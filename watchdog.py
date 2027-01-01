# -*- coding: utf-8 -*-
"""منبه الأعطال: يقرا سجل التشغيل ويدز لصاحب الصفحة رسالة وحدة لكل عطل (وحدة ثانية من يرجع يشتغل)، وفوراً إذا بوست ما نزل.
py watchdog.py | dry | status"""
import sys, re, datetime as dt
import common
from common import OFF3, ROOT, BAGHDAD, jread, jwrite, log, now, settings

STATE = OFF3 / "منبه الأعطال.json"
LOG = ROOT / "سجل التشغيل.txt"
NAMES = dict(alerts="التنبيهات العاجلة", news="قراءة الأخبار", web="جلب السعر من النت", owner="بوت صاحب الصفحة", tgnews="أخبار التلكرام")
LINE = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}) \[(.*?)\] (.*)$")
OPEN_MIN, OPEN_N, CLOSE_MIN, MAX_MSG = 60, 6, 90, 6

def name(k):
    if k in NAMES: return NAMES[k]
    j = k.removeprefix("cloud-")
    for p, t in (("track-", "المتابعة"), ("reel-", "ريل"), ("price-", "تجهيز ريل السعر"), ("edu-", "بوست التعليم"), ("paper-", "ريل الكولاج")):
        if j.startswith(p): return f"{t} {j[len(p):]}"
    return common.LABELS.get(j, j)

def source_key(office, msg):
    if "خطأ بالتنبيهات" in msg: return "alerts"
    if "ما كدرت أقرا الأخبار" in msg: return "news"
    if office == "السحابة" and msg.startswith("فشل web"): return "web"
    if office == "بوت صاحب الصفحة" and "خطأ" in msg: return "owner"
    if "خطأ tgnews" in msg: return "tgnews"
    if office == "السحابة" and msg.startswith("فشل "):
        m = re.match(r"فشل ([^:\s]+)", msg)
        return "cloud-" + m.group(1) if m else None
    return None

def missed(office, msg):
    return ((office == "الريلين" and "مو جاهز" in msg) or (office == "ريل السعر" and ("ماكو ريل اليوم" in msg or "فشل ريل السعر" in msg))
            or "فشل النشر" in msg or "يوتيوب فشل" in msg)

def t(s): return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=BAGHDAD)

def check(dry=False):
    if not (settings().get("watchdog") or {"on": True}).get("on", True): return []
    n = now(); ns = f"{n:%Y-%m-%d %H:%M}"; st = jread(STATE, {}) or {}
    if not st.get("last"):
        if not dry: jwrite(STATE, dict(last=ns, open={}))
        return []
    last, opn, out = st["last"], st.setdefault("open", {}), []
    lines = LOG.read_text(encoding="utf-8", errors="replace").splitlines() if LOG.exists() else []
    for ln in lines:
        m = LINE.match(ln)
        if not m or m.group(1) <= last or m.group(2) == "المنبه": continue
        at, office, msg = m.groups()
        k = source_key(office, msg)
        if k:
            x = opn.setdefault(k, dict(since=at, n=0, sent=False))
            x.update(n=x["n"] + 1, seen=at, text=msg)
        if missed(office, msg) and not (office == "الريلين" and t(at).weekday() >= 5):      # ريل السعر ما إله يوم بالعطلة: مو عطل
            out.append(f"⛔ بوست ما نزل ({at[11:]}): {msg[:200]}")
    quiet = n.hour < 8
    for k, x in list(opn.items()):
        idle = (n - t(x["seen"])).total_seconds() / 60
        if idle > CLOSE_MIN:
            if x["sent"] and quiet: continue      # نخليه لحد الصبح حتى توصل رسالة الرجوع
            if x["sent"]: out.append(f"✅ رجع يشتغل: {name(k)}")
            del opn[k]; continue
        if not x["sent"] and not quiet and ((t(x["seen"]) - t(x["since"])).total_seconds() / 60 >= OPEN_MIN or x["n"] >= OPEN_N):
            out.append(f"⚠️ عطل: {name(k)} يفشل من الساعة {x['since'][11:]} ({x['n']} مرة). آخر خطأ: {x['text'][:160]}"); x["sent"] = True
    if len(out) > MAX_MSG: out = out[:MAX_MSG - 1] + [f"و{len(out) - MAX_MSG + 1} تنبيهات ثانية"]
    if dry: return out
    st["last"] = ns; jwrite(STATE, st)
    if out:
        import owner
        for m in out: owner.send(m)
        log("المنبه", f"دزيت {len(out)} تنبيه لصاحب الصفحة")
    return out

def status():
    st = jread(STATE, {}) or {}
    print("آخر فحص:", st.get("last", "-"))
    for k, x in (st.get("open") or {}).items(): print(f"  {name(k)}: من {x['since']}، {x['n']} مرة، انبعث: {x['sent']}")

if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "run"
    if a == "status": status()
    else:
        try:
            for m in check(dry=a == "dry"): print(m)
        except Exception as e: log("المنبه", f"خطأ: {type(e).__name__}: {str(e)[:150]}")
