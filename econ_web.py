# -*- coding: utf-8 -*-
"""نتائج الأحداث الأمريكية بدون ميتاتريدر: من صفحة تقويم MQL5 العامة (نفس بيانات تقويم MT5 ونفس الأسماء، والوقت عالمي).
نقراها بس إذا اكو حدث طلع وقته وبعده بدون نتيجة."""
import re, html, urllib.request, datetime as dt

URL = "https://www.mql5.com/en/economic-calendar/united-states"
UNIT = {"K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}

def parse(s):
    m = re.search(r"(-?)\s*\$?\s*(-?[\d,]*\.?\d+)\s*([KMBT])?", s or "")
    return None if not m else (-1 if m[1] else 1) * float(m[2].replace(",", "")) * UNIT.get(m[3], 1)

def rows(page):
    """{(الوقت العالمي، الاسم): نص النتيجة}"""
    out = {}
    for x in re.findall(r'ec-table__item_inline">(.*?)</div>', page, re.S):
        t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", x))).strip()
        m = re.match(r"(\d{4}\.\d\d\.\d\d \d\d:\d\d), USD, (.+?), Actual: (.+?)(?:, Forecast: .*|, Previous: .*)?$", t)
        if m: out[(int(dt.datetime.strptime(m[1], "%Y.%m.%d %H:%M").replace(tzinfo=dt.timezone.utc).timestamp()), m[2].lower())] = m[3]
    return out

def fetch():
    try: return rows(urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=25).read().decode("utf-8", "replace"))
    except Exception: return {}

def fill(events, t0, off):
    """يكمل النتائج الناقصة لأحداث آخر 6 ساعات: نفس الاسم ونفس الدقيقة بالضبط. e['t'] بتوقيت السيرفر، و off الفرق عن العالمي."""
    W = [e for e in events if e.get("imp", 0) >= 2 and e.get("actual") is None and 0 <= t0 - (e["t"] - off) <= 6 * 3600 and (e.get("forecast") is not None or e.get("prev") is not None)]
    R = fetch() if W else {}
    for e in W:
        a = parse(R.get((e["t"] - off, e["name"].lower())))
        if a is not None: e["actual"] = round(a / 1000 ** (e.get("mult") or 0), max(0, e.get("digits", 1)))
    return events
