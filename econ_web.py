# -*- coding: utf-8 -*-
"""جلب نتائج الأحداث الاقتصادية الفعلية من تقويم ناسداك ومطابقتها مع التقويم."""
import json, os, re, sys, urllib.request, datetime as dt

def parse(s):
    if s is None: return None
    s_str = str(s).strip()
    if not s_str or s_str == "&nbsp;" or s_str.lower() == "none": return None
    clean = s_str.replace(",", "").strip()
    mult = 1.0
    if clean.endswith("%"):
        clean = clean[:-1].strip()
    elif clean.endswith("K") or clean.endswith("k"):
        clean = clean[:-1].strip()
        mult = 1000.0
    elif clean.endswith("M") or clean.endswith("m"):
        clean = clean[:-1].strip()
        mult = 1000000.0
    elif clean.endswith("B") or clean.endswith("b"):
        clean = clean[:-1].strip()
        mult = 1000000000.0
    try:
        return float(clean) * mult
    except (ValueError, TypeError):
        return None

def fetch(day):
    """أسطر أمريكا ليوم نيويورك. المصدر ياخذ تاريخ اليوم اللي بعده. من السحابة نمر بالجسر لأن المصدر يحظر سيرفراتها."""
    q = "economicevents?date=" + str(dt.date.fromisoformat(day) + dt.timedelta(days=1))
    T = [("https://api.nasdaq.com/api/calendar/" + q, {})]
    url, key = os.environ.get("TG_RELAY_URL"), os.environ.get("TG_RELAY_KEY")
    if url and key: T.insert(0 if sys.platform != "win32" else 1, (url.rstrip("/") + "/econ?date=" + q[-10:], {"x-relay-key": key}))
    for u, h in T:
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json", **h}), timeout=15).read())
            return [r for r in (d.get("data") or {}).get("rows") or [] if r.get("country") == "United States"]
        except Exception: continue
    return []

DROP = {"m", "q", "y", "s", "index", "change", "the", "of", "us", "final", "prelim", "fed", "weekly"}

def words(name):
    w = set(re.findall(r"\w+", name.lower().replace("philly", "philadelphia"))) - DROP
    return w - {"nonfarm"} if "adp" in w else w

def match(e, rows):
    """نتيجة الحدث من أسطر نفس الوقت: لازم الاسم نفسه بالضبط. وإذا أكثر من سطر بنفس الاسم (شهري وسنوي) نختار بالرقم السابق، وإذا مو واضح نرجع None."""
    k = 1 if e.get("unit") == 1 else 1000 ** (e.get("mult") or 0); C = []
    for r in rows:
        a = parse(r.get("actual")); p = parse(r.get("previous"))
        if words(r.get("eventName") or "") != words(e["name"]): continue
        pct = "%" in f"{r.get('actual')}{r.get('previous')}{r.get('consensus')}"
        if pct != (e.get("unit") == 1): continue
        C.append((None if p is None or e.get("prev") is None else abs(p / k - e["prev"]), a))
    if len(C) == 1:
        d, a = C[0]
        if a is None or (e.get("unit") == 1 and (d is None or d > 1)): return None      # نسبة بعيدة عن السابق: ممكن شهري بدل سنوي
    elif C:
        if any(d is None for d, _ in C): return None
        C.sort(key=lambda c: c[0]); d, a = C[0]
        if a is None or d > .35 * C[1][0]: return None
    else: return None
    return round(a / k, max(0, e.get("digits", 1)))

def fill(events, t0, off):
    """يكمل النتائج الناقصة لأحداث آخر 6 ساعات. e['t'] بتوقيت السيرفر، و off الفرق عن العالمي."""
    import web
    got = {}
    for e in events:
        u = e["t"] - off
        if e.get("imp", 0) < 2 or e.get("actual") is not None or not 0 <= t0 - u <= 6 * 3600: continue
        ny = dt.datetime.fromtimestamp(u + web.ny_offset(u), dt.timezone.utc); day = str(ny.date())
        if day not in got: got[day] = fetch(day)
        a = match(e, [r for r in got[day] if (r.get("gmt") or "").strip() == f"{ny:%H:%M}"])
        if a is not None: e["actual"] = a
    return events
