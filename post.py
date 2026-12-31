"""Sıradaki videoyu Instagram Reels olarak paylaşır. queue.json sırayla işlenir."""
import json, os, subprocess, sys, time, datetime, urllib.parse, urllib.request, urllib.error

API = "https://graph.facebook.com"  # Unified Login, system-user token
IG_ID = "17841463482641954"  # @explorersroadmap
TR = datetime.timezone(datetime.timedelta(hours=3))
SLOTS = {"ogle": "12:00", "aksam": "18:30", "gece": "23:00"}
# Her slot hangi sıradan video alır: "yeni" sırası (hat="yeni") sadece 18:30'a, diğerleri 12:00 ve 23:00'a gider
HAT = {"ogle": "eski", "aksam": "yeni", "gece": "eski"}
SLOT_BASLANGIC = {"gece": "2026-12-24"}  # 23:00 paylaşımı bu tarihten itibaren başlar
LATE = datetime.timedelta(hours=4)    # GitHub gecikirse bu süre içinde yine paylaş
AHEAD = datetime.timedelta(minutes=6)   # tetikleyici 5 dakikada bir gelir; bu kadar yakını bekle

def call(path, params, post=False):
    q = urllib.parse.urlencode(dict(params, access_token=os.environ["IG_TOKEN"]))
    req = urllib.request.Request(f"{API}/{path}" + ("" if post else "?" + q), data=q.encode() if post else None)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Instagram hatası {e.code}: {e.read().decode()[:500]}")

def pull():
    subprocess.run(["git", "pull", "--rebase"], check=True)

def save(queue, msg):
    with open("queue.json", "w", encoding="utf-8") as f:
        json.dump(queue, f, ensure_ascii=False, indent=1)
    subprocess.run(["git", "commit", "-am", msg], check=True)
    pull()
    subprocess.run(["git", "push"], check=True)

def load():
    return json.load(open("queue.json", encoding="utf-8"))

def candidates(queue, now):
    """(zaman, slot, video) listesi: paylaşılmayı bekleyenler, zaman sırasıyla."""
    # Sadece Ahmet'in onayladığı ve bekletilmeyen videolar paylaşılır
    free = [i for i in queue if i.get("onay") and not i.get("durum") and not i.get("beklet")]
    out, taken = [], set()
    for i in free:
        if not i.get("saat"):
            continue
        t = datetime.datetime.fromisoformat(i["saat"]).replace(tzinfo=TR)
        slot = next((s for s, h in SLOTS.items() if i["saat"][11:] == h), "ozel")
        taken.add(i["saat"])
        out.append((t, slot, i))
    ilk = {}
    for lane in set(HAT.values()):
        ilk[lane] = next((i for i in free if not i.get("saat") and i.get("hat", "eski") == lane), None)
    for day in (now.date() - datetime.timedelta(days=1), now.date(), now.date() + datetime.timedelta(days=1)):
        for slot, hour in sorted(SLOTS.items(), key=lambda kv: kv[1]):
            if day.isoformat() < SLOT_BASLANGIC.get(slot, "0000-00-00"):
                continue
            normal = ilk[HAT[slot]]
            key = f"{day.isoformat()}T{hour}"
            posted = any(i.get("tarih") == day.isoformat() and i.get("slot") == slot for i in queue)
            if normal and not posted and key not in taken:
                out.append((datetime.datetime.fromisoformat(key).replace(tzinfo=TR), slot, normal))
    return sorted((c for c in out if c[0] >= now - LATE), key=lambda c: c[0])

def main():
    dry = os.environ.get("DRY_RUN") == "true"
    if dry:
        print("Hesap:", call(IG_ID, {"fields": "username"}))
        # Audio API denemesi (sadece okuma): trend müzik listesi gelirse bot müzik ekleyebilir
        try:
            r = call("ig_audio", {"audio_type": "music", "user_id": IG_ID})
            for a in r.get("audio", [])[:10]:
                print("Müzik:", a.get("audio_id"), a.get("display_artist"), "-", a.get("title"), a.get("duration_in_ms"))
            print("Audio API çalışıyor, müzik sayısı:", len(r.get("audio", [])))
        except SystemExit as e:
            print("Audio API denemesi başarısız:", e)
    while True:
        queue, now = load(), datetime.datetime.now(TR)
        upcoming = candidates(queue, now)
        if not upcoming:
            print("Sırada onaylı video yok"); return
        t, slot, item = upcoming[0]
        if dry or t <= now:
            break
        if t - now > AHEAD:
            print("Şimdi paylaşılacak bir şey yok. Sıradaki:", item["dosya"], t.isoformat()); return
        time.sleep((t - now).total_seconds())
        pull()  # bekleme sırasında plan değişmiş olabilir
    today = t.date().isoformat()
    url = os.environ["BASE_URL"].rstrip("/") + "/videos/" + urllib.parse.quote(item["dosya"])
    print("Sıradaki:", item["dosya"], url)
    if dry:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
            print("Video erişilebilir:", r.status, r.headers.get("Content-Type"))
        return
    for deneme in range(3):  # Instagram bazen geçici ERROR döndürüyor, yayından önce tekrar dene
        params = {"media_type": "REELS", "video_url": url, "caption": item["aciklama"]}
        if item.get("audio_id") and deneme == 0:  # kuyrukta audio_id varsa Instagram kütüphanesinden müzik ekle; olmazsa videonun kendi sesiyle devam
            params["audio_configuration"] = json.dumps({"audio_id": item["audio_id"], "audio_volume": item.get("audio_volume", 100), "video_volume": item.get("video_volume", 0)})
            try:
                cid = call(f"{IG_ID}/media", params, post=True)["id"]
            except SystemExit as e:
                print("Müzikli kapsayıcı oluşmadı, müziksiz deneniyor:", e)
                params.pop("audio_configuration")
                cid = call(f"{IG_ID}/media", params, post=True)["id"]
        else:
            cid = call(f"{IG_ID}/media", params, post=True)["id"]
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
    # Video işlenirken plan değişmiş olabilir: güncel kuyruğu yeniden oku
    pull()
    queue = load()
    fresh = next((i for i in queue if i["dosya"] == item["dosya"]), None)
    keys = ("aciklama", "saat", "onay", "beklet", "durum")
    if not fresh or any(fresh.get(k) != item.get(k) for k in keys):
        print("Plan değişti, bu kez paylaşılmadı; bir sonraki kontrol yeni plana göre yapılır"); return
    item = fresh
    # Önce ayır, sonra yayınla: aynı video iki kez paylaşılmasın
    item.update(durum="gonderiliyor", tarih=today, slot=slot, zaman=datetime.datetime.now(TR).strftime("%Y-%m-%dT%H:%M"))
    save(queue, f"gonderiliyor: {item['dosya']}")
    res = call(f"{IG_ID}/media_publish", {"creation_id": cid}, post=True)
    item.update(durum="paylasildi", media_id=res["id"])
    save(queue, f"paylasildi: {item['dosya']}")
    print("Paylaşıldı:", res["id"])

if __name__ == "__main__":
    main()
