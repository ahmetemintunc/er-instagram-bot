"""Sıradaki videoyu Instagram Reels olarak paylaşır. queue.json sırayla işlenir."""
import json, os, subprocess, sys, time, datetime, urllib.parse, urllib.request, urllib.error

API = "https://graph.instagram.com"
TR = datetime.timezone(datetime.timedelta(hours=3))

def call(path, params, post=False):
    q = urllib.parse.urlencode(dict(params, access_token=os.environ["IG_TOKEN"]))
    req = urllib.request.Request(f"{API}/{path}" + ("" if post else "?" + q), data=q.encode() if post else None)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Instagram hatası {e.code}: {e.read().decode()[:500]}")

def save(queue, msg):
    with open("queue.json", "w", encoding="utf-8") as f:
        json.dump(queue, f, ensure_ascii=False, indent=1)
    subprocess.run(["git", "commit", "-am", msg], check=True)
    subprocess.run(["git", "push"], check=True)

def main():
    queue = json.load(open("queue.json", encoding="utf-8"))
    today = datetime.datetime.now(TR).date().isoformat()
    if any(i.get("tarih") == today for i in queue):
        print("Bugün zaten işlem yapıldı"); return
    item = next((i for i in queue if not i.get("durum")), None)
    if not item:
        sys.exit("Sıra bitti, queue.json'a yeni video ekle")
    url = os.environ["BASE_URL"].rstrip("/") + "/videos/" + urllib.parse.quote(item["dosya"])
    print("Sıradaki:", item["dosya"], url)
    if os.environ.get("DRY_RUN") == "true":
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
            print("Video erişilebilir:", r.status, r.headers.get("Content-Type"))
        print("Hesap:", call("me", {"fields": "user_id,username"}))
        return
    me = call("me", {"fields": "user_id"})["user_id"]
    cid = call(f"{me}/media", {"media_type": "REELS", "video_url": url, "caption": item["aciklama"]}, post=True)["id"]
    for _ in range(20):
        status = call(cid, {"fields": "status_code"})["status_code"]
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            sys.exit(f"Video işlenemedi: {status}")
        time.sleep(30)
    else:
        sys.exit("Video 10 dakikada işlenmedi")
    # Önce ayır, sonra yayınla: aynı video iki kez paylaşılmasın
    item.update(durum="gonderiliyor", tarih=today)
    save(queue, f"gonderiliyor: {item['dosya']}")
    res = call(f"{me}/media_publish", {"creation_id": cid}, post=True)
    item.update(durum="paylasildi", media_id=res["id"])
    save(queue, f"paylasildi: {item['dosya']}")
    print("Paylaşıldı:", res["id"])

if __name__ == "__main__":
    main()
