# -*- coding: utf-8 -*-
"""المكتب 2: عقل التحليل.
يقرا شموع الذهب من MetaTrader (15 دقيقة، ساعة، 4 ساعات، يومي، وأسبوعي نبنيه من اليومي)،
ويحسب 8 مؤشرات والترند والكسر الحقيقي والكاذب، ويضيف التحليل الاقتصادي (من الرادار) والنفسي (خوف وطمع)
والجيوسياسي (درجة توتر)، ويجمعها برأي واحد ويه نسبة ثقة. ذاكرته تسجل كل رأي وتفحصه بعد 4 و24 ساعة،
وتعدل أوزانها حسب صدقها، وبطاقات توقع الأخبار لها سجل صدق. ما يتصل بالنت، كلشي من الملفات."""
import json, statistics, re, sys, datetime as dt
from common import COMMON, MT5, WEB, OFF1, now, jread, jwrite, log

BR = OFF1 / "العقل"
SNAP, MEM, NLED = BR / "العقل.json", BR / "ذاكرة العقل.json", BR / "سجل توقعات الأخبار.json"
TFS = ["M15", "H1", "H4", "D1", "W1"]
TFW = dict(M15=.1, H1=.2, H4=.3, D1=.3, W1=.1)
DEFW = dict(technical=.55, economic=.25, sentiment=.10, geo=.10)
TF_AR = dict(M15="15 دقيقة", H1="ساعة", H4="4 ساعات", D1="يومي", W1="أسبوعي")
UP_W = r"rise|rises|gains|jumps|higher|record|يرتفع|ارتفع|يصعد|صعد|مكاسب|قياسي"
DN_W = r"falls|fell|drops|slips|lower|declines|ينخفض|انخفض|يتراجع|تراجع|يهبط|هبط"
GEO_W = (r"\bwar\b|attack|strike|missile|sanction|\bIran|Israel|Russia|Ukrain|Hormuz|Taiwan|tariff|conflict|"
         r"حرب|هجوم|ضربة|صواريخ|عقوبات|إيران|إسرائيل|روسيا|أوكرانيا|هرمز|تايوان|رسوم|توتر")

def clamp(x, a, b): return max(a, min(b, x))
def sgn(x): return (x > 0) - (x < 0)

# ------------------------------------------------------------------ المؤشرات
def ema(x, n):
    k, e, out = 2 / (n + 1), x[0], []
    for v in x: e = v * k + e * (1 - k); out.append(e)
    return out

def rma(x, n):
    r, out = x[0], []
    for v in x: r = (r * (n - 1) + v) / n; out.append(r)
    return out

def sma(x, n): return [statistics.fmean(x[max(0, i - n + 1):i + 1]) for i in range(len(x))]

def rsi(c, n=14):
    g = [0] + [max(c[i] - c[i - 1], 0) for i in range(1, len(c))]
    d = [0] + [max(c[i - 1] - c[i], 0) for i in range(1, len(c))]
    return [100 - 100 / (1 + a / b) if b > 0 else 100 for a, b in zip(rma(g, n), rma(d, n))]

def macd(c):
    m = [a - b for a, b in zip(ema(c, 12), ema(c, 26))]; s = ema(m, 9)
    return m, s, [a - b for a, b in zip(m, s)]

def stoch(h, l, c, k=14):
    raw = []
    for i in range(len(c)):
        hi, lo = max(h[max(0, i - k + 1):i + 1]), min(l[max(0, i - k + 1):i + 1])
        raw.append(100 * (c[i] - lo) / (hi - lo) if hi > lo else 50)
    K = sma(raw, 3); return K, sma(K, 3)

def demarker(h, l, n=14):
    up = [0] + [max(h[i] - h[i - 1], 0) for i in range(1, len(h))]
    dn = [0] + [max(l[i - 1] - l[i], 0) for i in range(1, len(l))]
    return [a / (a + b) if a + b else .5 for a, b in zip(sma(up, n), sma(dn, n))]

def trange(h, l, c): return [h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(1, len(c))]
def atr(h, l, c, n=14): return rma(trange(h, l, c), n)

def adx(h, l, c, n=14):
    pdm, mdm = [0], [0]
    for i in range(1, len(c)):
        u, d = h[i] - h[i - 1], l[i - 1] - l[i]
        pdm.append(u if u > d and u > 0 else 0); mdm.append(d if d > u and d > 0 else 0)
    t = rma(trange(h, l, c), n)
    pdi = [100 * a / b if b else 0 for a, b in zip(rma(pdm, n), t)]
    mdi = [100 * a / b if b else 0 for a, b in zip(rma(mdm, n), t)]
    dx = [100 * abs(a - b) / (a + b) if a + b else 0 for a, b in zip(pdi, mdi)]
    return rma(dx, n), pdi, mdi

def boll(c, n=20, k=2.0):
    mid, up, lo, wd = [], [], [], []
    for i in range(len(c)):
        w = c[max(0, i - n + 1):i + 1]; m = statistics.fmean(w); s = statistics.pstdev(w) if len(w) > 1 else 0
        mid.append(m); up.append(m + k * s); lo.append(m - k * s); wd.append(2 * k * s / m if m else 0)
    return mid, up, lo, wd

# ------------------------------------------------------------------ الشموع
def weekly(d1):
    out, key = [], None
    for t, o, h, l, c, *_ in d1:
        k = dt.datetime.fromtimestamp(t, dt.timezone.utc).isocalendar()[:2]
        if k != key: out.append([t, o, h, l, c]); key = k
        else: b = out[-1]; b[2] = max(b[2], h); b[3] = min(b[3], l); b[4] = c
    return out

def swings(h, l, w=3):
    sh = [i for i in range(w, len(h) - w) if h[i] == max(h[i - w:i + w + 1])]
    sl = [i for i in range(w, len(l) - w) if l[i] == min(l[i - w:i + w + 1])]
    return sh, sl

def find_break(h, l, c, sh, sl, a):
    n = len(c); start = n - 30; best = None
    for side, idx in (("فوك", sh), ("جوه", sl)):
        prior = [i for i in idx if i < start]
        if not prior: continue
        lvl = (h if side == "فوك" else l)[prior[-1]]
        beyond = (lambda x: x > lvl) if side == "فوك" else (lambda x: x < lvl)
        js = [k for k in range(start, n) if beyond(c[k]) and (k == start or not beyond(c[k - 1]))]
        j = js[-1] if js else None          # آخر مرة عبر المستوى، مو أول مرة
        if j is None: continue
        after = c[j + 1:j + 4]
        if any(not beyond(x) for x in after): kind = "كسر كاذب"
        elif len(after) == 0: kind = "كسر جديد"
        else: kind = "كسر حقيقي"
        retest = any((l[k] <= lvl + .3 * a if side == "فوك" else h[k] >= lvl - .3 * a) and beyond(c[k]) for k in range(j + 1, n))
        if retest and kind != "كسر كاذب": kind = "كسر حقيقي"
        r = dict(type=kind, dir=side, level=round(lvl, 2), bars_ago=n - 1 - j, retest=retest)
        if best is None or r["bars_ago"] < best["bars_ago"]: best = r
    return best

def analyze_tf(bars):
    bars = bars[-700:]
    h = [b[2] for b in bars]; l = [b[3] for b in bars]; c = [b[4] for b in bars]; x = c[-1]
    e50, e200 = ema(c, 50), ema(c, 200); A, P, M = adx(h, l, c); R = rsi(c); _, _, hist = macd(c)
    K, D = stoch(h, l, c); DM = demarker(h, l); AT = atr(h, l, c); _, bu, bl, bw = boll(c)
    v = {}
    if x > e50[-1] > e200[-1]: v["ema"] = (1, "السعر فوك متوسط 50 و200")
    elif x < e50[-1] < e200[-1]: v["ema"] = (-1, "السعر جوه متوسط 50 و200")
    else: v["ema"] = (0, "المتوسطات متشابكة")
    v["adx"] = (sgn(P[-1] - M[-1]), f"ترند قوي ADX {A[-1]:.0f}") if A[-1] >= 25 else (0, f"ترند ضعيف ADX {A[-1]:.0f}")
    r = R[-1]
    if r >= 70: v["rsi"] = (-1, f"RSI {r:.0f} تشبع شراء")
    elif r <= 30: v["rsi"] = (1, f"RSI {r:.0f} تشبع بيع")
    elif r > 50 and r > R[-4]: v["rsi"] = (1, f"RSI {r:.0f} فوك 50 ويصعد")
    elif r < 50 and r < R[-4]: v["rsi"] = (-1, f"RSI {r:.0f} جوه 50 وينزل")
    else: v["rsi"] = (0, f"RSI {r:.0f} محايد")
    if hist[-1] > 0 and hist[-1] > hist[-2]: v["macd"] = (1, "MACD موجب ويقوى")
    elif hist[-1] < 0 and hist[-1] < hist[-2]: v["macd"] = (-1, "MACD سالب ويقوى")
    else: v["macd"] = (0, "MACD يضعف")
    up = any(K[i - 1] <= D[i - 1] and K[i] > D[i] and K[i] < 20 for i in range(len(K) - 3, len(K)))
    dn = any(K[i - 1] >= D[i - 1] and K[i] < D[i] and K[i] > 80 for i in range(len(K) - 3, len(K)))
    v["stoch"] = (1, "الستوكاستك تقاطع صاعد تحت 20") if up else (-1, "الستوكاستك تقاطع نازل فوك 80") if dn else (0, f"الستوكاستك {K[-1]:.0f}")
    dm = DM[-1]
    v["demarker"] = (1, f"DeMarker {dm:.2f} تشبع بيع") if dm <= .3 else (-1, f"DeMarker {dm:.2f} تشبع شراء") if dm >= .7 else (0, f"DeMarker {dm:.2f}")
    avg = statistics.fmean(AT[-50:]); vs = "عالي" if AT[-1] > 1.3 * avg else "واطي" if AT[-1] < .75 * avg else "عادي"
    v["atr"] = (0, f"التذبذب {vs}")
    strong_up, strong_dn = A[-1] >= 25 and P[-1] > M[-1], A[-1] >= 25 and M[-1] > P[-1]
    if x > bu[-1]: v["boll"] = (1, "يركب الحد الفوكاني للبولنجر") if strong_up else (-1, "طالع برا البولنجر، ممكن يرجع")
    elif x < bl[-1]: v["boll"] = (-1, "يركب الحد الجوّاني للبولنجر") if strong_dn else (1, "نازل برا البولنجر، ممكن يرجع")
    else: v["boll"] = (0, "جوه البولنجر")
    sh, sl = swings(h, l)
    if len(sh) >= 2 and len(sl) >= 2:
        hh, hl = h[sh[-1]] > h[sh[-2]], l[sl[-1]] > l[sl[-2]]
        st = "صاعد" if hh and hl else "نازل" if not hh and not hl else "عرضي"
    else: st = "عرضي"
    s_v = {"صاعد": 1, "نازل": -1, "عرضي": 0}[st]
    trend = v["ema"][0] if v["ema"][0] == s_v else 0
    return dict(trend=trend, structure=st, votes={k: dict(v=a, why=b) for k, (a, b) in v.items()},
                atr=round(AT[-1], 2), atr_pct=round(AT[-1] / x * 100, 3), vol_state=vs,
                squeeze=bw[-1] <= min(bw[-120:]), brk=find_break(h, l, c, sh, sl, AT[-1]),
                _sw=([h[i] for i in sh], [l[i] for i in sl], AT[-1]))

def key_levels(tfs, price):
    pts_h, pts_l = [], []
    for k in ("H4", "D1"):
        if k in tfs: pts_h += tfs[k]["_sw"][0]; pts_l += tfs[k]["_sw"][1]
    a = tfs.get("D1", {}).get("_sw", (0, 0, 10))[2]
    def pick(xs, above):
        xs = sorted({round(x, 2) for x in xs if (x > price if above else x < price)}, reverse=not above); out = []
        for x in xs:
            if all(abs(x - y) > .2 * a for y in out): out.append(x)
            if len(out) == 3: break
        return out
    return dict(above=pick(pts_h, True), below=pick(pts_l, False))

# ------------------------------------------------------------------ اقتصادي ونفسي وجيوسياسي
def economic(radar, cal, off, utc):
    mk = radar.get("markets") or {}; s, why = 0, []
    for key, mult, name, eff in (("dxy", -40, "مؤشر الدولار", "عكس الذهب"), ("us10y", -15, "عائد السندات", "عكس الذهب"),
                                 ("oil", 5, "النفط", "تضخم يدعم الذهب"), ("spx", -5, "الأسهم", "شهية مخاطرة")):
        m = mk.get(key)
        if m and m.get("chg_pct") is not None:
            s += mult * m["chg_pct"]; why.append(f"{name} {m['chg_pct']:+.2f}% ({eff})")
    ev = [dict(id=e["id"], name=e["name"], t=e["t"] - off, forecast=e.get("forecast"), prev=e.get("prev"),
               when=dt.datetime.fromtimestamp(e["t"] - off + 3 * 3600, dt.timezone.utc).strftime("%Y-%m-%d %H:%M"))
          for e in (cal.get("events") or []) if e.get("imp") == 3 and utc < e["t"] - off <= utc + 48 * 3600]
    return dict(score=round(clamp(s, -100, 100)), reasons=why, events=ev)

def sentiment(radar, d1):
    c = [b[4] for b in d1[-700:]]; titles = [n.get("title", "") for n in radar.get("news") or []]
    up = sum(bool(re.search(UP_W, t, re.I)) for t in titles); dn = sum(bool(re.search(DN_W, t, re.I)) for t in titles)
    tone = (up - dn) / max(1, len(titles))
    fg = round(clamp(50 + .6 * (rsi(c)[-1] - 50) + 15 * sgn(c[-1] - ema(c, 200)[-1]) + 10 * tone, 0, 100))
    lab = "خوف شديد" if fg < 25 else "خوف" if fg < 45 else "حياد" if fg <= 55 else "طمع" if fg <= 75 else "طمع شديد"
    hits = [t for t in titles if re.search(GEO_W, t, re.I)]; tens = clamp(12 * len(hits), 0, 100)
    glab = "هادئ" if tens < 25 else "متوتر" if tens <= 60 else "توتر عالي"
    return dict(fear_greed=fg, label=lab, tone=round(tone, 2)), dict(tension=tens, label=glab, hits=hits[:5])

def banks(radar, price):
    t = [x for b in radar.get("banks") or [] for x in b.get("targets") or []]
    if not t: return dict(avg_target=None, vs_price_pct=None, n=0)
    a = statistics.fmean(t); return dict(avg_target=round(a), vs_price_pct=round((a / price - 1) * 100, 1), n=len(t))

# ------------------------------------------------------------------ الذاكرة
def close_after(h1, ts):
    for t, *_, c in ((b[0], b[4]) for b in h1):
        if t >= ts: return c
    return None

def remember(mem, snap, h1u, utc):
    calls = mem.setdefault("calls", [])
    if not calls or utc - calls[-1]["ts"] >= 55 * 60:
        calls.append(dict(ts=utc, at=snap["at"], price=snap["price"], bias=snap["bias"], total=snap["total"],
                          components=snap["components"], checked4=None, checked24=None))
    del calls[:-2000]
    for c in calls:
        for key, hrs in (("checked4", 4), ("checked24", 24)):
            if c[key] is None and utc - c["ts"] >= hrs * 3600:
                p = close_after(h1u, c["ts"] + hrs * 3600)
                if p is None: continue
                mv = (p - c["price"]) / c["price"] * 100
                hit = (c["bias"] == "صعود" and mv > .1) or (c["bias"] == "نزول" and mv < -.1) or (c["bias"] == "حياد" and abs(mv) <= .3)
                c[key] = dict(move=round(mv, 3), hit=hit)
    c4 = [c for c in calls if c["checked4"]]; c24 = [c for c in calls if c["checked24"]]
    byc = {}
    for comp in DEFW:
        xs = [c for c in c4 if abs(c["checked4"]["move"]) >= .1 and sgn(c["components"].get(comp, 0))]
        byc[comp] = dict(n=len(xs), hit_rate=round(sum(sgn(c["components"][comp]) == sgn(c["checked4"]["move"]) for c in xs) / len(xs), 3) if xs else None)
    st = dict(n4=len(c4), hit4=round(100 * sum(c["checked4"]["hit"] for c in c4) / len(c4)) if c4 else None,
              n24=len(c24), hit24=round(100 * sum(c["checked24"]["hit"] for c in c24) / len(c24)) if c24 else None, by_component=byc)
    mem["stats"] = st
    return st

def weights(mem):
    st = (mem.get("stats") or {}).get("by_component") or {}
    w = {k: DEFW[k] * (.5 + st[k]["hit_rate"]) if (st.get(k) or {}).get("n", 0) >= 30 else DEFW[k] for k in DEFW}
    for _ in range(5):
        s = sum(w.values()); w = {k: clamp(v / s, .05, .7) for k, v in w.items()}
    s = sum(w.values()); return {k: round(v / s, 3) for k, v in w.items()}

# ------------------------------------------------------------------ بطاقات توقع الأخبار
STRONG = r"Payroll|Employment Change|GDP|Retail Sales|CPI|PPI|PCE|ISM|PMI|Sentiment|Confidence"
REVERSE = r"Unemployment Rate|Jobless Claims"

def card(e, econ_score):
    f, p = e.get("forecast"), e.get("prev"); exp, d, conf = "غير واضح", 0, 40
    if re.search("Interest Rate", e["name"], re.I):
        d = sgn(econ_score); exp = "ترجيح دعم للذهب" if d > 0 else "ترجيح ضغط على الذهب" if d < 0 else "غير واضح"
    elif isinstance(f, (int, float)) and isinstance(p, (int, float)) and f != p:
        usd = (1 if f > p else -1) * (-1 if re.search(REVERSE, e["name"], re.I) else 1)
        if re.search(STRONG + "|" + REVERSE, e["name"], re.I):
            d, conf = -usd, 55
            exp = "داعم للدولار ← ضغط على الذهب" if usd > 0 else "ضعف للدولار ← دعم للذهب"
    return dict(id=e["id"], name=e["name"], when=e["when"], t=e["t"], forecast=f, prev=p, expect=exp, dir=d, confidence=conf,
                note="ترجيح مو وعد")

def news_ledger(cards, cal, off, h1u):
    L = jread(NLED, {}) or {}; items = L.setdefault("items", {})
    for c in cards:
        items.setdefault(str(c["id"]), dict(c, result=None))
    for e in cal.get("events") or []:
        it = items.get(str(e["id"]))
        if not it or it["result"] is not None or e.get("actual") is None: continue
        t = e["t"] - off; before = None
        for b in h1u:
            if b[0] <= t: before = b[4]
        after = close_after(h1u, t + 2 * 3600)
        if before is None or after is None: continue
        mv = (after - before) / before * 100
        beat = None if e.get("forecast") is None else ("فوك التوقع" if e["actual"] > e["forecast"] else "جوه التوقع" if e["actual"] < e["forecast"] else "نفس التوقع")
        right = "ما تحرك" if abs(mv) < .1 else (None if not it["dir"] else sgn(mv) == it["dir"])
        it["result"] = dict(actual=e["actual"], beat=beat, move=round(mv, 3), right=right)
    done = [v for v in items.values() if v["result"] and isinstance(v["result"]["right"], bool)]
    L["n"], L["right"] = len(done), sum(v["result"]["right"] for v in done)
    jwrite(NLED, L)
    last = sorted((v for v in items.values() if v["result"]), key=lambda v: v["t"])[-5:]
    return dict(n=L["n"], right=L["right"], last=[dict(name=v["name"], when=v["when"], expect=v["expect"], **v["result"]) for v in last])

# ------------------------------------------------------------------ التشغيل
def run():
    BR.mkdir(parents=True, exist_ok=True)
    utc = dt.datetime.now(dt.timezone.utc).timestamp()
    srcs = []
    for folder in dict.fromkeys([COMMON, MT5, WEB]):       # الأحدث بين الميتاتريدر ونسخة النت
        try: srcs.append((json.loads((folder / "gold_history.json").read_text(encoding="utf-8-sig")), folder))
        except Exception: pass
    d, src = max(srcs, key=lambda x: int(x[0]["gmtTime"]))
    off = int(d["serverTime"]) - int(d["gmtTime"]); stale = utc - int(d["gmtTime"]) > 6 * 3600
    cal = {}
    for folder in dict.fromkeys([src, MT5, WEB]):
        try: cal = json.loads((folder / "gold_calendar.json").read_text(encoding="utf-8-sig")); break
        except Exception: pass
    coff = int(cal["serverTime"]) - int(cal["gmtTime"]) if cal.get("serverTime") else off
    radar = jread(OFF1 / "الرادار" / "الرادار.json", {}) or {}
    bars = {k: d["tf"][k] for k in ("M15", "H1", "H4", "D1") if d["tf"].get(k)}; bars["W1"] = weekly(d["tf"]["D1"])   # نسخة النت ما بيها 15 دقيقة
    price = float(d.get("bid") or bars["M15"][-1][4])
    tfs = {k: analyze_tf(v) for k, v in bars.items()}
    econ = economic(radar, cal, coff, utc); sent, geo = sentiment(radar, bars["D1"])
    tech = 0; have = [k for k in TFS if k in tfs]; wsum = sum(TFW[k] for k in have)
    for k in have:
        vv = [x["v"] for n, x in tfs[k]["votes"].items() if n != "atr"]
        tech += TFW[k] / wsum * (.6 * 100 * statistics.fmean(vv) + .4 * 100 * tfs[k]["trend"])
    comps = dict(technical=round(tech), economic=econ["score"], sentiment=round((sent["fear_greed"] - 50) * 2 * .5), geo=round(geo["tension"] * .5))
    mem = jread(MEM, {}) or {}; w = weights(mem)
    total = round(clamp(sum(w[k] * comps[k] for k in comps), -100, 100))
    bias = "صعود" if total >= 15 else "نزول" if total <= -15 else "حياد"
    agree = sum(sgn(v) == sgn(total) for v in comps.values()) / 4 if total else 0
    conf = round(min(95, abs(total) * .8 + 20 * agree)) // (2 if stale else 1)
    lv = key_levels(tfs, price)
    tr = "، ".join(f"{TF_AR[k]} {tfs[k]['structure']}" for k in have)
    names = dict(technical="الفني", economic="الاقتصادي", sentiment="النفسي", geo="الجيوسياسي")
    big = max(comps, key=lambda k: abs(w[k] * comps[k]))
    other = (lv["below"][:1] if bias == "صعود" else lv["above"][:1] if bias == "نزول" else (lv["above"][:1] + lv["below"][:1]))
    story = [f"الترند: {tr}.",
             f"أقوى سبب: التحليل {names[big]} ({comps[big]:+d})" + (f"، وأهم محرك اقتصادي: {econ['reasons'][0]}" if big == "economic" and econ["reasons"] else "") + ".",
             (f"الرأي يتغير إذا السعر كسر {' أو '.join(str(x) for x in other)}." if other else "ماكو مستوى قريب واضح يغير الرأي.")]
    snap = dict(at=now().strftime("%Y-%m-%d %H:%M"), price=round(price, 2), stale=stale, source="الميتاتريدر" if src == MT5 and MT5 != WEB else "النت",
                tf={k: {a: b for a, b in v.items() if a != "_sw"} | {"break": v["brk"]} for k, v in tfs.items()},
                levels=lv, economic=econ, sentiment=sent, geo=geo, banks=banks(radar, price),
                components=comps, weights=w, total=total, bias=bias, confidence=conf, story=story)
    for k in snap["tf"]: snap["tf"][k].pop("brk", None)
    h1u = [[b[0] - off] + b[1:] for b in d["tf"]["H1"]]
    snap["memory"] = remember(mem, snap, h1u, utc); jwrite(MEM, mem)
    cards = [card(e, econ["score"]) for e in econ["events"]]
    snap["news_cards"] = cards; snap["news_ledger"] = news_ledger(cards, cal, coff, h1u)
    jwrite(SNAP, snap)
    log("العقل", f"الاتجاه {bias} بثقة {conf}%")
    return snap

def show(s):
    print(f"--- العقل ({s['at']}) السعر {s['price']}{' (بيانات قديمة)' if s['stale'] else ''} ---")
    print(f"الرأي: {s['bias']} ({s['total']:+d}) بثقة {s['confidence']}%"); [print("  " + x) for x in s["story"]]
    for k, v in s["tf"].items():
        b = v.get("break"); print(f"  {TF_AR[k]}: {v['structure']} ترند {v['trend']:+d}, تذبذب {v['vol_state']}" + (f", {b['type']} {b['dir']} {b['level']}" if b else ""))
    print("المكونات:", s["components"], "الأوزان:", s["weights"])
    print(f"الخوف والطمع {s['sentiment']['fear_greed']} ({s['sentiment']['label']}), التوتر {s['geo']['tension']} ({s['geo']['label']})")
    print("مستويات فوك:", s["levels"]["above"], "جوه:", s["levels"]["below"], "| البنوك:", s["banks"])
    m = s["memory"]; print(f"الذاكرة: 4 ساعات {m['hit4']}% من {m['n4']}، 24 ساعة {m['hit24']}% من {m['n24']}")
    for c in s["news_cards"]: print(f"  📅 {c['when']} {c['name']}: {c['expect']} ({c['confidence']}%)")
    print("سجل الأخبار:", s["news_ledger"]["right"], "صح من", s["news_ledger"]["n"])

if __name__ == "__main__":
    show(jread(SNAP) if sys.argv[1:] == ["show"] else run())
