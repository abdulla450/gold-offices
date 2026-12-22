# -*- coding: utf-8 -*-
"""بوستات العطلة (السوق مسكّر):
recap  السبت: حصاد الأسبوع        lesson السبت: درس من القناة ويه رابط الحلقة
stat   السبت: الذهب بالأرقام      quiz   السبت: صح لو خطأ
sunind الأحد: مؤشر الأسبوع        sunpoll الأحد: استطلاع
promo  الأحد: برنامج محلل الذهب   prep   الأحد: تجهيز الأسبوع الجاي"""
import re, html, pathlib, datetime as dt
from common import COMMON, OFF2, BAGHDAD, SITE, TELEGRAM, FOLLOW, PILL, DAYS, jread
import mid
from mid import UP, DN, GOLD

import common
KIT = pathlib.Path(common.P("YT_KIT", r"C:\Users\user\alatabi1\Desktop\youtube channal"))
SERIES = KIT / "أساسيات التداول"
CHANNEL = "https://www.youtube.com/@GoldAnalyzerPro"
FIRST_LESSON = dt.date(2026, 12, 19)
IDEAS = [   # فكرة وحدة من كل حلقة بالترتيب
 "بعقود CFD إنت تتداول على حركة السعر، وما تملك الذهب نفسه.",
 "قبل ما تودع دولار واحد، تأكد من ترخيص الوسيط من موقع الجهة الرقابية نفسها.",
 "مواصفات الرمز بمنصتك هي المرجع: حجم العقد وأقل لوت يختلفون من وسيط لوسيط.",
 "اختار الأسلوب اللي يناسب وقتك، مو اللي يعجبك بالفيديوهات.",
 "كلمة «نقطة» الناس تستخدمها بأكثر من معنى، فاحسب دائماً بالدولار.",
 "إذا عقد الذهب 100 أونصة، حركة دولار وحدة بلوت 0.01 تساوي دولار ربح أو خسارة.",
 "الصفقة تبدي خسرانة بقدر السبريد، فحسب التكلفة قبل الدخول.",
 "حجم اللوت هو اللي يحدد خسارتك، مو الرافعة وحدها.",
 "الإكويتي هو الرقم الحقيقي لحسابك والصفقات مفتوحة، مو الرصيد.",
 "من ينزل مستوى المارجن لحد الستوب آوت، الوسيط يسد صفقاتك بدون ما يسألك.",
 "الذيل الطويل يكلك وين انرفض السعر، والجسم يكلك منو سيطر.",
 "نمط الشمعة وحده مو إشارة دخول. المكان اللي طلع بيه أهم من شكله.",
 "ابدي من الفريم الجبير حتى تعرف الاتجاه، وانزل للصغير حتى تدخل.",
 "الدعم والمقاومة منطقة، مو خط رفيع مرسوم بالمسطرة.",
 "النموذج ما يكتمل إلا بعد الكسر، فلا تستعجل الدخول قبله.",
 "وقف الخسارة تحت القاع الواضح مكان يعرفه الكل، فانتبه من صيد الوقف.",
 "الأمر المعلق يخليك تدخل بالسعر اللي تريده، بدون ما تبقى كاعد على الشاشة.",
 "حدد وقف الخسارة قبل الدخول، مو بعد ما تبدي تخسر.",
 "وقت الأخبار والفجوات، الوقف ممكن يتنفذ بسعر أسوأ من اللي حطيته.",
 "التعزيز على صفقة خسرانة يكبّر الغلط، وما يصلحه.",
 "خاطر بـ 1% إلى 2% من حسابك بالصفقة، والمسافة للوقف تحدد اللوت.",
 "بعائد 1:2 يكفيك تربح ثلث صفقاتك حتى تتعادل (قبل التكاليف).",
 "إذا خسرت 50% من حسابك، تحتاج 100% ربح حتى ترجع لنقطة البداية.",
 "غالباً من يقوى الدولار يضغط على الذهب، بس مو كل يوم.",
 "الذهب ما يتحرك بنفس القوة طول اليوم. وقت الجلسة يفرق.",
 "وقت الخبر القوي السبريد يتوسع والسعر يقفز، والانتظار قرار بحد ذاته.",
 "الاختبار على الماضي يكلك شنو صار، وما يضمن اللي جاي.",
 "أي روبوت يوعدك بربح مضمون، ابتعد عنه.",
 "الصفقة اللي ما تنكتب بالسجل، ما تتعلم منها.",
 "أخطر صفقة هي اللي تدخلها حتى تنتقم من الخسارة.",
 "اللي يطلب منك فلوس ويضمن الربح نصاب، مهما چان كلامه حلو.",
 "بشركات التمويل اقرأ قواعد الخسارة اليومية قبل ما تدفع رسوم التحدي.",
]

def week_bars(d):
    """شموع D1 و H1 لأسبوع التداول اللي ينتهي قبل التاريخ d (الاثنين-الجمعة)."""
    mon = d - dt.timedelta(days=d.weekday())
    feed = jread(COMMON / "gold_feed.json"); off = feed["serverTime"] - feed["gmtTime"]
    day = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc).date()       # توقيت السيرفر
    D = [b for b in feed["tf"]["D1"]]; H = feed["tf"]["H1"]
    wk = [b for b in D if mon <= day(b[0]) <= mon + dt.timedelta(days=4)]
    prev = [b for b in D if day(b[0]) < mon]
    h1 = [(b[0] - off, *b[1:5]) for b in H if mon <= day(b[0]) <= mon + dt.timedelta(days=4)]
    return mon, wk, prev[-1] if prev else None, h1, day

def ready(mode, d):
    """حصاد وتجهيز لازم بيهم شمعة الجمعة، حتى ما ننشر أسبوع ناقص."""
    if mode not in ("recap", "prep"): return True
    mon, wk, _, _, day = week_bars(d)
    return bool(wk) and day(wk[-1][0]) == mon + dt.timedelta(days=4)

def events(a, b, imp=3):
    """أخبار بين تاريخين بتوقيت بغداد."""
    from office2 import ev_name
    c = jread(COMMON / "gold_calendar.json"); off = c["serverTime"] - c["gmtTime"]; out = []
    for e in c["events"]:
        t = dt.datetime.fromtimestamp(e["t"] - off, BAGHDAD)
        if e["imp"] >= imp and a <= t.date() <= b: out.append((t, ev_name(e["name"])))
    return sorted(out)

def data_recap(d):
    mon, wk, prev, h1, day = week_bars(d)
    base = prev[4] if prev else wk[0][1]; chain = [base] + [b[4] for b in wk]
    moves = [(day(b[0]), b[4] - chain[i]) for i, b in enumerate(wk)]
    L = jread(OFF2 / "سجل الصدق.json", {}) or {}
    vs = [v["verdict"] for k, v in L.items() if str(mon) <= k <= str(mon + dt.timedelta(days=4))]
    big = max(moves, key=lambda x: abs(x[1]))
    return dict(mon=mon, fri=mon + dt.timedelta(days=4), open=base, close=wk[-1][4], hi=max(b[2] for b in wk), lo=min(b[3] for b in wk),
                chg=wk[-1][4] - base, pct=100 * (wk[-1][4] / base - 1), moves=moves, big=big, h1=h1,
                right=sum(v.startswith("صح") for v in vs), wrong=sum(v.startswith("غلط") for v in vs), neutral=sum(v == "محايد" for v in vs),
                news=[n for t, n in events(big[0], big[0])][:2])

def line_svg(x):
    """خط سعر الإغلاق كل ساعة ويه فواصل الأيام."""
    W, H, R, B, T = 952, 326, 112, 46, 18; pts = x["h1"]; pw = W - R
    hi, lo = x["hi"], x["lo"]; pad = (hi - lo) * .07 or 1; hi += pad; lo -= pad
    X = lambda i: i * pw / max(len(pts) - 1, 1); Y = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)
    o = [f'<svg width="{W}" height="{H}" style="direction:ltr;display:block" font-family="C">']
    names, start = {}, {}
    for i, b in enumerate(pts): start.setdefault(dt.datetime.fromtimestamp(b[0], BAGHDAD).date(), i)
    ks = [k for k in start if k.weekday() < 5]
    for j, k in enumerate(ks):
        a = X(start[k]); b = X(start[ks[j + 1]]) if j + 1 < len(ks) else pw
        if j: o.append(f'<line x1="{a:.1f}" x2="{a:.1f}" y1="{T}" y2="{H-B}" stroke="#ffffff14"/>')
        o.append(f'<text x="{(a+b)/2:.1f}" y="{H-10}" fill="#cfd6e4" font-size="24" font-weight="700" text-anchor="middle">{DAYS[k.weekday()]}</text>')
    P = " ".join(f"{X(i):.1f},{Y(b[4]):.1f}" for i, b in enumerate(pts))
    o.append(f'<polygon points="0,{H-B} {P} {pw},{H-B}" fill="{GOLD}" opacity=".13"/><polyline points="{P}" fill="none" stroke="{GOLD}" stroke-width="4" stroke-linejoin="round"/>')
    ye = Y(pts[-1][4]); o.append(f'<circle cx="{pw}" cy="{ye:.1f}" r="8" fill="{GOLD}" stroke="#05070a" stroke-width="3"/>')
    for v, yy in ((x["hi"], Y(x["hi"])), (x["lo"], Y(x["lo"]))):
        o.append(f'<line x1="0" x2="{pw}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#ffffff26" stroke-dasharray="6 8"/>')
        if abs(yy - ye) > 30: o.append(f'<text x="{pw+14}" y="{yy+8:.1f}" fill="#cfd6e4" font-size="23" font-weight="700">{v:,.0f}</text>')
    o.append(f'<text x="{pw+14}" y="{ye+8:.1f}" fill="#fff" font-size="26" font-weight="900">{pts[-1][4]:,.0f}</text></svg>')
    return "".join(o)

def honest(x):
    n = x["right"] + x["wrong"]
    return f"{x['right']} صح · {x['wrong']} غلط" + (f" · {x['neutral']} محايد" if x["neutral"] else "") if n or x["neutral"] else "يبدي العد من الأسبوع الجاي"

def slide_recap(rep, d, page, chip, ctx):
    x = data_recap(d); c = UP if x["chg"] > 0 else DN; mx = max(abs(m) for _, m in x["moves"]) or 1
    days = "".join(f"""<div style="flex:1;text-align:center"><div style="height:74px;display:flex;align-items:flex-end;justify-content:center">
<div style="width:46px;height:{max(8, 70*abs(m)/mx):.0f}px;background:{UP if m>0 else DN};border-radius:6px 6px 0 0"></div></div>
<div class=n style="font-size:27px;font-weight:900;margin-top:6px">{m:+,.0f}$</div><div style="font-size:24px;font-weight:700;color:#cfd6e4">{DAYS[k.weekday()]}</div></div>""" for k, m in x["moves"])
    body = f"""<div style="position:absolute;top:156px;right:64px;left:64px">
<div style="display:flex;justify-content:space-between;align-items:flex-end"><div><h2 class=g>حصاد الأسبوع</h2><div class=sub style="margin-top:4px">من <span class=n>{x['mon']:%d/%m}</span> لحد <span class=n>{x['fri']:%d/%m}</span></div></div>
<div style="text-align:left"><div class=n style="font-size:64px;font-weight:900;line-height:1.1"><span style="color:{c}">{'▲' if x['chg']>0 else '▼'}</span> {x['chg']:+,.0f}$</div><div class=n style="font-size:32px;font-weight:800">{x['pct']:+.2f}%</div></div></div>
<div class=card style="margin-top:24px;padding:20px 0 6px;display:flex;justify-content:center">{line_svg(x)}</div>
<div style="display:flex;gap:16px;margin-top:20px">{"".join(f'<div class=card style="flex:1;padding:16px 8px;text-align:center"><div style="font-size:25px;font-weight:700;color:#cfd6e4">{t}</div><div class=n style="font-size:36px;font-weight:900">{v:,.0f}</div></div>' for t, v in (("بدا من", x['open']), ("سكّر", x['close']), ("أعلى", x['hi']), ("أدنى", x['lo'])))}</div>
<div class=card style="margin-top:20px;padding:18px 26px"><div style="font-size:28px;font-weight:900">حركة كل يوم</div><div style="display:flex;gap:10px">{days}</div></div>
<div class=card style="margin-top:20px;padding:20px 30px;display:flex;justify-content:space-between;font-size:32px;font-weight:900"><span style="color:#ffe6a3">تحليلاتنا هذا الأسبوع</span><span>{honest(x)}</span></div></div>"""
    return [page(body, 1, 1, chip)]

def caption_recap(rep, d, tail, ctx):
    x = data_recap(d); k, m = x["big"]
    nw = f"\n📰 بنفس اليوم چان اكو: {'، '.join(x['news'])}" if x["news"] else ""
    return f"""🏁 حصاد الذهب الأسبوعي | {x['mon']:%d/%m} - {x['fri']:%d/%m/%Y}

{'📈' if x['chg']>0 else '📉'} الذهب {'صعد' if x['chg']>0 else 'نزل'} {abs(x['chg']):,.2f}$ ({x['pct']:+.2f}%) وسكّر على {x['close']:,.2f}$
🔝 أعلى سعر: {x['hi']:,.2f} · 🔻 أدنى سعر: {x['lo']:,.2f}
⚡ أقوى يوم: {DAYS[k.weekday()]} ({m:+,.2f}$){nw}

📒 تحليلاتنا هذا الأسبوع: {honest(x)}
نكتبها مثل ما هي، حتى لو غلطنا.

شلون چان أسبوعك ويه الذهب؟ اكتبلنا 👇
باچر ننزل أهم أخبار ومستويات الأسبوع الجاي.

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail}"""

# ------------------------------------------------------------------ درس من القناة
def lesson(d):
    i = ((d - FIRST_LESSON).days // 7) % len(IDEAS)
    f = next(p for p in SERIES.iterdir() if p.name.startswith(f"{i+1:02d} - "))
    link = re.search(r"https://youtu\.be/[\w-]+", (f / "روابط النشر.txt").read_text(encoding="utf-8")).group(0)
    row = re.search(rf"^\| {i+1} \|([^|]*)\|([^|]*)\|", (KIT / "09 جدول سلسلة أساسيات التداول.md").read_text(encoding="utf-8"), re.M)
    clean = lambda s: re.sub(r"\*\*|\([^)]*\)", "", s).strip(" .")
    pts = [clean(p) for p in row.group(2).split("؛")] if row else []
    pts = [p for p in pts if 4 < len(p) < 60 and "S1" not in p][:3]
    return dict(n=i + 1, title=f.name[5:], link=link, idea=IDEAS[i], points=pts, thumb=f / "الصورة المصغرة 1280x720.png")

def slide_lesson(rep, d, page, chip, ctx):
    x = lesson(d)
    pts = "".join(f'<div style="font-size:31px;font-weight:700;margin-top:12px;display:flex;gap:14px"><span style="color:{GOLD}">◆</span><span>{html.escape(p)}</span></div>' for p in x["points"])
    body = f"""<div style="position:absolute;top:156px;right:64px;left:64px">
<div style="font-size:32px;font-weight:800;color:{UP}">● درس العطلة <span class=n>{x['n']}/32</span></div><h2 class=g style="font-size:{60 if len(x['title'])<26 else 48}px">{html.escape(x['title'])}</h2>
<img src="{x['thumb'].as_uri()}" style="width:952px;height:535px;object-fit:cover;border-radius:26px;border:2px solid #f5c75b55;margin-top:20px;display:block">
<div class=card style="margin-top:22px;padding:22px 30px;border-right:8px solid {GOLD};font-size:34px;font-weight:800;line-height:1.5;text-wrap:balance">{html.escape(x['idea'])}</div>
<div style="margin-top:16px">{pts}</div></div>"""
    return [page(body, 1, 1, chip)]

def caption_lesson(rep, d, tail, ctx):
    x = lesson(d); pts = "\n".join("• " + p for p in x["points"])
    return f"""🎓 درس العطلة: {x['title']}

💡 {x['idea']}

شنو تتعلم بالحلقة؟
{pts}

▶️ الحلقة كاملة على يوتيوب: {x['link']}
📺 القناة: {CHANNEL}

السوق مسكّر، فاستغل الوقت وتعلم. شنو الدرس اللي تريده الأسبوع الجاي؟ 👇

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail}"""

# ------------------------------------------------------------------ تجهيز الأسبوع
def data_prep(d):
    mon, wk, _, _, _ = week_bars(d); h, l, c = max(b[2] for b in wk), min(b[3] for b in wk), wk[-1][4]
    p = (h + l + c) / 3; a = mon + dt.timedelta(days=7)
    return dict(a=a, b=a + dt.timedelta(days=4), close=c, pivot=p, r1=2*p-l, s1=2*p-h, r2=p+h-l, s2=p-h+l, ev=events(a, a + dt.timedelta(days=4)))

def by_day(ev):
    g = {}
    for t, n in ev: g.setdefault(t.date(), []).append((t, n))
    return g

def slide_prep(rep, d, page, chip, ctx):
    x = data_prep(d); rows = ""
    g = by_day(x["ev"]); left = 7
    for k, es in g.items():
        if left <= 0: break
        show = es[:min(2, left)]; left -= len(show)
        rows += f"""<div style="display:flex;gap:24px;padding:13px 0;border-bottom:1px solid #ffffff14;align-items:center"><div style="width:170px"><div style="font-size:31px;font-weight:900;color:#ffe6a3">{DAYS[k.weekday()]}</div><div class=n style="font-size:24px;font-weight:700;color:#8b93a3;text-align:right">{k:%d/%m}</div></div>
<div style="flex:1">{"".join(f'<div style="font-size:29px;font-weight:700;display:flex;justify-content:space-between;gap:16px;line-height:1.55"><span>{html.escape(n)}</span><span class=n style="font-weight:900">{t:%H:%M}</span></div>' for t, n in show)}{f'<div style="font-size:24px;color:#8b93a3;font-weight:700">و{len(es)-len(show)} غيرها</div>' if len(es)>len(show) else ''}</div></div>"""
    rows = rows or '<div style="font-size:31px;font-weight:700;padding:18px 0">ماكو أخبار قوية مسجلة لحد هسه. غالباً أسبوع هادئ.</div>'
    lv = "".join(f'<div class=card style="flex:1;padding:16px 4px;text-align:center;border-top:6px solid {c}"><div style="font-size:24px;font-weight:700;color:#cfd6e4">{t}</div><div class=n style="font-size:35px;font-weight:900">{x[k]:,.0f}</div></div>' for k, t, c in (("r2", "مقاومة 2", DN), ("r1", "مقاومة 1", DN), ("pivot", "المحور", GOLD), ("s1", "دعم 1", UP), ("s2", "دعم 2", UP)))
    body = f"""<div style="position:absolute;top:156px;right:64px;left:64px"><h2 class=g>جهّز أسبوعك</h2>
<div class=sub style="margin-top:4px">الذهب من <span class=n>{x['a']:%d/%m}</span> لحد <span class=n>{x['b']:%d/%m}</span></div>
<div class=card style="margin-top:24px;padding:20px 32px 10px"><div style="display:flex;justify-content:space-between;align-items:baseline"><span style="font-size:33px;font-weight:900">أقوى الأخبار</span><span style="font-size:24px;color:#cfd6e4;font-weight:700">توقيت بغداد</span></div>{rows}</div>
<div style="font-size:33px;font-weight:900;margin:26px 0 14px">مستويات الأسبوع</div><div style="display:flex;gap:12px">{lv}</div>
<div class=card style="margin-top:22px;padding:18px 30px;display:flex;justify-content:space-between;align-items:center"><span style="font-size:29px;font-weight:700;color:#cfd6e4">آخر إغلاق</span><span class=n style="font-size:46px;font-weight:900">${x['close']:,.2f}</span></div></div>"""
    return [page(body, 1, 1, chip)]

def caption_prep(rep, d, tail, ctx):
    x = data_prep(d); ev = "\n".join(f"• {DAYS[t.weekday()]} {t:%d/%m} الساعة {t:%H:%M}: {n}" for t, n in x["ev"][:8]) or "• ماكو أخبار قوية مسجلة لحد هسه"
    return f"""🗓 تجهيز أسبوع الذهب | {x['a']:%d/%m} - {x['b']:%d/%m/%Y}

📰 أقوى الأخبار (بتوقيت بغداد):
{ev}

🎯 مستويات الأسبوع:
مقاومة {x['r1']:,.2f} ثم {x['r2']:,.2f}
المحور {x['pivot']:,.2f}
دعم {x['s1']:,.2f} ثم {x['s2']:,.2f}

💰 آخر إغلاق: {x['close']:,.2f}$. السوق ممكن يفتح بفجوة، فانتبه بأول ساعة.

وين تتوقع يسكّر الذهب الجمعة الجاية؟ اكتب رقمك 👇

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail}"""

# ------------------------------------------------------------------ الذهب بالأرقام
def weeks(d): return (d - FIRST_LESSON).days // 7

def stat(d):
    """إحصائية حقيقية من تاريخ الذهب، تتبدل كل أسبوع."""
    h = jread(COMMON / "gold_history.json"); feed = jread(COMMON / "gold_feed.json")
    sh = round((feed["serverTime"] - feed["gmtTime"]) / 3600)          # فرق السيرفر عن غرينتش
    u = lambda t: dt.datetime.fromtimestamp(t, dt.timezone.utc); D = h["tf"]["D1"][:-1][-500:]; avg = lambda v: sum(v) / len(v)
    k = weeks(d) % 4
    if k == 0:
        g = {}
        for b in h["tf"]["H1"][:-1]: g.setdefault((u(b[0]).hour - sh + 3) % 24, []).append(b[2] - b[3])
        g = {x: v for x, v in g.items() if len(v) >= 200}                 # ساعات عيناتها قليلة تضلل
        r = sorted(((f"{x:02d}:00", avg(v)) for x, v in g.items()), key=lambda z: -z[1])
        return dict(title="يمتى يتحرك الذهب أكثر؟", sub="معدل حركة السعر بالساعة الوحدة، بتوقيت بغداد", rows=r[:6], unit="$",
                    note=f"أهدأ ساعة هي {r[-1][0]} بمعدل {r[-1][1]:.1f}$ بس.", src=f"آخر {sum(map(len, g.values())):,} شمعة ساعة", q="بأي ساعة تتداول إنت؟")
    if k == 1:
        g = {}
        for b in D: g.setdefault(u(b[0]).weekday(), []).append(b[2] - b[3])
        r = [(DAYS[i], avg(g[i])) for i in range(5)]; m = max(r, key=lambda z: z[1]); n = min(r, key=lambda z: z[1])
        return dict(title="أي يوم يتحرك الذهب أكثر؟", sub="معدل المسافة بين أعلى وأدنى سعر باليوم", rows=r, unit="$",
                    note=f"أقوى يوم {m[0]} بمعدل {m[1]:.0f}$، وأهدأ يوم {n[0]} بمعدل {n[1]:.0f}$.", src=f"آخر {len(D)} يوم تداول", q="أي يوم تحب تتداول بيه؟")
    if k == 2:
        g = {}
        for a, b in zip(D, D[1:]): g.setdefault(u(b[0]).weekday(), []).append(b[4] > a[4])
        r = [(DAYS[i], 100 * avg(g[i])) for i in range(5)]
        return dict(title="أي يوم يصعد الذهب أكثر؟", sub="نسبة الأيام اللي سكّر بيها أعلى من اليوم اللي قبله", rows=r, unit="%",
                    note="الفروقات صغيرة ويم الـ 50%، فلا تدخل صفقة بس لأن اليوم «يوم صعود».", src=f"آخر {len(D)} يوم تداول", q="چنت تتوقع هذا اليوم؟")
    R = [100 * (b[2] - b[3]) / b[4] for b in D]; E = [(0, 1, "أقل من 1%"), (1, 2, "بين 1% و2%"), (2, 3, "بين 2% و3%"), (3, 99, "أكثر من 3%")]
    p = D[-1][4]
    return dict(title="شكد يتحرك الذهب باليوم؟", sub="كم يوم من كل 100 يوم وصلت حركته هالحد", rows=[(n, 100 * sum(a <= x < b for x in R) / len(R)) for a, b, n in E], unit="%",
                note=f"1% من سعر الذهب هسه يساوي {p/100:,.0f}$. حط وقفك وإنت تعرف هالرقم.", src=f"آخر {len(D)} يوم تداول", q="وقف الخسارة مالتك عادة شكد؟")

def slide_stat(rep, d, page, chip, ctx):
    x = stat(d); mx = max(v for _, v in x["rows"]); top = max(x["rows"], key=lambda z: z[1])[0]; f = "{:.0f}" if mx >= 20 else "{:.1f}"
    rows = "".join(f"""<div style="display:flex;align-items:center;gap:20px;margin-top:{22 if len(x['rows'])>5 else 30}px"><div style="width:200px;font-size:32px;font-weight:800">{n}</div>
<div style="flex:1;height:44px;background:#ffffff10;border-radius:8px"><div style="width:{100*v/mx:.1f}%;height:100%;background:{GOLD if n==top else '#8a7440'};border-radius:8px"></div></div>
<div class=n style="width:110px;font-size:38px;font-weight:900;text-align:left">{f.format(v)}{x['unit']}</div></div>""" for n, v in x["rows"])
    body = f"""<div style="position:absolute;top:165px;right:64px;left:64px"><div style="font-size:32px;font-weight:800;color:{UP}">● الذهب بالأرقام</div>
<h2 class=g>{x['title']}</h2><div class=sub style="margin-top:6px">{x['sub']}</div>
<div class=card style="margin-top:36px;padding:24px 36px 46px">{rows}</div>
<div class=card style="margin-top:30px;padding:28px 34px;border-right:8px solid {GOLD};font-size:36px;font-weight:800;line-height:1.5;text-wrap:balance">{x['note']}</div>
<div class=warn style="margin-top:24px">محسوبة من {x['src']} على XAUUSD. الماضي ما يضمن المستقبل.</div></div>"""
    return [page(body, 1, 1, chip)]

def caption_stat(rep, d, tail, ctx):
    x = stat(d); f = "{:.0f}" if max(v for _, v in x["rows"]) >= 20 else "{:.1f}"
    return f"""🔢 الذهب بالأرقام: {x['title']}

{x['sub']}:
{chr(10).join(f"• {n}: {f.format(v)}{x['unit']}" for n, v in x['rows'])}

💡 {x['note']}
📌 محسوبة من {x['src']}.

{x['q']} 👇

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، والماضي ما يضمن المستقبل.

{tail}"""

# ------------------------------------------------------------------ صح لو خطأ
QUIZ = [
 ("كل ما زادت الرافعة، زادت خسارتك بنفس اللوت.", False, "بنفس اللوت الخسارة نفسها. الرافعة تقلل المارجن المحجوز، وتخليك تكدر تفتح لوت أكبر، وهنا يجي الخطر."),
 ("تكدر تربح حتى لو خسرت أكثر من نص صفقاتك.", True, "إذا ربحك بالصفقة ضعف خسارتك (1:2)، يكفيك أكثر من ثلث الصفقات حتى تطلع رابح قبل التكاليف."),
 ("وقف الخسارة يتنفذ دائماً على السعر اللي حطيته بالضبط.", False, "وقت الأخبار والفجوات ممكن يتنفذ بسعر أسوأ. هذا اسمه الانزلاق السعري."),
 ("إذا خسرت 50% من حسابك، ربح 50% يرجعك.", False, "تحتاج 100%. حساب 1000$ صار 500$، ولازم يتضاعف حتى يرجع 1000$."),
 ("إذا مؤشر RSI فوق 70، لازم الذهب ينزل.", False, "بالاتجاه القوي يبقى فوق 70 فترة طويلة والسعر يكمل صعود. هو تنبيه، مو إشارة بيع وحده."),
 ("الذهب والدولار غالباً يتحركون عكس بعض.", True, "غالباً إي، لأن الذهب مسعّر بالدولار. بس اكو أيام يصعدون سوة، خصوصاً وقت الأزمات."),
 ("روبوت يربح 100% مضمون موجود، بس غالي.", False, "ماكو ربح مضمون بالتداول. أي واحد يضمنلك الربح، ابتعد عنه."),
 ("السبريد يتوسع وقت الأخبار القوية.", True, "السيولة تقل للحظات والسبريد يكبر، فممكن صفقتك تبدي بخسارة أكبر من العادي."),
 ("مضاعفة اللوت بعد كل خسارة ترجع فلوسك بأمان.", False, "هذي المارتينجيل. سلسلة خسائر وحدة تكفي تخلص الحساب، والسلاسل الطويلة تصير لكل متداول."),
 ("الحساب التجريبي يعلمك المنصة، بس ما يعلمك السيطرة على خوفك.", True, "بالتجريبي ماكو فلوس حقيقية، فماكو خوف ولا طمع. ابدي بيه، وبعدين انتقل بمبلغ صغير."),
]
def slide_quiz(rep, d, page, chip, ctx):
    s, ok, why = QUIZ[weeks(d) % len(QUIZ)]
    a = f"""<img class=host src=abdullah_think.png style="height:600px"><div style="position:absolute;top:175px;right:64px;left:64px"><div style="font-size:32px;font-weight:800;color:{UP}">● اختبر نفسك</div><h1 class=g>صح لو خطأ؟</h1>
<div class=card style="margin-top:44px;padding:44px 42px;font-size:54px;font-weight:900;line-height:1.45;text-wrap:balance">{s}</div></div>
<div style="position:absolute;bottom:170px;right:64px;width:560px;font-size:36px;font-weight:800;color:#ffe6a3;line-height:1.5">جاوب بالتعليقات أول،<br>وبعدين اسحب ⬅</div>"""
    b = f"""<img class=host src={'abdullah_thumb' if ok else 'abdullah_cross'}.png style="height:560px"><div style="position:absolute;top:175px;right:64px;left:64px"><div style="font-size:34px;font-weight:700;color:#cfd6e4;line-height:1.5">«{s}»</div>
<div style="font-size:150px;font-weight:900;line-height:1.3;color:{UP if ok else DN}">{'✓ صح' if ok else '✗ خطأ'}</div>
<div class=card style="margin-top:20px;padding:36px 40px;font-size:42px;font-weight:800;line-height:1.55;text-wrap:balance">{why}</div></div>
<div style="position:absolute;bottom:170px;right:64px;width:500px;font-size:33px;font-weight:800;color:#ffe6a3;line-height:1.5">جاوبتها صح؟ ابعثها لصديقك وشوف جوابه.</div>"""
    return [page(a, 1, 2, chip), page(b, 2, 2, chip)]

def caption_quiz(rep, d, tail, ctx):
    s, ok, why = QUIZ[weeks(d) % len(QUIZ)]
    return f"""❓ صح لو خطأ؟

«{s}»

جاوب بالتعليقات أول، وبعدين اسحب الصورة وشوف الجواب ⬅️

🎓 كورس أساسيات التداول كامل ومجاني: {CHANNEL}
📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail}"""

# ------------------------------------------------------------------ برنامج محلل الذهب (المعلومات من الموقع نفسه)
SHOTS = pathlib.Path(common.P("SITE_ASSETS", r"C:\Users\user\expert\GoldAnalyzerSite\assets"))
PROMO = [
 ("يقرا الشارت قبلك", "dash.webp", ["مقاومات ودعوم الذهب مرسومة وحدها", "رأي 6 فريمات من الدقيقة لليومي", "يكتب «ضعيف» على الإشارة إذا دقتها قليلة"]),
 ("يسألك قبل لا تدخل الصفقة", "trade.webp", ["وقفك وهدفك وخسارتك بالدولار قبل الإرسال", "ينبهك إذا المخاطرة أكبر من خطتك", "يرسل الصفقة مباشرة إلى MetaTrader 5"]),
 ("نافذة صغيرة يم شارتك", "mini.webp", ["تعرض الصفقة أول ما تظهر: دخول ووقف وهدف", "أربع أحجام تختار منها", "مدير صفقات ينقل الوقف ويلحك السعر"]),
]
def slide_promo(rep, d, page, chip, ctx):
    t, im, pts = PROMO[weeks(d) % len(PROMO)]; sq = im.startswith("mini")
    img = f'<img src="{(SHOTS/im).as_uri()}" style="{"width:520px;margin:30px auto 0" if sq else "width:952px;margin-top:34px"};border-radius:22px;border:2px solid #f5c75b66;display:block;box-shadow:0 30px 70px #000c">'
    body = f"""<div style="position:absolute;top:165px;right:64px;left:64px"><div style="font-size:32px;font-weight:800;color:{UP}">● برنامج محلل الذهب</div><h2 class=g style="font-size:72px">{t}</h2>{img}
<div style="margin-top:34px">{"".join(f'<div style="font-size:36px;font-weight:800;margin-top:14px;display:flex;gap:16px"><span style="color:{GOLD}">◆</span><span>{p}</span></div>' for p in pts)}</div></div>
<div class=card style="position:absolute;bottom:112px;right:64px;left:64px;padding:20px 34px;display:flex;justify-content:space-between;align-items:center"><span style="font-size:30px;font-weight:800">اكو تجربة قصيرة بعد التثبيت</span><span class=n style="font-size:29px;font-weight:800;color:#ffe6a3">gold-analyzer-pro.pages.dev</span></div>"""
    return [page(body, 1, 1, chip)]

def caption_promo(rep, d, tail, ctx):
    t, _, pts = PROMO[weeks(d) % len(PROMO)]
    return f"""🖥 برنامج محلل الذهب برو: {t}

{chr(10).join("✅ " + p for p in pts)}

البرنامج يساعدك تقرر، وما يضمن ربح. القرار والمخاطرة عليك.

⬇️ حمّله وجربه (ويندوز 10 و11): {SITE}
{FOLLOW}
✈️ أي سؤال: {TELEGRAM}
⚠️ تداول الذهب بيه مخاطرة عالية وممكن تخسر رأس مالك.

{tail}"""

def build(mode, rep, d, page, tail, ctx):
    chip = {"recap": "حصاد الأسبوع", "lesson": "درس السبت", "sunpoll": "استطلاع الأحد", "prep": "الأسبوع الجاي", "stat": "الذهب بالأرقام", "quiz": "سؤال السبت", "sunind": "مؤشر الأسبوع", "promo": "برنامجنا"}[mode] + f" · {DAYS[d.weekday()]} {d:%d/%m}"
    if mode == "sunpoll": return mid.slide_poll(rep, d, page, chip, ctx), mid.caption_poll(rep, d, tail, ctx)
    if mode == "sunind": return mid.slide_indicator(rep, d, page, chip, ctx), mid.caption_indicator(rep, d, tail, ctx).replace("مؤشر اليوم", "مؤشر الأسبوع").replace("إشارته على الذهب هسه", "إشارته على الذهب بآخر إغلاق")
    g = globals(); return g["slide_" + mode](rep, d, page, chip, ctx), g["caption_" + mode](rep, d, tail, ctx)
