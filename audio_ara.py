"""Instagram Audio API'de konulara göre müzik arar, sonucu audio_katalog.json'a yazar (paylaşım yapmaz)."""
import json, os, urllib.parse, urllib.request, urllib.error
API = "https://graph.facebook.com"
IG_ID = "17841463482641954"
SORGULAR = ["instrumental", "chill", "travel", "acoustic guitar", "piano", "upbeat", "happy", "summer", "cinematic",
            "lofi", "jazz", "bossa nova", "vacation", "adventure", "relaxing", "uplifting", "tropical", "world", "flamenco", "classical"]
def ara(q):
    p = {"audio_type": "music", "user_id": IG_ID, "access_token": os.environ["IG_TOKEN"]}
    if q: p["search_query"] = q
    try:
        with urllib.request.urlopen(f"{API}/ig_audio?" + urllib.parse.urlencode(p), timeout=60) as r:
            return json.load(r).get("audio", [])
    except urllib.error.HTTPError as e:
        print("Hata", q, e.code, e.read().decode()[:200]); return []
kat = {}
for q in [""] + SORGULAR:
    for a in ara(q):
        k = a["audio_id"]
        d = kat.setdefault(k, {"id": k, "sanatci": a.get("display_artist"), "ad": a.get("title"), "sure_sn": round((a.get("duration_in_ms") or 0) / 1000), "dinle": a.get("on_platform_audio_preview_link"), "sorgular": []})
        d["sorgular"].append(q or "trend")
    print(q or "trend", "->", len(kat), "benzersiz")
json.dump(list(kat.values()), open("audio_katalog.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("Toplam:", len(kat))
