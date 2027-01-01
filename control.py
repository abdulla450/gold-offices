# -*- coding: utf-8 -*-
"""التحكم من تطبيق المتابعة: بأول كل جولة ياخذ التغييرات اللي دزها صاحب الصفحة من التطبيق (الجسر يحفظها)، يطبقها على الإعدادات، ويبلغه بالبوت.
بس الإعدادات اللي بـ WL تتغير، وبس للقيم المسموحة (نفس القائمة بـ relay/functions/control.js).
py control.py | dry | list"""
import sys, json, re, urllib.request
import office3
from common import SETTINGS, jread, jwrite, log, settings

B = (True, False)
HM = lambda v: isinstance(v, str) and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", v) is not None
WL = {"auto_publish": B, "watchdog.on": B, "price_looks.on": B,
      "alerts.on": B, "alerts.news": B, "alerts.max": (0, 1, 2, 3, 4, 5, 6, 8, 10), "tg_news.on": B, "tg_news.every": (30, 60, 120, 180),
      "edu3.on": B, "edu3.every": (3, 6), "products.on": B, "products.time": HM, "tt_daily.on": B,
      "morning.on": B, "noon.on": B, "afternoon.on": B, "evening.on": B}
NAMES = {"auto_publish": "النشر التلقائي كله", "watchdog.on": "تنبيه الأعطال", "price_looks.on": "أشكال ريل السعر", "alerts.on": "التنبيهات والأخبار العاجلة", "alerts.news": "أخبار المصادر",
         "alerts.max": "حد التنبيهات باليوم", "tg_news.on": "أخبار التلكرام", "tg_news.every": "أخبار التلكرام كل (دقيقة)", "edu3.on": "بوستات التعليم", "edu3.every": "التعليم كل (ساعة)",
         "products.on": "بوست منتجات MQL5", "products.time": "وقت بوست المنتجات", "tt_daily.on": "فيديو التيك توك اليومي",
         "morning.on": "بوست الصبح", "noon.on": "بوست الظهر", "afternoon.on": "بوست العصر", "evening.on": "بوست المسا"}

def allowed(path, v):
    w = WL.get(path)
    if w is None or (isinstance(v, bool) and w is not B and not callable(w)): return False      # True ما يصير رقم 1
    return w(v) if callable(w) else v in w and type(v) is type(next(x for x in w if x == v))

def get_(s, path):
    for k in path.split("."): s = (s or {}).get(k)
    return s

def set_(s, path, v):
    *a, last = path.split(".")
    for k in a: s = s.setdefault(k, {})
    s[last] = v

def current():
    """القيم هسه، حتى التطبيق يرسم الأزرار."""
    st = settings(); return {p: get_(st, p) for p in WL}

def call(method, body=None):
    req = urllib.request.Request(office3.RELAY.rstrip("/") + "/control", data=None if body is None else json.dumps(body).encode(), method=method,
                                 headers={"content-type": "application/json", "x-relay-key": office3.RELAY_KEY, "user-agent": "gold-offices"})
    return json.loads(urllib.request.urlopen(req, timeout=20).read())

def run(dry=False):
    if not (office3.RELAY and office3.RELAY_KEY): return []
    L = call("GET").get("pending") or []
    if not L: return []
    raw = jread(SETTINGS, {}) or {}; done, bad = [], []
    for x in sorted(L, key=lambda x: x.get("at", 0)):
        p, v = x.get("path"), x.get("value")
        if not allowed(p, v): bad.append(x); continue
        full = settings(); base = get_(full, p.rsplit(".", 1)[0]) if "." in p else None
        if "." in p and get_(raw, p.rsplit(".", 1)[0]) is None and isinstance(base, dict): set_(raw, p.rsplit(".", 1)[0], dict(base))      # القسم من القيم الأصلية
        old = get_(full, p); set_(raw, p, v); done.append((x, old))
    if dry: return [(x["path"], old, x["value"]) for x, old in done]
    if done: jwrite(SETTINGS, raw)
    call("DELETE", {"ids": [x["id"] for x, _ in done] + [x["id"] for x in bad]})
    show = lambda v: "شغّال" if v is True else "مطفي" if v is False else str(v)
    lines = [f"{NAMES.get(x['path'], x['path'])}: {show(old)} ← {show(x['value'])}" for x, old in done]
    if lines:
        log("التحكم", "من التطبيق: " + "، ".join(lines))
        try:
            import owner; owner.send("📱 تغيّر من التطبيق:\n" + "\n".join(lines))
        except Exception: pass
    if bad: log("التحكم", f"رفضت {len(bad)} تغيير مو مسموح")
    return lines

if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "run"
    if a == "list": print(json.dumps(current(), ensure_ascii=False, indent=1))
    else:
        try: print(run(dry=a == "dry"))
        except Exception as e: log("التحكم", f"خطأ: {type(e).__name__}: {str(e)[:150]}")
