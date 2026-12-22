# -*- coding: utf-8 -*-
"""بوستات الوسط الاختيارية (بين الصباح والمسا):
أربع أنواع يختار بيناتهم المكتب الخامس: pulse شارت، indicator مؤشر اليوم، news نبض الأخبار، poll استطلاع."""
import html
import datetime as dt
from common import MODES, COMMON, BAGHDAD, SITE, TELEGRAM, FOLLOW, PILL, DAYS, jread

UP, DN, GOLD = "#22d06c", "#ff5470", "#f5c75b"
TF = (("H1", "ساعة"), ("H4", "4 ساعات"), ("D1", "يومي"))

INFO = {   # اسم المؤشر بالتقرير: (العنوان، شلون يشتغل، وين يغلط)
    "تقاطع المتوسطات 20/50": ("تقاطع المتوسطات", "إذا المتوسط السريع (20) فوق البطيء (50) يعتبره صعود، وإذا جوّاه يعتبره هبوط.", "يتأخر: يعطيك الإشارة بعد ما الحركة تبدي."),
    "RSI (ارتداد 30/70)": ("مؤشر RSI", "جوّا 30 يعني البيع زاد عن حده، وفوق 70 يعني الشراء زاد عن حده.", "بالاتجاه القوي يبقى فوق 70 أو جوّا 30 هواي، والسعر يكمل."),
    "MACD": ("مؤشر MACD", "يقارن متوسطين حتى يقيس زخم السعر. فوق خط الإشارة شراء، وجوّاه بيع.", "بالسوق العرضي يقلب إشارته هواي."),
    "بولنجر (ارتداد من الحافة)": ("البولنجر باند", "يرسم حدين حول السعر. إذا طلع السعر براهن، يتوقع يرجع للوسط.", "وقت الأخبار السعر يمشي على الحافة وما يرجع بسرعة."),
    "السعر فوق/تحت متوسط 50": ("متوسط 50", "السعر فوق متوسط 50 يعني صعود، وجوّاه يعني هبوط.", "إذا السعر يتحرك يم الخط، الإشارة تتبدل كل شوية."),
}

def data_pulse(rep):
    feed = jread(COMMON / "gold_feed.json"); off = feed["serverTime"] - feed["gmtTime"]
    bars = [(b[0] - off, *b[1:5]) for b in feed["tf"]["M15"]][-96:]
    price, lv = rep["price"], rep["levels"]
    names = {"r2": "مقاومة 2", "r1": "مقاومة 1", "pivot": "المحور", "s1": "دعم 1", "s2": "دعم 2"}
    up = sorted((lv[k], n) for k, n in names.items() if lv[k] > price)
    dn = sorted(((lv[k], n) for k, n in names.items() if lv[k] <= price), reverse=True)
    first = bars[0][1]
    return dict(bars=bars, price=price, above=up[0] if up else None, below=dn[0] if dn else None,
                chg=price - first, pct=100 * (price / first - 1), hi=max(b[2] for b in bars), lo=min(b[3] for b in bars))

def chart_svg(x, H=560, every=6):
    W, R, B, T = 952, 118, 46, 16           # R = مساحة أرقام السعر على اليمين
    vals = [x["hi"], x["lo"]]
    rng = x["hi"] - x["lo"] or 1
    lines = [(l, c) for l, c in ((x["above"], DN), (x["below"], UP)) if l and x["lo"] - rng * .6 <= l[0] <= x["hi"] + rng * .6]
    vals += [l[0] for l, _ in lines]
    hi, lo = max(vals) + rng * .08, min(vals) - rng * .08
    pw = W - R; step = pw / len(x["bars"])
    Y = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)
    o = [f'<svg width="{W}" height="{H}" viewBox="0 0 {W} {H}" style="direction:ltr;display:block" font-family="C">']
    raw = (hi - lo) / 4; tick = next(t for t in (1, 2, 5, 10, 20, 25, 50, 100, 200, 500) if t >= raw)
    marks = [l[0] for l, _ in lines] + [x["price"]]
    v = (int(lo / tick) + 1) * tick
    while v < hi:
        o.append(f'<line x1="0" x2="{pw}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#ffffff12"/>')
        if all(abs(Y(v) - Y(m)) > 32 for m in marks):
            o.append(f'<text x="{pw+12}" y="{Y(v)+8:.1f}" fill="#8b93a3" font-size="22" font-weight="600">{v:,.0f}</text>')
        v += tick
    for i, (t, op, h, l, c) in enumerate(x["bars"]):
        cx = i * step + step / 2; col = UP if c >= op else DN
        a, b = Y(max(op, c)), Y(min(op, c)); w = max(step - 2, 3)
        o.append(f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="{Y(h):.1f}" y2="{Y(l):.1f}" stroke="{col}" stroke-width="1.6"/>'
                 f'<rect x="{cx-w/2:.1f}" y="{a:.1f}" width="{w:.1f}" height="{max(b-a,1.6):.1f}" rx="1" fill="{col}"/>')
        z = dt.datetime.fromtimestamp(t, BAGHDAD)
        if z.minute == 0 and z.hour % every == 0 and 30 < cx < pw - 30:
            o.append(f'<text x="{cx:.1f}" y="{H-10}" fill="#8b93a3" font-size="22" font-weight="600" text-anchor="middle">{z:%H:%M}</text>')
    for (val, name), col in lines:
        o.append(f'<line x1="0" x2="{pw}" y1="{Y(val):.1f}" y2="{Y(val):.1f}" stroke="{col}" stroke-width="3" stroke-dasharray="10 8"/>')
        if abs(Y(val) - Y(x["price"])) > 34:
            o.append(f'<text x="{pw+12}" y="{Y(val)+8:.1f}" fill="#fff" font-size="22" font-weight="800">{val:,.0f}</text>')
    py = Y(x["price"])
    o.append(f'<line x1="0" x2="{pw}" y1="{py:.1f}" y2="{py:.1f}" stroke="{GOLD}" stroke-width="2"/>'
             f'<rect x="{pw+4}" y="{py-19:.1f}" width="{R-6}" height="38" rx="9" fill="{GOLD}"/>'
             f'<text x="{pw+4+(R-6)/2}" y="{py+8:.1f}" fill="#1c1200" font-size="23" font-weight="900" text-anchor="middle">{x["price"]:,.1f}</text></svg>')
    return "".join(o)

def level_card(title, lv, price, col):
    if not lv:
        return f'<div class=card style="flex:1;padding:24px 30px"><div style="font-size:28px;font-weight:700;color:#cfd6e4">{title}</div><div style="font-size:30px;font-weight:800;margin-top:8px">السعر برا مستويات اليوم</div></div>'
    return f"""<div class=card style="flex:1;padding:24px 30px;border-right:8px solid {col}">
<div style="font-size:28px;font-weight:700;color:#cfd6e4">{title} ({lv[1]})</div>
<div class=n style="font-size:50px;font-weight:900;text-align:right;line-height:1.3">{lv[0]:,.2f}</div>
<div style="font-size:26px;font-weight:700;color:#cfd6e4">يبعد <span class=n>{abs(lv[0]-price):,.2f}$</span></div></div>"""

def slide_pulse(rep, d, page, chip, ctx):
    x = data_pulse(rep); col = UP if x["chg"] > 0 else DN
    body = f"""<div style="position:absolute;top:160px;right:64px;left:64px">
<div style="display:flex;justify-content:space-between;align-items:flex-end">
 <div><h2 class=g>نبض الذهب</h2><div class=sub style="margin-top:4px">حركة الذهب بآخر 24 ساعة تداول</div></div>
 <div style="text-align:left"><div class=n style="font-size:66px;font-weight:900;line-height:1.1">${x['price']:,.2f}</div>
 <div class=n style="font-size:32px;font-weight:800"><span style="color:{col}">{'▲' if x['chg']>0 else '▼'}</span> {x['chg']:+,.2f}$ ({x['pct']:+.2f}%)</div></div></div>
<div class=card style="margin-top:28px;padding:22px 0 10px 0"><div style="display:flex;justify-content:center">{chart_svg(x)}</div></div>
<div style="display:flex;gap:22px;margin-top:24px">{level_card('أقرب مقاومة', x['above'], x['price'], DN)}{level_card('أقرب دعم', x['below'], x['price'], UP)}</div>
<div class=warn style="margin-top:18px">شموع 15 دقيقة، الأوقات بتوقيت بغداد. المستويات محسوبة من شمعة أمس.</div></div>"""
    return [page(body, 1, 1, chip)]

def caption_pulse(rep, d, tail, ctx):
    x = data_pulse(rep)
    a = f"🎯 أقرب مقاومة: {x['above'][0]:,.2f} (يبعد {x['above'][0]-x['price']:,.2f}$)" if x["above"] else "🎯 السعر فوق كل مقاومات اليوم"
    b = f"🛡 أقرب دعم: {x['below'][0]:,.2f} (يبعد {x['price']-x['below'][0]:,.2f}$)" if x["below"] else "🛡 السعر جوّا كل دعوم اليوم"
    return f"""⏱ نبض الذهب | {DAYS[d.weekday()]} {d:%d/%m/%Y}

💰 السعر هسه: {x['price']:,.2f}$ ({x['chg']:+,.2f}$ بآخر 24 ساعة تداول)
📈 أعلى سعر: {x['hi']:,.2f} · 📉 أدنى سعر: {x['lo']:,.2f}
{a}
{b}

برأيك يوصل للمقاومة أول لو للدعم؟ اكتبلي بالتعليقات 👇
المسا ننزل النتيجة ونشوف تحليل الصبح صح لو غلط.

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail}"""

def pick(rep, d):
    name = list(INFO)[d.toordinal() % len(INFO)]
    rows = [(ar, next(r for r in rep["frames"][tf]["indicators"] if r["indicator"] == name)) for tf, ar in TF]
    return name, rows

def verdict(rows):
    best = max((r["accuracy"] or 0) for _, r in rows)
    if best >= 53: return "أحسن من الصدفة بشوية، بس ما يكفي وحده."
    if best >= 50: return "قريب كلش من رمي العملة (50%)."
    return "أقل من رمي العملة على الذهب، فلا تعتمد عليه وحده."

def slide_indicator(rep, d, page, chip, ctx):
    name, rows = pick(rep, d); title, how, weak = INFO[name]
    sc = {"شراء": (UP, "▲ شراء"), "بيع": (DN, "▼ بيع"), "محايد": ("#8b93a3", "◆ ماكو إشارة")}
    sig = "".join(f'<div class=card style="flex:1;padding:20px 12px;text-align:center"><div style="font-size:27px;font-weight:700;color:#cfd6e4">{ar}</div>'
                  f'<div style="font-size:34px;font-weight:900;color:{sc[r["now"]][0]};margin-top:4px">{sc[r["now"]][1]}</div></div>' for ar, r in rows)
    bars = ""
    for ar, r in rows:
        a = r["accuracy"] or 0
        bars += f"""<div style="display:flex;align-items:center;gap:20px;margin-top:20px"><div style="width:130px;font-size:28px;font-weight:800">{ar}</div>
<div style="flex:1;height:34px;background:#ffffff12;border-radius:6px;position:relative"><div style="position:absolute;right:0;top:0;bottom:0;width:{a}%;background:{GOLD};border-radius:6px"></div>
<div style="position:absolute;right:50%;top:-8px;bottom:-8px;width:3px;background:#fff"></div></div>
<div class=n style="width:120px;font-size:34px;font-weight:900;text-align:left">{a}%</div></div>"""
    body = f"""<div style="position:absolute;top:160px;right:64px;left:64px">
<div style="font-size:32px;font-weight:800;color:{UP}">● {"مؤشر اليوم" if d.weekday() < 5 else "مؤشر الأسبوع"}</div><h2 class=g style="font-size:74px">{title}</h2>
<div class=sub style="margin-top:8px">{how}</div>
<div style="font-size:34px;font-weight:900;margin:34px 0 14px">{"شنو يكول على الذهب هسه؟" if d.weekday() < 5 else "شنو يكول على آخر إغلاق؟"}</div><div style="display:flex;gap:18px">{sig}</div>
<div class=card style="margin-top:30px;padding:24px 32px 30px"><div style="display:flex;justify-content:space-between;align-items:baseline"><span style="font-size:34px;font-weight:900">شكد صدك تاريخياً؟</span><span style="font-size:24px;font-weight:700;color:#cfd6e4">الخط الأبيض = 50%</span></div>{bars}
<div style="font-size:29px;font-weight:800;color:#ffe6a3;margin-top:24px">{verdict(rows)}</div></div>
<div style="font-size:30px;font-weight:700;margin-top:28px;line-height:1.5"><span style="color:#ffe6a3;font-weight:900">وين يغلط؟</span> {weak}</div></div>"""
    return [page(body, 1, 1, chip)]

def caption_indicator(rep, d, tail, ctx):
    name, rows = pick(rep, d); title, how, weak = INFO[name]
    now_ = " · ".join(f"{ar}: {r['now'] if r['now'] != 'محايد' else 'ماكو إشارة'}" for ar, r in rows)
    acc = "\n".join(f"• فريم {ar}: {r['accuracy']}% من {r['samples']:,} شمعة" for ar, r in rows)
    return f"""📚 مؤشر اليوم: {title} | {DAYS[d.weekday()]} {d:%d/%m/%Y}

شلون يشتغل؟ {how}

🧭 إشارته على الذهب هسه: {now_}

🔍 شكد تحرك السعر باتجاه إشارته تاريخياً:
{acc}
{verdict(rows)}

⚠️ وين يغلط؟ {weak}

تستخدمه بتداولك؟ اكتبلي بالتعليقات 👇

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail}"""


def bar(label, v, mx, total, col):
    return f"""<div style="display:flex;align-items:center;gap:20px;margin-top:18px"><div style="width:290px;font-size:30px;font-weight:800">{label}</div>
<div style="flex:1;height:32px;background:#ffffff12;border-radius:6px"><div style="width:{100*v/mx:.0f}%;height:100%;background:{col};border-radius:6px"></div></div>
<div class=n style="width:70px;font-size:34px;font-weight:900;text-align:left">{v}</div></div>"""

def slide_news(rep, d, page, chip, ctx):
    n = ctx["news"]; mx = max(v for _, v in n["themes"])
    themes = "".join(bar(k, v, mx, n["count"], GOLD) for k, v in n["themes"])
    flat = n["count"] - n["down"] - n["up"]
    body = f"""<div style="position:absolute;top:160px;right:64px;left:64px">
<h2 class=g>شنو تحچي الأخبار عن الذهب؟</h2><div class=sub style="margin-top:4px">قرينا <span class=n>{n['count']}</span> خبر من <span class=n>{n['sources']}</span> مصدر خلال آخر 24 ساعة</div>
<div style="display:flex;gap:18px;margin-top:34px">{"".join(f'<div class=card style="flex:1;padding:22px 10px;text-align:center"><div class=n style="font-size:78px;font-weight:900;line-height:1.1">{v}</div><div style="font-size:28px;font-weight:800;color:{c}">{t}</div></div>' for v, t, c in ((n['down'], '▼ تحچي عن نزول', DN), (n['up'], '▲ تحچي عن صعود', UP), (flat, '◆ محايدة', '#cfd6e4')))}</div>
<div class=card style="margin-top:26px;padding:26px 34px 32px"><div style="font-size:34px;font-weight:900">شنو السبب اللي ينذكر أكثر؟</div>{themes}</div>
<div style="display:flex;justify-content:space-between;align-items:center;margin-top:26px" class=card><div style="padding:22px 34px;font-size:30px;font-weight:700;color:#cfd6e4">سعر الأونصة هسه</div><div class=n style="padding:14px 34px;font-size:54px;font-weight:900">${rep['price']:,.2f}</div></div>
{f'<div style="font-size:26px;font-weight:700;color:#cfd6e4;margin-top:18px">المصادر: {html.escape(" · ".join(n["names"][:5]))}</div>' if n.get("names") else ''}
<div class=warn style="margin-top:10px">عد آلي لعناوين المصادر الاقتصادية. الأخبار توصف اللي صار، وما تضمن اللي جاي.</div></div>"""
    return [page(body, 1, 1, chip)]

def caption_news(rep, d, tail, ctx):
    n = ctx["news"]; th = "\n".join(f"• {k}: {v} خبر" for k, v in n["themes"])
    src = ("\n📌 المصادر: " + "، ".join(n["names"][:6])) if n.get("names") else ""
    return f"""📰 نبض أخبار الذهب | {DAYS[d.weekday()]} {d:%d/%m/%Y}

قرينا {n['count']} خبر من {n['sources']} مصدر خلال آخر 24 ساعة:
▼ {n['down']} تحچي عن نزول · ▲ {n['up']} تحچي عن صعود

شنو السبب اللي ينذكر أكثر؟
{th}

💰 السعر هسه: {rep['price']:,.2f}$
تذكر: الأخبار توصف اللي صار، مو اللي راح يصير. لا تدخل صفقة بسبب عنوان.{src}

أي سبب تشوفه يأثر أكثر على الذهب؟ 👇

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail}"""

def slide_poll(rep, d, page, chip, ctx):
    p = ctx["poll"]; q = html.escape(p["question"]); fs = 68 if len(q) < 48 else 56
    opts = "".join(f"""<div class=card style="padding:22px 28px;margin-top:20px;display:flex;align-items:center;gap:26px">
<div style="width:84px;height:84px;border-radius:24px;background:{GOLD};color:#1c1200;font-size:50px;font-weight:900;display:grid;place-items:center;flex:none">{l}</div>
<div style="font-size:38px;font-weight:800;line-height:1.35">{html.escape(o)}</div></div>""" for l, o in zip("أبج", p["options"]))
    body = f"""<img class=host src=abdullah_think.png style="height:560px">
<div style="position:absolute;top:165px;right:64px;left:64px"><div style="font-size:32px;font-weight:800;color:{UP}">● رأيك يهمنا</div>
<h2 class=g style="font-size:{fs}px;line-height:1.3">{q}</h2></div>
<div style="position:absolute;top:520px;right:64px;width:620px">{opts}
<div style="font-size:32px;font-weight:800;color:#ffe6a3;margin-top:34px;line-height:1.5">اكتب اختيارك وليش بالتعليقات</div>
<div style="font-size:28px;font-weight:700;color:#cfd6e4;margin-top:6px">سعر الذهب {"هسه" if d.weekday() < 5 else "بآخر إغلاق"}: <span class=n>${rep['price']:,.2f}</span></div></div>"""
    return [page(body, 1, 1, chip)]

def caption_poll(rep, d, tail, ctx):
    p = ctx["poll"]; o = "\n".join(f"{l}) {x}" for l, x in zip("أبج", p["options"]))
    last = (ctx.get("last") + "\n\n") if ctx.get("last") else ""
    return f"""🗳 استطلاع محلل الذهب | {DAYS[d.weekday()]} {d:%d/%m/%Y}

{p['question']}

{o}

اكتب رأيك بالتعليقات وكلنا ليش، ونعد الأصوات وننزل النتيجة بالاستطلاع الجاي.

{last}💰 سعر الذهب {'هسه' if d.weekday() < 5 else 'بآخر إغلاق'}: {rep['price']:,.2f}$

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail}"""

def slide_video(rep, d, page, chip, ctx):
    """كاروسيل من فيديو بالقناة: غلاف، تعليمات (3 بكل صورة)، وختام ويه الرابط."""
    import pathlib
    v = ctx["video"]; e = html.escape; pts = v["points"]; per = 3; parts = [pts[i:i + per] for i in range(0, len(pts), per)]
    if len(parts) > 1 and len(parts[-1]) == 1: parts[-2], parts[-1] = parts[-2][:-1], parts[-2][-1:] + parts[-1]      # حتى ما تبقى نقطة وحدها
    n = len(parts) + 2; ser = e(v["series"]) + (f' · <span class=n>{v["n"]}</span>' if v["n"] else ""); fs = 78 if len(v["title"]) < 24 else 60 if len(v["title"]) < 38 else 50
    S = [f"""<div style="position:absolute;top:165px;right:64px;left:64px"><div style="font-size:32px;font-weight:800;color:{UP}">● {ser}</div><h1 class=g style="font-size:{fs}px;text-wrap:balance">{e(v['title'])}</h1>
<div style="position:relative;margin-top:30px"><img src="{pathlib.Path(v['thumb']).as_uri()}" style="width:952px;height:535px;object-fit:cover;border-radius:28px;border:2px solid #f5c75b66;display:block;box-shadow:0 30px 70px #000c">
<div style="position:absolute;left:24px;bottom:24px;background:#e0294a;color:#fff;border-radius:16px;padding:10px 24px;font-size:28px;font-weight:900">▶ من قناتنا</div></div>
<div class=sub style="font-size:37px;font-weight:800;margin-top:34px;color:#fff;text-wrap:balance">{e(v['idea']) or 'أهم تعليمات الحلقة بصور سريعة'}</div></div>
<div style="position:absolute;bottom:128px;right:64px;font-size:36px;font-weight:900;color:#ffe6a3">اسحب وخذ التعليمات ⬅</div>"""]
    k = 0
    for j, part in enumerate(parts):
        rows = ""
        for h, b in part:
            k += 1; big = len(h + b) < 95; z = 8 if len(part) < 3 else 0      # نقطتين بس = خط أكبر
            rows += f"""<div class=card style="padding:{30+2*z}px 34px;margin-bottom:{24+z}px;display:flex;gap:28px;align-items:flex-start"><div class=n style="width:74px;height:74px;border-radius:22px;background:{GOLD};color:#1c1200;font-size:42px;font-weight:900;display:grid;place-items:center;flex:none">{k}</div>
<div style="flex:1">{f'<div style="font-size:{(42 if big else 38)+z}px;font-weight:900;line-height:1.35;color:#ffe6a3">{e(h)}</div>' if h else ''}<div style="font-size:{(38 if big else 33)+z}px;font-weight:{700 if h else 800};line-height:1.55;margin-top:{6 if h else 0}px">{e(b)}</div></div></div>"""
        S.append(f"""<div style="position:absolute;top:160px;right:64px;left:64px"><h2 class=g style="font-size:54px;margin-bottom:28px">{'شنو تتعلم بالحلقة؟' if j == 0 else 'وبعد؟'}</h2>{rows}</div>""")
    S.append(f"""<img class=host src=abdullah_phone.png style="height:640px"><div style="position:absolute;top:175px;right:64px;left:64px"><div style="font-size:32px;font-weight:800;color:{UP}">● الشرح الكامل بالفيديو</div><h1 class=g style="font-size:80px">شوف الحلقة<br>على يوتيوب</h1>
<div class=card style="margin-top:34px;padding:30px 36px"><div style="font-size:38px;font-weight:900;text-wrap:balance">{e(v['title'])}</div><div class=n style="font-size:32px;font-weight:800;color:#ffe6a3;text-align:right;margin-top:10px">@GoldAnalyzerPro</div></div></div>
<div style="position:absolute;top:690px;right:64px;width:520px"><div style="font-size:34px;font-weight:800;line-height:1.6">الرابط بوصف البوست.<br>اشترك وفعّل الجرس حتى توصلك الحلقة الجاية.</div>
{f'<div class=card style="margin-top:28px;padding:26px 30px;border-right:8px solid {GOLD}"><div style="font-size:27px;font-weight:800;color:#ffe6a3">سؤال الحلقة</div><div style="font-size:33px;font-weight:800;line-height:1.5;margin-top:4px">{e(v["question"])}</div></div>' if v.get("question") and len(v["question"]) < 110 else ''}</div>""")
    return [page(s, i + 1, n, chip) for i, s in enumerate(S)]

def caption_video(rep, d, tail, ctx):
    v = ctx["video"]; e = "\n".join(f"{i}. {h + ': ' if h else ''}{b}" for i, (h, b) in enumerate(v["points"], 1))
    idea = f"💡 {v['idea']}\n\n" if v.get("idea") else ""
    return f"""🎬 {v['title']}{f" | {v['series']} {v['n']}" if v['n'] else ''}

{idea}أهم التعليمات:
{e}

▶️ الشرح الكامل بالفيديو: {v['link']}
{__import__("office7").line(v.get("related"))}📺 اشترك بالقناة: https://www.youtube.com/@GoldAnalyzerPro

{v.get('question') or 'شنو أكثر نقطة استفدت منها؟'} 👇

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail}"""

def build(mode, rep, d, page, tail, ctx):
    k = ctx["kind"]
    if k in ("topic", "robot", "program"):
        import aft
        chip = {"topic": "موضوع العصر", "robot": "من أدواتنا", "program": "برنامج محلل الذهب"}[k] + f" · {DAYS[d.weekday()]} {d:%d/%m}"
        return getattr(aft, "slide_" + k)(rep, d, page, chip, ctx), getattr(aft, "caption_" + k)(rep, d, tail, ctx)
    chip = f"{('درس ' if k == 'video' else 'تحديث ') + MODES[mode][1]} · {DAYS[d.weekday()]} {d:%d/%m}"
    return globals()["slide_" + k](rep, d, page, chip, ctx), globals()["caption_" + k](rep, d, tail, ctx)
