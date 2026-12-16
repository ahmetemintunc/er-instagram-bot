"""Sıradaki videoyu Instagram Reels olarak paylaşır. queue.json sırayla işlenir."""
import json, os, subprocess, sys, time, datetime, urllib.parse, urllib.request, urllib.error

API = "https://graph.facebook.com"  # Unified Login, system-user token
IG_ID = "17841463482641954"  # @explorersroadmap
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
    dry = os.environ.get("DRY_RUN") == "true"
    if dry:
        print("Hesap:", call(IG_ID, {"fields": "username"}))
    queue = json.load(open("queue.json", encoding="utf-8"))
    now = datetime.datetime.now(TR)
    today = now.date().isoformat()
    slot = os.environ.get("SLOT") or ("ogle" if now.hour < 15 else "aksam")
    if not dry and any(i.get("tarih") == today and i.get("slot") == slot for i in queue):
        print("Bu saat için zaten paylaşım yapıldı:", slot); return
    # Sadece Ahmet'in onayladığı videolar paylaşılır
    item = next((i for i in queue if i.get("onay") and not i.get("durum")), None)
    if not item:
        print("Onaylı video yok, paylaşım yapılmadı"); return
    url = os.environ["BASE_URL"].rstrip("/") + "/videos/" + urllib.parse.quote(item["dosya"])
    print("Sıradaki:", item["dosya"], url)
    if dry:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
            print("Video erişilebilir:", r.status, r.headers.get("Content-Type"))
        return
    for deneme in range(3):  # Instagram bazen geçici ERROR döndürüyor, yayından önce tekrar dene
        cid = call(f"{IG_ID}/media", {"media_type": "REELS", "video_url": url, "caption": item["aciklama"]}, post=True)["id"]
        for _ in range(20):
            info = call(cid, {"fields": "status_code,status"})
            status = info["status_code"]
            if status in ("FINISHED", "ERROR", "EXPIRED"):
                break
            time.sleep(30)
        if status == "FINISHED":
            break
        print(f"Deneme {deneme + 1} olmadı: {status} - {info.get('status')}")
        time.sleep(60)
    else:
        sys.exit("Video 3 denemede işlenemedi")
    # Önce ayır, sonra yayınla: aynı video iki kez paylaşılmasın
    item.update(durum="gonderiliyor", tarih=today, slot=slot)
    save(queue, f"gonderiliyor: {item['dosya']}")
    res = call(f"{IG_ID}/media_publish", {"creation_id": cid}, post=True)
    item.update(durum="paylasildi", media_id=res["id"])
    save(queue, f"paylasildi: {item['dosya']}")
    print("Paylaşıldı:", res["id"])

if __name__ == "__main__":
    main()
