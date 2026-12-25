# -*- coding: utf-8 -*-
"""المكتب 7: التخطيط والجدولة. يجمع بصورة وحدة:
- جدول اليوم: كل موعد نشر وحالته (جاهز، منشور، فشل، ملغي، أوقفه الفرز أو الجودة).
- توازن المحتوى آخر 7 أيام (أخبار، تعليم، إعلان) من سجل مكتب الفرز، ويقترح التصحيح.
- حدود المنصات اليوم (تيك توك 15 بالـ API، إنستغرام 25، وغيرها).
- خطة فيديوهات القناة (office7.py) تبقى جزء من هذا المكتب."""
import datetime as dt
from common import MODES, OFF2, OFF3, now, jread, settings

LIMITS = dict(tiktok=(15, "تيك توك"), instagram=(25, "إنستغرام"), facebook=(50, "فيسبوك"), telegram=(200, "تلكرام"))
SAT, SUN = ("recap", "stat", "lesson", "quiz"), ("sunind", "sunpoll", "promo", "prep")

def slots(d=None):
    d = d or now().date(); st = settings(); wd = d.weekday(); out = []
    modes = SAT if wd == 5 else SUN if wd == 6 else (("morning", "noon", "afternoon", "evening") if wd in st.get("days", [0, 1, 2, 3, 4]) else ())
    for m in modes:
        cfg = st.get(m) or {}
        if not cfg.get("on", True): continue
        pj = jread(OFF2 / str(d) / MODES[m][0] / "post.json", {}) or {}
        out.append(dict(mode=m, name=MODES[m][1], time=cfg.get("time", ""), status=pj.get("status") or ("ينتظر" if not pj else "جاهز"),
                        kind=pj.get("kind"), title=(pj.get("caption") or "").split("\n")[0][:70]))
    pr = st.get("products") or {}
    if pr.get("on"): out.append(dict(mode="product", name="منتج MQL5", time=pr.get("time", ""), status="حسب الموافقة", kind="robot", title=""))
    p2 = st.get("plan2") or {}; sh = st.get("short") or {}
    if p2.get("on"):      # خطة الريلين: موعدين لكل الريلز
        out += [dict(mode="reel", name="ريل اليوم", time=s["time"], status="حسب الدور", kind="reel", title="") for s in p2.get("slots", []) if s.get("source", "auto") != "off"]
        return sorted(out, key=lambda x: x["time"])
    if sh.get("on", True):
        pj = jread(OFF2 / str(d) / "شورت" / "يومي" / "post.json", {}) or {}
        out.append(dict(mode="short", name="الشورت اليومي", time=sh.get("time", "11:00"), status=pj.get("status") or "ينتظر",
                        kind="short", title=pj.get("title", "")))
    ar = st.get("appreels") or {}
    if ar.get("on", True):
        pj = jread(OFF2 / str(d) / "شورت" / "برنامج" / "post.json", {}) or {}
        out.append(dict(mode="short-برنامج", name="ريل شرح البرنامج", time=ar.get("time", "19:30"), status=pj.get("status") or "ينتظر",
                        kind="appreel", title=pj.get("title", "")))
    return sorted(out, key=lambda x: x["time"])

def balance(days=7):
    L = jread(OFF3 / "سجل الفرز.json", []) or []; since = str(now().date() - dt.timedelta(days=days - 1))
    c = dict(news=0, edu=0, ad=0)
    for e in L:
        if e.get("date", "") >= since and e.get("status") == "منشور" and not e.get("mode", "").startswith("tg-"): c[e["cat"]] = c.get(e["cat"], 0) + 1
    tot = sum(c.values()) or 1; pct = {k: round(100 * v / tot) for k, v in c.items()}
    tips = []
    if pct["ad"] > 25: tips.append("الإعلانات أكثر من ربع المنشور، خفف البرنامج والروبوتات")
    if pct["edu"] < 30: tips.append("التعليم قليل، خلي بوست الظهر فيديو من القناة أو موضوع تعليمي")
    if pct["news"] > 65: tips.append("الأخبار مسيطرة، خلي العصر موضوع تعليمي")
    return dict(count=c, pct=pct, tips=tips or ["التوازن زين"])

def usage(d=None):
    d = str(d or now().date()); u = dict(tiktok=0, instagram=0, facebook=0, telegram=0)
    for p in (OFF2 / d).glob("**/post.json"):
        j = jread(p, {}) or {}
        u["facebook"] += bool(j.get("fb_post_id")); u["instagram"] += bool(j.get("ig_media_id"))
        u["telegram"] += bool(j.get("tg_message_id")); u["tiktok"] += bool(j.get("tt_post_id"))
    for p in (OFF2.parent / "6 - منتجات MQL5" / "البوستات").glob("*/post.json"):
        j = jread(p, {}) or {}
        if (j.get("published_at") or "").startswith(d):
            u["facebook"] += bool(j.get("fb_post_id")); u["tiktok"] += bool(j.get("tt_post_id")); u["telegram"] += bool(j.get("tg_message_id"))
    waiting = len(jread(OFF3 / "التيك توك بالانتظار.json", []) or [])
    return {k: dict(used=v, limit=LIMITS[k][0], name=LIMITS[k][1], near=v >= LIMITS[k][0] * .8) for k, v in u.items()} | {"tiktok_waiting": waiting}

def today():
    return dict(at=now().strftime("%Y-%m-%d %H:%M"), slots=slots(), balance=balance(), usage=usage())

if __name__ == "__main__":
    import json; print(json.dumps(today(), ensure_ascii=False, indent=1))
