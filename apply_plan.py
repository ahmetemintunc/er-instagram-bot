"""Uygulamadaki planı (oto/plan) queue.json'a işler: python apply_plan.py plan.json
Onay alanına ve paylaşılmış kayıtlara dokunmaz, kuyruğa yeni video eklemez."""
import json, re, sys

def apply(queue, plan):
    for n, i in enumerate(queue):
        i.setdefault("sira", n)
    done = [i for i in queue if i.get("durum")]
    rest = sorted((i for i in queue if not i.get("durum")), key=lambda i: i["sira"])
    pos = {f: n for n, f in enumerate(plan.get("order") or [])}
    rest.sort(key=lambda i: pos.get(i["dosya"], len(pos)))  # planda olmayanlar sona
    hold, caps, times = set(plan.get("hold") or []), plan.get("cap") or {}, plan.get("time") or {}
    for i in rest:
        f = i["dosya"]
        if f in hold: i["beklet"] = True
        else: i.pop("beklet", None)
        if f in caps:
            text = str(caps[f]).strip()
            if not text or len(text) > 2200: sys.exit(f"Açıklama boş ya da 2200 karakterden uzun: {f}")
            i.setdefault("asil_aciklama", i["aciklama"]); i["aciklama"] = text
        elif "asil_aciklama" in i:
            i["aciklama"] = i.pop("asil_aciklama")
        if f in times:
            if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d", str(times[f])): sys.exit(f"Saat biçimi hatalı: {f}")
            i["saat"] = times[f]
        else: i.pop("saat", None)
    unknown = sorted((set(pos) | hold | set(caps) | set(times)) - {i["dosya"] for i in queue})
    return done + rest, unknown

if __name__ == "__main__":
    queue = json.load(open("queue.json", encoding="utf-8"))
    queue, unknown = apply(queue, json.load(open(sys.argv[1], encoding="utf-8")))
    with open("queue.json", "w", encoding="utf-8") as f:
        json.dump(queue, f, ensure_ascii=False, indent=1)
    print("Kuyrukta olmayan (eklenmedi):", unknown)
    print("Sıradakiler:", [i["dosya"] for i in queue if not i.get("durum") and not i.get("beklet")][:3])
