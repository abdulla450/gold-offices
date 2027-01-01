# -*- coding: utf-8 -*-
"""المصدر البديل: إذا MetaTrader مسدود، يكمّل آخر بيانات محفوظة منه بأسعار من النت.
- الشموع الناقصة: عقود الذهب الآجلة (Yahoo، متأخرة حوالي 10 دقايق) معدلة على سعر وسيطك بالفرق الحقيقي بيناتهم.
- السعر الفوري هسه: gold-api.com.
يكتب نفس ملفات MT5 بمجلد خاص، وباقي المكاتب تشتغل عليه بدون أي تغيير. ما يكتب رقم الحساب أبداً."""
import json, os, time, zlib, calendar, statistics, urllib.request, urllib.parse, datetime as dt
from common import MT5, WEB, jread, log

STEP = dict(M1=60, M5=300, M15=900, M30=1800, H1=3600, H4=14400, D1=86400)
KEEP = dict(H1=8000, H4=3000, D1=2000)
FF = {"Federal Funds Rate": "Fed Interest Rate Decision", "Non-Farm Employment Change": "Nonfarm Payrolls", "Unemployment Claims": "Initial Jobless Claims",
      "ADP Non-Farm Employment Change": "ADP Nonfarm Employment Change", "ISM Services PMI": "ISM Services PMI", "Prelim UoM Consumer Sentiment": "Michigan Consumer Sentiment",
      "Revised UoM Consumer Sentiment": "Michigan Consumer Sentiment", "CB Consumer Confidence": "CB Consumer Confidence Index", "Advance GDP q/q": "GDP q/q", "Prelim GDP q/q": "GDP q/q",
      "Final GDP q/q": "GDP q/q", "Philly Fed Manufacturing Index": "Philadelphia Fed Manufacturing Index", "Empire State Manufacturing Index": "NY Fed Empire State Manufacturing Index"}

def get(u):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20).read())

def ny_offset(t):
    """فرق نيويورك عن غرينتش (توقيت صيفي: ثاني أحد بآذار إلى أول أحد بتشرين الثاني)."""
    y = dt.datetime.fromtimestamp(t, dt.timezone.utc).year
    sun = lambda m, n: [d for d in calendar.Calendar().itermonthdates(y, m) if d.month == m and d.weekday() == 6][n]
    a = calendar.timegm((*sun(3, 1).timetuple()[:3], 7, 0, 0)); b = calendar.timegm((*sun(11, 0).timetuple()[:3], 6, 0, 0))
    return -4 * 3600 if a <= t < b else -5 * 3600

def srv(t): return t + ny_offset(t) + 7 * 3600          # توقيت السيرفر: يوم التداول يبدي 5 المسا بنيويورك

def market_open(t=None):
    n = dt.datetime.fromtimestamp((t := t or time.time()) + ny_offset(t), dt.timezone.utc); w, h = n.weekday(), n.hour
    return not (w == 5 or (w == 4 and h >= 17) or (w == 6 and h < 18) or h == 17)

def yahoo(sym, interval, rng):
    try: return _yahoo("query1", sym, interval, rng)
    except Exception: return _yahoo("query2", sym, interval, rng)      # الخادم الثاني لياهو قبل ما نستسلم

def _yahoo(host, sym, interval, rng):
    u = f"https://{host}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?interval={interval}"; r = get(f"{u}&range={rng}")["chart"]["result"][0]
    if not r.get("timestamp"):      # ياهو يرجّع الفترات القصيرة فارغة أحياناً (30/12/2026): فترة أطول تجاوب
        r = get(f"{u}&range={'7d' if interval == '1m' else '1mo'}")["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    return [(t, o, h, l, c) for t, o, h, l, c in zip(r["timestamp"], q["open"], q["high"], q["low"], q["close"]) if None not in (o, h, l, c)]

def spot():
    d = get("https://api.gold-api.com/price/XAU"); at = dt.datetime.fromisoformat(d["updatedAt"].replace("Z", "+00:00")).timestamp()
    return float(d["price"]) if time.time() - at < 900 else None

def merge(base, new, step):
    """يكمّل شموع MT5 بالجديد: نفس الشمعة تتحدث، والباقي ينضاف."""
    B = {b[0]: list(b[:5]) + [b[5] if len(b) > 5 else 0] for b in base}
    for t, o, h, l, c in new:
        k = t // step * step; x = B.get(k)
        if x: x[2], x[3], x[4] = max(x[2], h), min(x[3], l), c
        else: B[k] = [k, o, h, l, c, 0]
    return [[v if i in (0, 5) else round(v, 2) for i, v in enumerate(B[k])] for k in sorted(B)]

def build(cut=None):
    """cut للتجربة فقط: يتصرف كأن MT5 انسد بهذا الوقت (UTC)."""
    F, H = jread(MT5 / "gold_feed.json", {}) or {}, jread(MT5 / "gold_history.json", {}) or {}
    t0 = time.time(); opened = market_open(t0); end = None if cut is None else srv(cut)
    base = {}
    for tf, st in STEP.items():
        B = {b[0]: b for b in H.get("tf", {}).get(tf, [])}; B.update({b[0]: b for b in F.get("tf", {}).get(tf, [])})
        base[tf] = [B[k] for k in sorted(B) if end is None or k + st <= end]
    only_spot = False
    try: y1 = [(srv(t), *r) for t, *r in yahoo("GC=F", "1m", "5d")]; y60 = [(srv(t), *r) for t, *r in yahoo("GC=F", "1h", "60d")]
    except Exception:
        s = spot() if MT5 == WEB else None      # بالسحابة: ياهو عطلان، نكمّل بالسعر الفوري بس حتى ريل السعر ما يفوت
        if s is None: raise
        only_spot = True; y1 = [(int(srv(t0)) // 60 * 60, s, s, s, s)]; y60 = []
        B = jread(WEB / "بديل السعر.json", {}) or {}
        if t0 - B.get("at", 0) > 3600: log("البديل", "ياهو ما جاوب، كملت بالسعر الفوري بس"); (WEB / "بديل السعر.json").write_text(json.dumps(dict(at=t0)), encoding="utf-8")
    last = base["M1"][-1][0] if base["M1"] else 0; diff = 0 if only_spot else None
    for new, old in (() if only_spot else ((y1, base["M1"]), (y60, base["H1"]))):      # الفرق بين العقود وسعر الوسيط بنفس الدقيقة
        O = {b[0]: b[4] for b in old}; d = [O[t] - c for t, _, _, _, c in new if t in O][-300:]
        if len(d) >= 5: diff = statistics.median(d); break
    s = spot() if opened else None
    if MT5 == WEB and not only_spot:      # بالسحابة ماكو وسيط: السعر يكمّل نفسه، والفرق نحسبه من عينات السعر الفوري حتى ما ينحرف ويه الأيام
        last -= 1800; now_m = int(srv(t0)) // 60 * 60; L = jread(WEB / "عينات السعر.json", []) or []
        if s is not None: L = [x for x in L if x[0] != now_m and x[0] > now_m - 3 * 86400] + [[now_m, s]]; WEB.mkdir(parents=True, exist_ok=True); (WEB / "عينات السعر.json").write_text(json.dumps(L), encoding="utf-8")
        C = {t: c for t, _, _, _, c in y1}; d = [p - C[t] for t, p in L if t in C][-30:]
        if len(d) >= 5: diff = statistics.median(d)
    if diff is None:
        if s is None: raise RuntimeError("ماكو طريقة نعدل بيها سعر العقود")
        diff = s - y1[-1][4]
    adj = lambda R: [(t, o + diff, h + diff, l + diff, c + diff) for t, o, h, l, c in R]
    y1, y60 = adj(y1), adj(y60); fut = y1[-1][4]
    if s is not None and abs(s / fut - 1) > .02: raise RuntimeError(f"المصدرين مختلفين هواي ({s:.0f} و {fut:.0f})")
    price = s if s is not None else fut
    if opened and s is None and srv(t0) - y1[-1][0] > 1500: raise RuntimeError("سعر النت قديم")
    m1 = [b for b in y1 if b[0] > last]; n = int(srv(t0)) // 60 * 60
    if s is not None: p = m1[-1][4] if m1 else fut; m1.append((n, p, max(p, s), min(p, s), s))
    old = [b for b in y60 if b[0] > last and b[0] < y1[0][0] - 3600]       # إذا MT5 مسدود من أكثر من 5 أيام
    tf = {k: merge(base[k], (old if st >= 3600 else []) + m1, st) for k, st in STEP.items()}
    g = int(t0) if opened else int(m1[-1][0] - srv(t0) + t0) if m1 else int(t0)
    head = dict(symbol="XAUUSD", digits=2, bid=round(price, 2), ask=round(price, 2), serverTime=int(g + srv(t0) - t0), gmtTime=g, source="web")
    WEB.mkdir(parents=True, exist_ok=True)
    wr = lambda name, o: (WEB / name).write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8")
    wr("gold_feed.json", dict(head, tf={k: v[-400:] for k, v in tf.items()}))
    wr("gold_history.json", dict(head, tf={k: tf[k][-n_:] for k, n_ in KEEP.items()}))
    wr("gold_calendar.json", dict(serverTime=int(srv(t0)), gmtTime=int(t0), events=events(t0)))
    sy = {}
    for k, y in dict(XAGUSD="SI=F", EURUSD="EURUSD=X", USDJPY="JPY=X", USDCHF="CHF=X").items():
        try: sy[k] = dict(D1=[[srv(t), *r, 0] for t, *r in yahoo(y, "1d", "1mo")])
        except Exception: pass
    wr("gold_intermarket.json", dict(symbols={k: v for k, v in sy.items() if len(v["D1"]) > 1}))
    return dict(price=price, diff=round(diff, 2), filled=len(m1))

def num(s):
    try: return float(str(s).strip("%KMBT ").replace(",", ""))
    except ValueError: return None

def events(t0):
    """التقويم ويه نتائج الأحداث اللي طلعت (من النت)."""
    ev = calendar_events(t0)
    try:
        import econ_web; return econ_web.fill(ev, t0, srv(t0) - t0)
    except Exception: return ev

def calendar_events(t0):
    """آخر تقويم محفوظ من MT5 إذا يغطي 36 ساعة جاية، وإلا تقويم ForexFactory (بدون نتائج)."""
    c = jread(MT5 / "gold_calendar.json", {}) or {}
    if c.get("events") and max(e["t"] for e in c["events"]) > srv(t0) + 36 * 3600: return c["events"]
    out = []
    try: src = get("https://nfs.faireconomy.media/ff_calendar_thisweek.json")
    except Exception: return c.get("events", [])
    for e in src:
        if e["country"] == "USD" and e["impact"] in ("High", "Medium"):
            f = e["forecast"] or e["previous"]; t = dt.datetime.fromisoformat(e["date"]).timestamp()
            out.append(dict(id=zlib.crc32((e["title"] + e["date"]).encode()) % 10**8, name=FF.get(e["title"], e["title"]), imp=3 if e["impact"] == "High" else 2, t=int(srv(t)), actual=None,
                            forecast=num(e["forecast"]), prev=num(e["previous"]), impact=0, unit=1 if "%" in f else 0, mult={"K": 1, "M": 2, "B": 3}.get(f[-1:], 0), digits=1))
    return out

def confirm(price):
    """قبل التنبيه: يقرا السعر مرة ثانية بعد نص دقيقة حتى ما ننشر على رقم غلط."""
    time.sleep(30); s = spot()
    return s is not None and abs(s / price - 1) < .004

if __name__ == "__main__":
    print(build())
