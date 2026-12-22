# -*- coding: utf-8 -*-
"""المكتب الأول: يقرأ بيانات الذهب الحية من MT5، يحسب المؤشرات، ويقيس دقة كل مؤشر
تاريخياً على الذهب (ساعة/4 ساعات)، ويكتب report.json + تقرير عربي.
لا يكتب رقم الحساب أو الوسيط أبداً."""
import json, math, sys, datetime as dt
from common import COMMON, OFF1 as OUT, BAGHDAD, log

def ema(x, n):
    k, out, e = 2 / (n + 1), [], None
    for v in x:
        e = v if e is None else v * k + e * (1 - k)
        out.append(e)
    return out

def rsi(c, n=14):
    out, ag, al = [50.0] * len(c), 0.0, 0.0
    for i in range(1, len(c)):
        d = c[i] - c[i - 1]
        g, l = max(d, 0), max(-d, 0)
        if i <= n:
            ag += g / n; al += l / n
        else:
            ag = (ag * (n - 1) + g) / n; al = (al * (n - 1) + l) / n
        if i >= n:
            out[i] = 100 - 100 / (1 + ag / al) if al else 100.0
    return out

def atr(h, l, c, n=14):
    tr = [h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i-1]), abs(l[i] - c[i-1])) for i in range(1, len(c))]
    return ema(tr, n)

def boll(c, n=20, k=2.0):
    up, lo, mid = [], [], []
    for i in range(len(c)):
        w = c[max(0, i - n + 1): i + 1]
        m = sum(w) / len(w); sd = math.sqrt(sum((v - m) ** 2 for v in w) / len(w))
        mid.append(m); up.append(m + k * sd); lo.append(m - k * sd)
    return up, mid, lo

def signals(c, h, l):
    """إشارة كل مؤشر لكل شمعة: +1 شراء، -1 بيع، 0 لا شي."""
    e20, e50 = ema(c, 20), ema(c, 50)
    r = rsi(c)
    m = [a - b for a, b in zip(ema(c, 12), ema(c, 26))]; s = ema(m, 9)
    up, mid, lo = boll(c)
    S = {}
    S["تقاطع المتوسطات 20/50"] = [1 if e20[i] > e50[i] else -1 for i in range(len(c))]
    S["RSI (ارتداد 30/70)"] = [1 if r[i] < 30 else -1 if r[i] > 70 else 0 for i in range(len(c))]
    S["MACD"] = [1 if m[i] > s[i] else -1 for i in range(len(c))]
    S["بولنجر (ارتداد من الحافة)"] = [1 if c[i] < lo[i] else -1 if c[i] > up[i] else 0 for i in range(len(c))]
    S["السعر فوق/تحت متوسط 50"] = [1 if c[i] > e50[i] else -1 for i in range(len(c))]
    return S, dict(ema20=e20[-1], ema50=e50[-1], rsi=r[-1], macd=m[-1], macd_sig=s[-1],
                   bb_up=up[-1], bb_mid=mid[-1], bb_lo=lo[-1], atr=atr(h, l, c)[-1])

def accuracy(c, sig, ahead):
    """نسبة المرات اللي راح بيها السعر باتجاه الإشارة بعد ahead شمعة (بدون الشمعة الحالية)."""
    hit = n = 0
    for i in range(60, len(c) - ahead):
        if sig[i] == 0: continue
        n += 1
        if (c[i + ahead] - c[i]) * sig[i] > 0: hit += 1
    return (round(100 * hit / n, 1) if n else None), n

def load(name):
    return json.loads((COMMON / name).read_text(encoding="utf-8"))

def main():
    hist, feed = load("gold_history.json"), load("gold_feed.json")
    price = round((feed["bid"] + feed["ask"]) / 2, 2)
    rep = dict(made=dt.datetime.now(BAGHDAD).strftime("%Y-%m-%d %H:%M"), symbol="XAUUSD", price=price, frames={},
               ts_utc=feed["gmtTime"], srv_off=feed["serverTime"] - feed["gmtTime"])
    for tf, ahead, label in (("H1", 4, "4 ساعات"), ("H4", 3, "12 ساعة"), ("D1", 1, "يوم")):
        bars = hist["tf"][tf]
        c = [b[4] for b in bars]; h = [b[2] for b in bars]; l = [b[3] for b in bars]
        S, now = signals(c, h, l)
        rows = []
        for name, sg in S.items():
            acc, n = accuracy(c, sg, ahead)
            rows.append(dict(indicator=name, now={1: "شراء", -1: "بيع", 0: "محايد"}[sg[-1]],
                             accuracy=acc, samples=n, horizon=label))
        rows.sort(key=lambda r: -(r["accuracy"] or 0))
        votes = sum(S[k][-1] for k in S)
        trend = "صاعد" if now["ema20"] > now["ema50"] and c[-1] > now["ema50"] else \
                "هابط" if now["ema20"] < now["ema50"] and c[-1] < now["ema50"] else "عرضي"
        rep["frames"][tf] = dict(trend=trend, votes=votes, indicators=rows,
                                 values={k: round(v, 2) for k, v in now.items()},
                                 bars=len(c), change_pct=round(100 * (c[-1] / c[-2] - 1), 2))
    d = hist["tf"]["D1"]
    ph, pl, pc = d[-2][2], d[-2][3], d[-2][4]
    p = (ph + pl + pc) / 3
    rep["levels"] = dict(pivot=round(p, 2), r1=round(2 * p - pl, 2), s1=round(2 * p - ph, 2),
                         r2=round(p + ph - pl, 2), s2=round(p - ph + pl, 2),
                         prev_high=ph, prev_low=pl, week_high=max(b[2] for b in d[-6:-1]),
                         week_low=min(b[3] for b in d[-6:-1]))
    # الأجندة: وقت السيرفر GMT+2 تقريباً، نحسب الفرق من الملف نفسه
    cal = load("gold_calendar.json"); off = cal["serverTime"] - cal["gmtTime"]
    now_s = cal["serverTime"]
    rep["events"] = [dict(time=dt.datetime.fromtimestamp(e["t"] - off, BAGHDAD).strftime("%a %d/%m %H:%M"),
                          name=e["name"], importance=e["imp"], forecast=e["forecast"], prev=e["prev"])
                     for e in cal["events"] if now_s <= e["t"] <= now_s + 36 * 3600 and e["imp"] >= 2][:10]
    im = load("gold_intermarket.json")["symbols"]
    rep["intermarket"] = {k: round(100 * (v["D1"][-1][4] / v["D1"][-2][4] - 1), 2)
                          for k, v in im.items() if k in ("XAGUSD", "EURUSD", "USDJPY", "USDCHF")}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    # تقرير عربي مقروء
    L = [f"# تقرير الذهب — {rep['made']} (بغداد)", f"السعر الآن: **{price}**", ""]
    for tf, f in rep["frames"].items():
        L += [f"## فريم {tf}: الاتجاه {f['trend']} (تصويت المؤشرات {f['votes']:+d} من 5)",
              "| المؤشر | إشارته الآن | دقته على الذهب تاريخياً | عدد الإشارات |", "|---|---|---|---|"]
        L += [f"| {r['indicator']} | {r['now']} | {r['accuracy']}% بعد {r['horizon']} | {r['samples']} |" for r in f["indicators"]]
        L.append("")
    lv = rep["levels"]
    L += ["## المستويات", f"مقاومة 2: {lv['r2']} · مقاومة 1: {lv['r1']} · المحور: {lv['pivot']} · دعم 1: {lv['s1']} · دعم 2: {lv['s2']}",
          f"أعلى/أدنى الأسبوع: {lv['week_high']} / {lv['week_low']}", "", "## أخبار مهمة خلال 36 ساعة (توقيت بغداد)"]
    L += [f"- {e['time']} — {e['name']} {'🔴' if e['importance']==3 else '🟠'}" for e in rep["events"]] or ["- لا يوجد"]
    L += ["", "## الأسواق المرتبطة (تغير آخر يوم %)"] + [f"- {k}: {v:+}%" for k, v in rep["intermarket"].items()]
    L += ["", "> الدقة = نسبة المرات اللي تحرك بيها السعر باتجاه الإشارة تاريخياً. 50% = مثل رمي عملة. هذا تحليل تعليمي، مو توصية."]
    (OUT / "تقرير اليوم.md").write_text("\n".join(L), encoding="utf-8")
    log("المكتب 1", f"تقرير جديد، السعر {price}")
    print("\n".join(L))

if __name__ == "__main__":
    main()
