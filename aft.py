# -*- coding: utf-8 -*-
"""بوست العصر (ما ياخذ من القناة):
topic   = موضوع عن الذهب بشكل مختلف كل مرة: مصطلح، خرافة وحقيقة، خطوات، أو حاسبة حية
robot   = أداة أو روبوت من منتجاتك على MQL5 ويه صورته ورابطه
program = برنامج محلل الذهب ويه الموقع
news    = أخبار الذهب من المنصات الموثوقة (موجود بـ mid.py)"""
import html, pathlib
from common import COMMON, SITE, TELEGRAM, FOLLOW, PILL, DAYS, jread
from mid import UP, DN, GOLD

e = html.escape
SELLER = "https://www.mql5.com/en/users/abdmoh94m/seller"
import common
KIT = pathlib.Path(common.P("MQL5_KIT", r"C:\Users\user\alatabi1\Desktop\كل مشاريعي\mql5 market app"))
OZ = 31.1035                      # غرام بالأونصة التروي
KARATS = ((24, .999), (22, .916), (21, .875), (18, .750))

# ------------------------------------------------------------------ مواضيع الذهب
TOPICS = [
 dict(f="calc", t="شكد سعر غرام الذهب؟", calc="gram"),
 dict(f="myth", t="«الذهب دائماً يصعد وقت الأزمات»", a="مو دائماً. بأول أيام الأزمة ممكن ينزل، لأن الناس تبيع كلشي حتى توفر دولار. بآذار 2020 نزل الذهب بقوة أول ما بدت أزمة كورونا، وبعدين رجع وصعد.", tip="الملاذ الآمن يشتغل على المدى الأطول، مو بكل يوم."),
 dict(f="term", t="الأونصة التروي", a="أونصة الذهب مو مثل الأونصة العادية. أونصة الذهب (Troy Ounce) تساوي 31.1035 غرام، أما العادية 28.35 غرام.", ex="gram24"),
 dict(f="steps", t="شلون تقرأ خبر اقتصادي قبل لا يطلع", s=["حوّل وقته لتوقيت بغداد", "شوف الرقم المتوقع والرقم السابق", "الفرق الكبير بين النتيجة والمتوقع هو اللي يحرك السوق", "انتظر دقايق بعد الخبر، لأن السبريد يتوسع والسعر يقفز"]),
 dict(f="term", t="العيار", a="العيار يكول شكد ذهب خالص بالقطعة. كل ما يكبر رقم العيار، الذهب أنقى. الباقي معادن ثانية تنضاف حتى تصير القطعة أقوى وما تنعوج بسرعة.", ex="karats"),
 dict(f="myth", t="«الذهب ما يخسر أبداً»", a="غلط. الذهب وصل قمة قريبة من 1,920$ بأيلول 2011، وبعدها نزل لحد حوالي 1,050$ بكانون الأول 2015، يعني خسر قرابة 45% وبقى سنين حتى رجع.", tip="حتى الذهب يحتاج وقف خسارة إذا تتداوله."),
 dict(f="term", t="السعر الفوري والعقود الآجلة", a="السعر الفوري (Spot) هو سعر الذهب للتسليم هسه. العقود الآجلة (Futures) سعرها يختلف شوية لأن بيه فائدة وتكلفة تخزين لحد موعد التسليم.", tip="لهذا سعر منصتك ممكن يختلف عن الرقم اللي تشوفه بالأخبار."),
 dict(f="steps", t="قبل ما تفتح صفقة ذهب", s=["حدد وين وقف الخسارة قبل الدخول", "احسب خسارتك بالدولار إذا ضرب الوقف", "خلي المخاطرة 1% إلى 2% من حسابك", "شوف إذا أكو خبر قوي خلال الساعات الجاية"]),
 dict(f="term", t="الفائدة الحقيقية", a="الفائدة الحقيقية = الفائدة ناقص التضخم. الذهب ما يعطي فائدة، فمن ترتفع الفائدة الحقيقية يصير أقل جاذبية وغالباً ينضغط، ومن تنزل يصير أحسن.", tip="«غالباً» مو «دائماً»: أسباب ثانية تأثر بنفس الوقت."),
 dict(f="calc", t="نسبة الذهب للفضة", calc="ratio"),
 dict(f="myth", t="«المؤشر اللي ربح البارحة يربح اليوم»", a="نسب نجاح المؤشرات على الذهب قريبة من 50% بأغلب الفريمات، وهذا شي نقيسه كل صبح ببوست التحليل.", tip="المؤشر يساعدك تقرر، والربح يجي من إدارة المخاطرة."),
 dict(f="term", t="البنوك المركزية والذهب", a="البنوك المركزية تحتفظ بالذهب ضمن احتياطياتها، وشراؤها وبيعها يأثر على الطلب العالمي. مجلس الذهب العالمي (World Gold Council) ينشر أرقام مشترياتها كل ربع سنة.", tip="خبر شراء البنوك يأثر على المدى الطويل، مو على شمعة الدقيقة."),
 dict(f="steps", t="شلون تتأكد إن الوسيط موثوق", s=["خذ رقم الترخيص من موقع الوسيط", "افتح موقع الجهة الرقابية نفسها وابحث عن الرقم", "تأكد إن اسم الشركة وموقعها نفسهم", "ابتعد عن أي واحد يضمنلك ربح أو يطلب تحويل لحساب شخصي"]),
 dict(f="myth", t="«الرافعة الكبيرة تخليك تربح أكثر»", a="الرافعة ما تغير ربحك ولا خسارتك بنفس اللوت. هي بس تقلل المارجن المحجوز، فتخليك تكدر تفتح لوت أكبر، وهنا يجي الخطر.", tip="اللي يحدد خسارتك هو اللوت والوقف."),
 dict(f="term", t="السبريد على الذهب", a="السبريد هو الفرق بين سعر الشراء (Ask) وسعر البيع (Bid). كل صفقة تبدي بخسارة صغيرة بقدره، ويتوسع وقت الأخبار وفتح الأسبوع والساعة الأخيرة باليوم.", ex="spread"),
]
ICON = dict(term="📖 مصطلح", myth="❌ خرافة وحقيقة ✅", steps="🪜 خطوات", calc="🧮 حاسبة حية")

def idx(d, ctx): return (ctx or {}).get("v", d.toordinal())

def topic(d, ctx=None):
    return TOPICS[idx(d, ctx) % len(TOPICS)]

def live(rep):
    """السعر هسه، ونسبة الذهب للفضة من آخر شمعة يومية."""
    p = rep["price"]; im = jread(COMMON / "gold_intermarket.json", {}) or {}
    s = ((im.get("symbols") or {}).get("XAGUSD") or {}).get("D1") or []
    return p, (p / s[-1][4] if s and s[-1][4] else None), (s[-1][4] if s else None)

def gram_rows(p):
    return [(k, p / OZ * pur) for k, pur in KARATS]

def slide_topic(rep, d, page, chip, ctx):
    x = topic(d, ctx); p, ratio, silver = live(rep); head = f'<div style="font-size:32px;font-weight:800;color:{UP}">● {ICON[x["f"]]}</div>'
    if x["f"] == "calc" and x["calc"] == "gram":
        rows = "".join(f'<div class=card style="padding:26px 34px;margin-top:20px;display:flex;justify-content:space-between;align-items:center"><span style="font-size:40px;font-weight:900">عيار {k}</span><span class=n style="font-size:58px;font-weight:900;color:#ffe6a3">${v:,.2f}</span></div>' for k, v in gram_rows(p))
        body = f"""{head}<h2 class=g style="font-size:68px">{e(x['t'])}</h2><div class=sub>محسوب من سعر الأونصة هسه: <span class=n>${p:,.2f}</span></div>{rows}
<div style="font-size:30px;font-weight:700;margin-top:30px;line-height:1.6;text-wrap:balance">سعر الغرام = سعر الأونصة ÷ 31.1035 × نسبة الذهب بالعيار. سعر محلات الصياغة يكون أعلى بسبب المصنعية والضرائب.</div>"""
    elif x["f"] == "calc":
        if not ratio: return slide_topic(rep, d, page, chip, dict(ctx or {}, v=idx(d, ctx) + 1))
        body = f"""{head}<h2 class=g style="font-size:68px">{e(x['t'])}</h2><div class=sub>كم أونصة فضة تشتري بأونصة ذهب وحدة؟</div>
<div class=card style="margin-top:40px;padding:44px;text-align:center"><div class=n style="font-size:170px;font-weight:900;line-height:1;color:#ffe6a3">{ratio:,.0f}</div><div style="font-size:36px;font-weight:800;margin-top:14px">أونصة فضة = أونصة ذهب وحدة</div></div>
<div style="display:flex;gap:20px;margin-top:26px">{"".join(f'<div class=card style="flex:1;padding:24px;text-align:center"><div style="font-size:28px;font-weight:700;color:#cfd6e4">{a}</div><div class=n style="font-size:46px;font-weight:900">${v:,.2f}</div></div>' for a, v in (("أونصة الذهب", p), ("أونصة الفضة", silver)))}</div>
<div style="font-size:30px;font-weight:700;margin-top:30px;line-height:1.6;text-wrap:balance">النسبة = سعر الذهب ÷ سعر الفضة. ارتفاعها يعني الذهب صار أغلى نسبةً للفضة. هي معلومة للمقارنة، مو إشارة شراء أو بيع.</div>"""
    elif x["f"] == "myth":
        body = f"""<img class=host src=dana_cross.png style="position:fixed;height:620px">{head}<div class=card style="margin-top:26px;padding:30px 36px;border-right:8px solid {DN}"><div style="font-size:30px;font-weight:800;color:{DN}">❌ الخرافة</div><div style="font-size:52px;font-weight:900;line-height:1.35;margin-top:6px;text-wrap:balance">{e(x['t'])}</div></div>
<div class=card style="margin-top:22px;padding:30px 36px;border-right:8px solid {UP};width:640px;margin-right:0"><div style="font-size:30px;font-weight:800;color:{UP}">✅ الحقيقة</div><div style="font-size:36px;font-weight:700;line-height:1.55;margin-top:6px">{e(x['a'])}</div></div>
<div style="font-size:31px;font-weight:800;color:#ffe6a3;margin-top:24px;width:620px;line-height:1.5">{e(x['tip'])}</div>"""
    elif x["f"] == "steps":
        st = "".join(f'<div class=card style="padding:26px 30px;margin-top:20px;display:flex;gap:26px;align-items:center"><div class=n style="width:72px;height:72px;border-radius:22px;background:{GOLD};color:#1c1200;font-size:40px;font-weight:900;display:grid;place-items:center;flex:none">{i}</div><div style="font-size:38px;font-weight:800;line-height:1.45">{e(s)}</div></div>' for i, s in enumerate(x["s"], 1))
        body = f"""{head}<h2 class=g style="font-size:64px;text-wrap:balance">{e(x['t'])}</h2>{st}"""
    else:
        exb = ""
        if x.get("ex") == "gram24": exb = f'<div class=card style="margin-top:26px;padding:28px 34px"><div style="font-size:30px;font-weight:700;color:#cfd6e4">مثال بسعر هسه</div><div style="font-size:38px;font-weight:900;margin-top:6px">الأونصة <span class=n>${p:,.2f}</span> ← الغرام عيار 24 تقريباً <span class=n style="color:#ffe6a3">${p / OZ * .999:,.2f}</span></div></div>'
        if x.get("ex") == "karats": exb = '<div style="display:flex;gap:14px;margin-top:26px">' + "".join(f'<div class=card style="flex:1;padding:22px 8px;text-align:center"><div style="font-size:30px;font-weight:900">عيار {k}</div><div class=n style="font-size:44px;font-weight:900;color:#ffe6a3">{pur*100:.1f}%</div></div>' for k, pur in KARATS) + "</div>"
        if x.get("ex") == "spread": exb = f'<div class=card style="margin-top:26px;padding:28px 34px"><div style="font-size:30px;font-weight:700;color:#cfd6e4">مثال</div><div style="font-size:36px;font-weight:800;margin-top:6px;line-height:1.55">إذا السبريد 0.20$ وفتحت 0.10 لوت (10 أونصات)، تبدي الصفقة خسرانة حوالي <span class=n style="color:#ffe6a3">2$</span></div></div>'
        body = f"""{head}<h2 class=g style="font-size:72px">{e(x['t'])}</h2><div class=card style="margin-top:30px;padding:34px 38px;font-size:40px;font-weight:700;line-height:1.6">{e(x['a'])}</div>{exb}
{f'<div style="font-size:32px;font-weight:800;color:#ffe6a3;margin-top:28px;line-height:1.5">{e(x["tip"])}</div>' if x.get('tip') else ''}"""
    return [page(f'<div style="position:absolute;top:160px;right:64px;left:64px">{body}</div>', 1, 1, chip)]

def caption_topic(rep, d, tail, ctx):
    x = topic(d, ctx); p, ratio, silver = live(rep)
    if x["f"] == "calc" and x["calc"] == "gram":
        txt = "محسوب من سعر الأونصة هسه (" + f"{p:,.2f}$):\n" + "\n".join(f"• عيار {k}: {v:,.2f}$ للغرام" for k, v in gram_rows(p)) + "\n\nسعر الغرام = سعر الأونصة ÷ 31.1035 × نسبة الذهب بالعيار. سعر الصياغة أعلى بسبب المصنعية والضرائب."
    elif x["f"] == "calc":
        if not ratio: return caption_topic(rep, d, tail, dict(ctx or {}, v=idx(d, ctx) + 1))
        txt = f"نسبة الذهب للفضة هسه: {ratio:,.0f}\nيعني أونصة ذهب وحدة تساوي حوالي {ratio:,.0f} أونصة فضة.\nالذهب {p:,.2f}$ · الفضة {silver:,.2f}$\n\nالنسبة = سعر الذهب ÷ سعر الفضة. معلومة للمقارنة، مو إشارة شراء أو بيع."
    elif x["f"] == "myth":
        txt = f"❌ الخرافة: {x['t']}\n✅ الحقيقة: {x['a']}\n\n💡 {x['tip']}"
    elif x["f"] == "steps":
        txt = "\n".join(f"{i}. {s}" for i, s in enumerate(x["s"], 1))
    else:
        txt = x["a"] + (f"\n\n💡 {x['tip']}" if x.get("tip") else "")
    return f"""{ICON[x['f']]}: {x['t'].strip('«»')}

{txt}

احفظ البوست، وشنو الموضوع اللي تريدنا نشرحه بعدين؟ 👇

🎓 دروس التداول كاملة ومجانية: https://www.youtube.com/@GoldAnalyzerPro
📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail}"""

# ------------------------------------------------------------------ روبوتاتك وأدواتك (المعلومات من أوصافها الحقيقية)
PRODUCTS = [
 dict(id=214667, n="Gold Spike Reversal EA", k="ea", img="Gold Spike Reversal EA/Screenshots/1 Strategy example.png",
      p=["ينتظر قفزة مفاجئة بشمعة الدقيقة على الذهب", "يدخل عكس القفزة بوقف صغير وهدف أكبر بثلاث مرات", "صفقة وحدة بالوقت، ويطلع منها بعد 10 شمعات إذا ما وصلت"]),
 dict(id=217975, n="GA Strategy Scanner", k="tool", img="GA Strategy Scanner/Screenshots/1 Trend pullback H1.png",
      p=["يفحص استراتيجية وحدة على كل رموز منصتك سوة", "يكلك وين طلعت إشارة هسه، وشلون چانت نتيجتها تاريخياً", "ما يفتح صفقات، بس ينبهك بصوت أو إشعار"]),
 dict(id=214967, n="GA Session Ranges", k="free", img="GA Session Ranges/01_m15_sessions.png",
      p=["يرسم جلسات آسيا ولندن ونيويورك على الشارت", "يطلع مستويات الكسر وأهداف الحركة من الجلسة", "ما يعيد رسم المستويات بعد ما تنرسم"]),
 dict(id=218107, n="GA Trade Panel", k="tool", img="GA Trade Panel/Screenshots/1 Plan with lines.png",
      p=["تسحب خط الوقف والهدف على الشارت، وهو يحسب اللوت من نسبة مخاطرتك", "يفتح الصفقة بضغطة وحدة، فوري أو معلقة", "إدارة الصفقة: نقل الوقف للدخول، تسكير النص، ووقف متحرك"]),
 dict(id=214636, n="H4 Trend Rider EA", k="ea", img="H4 Trend Rider EA/Screenshots/1 Strategy example.png",
      p=["روبوت اتجاه لمؤشرات ناسداك وداو جونز على فريم 4 ساعات", "يدخل مع القمة الجديدة والسعر فوق متوسط 100", "يلحك السعر بوقف متحرك ويطلع إذا انكسر القاع"]),
 dict(id=215421, n="GA Market Structure Zones", k="free", img="GA Market Structure Zones/smc_01_m15.png",
      p=["كسر الهيكل وتغير الاتجاه (BOS و CHoCH)", "مناطق الأوردر بلوك والفجوات السعرية والسيولة", "لوحة تبين الاتجاه على 4 فريمات سوة"]),
 dict(id=217464, n="GA Strategy Builder", k="tool", img="GA Strategy Builder/Screenshots/1 - build from menus.png",
      p=["تبني استراتيجيتك من قوائم، بدون برمجة", "تختبرها على تاريخ الشارت بضغطة وحدة وتشوف كل صفقة", "ينبهك بصوت أو إشعار من تطلع الإشارة"]),
 dict(id=214593, n="Forex Trend Pullback EA", k="ea", img="Forex Trend Pullback EA/Screenshots/1 Strategy example.png",
      p=["يدخل ويه الاتجاه وقت التصحيح على أزواج الفوركس الرئيسية", "الاتجاه من متوسط 50 و200، والتصحيح من RSI", "كل صفقة بيها وقف وهدف من أول لحظة"]),
 dict(id=215419, n="GA Elliott Wave Probabilities", k="free", img="GA Elliott Wave Probabilities/ew_01_h4.png",
      p=["يقيّم كل عدّات موجات إليوت المحتملة بدل عدّة وحدة", "يبين الهدف القادم والسعر اللي يلغي العدّة", "يحسب شكد صدقت العدّة على تاريخ نفس الشارت"]),
 dict(id=214648, n="Bollinger Squeeze Breakout EA", k="ea", img="Bollinger Squeeze Breakout EA/Screenshots/1 Strategy example.png",
      p=["ينتظر خطوط البولنجر تنضغط والسوق يهدأ", "يدخل ويه الكسر اللي يجي بعد الانضغاط", "وقف وهدف محددين، وخروج زمني إذا طولت الصفقة"]),
]
KIND = dict(ea=("🤖 روبوت تداول", "شغّله على حساب تجريبي أول. النتائج السابقة ما تضمن المستقبل."),
            tool=("🛠 أداة لميتاتريدر 5", "أداة تساعدك تقرر وتنظم شغلك، والقرار والمخاطرة عليك."),
            free=("🎁 مؤشر مجاني", "مجاني على سوق MQL5، نزّله وجربه."))

def product(d, ctx=None):
    return PRODUCTS[idx(d, ctx) % len(PRODUCTS)]

def slide_robot(rep, d, page, chip, ctx):
    x = product(d, ctx); k, note = KIND[x["k"]]
    pts = "".join(f'<div style="font-size:35px;font-weight:800;margin-top:16px;display:flex;gap:16px;line-height:1.45"><span style="color:{GOLD}">◆</span><span>{e(s)}</span></div>' for s in x["p"])
    body = f"""<div style="position:absolute;top:160px;right:64px;left:64px"><div style="font-size:32px;font-weight:800;color:{UP}">● {k}</div><h2 class=g style="font-size:{64 if len(x['n']) < 22 else 54}px;direction:ltr;text-align:right">{e(x['n'])}</h2>
<img src="{(KIT / x['img']).as_uri()}" style="width:952px;height:470px;object-fit:cover;object-position:top;border-radius:24px;border:2px solid #f5c75b66;margin-top:22px;display:block;box-shadow:0 30px 70px #000c">
<div style="margin-top:18px">{pts}</div></div>
<div class=card style="position:absolute;bottom:112px;right:64px;left:64px;padding:20px 32px"><div style="font-size:27px;font-weight:700;color:#cfd6e4">{e(note)}</div><div class=n style="font-size:27px;font-weight:800;color:#ffe6a3;margin-top:4px;text-align:right">mql5.com · abdmoh94m</div></div>"""
    return [page(body, 1, 1, chip)]

def caption_robot(rep, d, tail, ctx):
    x = product(d, ctx); k, note = KIND[x["k"]]
    return f"""{k}: {x['n']}

{chr(10).join("✅ " + s for s in x['p'])}

{'⚠️ ' if x['k'] == 'ea' else '💡 '}{note}

🔗 صفحة {'المؤشر' if x['k'] == 'free' else 'الأداة' if x['k'] == 'tool' else 'الروبوت'}: https://www.mql5.com/en/market/product/{x['id']}
🛒 كل روبوتاتي ومؤشراتي: {SELLER}
📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ أي سؤال: {TELEGRAM}
⚠️ التداول بيه مخاطرة عالية وممكن تخسر رأس مالك.

{tail}"""

# ------------------------------------------------------------------ برنامج محلل الذهب (نفس صور الموقع، وتسلسل غير الأحد)
def slide_program(rep, d, page, chip, ctx):
    import weekend
    t = weekend.PROMO[idx(d, ctx) % len(weekend.PROMO)]
    old = weekend.weeks; weekend.weeks = lambda _d: weekend.PROMO.index(t)
    try: return weekend.slide_promo(rep, d, page, chip, ctx)
    finally: weekend.weeks = old

def caption_program(rep, d, tail, ctx):
    import weekend
    t = weekend.PROMO[idx(d, ctx) % len(weekend.PROMO)]
    old = weekend.weeks; weekend.weeks = lambda _d: weekend.PROMO.index(t)
    try: return weekend.caption_promo(rep, d, tail, ctx)
    finally: weekend.weeks = old
