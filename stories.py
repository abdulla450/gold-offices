# -*- coding: utf-8 -*-
"""الستوريات: صور 1080x1920 جاهزة تنحط بمجلد «وارد» (add)، وتنتشر كستوري بفيسبوك وإنستغرام بالتدريج. مطفية لحد ما settings.stories.on = true.
التيك توك ما يسمح بنشر ستوري تلقائي: البوت يدز لصاحب الصفحة أحسن ستوريات اليوم حتى ينشرهن من الموبايل. ما ينزل بوست عادي أبداً بدل الستوري.
py stories.py run | bot | status | add <jpg> <kind> [urgent] [title]"""
import shutil
import sys
from datetime import datetime, date, timedelta
from pathlib import Path

from common import ROOT, jread, jwrite, log, now, settings, cloud_live
import office3

BOX = ROOT / "11 - الستوريات"
IN = BOX / "وارد"
OUT = BOX / "منشور"
BAD = BOX / "ما انتشر"
STATE = BOX / "الحالة.json"
PROMO = {"product", "robot", "program", "promo", "ad"}
NEWS = {"news", "alert", "analysis"}
DEF = dict(
    on=False,
    per_day=9,
    start=8,
    end=24,
    gap=60,
    urgent_gap=15,
    promo_every=5,
    ig_max=40,
    facebook=True,
    instagram=True,
    bot=True,
    bot_time="18:00",
    bot_count=3,
    news_max=5,
    keep=2,
)

def cfg():
    d = DEF.copy()
    s = settings().get("stories") or {}
    d.update(s)
    return d

def add(src, kind, urgent=False, title="", source=""):
    p = Path(src)
    if not p.exists():
        raise ValueError(f"المصدر غير موجود: {src}")
    with open(p, "rb") as f:
        magic = f.read(2)
    if magic != b"\xff\xd8":
        raise ValueError("الملف ليس بصيغة JPEG صالحة (يفتقد بايتات FF D8)")
    
    IN.mkdir(parents=True, exist_ok=True)
    base_name = f"{now():%Y%m%d-%H%M%S}-{kind}"
    fname = f"{base_name}.jpg"
    target_jpg = IN / fname
    counter = 2
    while target_jpg.exists():
        fname = f"{base_name}-{counter}.jpg"
        target_jpg = IN / fname
        counter += 1
    
    target_json = target_jpg.with_suffix(".json")
    shutil.copy2(p, target_jpg)
    meta = {
        "kind": kind,
        "urgent": bool(urgent),
        "title": str(title),
        "source": str(source),
        "added": now().isoformat()
    }
    jwrite(target_json, meta)
    return target_jpg.name

def waiting():
    if not IN.exists():
        return []
    items = []
    for jpg_path in IN.glob("*.jpg"):
        json_path = jpg_path.with_suffix(".json")
        if json_path.exists():
            meta = jread(json_path, {}) or {}
            meta["name"] = jpg_path.name
            items.append((jpg_path, meta))
    
    items.sort(key=lambda x: (0 if x[1].get("urgent") else 1, x[1].get("added", "")))
    return [meta for _, meta in items]

def drop(item, why):
    name = item["name"]
    jpg_p = IN / name
    json_p = jpg_p.with_suffix(".json")
    
    today_str = str(now().date())
    bad_dir = BAD / today_str
    bad_dir.mkdir(parents=True, exist_ok=True)
    
    meta = jread(json_p, {}) or {}
    meta["why"] = why
    meta["dropped"] = now().isoformat()
    
    if json_p.exists():
        jwrite(bad_dir / json_p.name, meta)
        json_p.unlink(missing_ok=True)
    if jpg_p.exists():
        shutil.move(str(jpg_p), str(bad_dir / jpg_p.name))
        
    log("الستوريات", f"شلت {name}: {why}")

def today_list(st):
    return st.setdefault("days", {}).setdefault(str(now().date()), [])

def pick(st, c, dry=False):
    current_time = now()
    hour = current_time.hour
    if not (c["start"] <= hour < c["end"]):
        return None
    
    t_list = today_list(st)
    if len(t_list) >= c["per_day"]:
        return None
    
    w = waiting()
    for item in w:
        added_str = item.get("added")
        if added_str:
            try:
                added_dt = datetime.fromisoformat(added_str)
                age_hours = (current_time - added_dt).total_seconds() / 3600
                is_urgent = item.get("urgent", False)
                if (is_urgent and age_hours > 3) or (not is_urgent and age_hours > 24):
                    if not dry:
                        drop(item, "قديم")
                    item["stale"] = True
            except Exception:
                pass
    
    w = [x for x in w if not x.get("stale")]
    if not w:
        return None
    
    w.sort(key=lambda x: 0 if x.get("kind") in ("price", "mithqal") else 1)

    last_str = st.get("last")
    last_dt = None
    if last_str:
        try:
            last_dt = datetime.fromisoformat(last_str)
        except Exception:
            pass
    
    recent = st.get("recent", [])
    promo_limit = c.get("promo_every", 5) - 1
    
    for item in w:
        is_urgent = item.get("urgent", False)
        req_gap = c["urgent_gap"] if is_urgent else c["gap"]
        
        if last_dt:
            minutes_since_last = (current_time - last_dt).total_seconds() / 60
            if minutes_since_last < req_gap:
                continue
        
        kind = item.get("kind", "")
        if kind in NEWS and not is_urgent:
            news_count = sum(1 for entry in t_list if entry.get("kind") in NEWS)
            if news_count >= c["news_max"] or len(t_list) >= c["per_day"] - c["keep"]:
                continue

        if kind in PROMO:
            last_kinds = recent[-promo_limit:] if promo_limit > 0 else []
            if any(k in PROMO for k in last_kinds):
                continue
        
        return item
    
    return None

def fb_story(jpg):
    res = office3.call("POST", f"{office3.PAGE}/photos", {"published": "false"}, files={"source": Path(jpg)})
    pid = res["id"]
    r = office3.call("POST", f"{office3.PAGE}/photo_stories", {"photo_id": pid})
    return (pid, r.get("post_id") or r.get("id"))

def ig_story(pid, c):
    ig = office3.ig_account()
    q = office3.call("GET", f"{ig}/content_publishing_limit", {"fields": "quota_usage"})
    used = ((q.get("data") or [{}])[0]).get("quota_usage", 0)
    if used >= c["ig_max"]:
        raise office3.FBError("حد إنستغرام اليومي قريب")
    
    imgs_data = office3.call("GET", pid, {"fields": "images"})
    imgs = imgs_data.get("images", [])
    if not imgs:
        raise office3.FBError("لا توجد صور للستوري في إنستغرام")
    widest = max(imgs, key=lambda x: x.get("width", 0))
    url = widest["source"]
    
    cid_res = office3.call("POST", f"{ig}/media", {"image_url": url, "media_type": "STORIES"})
    cid = cid_res["id"]
    office3.ig_wait(cid)
    pub_res = office3.call("POST", f"{ig}/media_publish", {"creation_id": cid})
    return pub_res["id"]

def run():
    c = cfg()
    if not c["on"]:
        return
    if cloud_live():
        print("ملاحظة: النظام في وضع الاستعداد (Cloud Live)، لا يتم النشر.")
        return
    if office3.fb_down():      # ميتا رافضة المفتاح (190): الستوريات تنتظر بالوارد، ما تنشال ولا نلح على ميتا
        return
    
    st = jread(STATE, {}) or {}
    item = pick(st, c)
    if not item:
        jwrite(STATE, st)
        return
    
    jpg_path = IN / item["name"]
    if not jpg_path.exists():
        return
    
    fb = None
    pid = None
    ig = None
    reasons = []
    
    fb_attempted = c.get("facebook", True)
    ig_attempted = c.get("instagram", True)
    
    if fb_attempted:
        try:
            pid, fb = fb_story(jpg_path)
        except Exception as e:
            reasons.append(f"فيسبوك: {e}")
            log("الستوريات", f"خطأ فيسبوك {item['name']}: {e}")
    
    if ig_attempted:
        if not pid:
            try:
                res = office3.call("POST", f"{office3.PAGE}/photos", {"published": "false"}, files={"source": jpg_path})
                pid = res["id"]
            except Exception as e:
                reasons.append(f"رفع إنستغرام: {e}")
                log("الستوريات", f"خطأ رفع إنستغرام {item['name']}: {e}")
        if pid:
            try:
                ig = ig_story(pid, c)
            except Exception as e:
                reasons.append(f"إنستغرام: {e}")
                log("الستوريات", f"خطأ إنستغرام {item['name']}: {e}")
    
    if not fb and not ig:      # ولا منصة أخذته: ينشال بدون إعادة
        reason_str = ", ".join(reasons) if reasons else "فشل النشر"
        drop(item, "ما انتشر: " + reason_str)
        return
    
    today_str = str(now().date())
    out_dir = OUT / today_str
    out_dir.mkdir(parents=True, exist_ok=True)
    
    json_p = jpg_path.with_suffix(".json")
    meta = jread(json_p, {}) or {}
    meta["fb"] = fb
    meta["ig"] = ig
    meta["at"] = now().isoformat()
    
    jwrite(out_dir / json_p.name, meta)
    json_p.unlink(missing_ok=True)
    shutil.move(str(jpg_path), str(out_dir / jpg_path.name))
    
    t_list = today_list(st)
    hh_mm = now().strftime("%H:%M")
    t_list.append(dict(at=hh_mm, name=item["name"], kind=item["kind"], title=item.get("title", ""), fb=fb, ig=ig))
    
    st["last"] = now().isoformat()
    st["recent"] = (st.get("recent", []) + [item["kind"]])[-10:]
    
    days = st.get("days", {})
    if len(days) > 14:
        sorted_days = sorted(days.keys())
        for d_key in sorted_days[:-14]:
            days.pop(d_key, None)
            
    jwrite(STATE, st)
    log("الستوريات", f"نشرت {item['name']} (fb: {fb}, ig: {ig})")

def bot():
    c = cfg()
    if not c["on"] or not c.get("bot", True):
        return
    
    st = jread(STATE, {}) or {}
    today_str = str(now().date())
    if st.get("bot_date") == today_str:
        return
    
    if now().strftime("%H:%M") < c.get("bot_time", "18:00"):
        return
    
    chat = (jread(ROOT / "3 - النشر والمتابعة" / "بوت صاحب الصفحة.json", {}) or {}).get("chat_id")
    if not chat:
        return
    
    out_dir = OUT / today_str
    if not out_dir.exists():
        return
    
    candidates = []
    for jpg_p in out_dir.glob("*.jpg"):
        json_p = jpg_p.with_suffix(".json")
        meta = jread(json_p, {}) or {}
        meta["path"] = jpg_p
        mtime = jpg_p.stat().st_mtime
        candidates.append((mtime, meta))
    
    if not candidates:
        return
    
    candidates.sort(key=lambda x: x[0], reverse=True)
    raw_items = [item for _, item in candidates]
    
    selected = []
    picked_kinds = set()
    
    for item in raw_items:
        if len(selected) >= c.get("bot_count", 3):
            break
        kind = item.get("kind", "")
        if kind not in NEWS and kind not in picked_kinds:
            selected.append(item)
            picked_kinds.add(kind)
            
    if len(selected) < c.get("bot_count", 3):
        for item in raw_items:
            if len(selected) >= c.get("bot_count", 3):
                break
            if item not in selected and item.get("kind", "") not in NEWS:
                selected.append(item)
                
    if len(selected) < c.get("bot_count", 3):
        for item in raw_items:
            if len(selected) >= c.get("bot_count", 3):
                break
            kind = item.get("kind", "")
            if item in selected:
                continue
            if kind not in picked_kinds:
                selected.append(item)
                picked_kinds.add(kind)
                
    if len(selected) < c.get("bot_count", 3):
        for item in raw_items:
            if len(selected) >= c.get("bot_count", 3):
                break
            if item not in selected:
                selected.append(item)
                
    if not selected:
        return
    
    for item in selected:
        try:
            path = item["path"]
            title = item.get("title") or item.get("kind", "")
            try: office3.tg_call("sendDocument", {"chat_id": chat, "caption": title}, files={"document": path})      # ملف = بدون ضغط
            except Exception: office3.tg_call("sendPhoto", {"chat_id": chat, "caption": title}, files={"photo": path})      # الجسر ما يسمح بالملفات بعد: صورة (تلكرام يصغرها)
        except Exception as e:
            log("الستوريات", f"البوت ما دز ستوري {path.name}: {e}")
    try: office3.tg_call("sendMessage", {"chat_id": chat, "text": "📲 ستوريات اليوم للتيك توك: احفظهن وانشرهن من الموبايل (التيك توك ما يسمح بنشر الستوري تلقائياً)."})
    except Exception as e: log("الستوريات", f"البوت ما دز الرسالة: {e}")

    st["bot_date"] = today_str
    jwrite(STATE, st)

def status():
    c = cfg()
    on_status = "مفعل" if c["on"] else "متوقف"
    w = waiting()
    w_count = len(w)
    st = jread(STATE, {}) or {}
    t_list = today_list(st)
    
    chosen = pick(st, c, dry=True)
    
    print(f"حالة الستوريات: {on_status}")
    print(f"الانتظار: {w_count} ستوري")
    print(f"المنشور اليوم: {len(t_list)}")
    for item in t_list:
        print(f" - [{item.get('at')}] {item.get('kind')} : {item.get('title') or item.get('name')}")
    if chosen:
        print(f"سيتم نشر التالي: {chosen.get('name')} ({chosen.get('kind')})")
    else:
        print("لا يوجد ستوري مختار للنشر الآن.")

def main():
    args = sys.argv[1:]
    cmd = args[0] if args else "status"
    
    if cmd == "run":
        run()
    elif cmd == "bot":
        bot()
    elif cmd == "add":
        if len(args) < 3:
            print("الاستخدام: python stories.py add <jpg> <kind> [urgent] [title]")
            return
        src = args[1]
        kind = args[2]
        urgent = False
        title = ""
        source = ""
        if len(args) > 3:
            val = args[3]
            if val.lower() in ("true", "1", "yes", "urgent", "عاجل"):
                urgent = True
                if len(args) > 4:
                    title = args[4]
            else:
                title = val
                if len(args) > 4 and args[4].lower() in ("true", "1", "yes", "urgent", "عاجل"):
                    urgent = True
        try:
            name = add(src, kind, urgent=urgent, title=title, source=source)
            print(f"تمت الإضافة بنجاح: {name}")
        except Exception as e:
            print(f"خطأ في الإضافة: {e}")
    else:
        status()

if __name__ == "__main__":
    main()
