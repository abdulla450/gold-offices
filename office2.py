# -*- coding: utf-8 -*-
"""المكتب الثاني: ياخذ تقرير المكتب الأول ويسوي بوست فيسبوك جاهز:
نص البوست (لهجة عراقية، أرقام صادقة) + صور كاروسيل 1080x1350.
الاستخدام:  py office2.py morning   |   py office2.py evening"""
import sys, html, shutil, subprocess, datetime as dt
import mid
from common import (ON_WEB, settings, MODES, WEEKEND, ROOT, OFF1, OFF2, POSES, FONTS, CHROME, BAGHDAD, SITE, TELEGRAM, FOLLOW, PILL, DAYS,
                    COMMON, now, jread, jwrite, log)

W, H = 1080, 1350
TF_AR = {"H1": "ساعة", "H4": "4 ساعات", "D1": "يومي"}
EV_AR = {
    "Philadelphia Fed Manufacturing Index": "مؤشر فيلادلفيا الصناعي",
    "Housing Starts": "بدء بناء المساكن", "Building Permits": "تصاريح البناء",
    "Pending Home Sales m/m": "مبيعات المنازل المعلقة", "Michigan Consumer Sentiment": "ثقة المستهلك (ميشيغان)",
    "Michigan Inflation Expectations": "توقعات التضخم (ميشيغان)", "Nonfarm Payrolls": "الوظائف غير الزراعية",
    "Unemployment Rate": "معدل البطالة", "CPI m/m": "التضخم الشهري CPI", "CPI y/y": "التضخم السنوي CPI",
    "Core CPI m/m": "التضخم الأساسي CPI", "Fed Interest Rate Decision": "قرار الفائدة الأمريكية",
    "FOMC Statement": "بيان الفيدرالي", "Initial Jobless Claims": "طلبات إعانة البطالة", "Continuing Jobless Claims": "طلبات الإعانة المستمرة",
    "Retail Sales m/m": "مبيعات التجزئة", "GDP q/q": "الناتج المحلي GDP", "PPI m/m": "أسعار المنتجين PPI",
    "Core PCE Price Index m/m": "مؤشر PCE الأساسي", "ISM Manufacturing PMI": "PMI الصناعي ISM",
    "ISM Services PMI": "PMI الخدمات ISM", "Import Price Index m/m": "أسعار الواردات",
    "CB Consumer Confidence": "ثقة المستهلك", "Housing Starts m/m": "بدء بناء المساكن الشهري",
    "Export Price Index m/m": "أسعار الصادرات", "Philadelphia Fed Employment": "توظيف فيلادلفيا",
    "Michigan Consumer Expectations": "توقعات المستهلك (ميشيغان)", "Current Account": "الحساب الجاري",
    "Michigan 5-Year Inflation Expectations": "توقعات التضخم 5 سنوات", "CB Leading Economic Index m/m": "المؤشر الاقتصادي القائد",
    "Baker Hughes US Oil Rig Count": "منصات النفط الأمريكية", "Existing Home Sales": "مبيعات المنازل القائمة",
    "New Home Sales": "مبيعات المنازل الجديدة",
    "CPI": "مؤشر التضخم CPI", "Core CPI n.s.a. m/m": "التضخم الأساسي CPI", "Core CPI y/y": "التضخم الأساسي السنوي CPI",
    "ADP Nonfarm Employment Change": "وظائف القطاع الخاص ADP", "CB Consumer Confidence Index": "ثقة المستهلك الأمريكي",
    "GDP Sales q/q": "مبيعات الناتج المحلي", "Core Durable Goods Orders m/m": "السلع المعمرة الأساسية", "Core PPI m/m": "أسعار المنتجين الأساسية PPI",
    "Core Retail Sales m/m": "مبيعات التجزئة الأساسية", "FOMC Press Conference": "مؤتمر رئيس الفيدرالي", "FOMC Economic Projections": "توقعات الفيدرالي الاقتصادية",
    "PCE Price Index m/m": "مؤشر التضخم PCE", "PCE Price Index y/y": "مؤشر التضخم PCE السنوي", "Personal Spending m/m": "الإنفاق الشخصي", "Real PCE q/q": "الإنفاق الحقيقي PCE",
    "Existing Home Sales m/m": "مبيعات المنازل القائمة", "New Home Sales m/m": "مبيعات المنازل الجديدة", "Retail Control m/m": "مبيعات التجزئة (المجموعة الضابطة)",
    "NY Fed Empire State Manufacturing Index": "مؤشر نيويورك الصناعي", "Trade Balance": "الميزان التجاري", "Fed Industrial Production m/m": "الإنتاج الصناعي",
    "Fed Governor Bowman Speech": "كلمة بومان (الفيدرالي)", "Fed Governor Cook Speech": "كلمة كوك (الفيدرالي)", "Fed Governor Waller Speech": "كلمة والر (الفيدرالي)",
    "EIA Crude Oil Stocks Change": "مخزونات النفط الأمريكية", "Unit Labor Costs q/q": "تكلفة العمل", "Nonfarm Productivity q/q": "إنتاجية العمل", "Durable Goods Orders m/m": "طلبيات السلع المعمرة",
    "Core PCE Price Index y/y": "مؤشر PCE الأساسي السنوي", "GDP q/q (final)": "الناتج المحلي النهائي", "JOLTS Job Openings": "الوظائف الشاغرة JOLTS",
}

def ev_name(n):
    return EV_AR.get(n, n)

def ev_time(e, day=False):
    t = e["time"].split()  # [Thu, 17/12, 16:30]
    return f"{t[1]} {t[2]}" if day else t[2]

def bias_of(rep):
    v = rep["frames"]["H4"]["votes"]
    return "صاعد" if v >= 2 else "هابط" if v <= -2 else "محايد"

def color(word):
    return {"صاعد": "#22d06c", "شراء": "#22d06c", "هابط": "#ff5470", "بيع": "#ff5470"}.get(word, "#c9b98a")

def arrow(word):
    return {"صاعد": "▲", "هابط": "▼"}.get(word, "◆")

# ------------------------------------------------------------------ التصميم
CSS = """
@font-face{font-family:C;src:url(cairo1.woff2);font-weight:200 1000;unicode-range:U+0600-06FF,U+0750-077F,U+FB50-FEFF}
@font-face{font-family:C;src:url(cairo2.woff2);font-weight:200 1000;unicode-range:U+0100-02FF}
@font-face{font-family:C;src:url(cairo3.woff2);font-weight:200 1000;unicode-range:U+0000-00FF,U+2000-206F,U+2190-25FF}
*{margin:0;padding:0;box-sizing:border-box}
body{width:1080px;height:1350px;overflow:hidden;position:relative;font-family:C;color:#fff;direction:rtl;
 background:radial-gradient(ellipse 700px 600px at 20% 75%,#0d3b2a,transparent 70%),
 radial-gradient(ellipse 800px 600px at 85% 15%,#2b2108,transparent 70%),#05070a}
.grid{position:absolute;inset:0;background-image:linear-gradient(#ffffff08 1px,transparent 1px),linear-gradient(90deg,#ffffff08 1px,transparent 1px);background-size:90px 90px}
.g{background:linear-gradient(#fff3c0 10%,#f5c75b 50%,#b8741c 92%);-webkit-background-clip:text;color:transparent;padding-bottom:.16em;margin-bottom:-.16em}
.n{direction:ltr;unicode-bidi:isolate;font-variant-numeric:tabular-nums}
.top{position:absolute;top:56px;right:64px;left:64px;display:flex;justify-content:space-between;align-items:center}
.chip{font-size:28px;font-weight:800;padding:10px 26px;border-radius:40px;border:2px solid #f5c75b88;background:#f5c75b14;color:#ffe6a3}
.pg{font-size:26px;font-weight:700;color:#8b93a3}
.brand{position:absolute;bottom:44px;right:64px;left:64px;display:flex;justify-content:space-between;align-items:center;font-size:24px;color:#8b93a3;font-weight:700}
.brand b{letter-spacing:5px;font-size:24px}
h1{font-size:84px;font-weight:900;line-height:1.12}
h2{font-size:64px;font-weight:900;line-height:1.15}
.sub{text-wrap:balance;font-size:32px;font-weight:600;color:#cfd6e4;margin-top:14px;line-height:1.45}
.card{background:linear-gradient(160deg,#ffffff10,#ffffff05);border:1.5px solid #ffffff1c;border-radius:34px}
.host{position:absolute;bottom:0;left:0;height:760px;filter:drop-shadow(0 0 50px #000a)}
.warn{font-size:22px;color:#6f7787;font-weight:600}
"""

def page(body, idx, total, chip):
    return f"""<!doctype html><html dir=rtl><meta charset=utf-8><style>{CSS}</style><body><div class=grid></div>
<div class=top><span class=chip>{chip}</span><span class="pg n">{idx}/{total}</span></div>
{body}
<div class=brand><span>محلل الذهب · تحليل تعليمي، مو توصية</span>{PILL}</div></body></html>"""

def slides_morning(rep, d):
    f = rep["frames"]; lv = rep["levels"]; price = rep["price"]; b = bias_of(rep)
    chip = f"تحليل الصباح · {DAYS[d.weekday()]} {d:%d/%m}"
    S = []
    # 1) الغلاف
    S.append(f"""<img class=host src=dana_point.png>
<div style="position:absolute;top:190px;right:64px;width:620px">
 <div style="font-size:34px;font-weight:800;color:#22d06c">● الذهب اليوم</div>
 <h1 class=g style="margin-top:6px">شنو تكول<br>المؤشرات؟</h1>
 <div class=sub>وشكد نصدّكها بالأرقام الحقيقية</div>
 <div class=card style="margin-top:44px;padding:30px 36px">
  <div style="font-size:28px;color:#cfd6e4;font-weight:700">سعر الأونصة هسه</div>
  <div class="n g" style="font-size:112px;font-weight:900;line-height:1.05;text-align:right">${price:,.2f}</div>
  <div style="font-size:36px;font-weight:900;color:{color(b)};margin-top:8px">{arrow(b)} الميل على 4 ساعات: {b}</div>
 </div>
 <div style="margin-top:40px;font-size:34px;font-weight:800;color:#ffe6a3">اسحب ⬅ وشوف التفاصيل</div>
</div>""")
    # 2) الاتجاه على 3 فريمات
    cards = ""
    for tf in ("H1", "H4", "D1"):
        fr = f[tf]
        dots = "".join(f'<span style="display:inline-block;width:30px;height:30px;border-radius:50%;margin-left:10px;background:{color(r["now"]) if r["now"]!="محايد" else "#3a3f4b"}"></span>' for r in fr["indicators"])
        cards += f"""<div class=card style="padding:30px 40px;margin-bottom:28px;display:flex;align-items:center;justify-content:space-between">
 <div><div style="font-size:30px;color:#cfd6e4;font-weight:700">فريم {TF_AR[tf]}</div>
  <div style="font-size:64px;font-weight:900;color:{color(fr['trend'])}">{arrow(fr['trend'])} {fr['trend']}</div>
  <div style="margin-top:12px">{dots}</div></div>
 <div style="text-align:center"><div class=n style="font-size:58px;font-weight:900;color:{color('شراء' if fr['votes']>0 else 'بيع' if fr['votes']<0 else '')}">{fr['votes']:+d}</div>
  <div style="font-size:24px;color:#8b93a3;font-weight:700">تصويت 5 مؤشرات</div></div></div>"""
    S.append(f"""<div style="position:absolute;top:170px;right:64px;left:64px">
<h2 class=g>الاتجاه على 3 فريمات</h2><div class=sub style="margin-bottom:40px">كل دائرة مؤشر: أخضر شراء، أحمر بيع، رمادي محايد</div>{cards}</div>""")
    # 3) المستويات
    lv_rows = [("مقاومة 2", lv["r2"], "#ff5470"), ("مقاومة 1", lv["r1"], "#ff8a9b"), ("المحور", lv["pivot"], "#f5c75b"),
               ("دعم 1", lv["s1"], "#5fe39a"), ("دعم 2", lv["s2"], "#22d06c")]
    hi, lo = lv["r2"], lv["s2"]; span = max(hi - lo, 1)
    top0, h0 = 420, 700
    def y(v): return top0 + (hi - v) / span * h0
    lines = "".join(f"""<div style="position:absolute;top:{y(v):.0f}px;right:64px;left:64px;border-top:3px dashed {c}88"></div>
<div style="position:absolute;top:{y(v)-52:.0f}px;right:70px;font-size:32px;font-weight:800;color:{c}">{name}</div>
<div class=n style="position:absolute;top:{y(v)-54:.0f}px;left:70px;font-size:38px;font-weight:900;color:{c}">{v:,.2f}</div>""" for name, v, c in lv_rows)
    py_ = min(max(y(price), top0 - 30), top0 + h0 + 30)
    S.append(f"""<div style="position:absolute;top:170px;right:64px;left:64px"><h2 class=g>مستويات اليوم</h2>
<div class=sub>محسوبة من شمعة أمس (Pivot Points)</div></div>{lines}
<div style="position:absolute;top:{py_-34:.0f}px;left:50%;transform:translateX(-50%);background:#f5c75b;color:#05070a;font-size:34px;font-weight:900;padding:8px 30px;border-radius:40px;box-shadow:0 0 40px #f5c75b88">السعر هسه <span class=n>{price:,.2f}</span></div>""")
    # 4) دقة المؤشرات (صادقة)
    rows = f["H4"]["indicators"]
    bars = ""
    for r in rows:
        acc = r["accuracy"] or 0; wpx = int(acc / 70 * 560)
        good = acc >= 52
        bars += f"""<div style="margin-bottom:34px"><div style="display:flex;justify-content:space-between;font-size:30px;font-weight:800">
 <span>{html.escape(r['indicator'])}</span><span style="color:{color(r['now'])}">هسه: {r['now']}</span></div>
 <div style="position:relative;height:46px;margin-top:10px;background:#ffffff0d;border-radius:14px">
  <div style="position:absolute;right:0;top:0;bottom:0;width:{wpx}px;border-radius:14px;background:{'linear-gradient(90deg,#b8741c,#f5c75b)' if good else '#4a505c'}"></div>
  <div class=n style="position:absolute;right:{wpx+16}px;top:2px;font-size:30px;font-weight:900;color:{'#ffe6a3' if good else '#aab1bf'}">{acc}%</div></div></div>"""
    fifty = int(50 / 70 * 560)
    S.append(f"""<div style="position:absolute;top:170px;right:64px;left:64px"><h2 class=g>شكد نصدّك المؤشرات؟</h2>
<div class=sub>كم مرة مشى سعر الذهب باتجاه إشارة المؤشر بعد 12 ساعة (فريم 4 ساعات، آخر سنتين تقريباً)</div>
<div style="position:relative;margin-top:50px">
<div style="position:absolute;right:{fifty}px;top:-20px;bottom:0;border-right:3px dashed #ff547099"></div>
<div style="position:absolute;right:{fifty-90}px;top:-58px;font-size:24px;color:#ff8a9b;font-weight:800">50% = عملة</div>
{bars}</div>
<div class=card style="padding:24px 32px;font-size:30px;font-weight:700;line-height:1.5;color:#ffe6a3">الخلاصة: ولا مؤشر لحاله يضمن الربح. استخدمها سوه، ووكّف خسارتك دائماً.</div></div>""")
    # 5) الأخبار والأسواق
    evs = rep["events"][:6]
    ev_html = "".join(f"""<div style="display:flex;align-items:center;gap:22px;padding:18px 0;border-bottom:1px solid #ffffff14">
 <span style="width:22px;height:22px;border-radius:50%;background:{'#ff5470' if e['importance']==3 else '#f5a54b'};flex:none"></span>
 <span class=n style="font-size:30px;font-weight:900;color:#ffe6a3;flex:none;width:250px;text-align:right">{ev_time(e, True)}</span>
 <span style="font-size:31px;font-weight:700">{html.escape(ev_name(e['name']))}</span></div>""" for e in evs) or '<div class=sub>ماكو أخبار قوية خلال اليوم</div>'
    im = rep["intermarket"]
    names = {"XAGUSD": "الفضة", "EURUSD": "اليورو/دولار", "USDJPY": "دولار/ين", "USDCHF": "دولار/فرنك"}
    ims = "".join(f'<div class=card style="padding:18px 10px;text-align:center;flex:1"><div style="font-size:26px;color:#cfd6e4;font-weight:700">{names.get(k,k)}</div><div class=n style="font-size:40px;font-weight:900;color:{"#22d06c" if v>0 else "#ff5470" if v<0 else "#c9b98a"}">{v:+.2f}%</div></div>' for k, v in im.items())
    S.append(f"""<div style="position:absolute;top:170px;right:64px;left:64px"><h2 class=g>أخبار تحرك الذهب</h2>
<div class=sub>بتوقيت بغداد · الأحمر قوي جداً</div><div style="margin-top:26px">{ev_html}</div>
<div style="font-size:34px;font-weight:900;margin:46px 0 18px">الأسواق المرتبطة (آخر يوم)</div>
<div style="display:flex;gap:18px">{ims}</div></div>""")
    # 6) الختام
    S.append(f"""<img class=host src=dana_thumb.png>
<div style="position:absolute;top:230px;right:64px;width:600px">
<h1 class=g>احفظ البوست</h1><div class=sub style="font-size:38px;margin-top:20px">وارجعلنا المسا 🌙<br>نشوف التحليل صح لو غلط، وبالأرقام.</div>
<div class=card style="margin-top:50px;padding:30px 34px;font-size:30px;font-weight:700;line-height:1.7">
📊 برنامج محلل الذهب<br><span class=n style="color:#ffe6a3;font-size:27px">gold-analyzer-pro.pages.dev</span><br>
📢 تابع قناتنا على التلكرام<br><span class=n style="color:#ffe6a3;font-size:27px">t.me/goldanalyzerpro</span></div>
<div class=warn style="margin-top:30px;line-height:1.5">تداول الذهب بيه مخاطرة عالية. هذا محتوى تعليمي وما نضمن أي نتيجة.</div></div>""")
    keep = sorted(set(settings()["morning_slides"]) | {1})
    S = [S[i - 1] for i in keep if 1 <= i <= len(S)]
    return [page(b_, i + 1, len(S), chip) for i, b_ in enumerate(S)]

def tail():
    st = settings()
    note = "📌 سعر هالبوست من مصدر على النت، وممكن يختلف شوية عن منصتك.\n\n" if ON_WEB else ""
    return note + ((st["extra_line"].strip() + "\n\n") if st["extra_line"].strip() else "") + st["hashtags"].strip()

def caption_morning(rep, d):
    f = rep["frames"]; lv = rep["levels"]; b = bias_of(rep)
    top = max(f["H4"]["indicators"], key=lambda r: r["accuracy"] or 0)
    ev = next((e for e in rep["events"] if e["importance"] == 3), rep["events"][0] if rep["events"] else None)
    evl = f"📰 أهم خبر: {ev_name(ev['name'])} يوم {ev_time(ev, True).split()[0]} الساعة {ev_time(ev)} بتوقيت بغداد" if ev else "📰 ماكو أخبار قوية اليوم"
    return f"""☀️ تحليل الذهب الصباحي | {DAYS[d.weekday()]} {d:%d/%m/%Y}

💰 السعر هسه: {rep['price']:,.2f}$
📊 الاتجاه: ساعة {f['H1']['trend']} · 4 ساعات {f['H4']['trend']} · يومي {f['D1']['trend']}
🧭 الميل العام اليوم: {b}
🎯 مقاومة {lv['r1']:,.2f} ثم {lv['r2']:,.2f}
🛡 دعم {lv['s1']:,.2f} ثم {lv['s2']:,.2f}
{evl}

🔍 أصدق مؤشر على فريم 4 ساعات تاريخياً: {top['indicator']} بنسبة {top['accuracy']}%. يعني حتى أحسن مؤشر مو مضمون، فخلي وقف الخسارة دائماً.

اسحب الصور ⬅️ واحفظ البوست، وابعثه لصديقك اللي يتداول ذهب.
المسا ننزل تحديث ونشوف التحليل صح لو غلط 👀

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail()}"""

# ------------------------------------------------------------------ المساء
def evening_data(morning, rep):
    """شنو صار من الصبح لهسه: التغير، المستويات اللي انلمست، وهل الميل كان صح."""
    feed = jread(COMMON / "gold_feed.json")
    off = feed["serverTime"] - feed["gmtTime"]
    since = morning["ts_utc"]
    bars = [b for b in feed["tf"]["M5"] if b[0] - off >= since]
    hi = max([b[2] for b in bars] or [rep["price"]]); lo = min([b[3] for b in bars] or [rep["price"]])
    lv = morning["levels"]
    touched = [n for n, k in (("مقاومة 2", "r2"), ("مقاومة 1", "r1"), ("دعم 1", "s1"), ("دعم 2", "s2"))
               if (k[0] == "r" and hi >= lv[k]) or (k[0] == "s" and lo <= lv[k])]
    chg = rep["price"] - morning["price"]; b = bias_of(morning)
    if b == "محايد" or abs(chg) < 2:
        verdict = "محايد"
    else:
        verdict = "صح ✅" if (chg > 0) == (b == "صاعد") else "غلط ❌"
    return dict(chg=round(chg, 2), pct=round(100 * chg / morning["price"], 2), hi=hi, lo=lo,
                touched=touched, bias=b, verdict=verdict)

def ledger_update(d, ev):
    p = OFF2 / "سجل الصدق.json"; L = jread(p, {})
    L[str(d)] = dict(bias=ev["bias"], verdict=ev["verdict"], chg=ev["chg"])
    jwrite(p, L)
    scored = [v for v in L.values() if v["verdict"] != "محايد"]
    right = sum(1 for v in scored if v["verdict"].startswith("صح"))
    return right, len(scored)

def slide_evening(morning, rep, ev, d, score):
    right, n = score
    vc = "#22d06c" if ev["verdict"].startswith("صح") else "#ff5470" if ev["verdict"].startswith("غلط") else "#c9b98a"
    tl = "، ".join(ev["touched"]) if ev["touched"] else "ما انلمس ولا مستوى"
    pose = "dana_win.png" if ev["verdict"].startswith("صح") else "dana_think.png"
    nxt = rep["events"][:2]
    nx = "".join(f'<div style="font-size:28px;font-weight:700;margin-top:8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">• <span class=n>{ev_time(e, True)}</span> {html.escape(ev_name(e["name"]))}</div>' for e in nxt) or '<div style="font-size:28px">• ماكو أخبار قوية</div>'
    body = f"""<img class=host src={pose} style="height:640px">
<div style="position:absolute;top:150px;right:64px;width:640px">
<h1 class=g>تحديث المسا</h1><div class=sub>تحليل الصبح كان صح لو غلط؟</div>
<div class=card style="margin-top:26px;padding:22px 34px">
 <div style="display:flex;justify-content:space-between;font-size:30px;font-weight:700;color:#cfd6e4"><span>الصبح</span><span>هسه</span></div>
 <div style="display:flex;justify-content:space-between;font-size:52px;font-weight:900"><span class=n style="color:#8b93a3">{morning['price']:,.2f}</span><span class=n>{rep['price']:,.2f}</span></div>
 <div class=n style="font-size:44px;font-weight:900;color:{'#22d06c' if ev['chg']>0 else '#ff5470' if ev['chg']<0 else '#c9b98a'};text-align:right">{ev['chg']:+,.2f}$  ({ev['pct']:+.2f}%)</div></div>
<div class=card style="margin-top:18px;padding:20px 34px">
 <div style="font-size:30px;font-weight:700;color:#cfd6e4">الميل الصباحي: {ev['bias']}</div>
 <div style="font-size:64px;font-weight:900;color:{vc}">{ev['verdict']}</div>
 <div style="font-size:27px;font-weight:700;color:#cfd6e4;margin-top:6px">المستويات اللي انلمست: {tl}</div></div>
<div class=card style="margin-top:18px;padding:18px 34px;font-size:30px;font-weight:800;color:#ffe6a3">سجل صدكنا لحد هسه: <span class=n>{right}/{n}</span> يوم</div>
<div style="margin-top:18px;font-size:30px;font-weight:900">جاي بعدين:</div>{nx}</div>"""
    return [page(body, 1, 1, f"تحديث المساء · {DAYS[d.weekday()]} {d:%d/%m}")]

def caption_evening(morning, rep, ev, d, score):
    right, n = score
    tl = "، ".join(ev["touched"]) if ev["touched"] else "ما انلمس ولا مستوى"
    return f"""🌙 تحديث الذهب المسائي | {DAYS[d.weekday()]} {d:%d/%m/%Y}

الصبح كان السعر {morning['price']:,.2f}$ وهسه {rep['price']:,.2f}$ ({ev['chg']:+,.2f}$ / {ev['pct']:+.2f}%)
أعلى سعر من الصبح: {ev['hi']:,.2f} · أدنى سعر: {ev['lo']:,.2f}
🧭 الميل الصباحي كان: {ev['bias']} ← النتيجة: {ev['verdict']}
🎯 المستويات اللي انلمست: {tl}
📒 سجل صدكنا لحد هسه: {right} من {n} يوم

نكتب النتيجة كل يوم حتى لو غلطنا، لأن الصدق أهم من الكلام الحلو.
اكتبلي بالتعليقات: الذهب باجر يصعد لو ينزل؟ 👇

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail()}"""

# ------------------------------------------------------------------ الرسم
def render(pages, out, poses):
    src = out / "_src"; src.mkdir(parents=True, exist_ok=True)
    for p in FONTS.glob("*.woff2"):
        shutil.copy2(p, src / p.name)
    for pose in poses:
        shutil.copy2(POSES / pose, src / pose)
    files = []
    for i, h in enumerate(pages, 1):
        hp = src / f"{i:02d}.html"; hp.write_text(h, encoding="utf-8")
        png = out / f"صورة {i}.png"
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                        f"--window-size={W},{H}", "--virtual-time-budget=4000", f"--screenshot={png}", hp.as_uri()],
                       check=True, capture_output=True, timeout=120)
        files.append(png.name)
    return files

def main(mode):
    d = now().date()
    rep = jread(OFF1 / "report.json")
    if not rep:
        raise SystemExit("ماكو تقرير من المكتب الأول، شغّل office1.py أول")
    day = OFF2 / str(d)
    done = jread(day / MODES[mode][0] / "post.json", {})
    if done.get("fb_post_id"):
        log("المكتب 2", f"بوست {mode} لليوم منشور من قبل، ما أعيده")
        print("منشور من قبل"); return
    kind = mode
    if mode == "morning":
        out = day / "صباح"
        if out.exists(): shutil.rmtree(out)
        out.mkdir(parents=True)
        jwrite(out / "report.json", rep)
        imgs = render(slides_morning(rep, d), out, ["dana_point.png", "dana_thumb.png"])
        cap = caption_morning(rep, d)
    elif mode in WEEKEND:
        import weekend, office5
        if not weekend.ready(mode, d): raise SystemExit("بيانات الأسبوع ناقصة (ماكو شمعة الجمعة). افتح MetaTrader حتى تتحدث")
        out = day / MODES[mode][0]
        if out.exists(): shutil.rmtree(out)
        out.mkdir(parents=True)
        jwrite(out / "report.json", rep); kind = "poll" if mode == "sunpoll" else mode
        if mode == "lesson":          # درس السبت = الفيديو الجاي بنفس تسلسل القناة
            try:
                ctx = office5.take_video(d, mode); kind = "video"; chip = f"درس السبت · {DAYS[d.weekday()]} {d:%d/%m}"
                pages, cap = mid.slide_video(rep, d, page, chip, ctx), mid.caption_video(rep, d, tail(), ctx)
            except SystemExit:             # ماكو فيديو جديد بدون عبدالله: موضوع تعليمي بمكانه
                import aft
                chip, ctx, kind = f"درس السبت · {DAYS[d.weekday()]} {d:%d/%m}", dict(kind="topic"), "topic"
                pages, cap = aft.slide_topic(rep, d, page, chip, ctx), aft.caption_topic(rep, d, tail(), ctx)
        else:
            pages, cap = weekend.build(mode, rep, d, page, tail(), office5.sunday_poll(d) if mode == "sunpoll" else {})
        imgs = render(pages, out, ["dana_think.png", "dana_thumb.png", "dana_cross.png", "dana_phone.png"])
    elif mode in ("noon", "afternoon"):
        out = day / MODES[mode][0]
        if out.exists(): shutil.rmtree(out)
        out.mkdir(parents=True)
        jwrite(out / "report.json", rep)
        ctx = (jread(ROOT / "5 - التخطيط والاستطلاعات" / "الخطة.json", {}) or {}).get(str(d), {}).get(mode) or dict(kind="pulse")
        pages, cap = mid.build(mode, rep, d, page, tail(), ctx); kind = ctx["kind"]
        imgs = render(pages, out, ["dana_think.png", "dana_phone.png", "dana_cross.png"])
    else:
        morning = jread(day / "صباح" / "report.json")
        if not morning:
            raise SystemExit("ماكو بوست صباحي لليوم، فما أكدر أسوي مقارنة المسا")
        out = day / "مساء"
        if out.exists(): shutil.rmtree(out)
        out.mkdir(parents=True)
        ev = evening_data(morning, rep); score = ledger_update(d, ev)
        jwrite(out / "report.json", rep)
        imgs = render(slide_evening(morning, rep, ev, d, score), out, ["dana_win.png", "dana_think.png"])
        cap = caption_evening(morning, rep, ev, d, score)
    (out / "نص البوست.txt").write_text(cap, encoding="utf-8")
    jwrite(out / "post.json", dict(mode=mode, date=str(d), images=imgs, caption=cap, status="جاهز للنشر", kind=kind, **({"video": ctx["video"]["title"]} if kind == "video" and isinstance(locals().get("ctx"), dict) and ctx.get("video") else {})))
    log("المكتب 2", f"بوست {mode} جاهز: {len(imgs)} صور -> {out}")
    print(out)

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "morning")
