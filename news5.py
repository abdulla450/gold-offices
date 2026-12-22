# -*- coding: utf-8 -*-
"""بوست الخبر: خمس تصاميم لصورة 1080x1350 بيها موجز الخبر، الوقت والتاريخ، المصدر، السبب، تأثيره على الذهب، وتفصيلة من عدنا.
الموجز بكلماتنا (ما ننسخ عنوان المصدر)، ورابط الخبر الأصلي ينحط بنص البوست."""
import re, json, html, datetime as dt, urllib.request, urllib.parse
from common import COMMON, OFF1, BAGHDAD, SITE, TELEGRAM, FOLLOW, PILL, DAYS, jread, now
import mid

e = html.escape
STYLES = {1: "شريط عاجل", 2: "جريدة", 3: "عبدالله يشرح", 4: "لون الاتجاه", 5: "شارت وخبر"}
EFFECT = {
 "الدولار": "الذهب مسعّر بالدولار. من يقوى الدولار غالباً ينضغط الذهب، ومن يضعف غالباً يتنفس.",
 "الفيدرالي والفائدة": "الذهب ما يعطي فائدة. توقع فائدة أعلى غالباً يضغط عليه، وتوقع تخفيضها غالباً يدعمه.",
 "عوائد السندات": "من ترتفع عوائد السندات تصير أحلى من الذهب للمستثمر، فغالباً ينضغط الذهب.",
 "التضخم": "التضخم العالي يدعم الذهب كمخزن قيمة، بس إذا رفع توقعات الفائدة يضغط عليه.",
 "الوظائف الأمريكية": "سوق عمل قوي غالباً يقوّي الدولار ويضغط على الذهب، والضعيف غالباً يدعمه.",
 "الحرب والتوترات": "وقت التوتر الناس تدور على ملاذ آمن، وغالباً يزيد الطلب على الذهب. بس الأثر ممكن يكون قصير.",
 "البنوك المركزية": "شراء البنوك المركزية يدعم الطلب على المدى الطويل، وغالباً ما يحرك السعر بنفس اليوم.",
}
WHY = {"الدولار": "حركة الدولار", "الفيدرالي والفائدة": "توقعات الفائدة الأمريكية", "عوائد السندات": "عوائد السندات", "التضخم": "أرقام التضخم",
       "الوظائف الأمريكية": "بيانات الوظائف الأمريكية", "الحرب والتوترات": "التوترات السياسية", "البنوك المركزية": "مشتريات البنوك المركزية"}

def real_link(link):
    """رابط المقال الأصلي بدل رابط Google News الطويل. إذا ما كدرنا نحله يرجع نفسه."""
    try:
        i = urllib.parse.urlparse(link).path.split("/")[-1]; H = {"User-Agent": "Mozilla/5.0"}
        p = urllib.request.urlopen(urllib.request.Request(f"https://news.google.com/rss/articles/{i}", headers=H), timeout=15).read().decode("utf-8", "ignore")
        sg, ts = re.search(r'data-n-a-sg="([^"]+)"', p).group(1), re.search(r'data-n-a-ts="([^"]+)"', p).group(1)
        req = ["garturlreq", [["X", "X", ["X", "X"], None, None, 1, 1, "US:en", None, 1, None, None, None, None, None, 0, 1], "X", "X", 1, [1, 1, 1], 1, 1, None, 0, 0, None, 0], i, int(ts), sg]
        body = urllib.parse.urlencode({"f.req": json.dumps([[["Fbv4je", json.dumps(req), None, "generic"]]])}).encode()
        r = urllib.request.urlopen(urllib.request.Request("https://news.google.com/_/DotsSplashUi/data/batchexecute", body, {**H, "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"}), timeout=15).read().decode("utf-8", "ignore")
        u = json.loads(json.loads(r.split("\n\n", 1)[1])[0][2])[1]
        return u if u.startswith("http") else link
    except Exception:
        return link

def brief(x, feed=None, news=None):
    """كل اللي ينكتب بالصورة والنص، من الخبر ومن بياناتنا."""
    feed = feed or jread(COMMON / "gold_feed.json"); rep = jread(OFF1 / "report.json", {}) or {}
    price = round((feed["bid"] + feed["ask"]) / 2, 2); D = feed["tf"]["D1"][-1]; chg = price - D[1]
    t = dt.datetime.strptime(x["time"], "%Y-%m-%d %H:%M"); th = x["themes"][:2]
    head = {"down": "الذهب ينزل", "up": "الذهب يصعد"}.get(x["dir"], "الذهب بالأخبار")
    sub = ("والسبب المذكور: " + " و".join(WHY[k] for k in th)) if th else "خبر جديد من مصدر موثوق"
    same = sum(1 for i in (news or {}).get("items", []) if i["source"] != x["source"] and set(i["themes"]) & set(th)) if th else 0
    det = [f"{x['source']} نشر الخبر الساعة {t:%H:%M} بتوقيت بغداد",
           {"down": "الخبر يحچي عن نزول بسعر الذهب", "up": "الخبر يحچي عن صعود بسعر الذهب"}.get(x["dir"], "الخبر يتابع وضع الذهب بدون اتجاه واضح")]
    if th: det.append("السبب اللي يذكره: " + " و".join(WHY[k] for k in th))
    if same: det.append(f"{same} مصادر ثانية ذكرت نفس السبب خلال آخر 24 ساعة" if same > 2 else "مصدرين ثانيين ذكروا نفس السبب خلال آخر 24 ساعة" if same == 2 else "مصدر ثاني ذكر نفس السبب خلال آخر 24 ساعة")
    lv = rep.get("levels") if rep.get("made", "")[:10] == str(now().date()) else None; mine = f"الذهب هسه {price:,.2f}$، {'صاعد' if chg > 0 else 'نازل'} {abs(chg):,.2f}$ من فتح اليوم"
    if lv:
        L = sorted(lv[k] for k in ("r2", "r1", "pivot", "s1", "s2")); up = next((v for v in L if v > price), None); dn = next((v for v in reversed(L) if v <= price), None)
        if up and dn: mine += f". أقرب مقاومة {up:,.0f} وأقرب دعم {dn:,.0f}"
    return dict(head=head, sub=sub, det=det, effect=EFFECT[th[0]] if th else "الخبر يوصف حركة السعر. تابع الدعم والمقاومة القريبة بدل ما تلحك العنوان.",
                mine=mine, price=price, chg=chg, source=x["source"], date=f"{DAYS[t.weekday()]} {t:%d/%m/%Y}", time=f"{t:%H:%M}", dir=x["dir"], feed=feed)

FONT = """@font-face{font-family:C;src:url(cairo1.woff2);font-weight:200 1000;unicode-range:U+0600-06FF,U+0750-077F,U+FB50-FEFF}
@font-face{font-family:C;src:url(cairo2.woff2);font-weight:200 1000;unicode-range:U+0100-02FF}
@font-face{font-family:C;src:url(cairo3.woff2);font-weight:200 1000;unicode-range:U+0000-00FF,U+2000-206F,U+2190-25FF}
*{margin:0;padding:0;box-sizing:border-box}body{width:1080px;height:1350px;overflow:hidden;position:relative;font-family:C;direction:rtl}
.n{direction:ltr;unicode-bidi:isolate;display:inline-block;font-variant-numeric:tabular-nums}h1,h2,p{text-wrap:balance}h1{padding-bottom:.12em}"""
# إذا الكتابة طويلة تصغر وحدها حتى ما تنقص تحت الشريط السفلي
FIT = """<script>document.fonts.ready.then(()=>{const f=document.querySelector('.ft'),B=[...document.body.children].filter(x=>!x.matches('.ft,.me,.bar,script,style')),
low=()=>Math.max(...B.flatMap(x=>[...x.querySelectorAll('p,li,h2,.bx')]).map(x=>x.getBoundingClientRect().bottom));let z=1;while(z>.66&&low()>f.getBoundingClientRect().top-16){z-=.03;B.forEach(x=>x.style.zoom=z)}})</script>"""
doc = lambda css, body: f"<!doctype html><html dir=rtl><meta charset=utf-8><style>{FONT}{css}</style><body>{body}{FIT}</body></html>"
li = lambda b, s="": "".join(f"<li style='{s}'>{e(d)}</li>" for d in b["det"])
col = lambda b, up="#22d06c", dn="#ff5470", fl="#f5c75b": {"up": up, "down": dn}.get(b["dir"], fl)
arrow = lambda b: {"up": "▲", "down": "▼"}.get(b["dir"], "◆")
foot = "محلل الذهب · محتوى تعليمي، مو توصية"

def d1(b):   # شريط عاجل
    return doc("""body{background:#0b0d12;color:#fff}.bar{background:#d81f3d;padding:26px 60px;display:flex;justify-content:space-between;align-items:center;font-weight:900;font-size:40px}
.w{padding:44px 60px}h1{font-size:104px;font-weight:900;line-height:1.1}h2{font-size:42px;font-weight:700;color:#ffd98a;margin-top:10px}
ul{list-style:none;margin-top:34px;border-right:6px solid #d81f3d;padding-right:26px}li{font-size:38px;font-weight:600;line-height:1.5;margin-bottom:14px;color:#e6e9ef}
.bx{background:#161a23;border-radius:22px;padding:30px 34px;margin-top:26px}.bx small{display:block;font-size:27px;font-weight:800;color:#ffd98a;margin-bottom:4px}.bx p{font-size:37px;font-weight:700;line-height:1.5}
.ft{position:absolute;bottom:0;right:0;left:0;background:#f5c75b;color:#1c1200;font-size:27px;font-weight:800;padding:16px 60px;display:flex;justify-content:space-between}""",
     f"""<div class=bar><span>خبر الذهب</span><span class=n>{b['time']} · {b['date'].split()[1]}</span></div><div class=w>
<div style="font-size:30px;font-weight:700;color:#aab1bf">{b['date']} · المصدر: {e(b['source'])}</div><h1><span style="color:{col(b)}">{arrow(b)}</span> {b['head']}</h1><h2>{e(b['sub'])}</h2>
<ul>{li(b)}</ul><div class=bx><small>شنو تأثيره على الذهب؟</small><p>{e(b['effect'])}</p></div><div class=bx><small>من عدنا</small><p>{e(b['mine'])}</p></div></div>
<div class=ft><span>{foot}</span>{PILL}</div>""")

def d2(b):   # جريدة
    return doc("""body{background:#f3ecdc;color:#1d1a14;padding:54px 64px}.mh{border-top:10px solid #1d1a14;border-bottom:3px solid #1d1a14;padding:14px 0;display:flex;justify-content:space-between;align-items:baseline}
.mh b{font-size:54px;font-weight:900}.mh span{font-size:27px;font-weight:700}h1{font-size:112px;font-weight:900;line-height:1.08;margin-top:34px}h2{font-size:40px;font-weight:700;margin-top:12px;color:#6b4a12}
.two{display:grid;grid-template-columns:1.15fr 1fr;gap:40px;margin-top:36px;border-top:3px solid #1d1a14;padding-top:28px}ul{list-style:none}li{font-size:36px;line-height:1.6;margin-bottom:18px;font-weight:600}
h3{font-size:30px;font-weight:900;border-bottom:2px solid #1d1a14;padding-bottom:6px;margin-bottom:10px}.two p{font-size:35px;line-height:1.6;font-weight:600;margin-bottom:26px}
.ft{position:absolute;bottom:44px;right:64px;left:64px;border-top:3px solid #1d1a14;padding-top:12px;font-size:25px;font-weight:700;display:flex;justify-content:space-between}""",
     f"""<div class=mh><b>موجز الذهب</b><span>{b['date']} · <span class=n>{b['time']}</span> بغداد</span></div>
<h1>{b['head']} <span style="color:{col(b, '#16794c', '#b3261e', '#8a5a00')}">{arrow(b)}</span></h1><h2>{e(b['sub'])}</h2>
<div class=two><div><h3>تفاصيل الخبر</h3><ul>{li(b)}</ul></div><div><h3>التأثير على الذهب</h3><p>{e(b['effect'])}</p><h3>من عدنا</h3><p>{e(b['mine'])}</p></div></div>
<div class=ft><span>المصدر: {e(b['source'])}، والرابط بالوصف · محتوى تعليمي</span>{PILL}</div>""")

def d3(b):   # عبدالله يشرح
    pose = {"down": "abdullah_warn.png", "up": "abdullah_point.png"}.get(b["dir"], "abdullah_explain.png")
    return doc("""body{background:radial-gradient(ellipse 800px 600px at 85% 10%,#3a2c08,transparent 70%),#07090d;color:#fff}.w{position:absolute;top:56px;right:60px;left:60px}
.ch{display:inline-block;border:2px solid #f5c75b88;color:#ffe6a3;border-radius:40px;padding:8px 26px;font-size:28px;font-weight:800}h1{font-size:98px;font-weight:900;line-height:1.1;margin-top:20px;background:linear-gradient(#fff3c0,#f5c75b 55%,#b8741c);-webkit-background-clip:text;color:transparent;padding-bottom:.15em}
h2{font-size:38px;font-weight:700;color:#dfe4ee}.c{background:#ffffff10;border:1.5px solid #ffffff22;border-radius:28px;padding:24px 30px;margin-top:20px}.c small{display:block;font-size:26px;font-weight:800;color:#ffe6a3}.c p,.c li{font-size:30px;font-weight:700;line-height:1.5}
ul{list-style:none}.me{position:absolute;bottom:0;left:0;height:560px}.r{width:650px}.ft{position:absolute;bottom:30px;right:60px;font-size:24px;font-weight:700;color:#8b93a3}""",
     f"""<img class=me src={pose}><div class=w><span class=ch>خبر الذهب · {b['date']} · <span class=n>{b['time']}</span></span><h1>{b['head']} <span style="-webkit-text-fill-color:{col(b)}">{arrow(b)}</span></h1><h2>{e(b['sub'])}</h2>
<div class=c><small>تفاصيل الخبر (المصدر: {e(b['source'])})</small><ul>{li(b)}</ul></div>
<div class="c r"><small>شنو تأثيره على الذهب؟</small><p>{e(b['effect'])}</p></div><div class="c r"><small>من عدنا</small><p>{e(b['mine'])}</p></div></div><div class=ft>{foot} &nbsp; {PILL}</div>""")

def d4(b):   # لون الاتجاه
    bg = col(b, "#0e7a52", "#b3261e", "#9a6a10")
    return doc(f"""body{{background:#fff;color:#14181f}}.tp{{background:{bg};color:#fff;padding:54px 64px 46px;border-radius:0 0 0 90px}}.tp small{{font-size:30px;font-weight:700;opacity:.9}}
h1{{font-size:118px;font-weight:900;line-height:1.05;margin-top:10px}}h2{{font-size:40px;font-weight:700;margin-top:8px}}.ar{{position:absolute;top:40px;left:64px;font-size:190px;line-height:1;opacity:.28}}
.w{{padding:34px 64px}}ul{{list-style:none}}li{{font-size:38px;font-weight:600;line-height:1.5;padding:16px 0;border-bottom:2px solid #e6e9ee}}
.g{{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-top:28px}}.g div{{background:#f2f4f7;border-radius:24px;padding:30px 30px}}.g small{{display:block;font-size:27px;font-weight:900;color:{bg}}}.g p{{font-size:35px;font-weight:700;line-height:1.5;margin-top:4px}}
.ft{{position:absolute;bottom:38px;right:64px;left:64px;font-size:25px;font-weight:700;color:#5d6675;display:flex;justify-content:space-between}}""",
     f"""<div class=tp><div class=ar>{arrow(b)}</div><small>خبر الذهب · {b['date']} · <span class=n>{b['time']}</span> بغداد</small><h1>{b['head']}</h1><h2>{e(b['sub'])}</h2></div>
<div class=w><ul>{li(b)}</ul><div class=g><div><small>التأثير على الذهب</small><p>{e(b['effect'])}</p></div><div><small>من عدنا</small><p>{e(b['mine'])}</p></div></div></div>
<div class=ft><span>المصدر: {e(b['source'])}، والرابط بالوصف · محتوى تعليمي</span>{PILL}</div>""")

def d5(b):   # شارت وخبر
    f = b["feed"]; off = f["serverTime"] - f["gmtTime"]; B = [(x[0] - off, *x[1:5]) for x in f["tf"]["M15"]][-64:]
    ch = mid.chart_svg(dict(bars=B, price=b["price"], above=None, below=None, hi=max(x[2] for x in B), lo=min(x[3] for x in B)), H=400, every=3)
    return doc("""body{background:#0f1b2d;color:#fff;padding:50px 64px}.tp{display:flex;justify-content:space-between;align-items:center;font-size:29px;font-weight:800;color:#9fb4d1}
h1{font-size:92px;font-weight:900;line-height:1.1;margin-top:14px}h2{font-size:37px;font-weight:700;color:#ffd98a}.cd{background:#0a1322;border-radius:26px;padding:18px 0 6px;margin-top:22px;display:flex;justify-content:center}
.g{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:20px}.g div{background:#17263d;border-radius:22px;padding:20px 24px}.g small{display:block;font-size:25px;font-weight:900;color:#ffd98a}.g p,.g li{font-size:27px;font-weight:700;line-height:1.5}
ul{list-style:none}.f{grid-column:1/-1}.ft{position:absolute;bottom:34px;right:64px;left:64px;font-size:24px;font-weight:700;color:#8296b3;display:flex;justify-content:space-between}""",
     f"""<div class=tp><span>خبر الذهب · {b['date']}</span><span class=n>{b['time']}</span></div><h1><span style="color:{col(b)}">{arrow(b)}</span> {b['head']}</h1><h2>{e(b['sub'])}</h2>
<div class=cd>{ch}</div><div class=g><div class=f><small>تفاصيل الخبر (المصدر: {e(b['source'])})</small><ul>{li(b)}</ul></div>
<div><small>التأثير على الذهب</small><p>{e(b['effect'])}</p></div><div><small>من عدنا</small><p>{e(b['mine'])}</p></div></div><div class=ft><span>شموع 15 دقيقة، بتوقيت بغداد · محتوى تعليمي، مو توصية</span>{PILL}</div>""")

def slide(b, style): return [d1, d2, d3, d4, d5][style - 1](b)
POSES = ["abdullah_warn.png", "abdullah_point.png", "abdullah_explain.png"]

def caption(x, b, tail):
    return f"""📰 موجز خبر الذهب | {b['date']} · {b['time']} بغداد

{ {'down': '📉', 'up': '📈'}.get(b['dir'], '📌') } {b['head']}، {b['sub']}

{chr(10).join('• ' + d for d in b['det'])}

💡 شنو تأثيره على الذهب؟
{b['effect']}

🔎 من عدنا: {b['mine']}.

🔗 الخبر من المصدر ({b['source']}):
{real_link(x['link'])}

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ الخبر يوصف اللي صار، مو توصية شراء أو بيع.

{tail}"""

# ------------------------------------------------------------------ مقالة الخبر (بكلماتنا، من الحقائق وبياناتنا)
DEEP = {
 "الدولار": ("الدولار هو العملة اللي يتسعّر بيها الذهب. من يقوى الدولار، المشتري اللي عملته غير الدولار يدفع أكثر بنفس الأونصة، فيقل الطلب وغالباً ينضغط السعر.",
             "ومن يضعف الدولار يصير العكس: الذهب يرخص على باقي العملات ويزيد الطلب عليه. لهذا أغلب المتداولين يراقبون مؤشر الدولار يم شارت الذهب."),
 "الفيدرالي والفائدة": ("الفائدة الأمريكية من أهم الأشياء اللي تحرك الذهب. الذهب ما يعطي فائدة ولا أرباح، فمن ترتفع الفائدة يصير الدولار والسندات أحلى للمستثمر، وغالباً ينضغط الذهب.",
                        "ومن السوق يتوقع تخفيض الفائدة، يرجع الذهب يصير جذاب وغالباً يتحسن. المهم مو بس القرار نفسه، حتى كلام مسؤولي الفيدرالي وتوقعات السوق تحرك السعر قبل القرار."),
 "عوائد السندات": ("عوائد السندات الأمريكية تنافس الذهب مباشرة. من ترتفع العوائد، المستثمر ياخذ ربح مضمون من السند، فيقل اهتمامه بالذهب اللي ما يعطي عائد.",
                   "ومن تنزل العوائد يخف هالضغط وغالباً يتنفس الذهب. عائد السندات لعشر سنوات هو الرقم اللي يراقبه أغلب المتداولين."),
 "التضخم": ("التضخم سلاح بحدين للذهب. من جهة الذهب معروف كمخزن قيمة، فالناس تتوجه إله من الأسعار ترتفع.",
            "ومن جهة ثانية التضخم العالي يخلي السوق يتوقع فائدة أعلى، وهذا يضغط على الذهب. لهذا ردة فعل الذهب على أرقام التضخم مو دائماً بنفس الاتجاه."),
 "الوظائف الأمريكية": ("بيانات الوظائف الأمريكية تبين قوة الاقتصاد. أرقام قوية تعني اقتصاد متين، وهذا غالباً يقوّي الدولار ويبعد تخفيض الفائدة، فينضغط الذهب.",
                       "وأرقام ضعيفة تخلي السوق يتوقع تخفيض فائدة أقرب، وهذا غالباً يدعم الذهب. الحركة وقت صدور هالبيانات تكون سريعة والسبريد يتوسع."),
 "الحرب والتوترات": ("الذهب معروف كملاذ آمن. وقت الحروب والتوترات السياسية المستثمرين يبتعدون عن المخاطرة ويتوجهون للذهب، فغالباً يزيد الطلب عليه.",
                     "بس هالأثر ممكن يكون قصير: إذا هدأت الأوضاع بسرعة، يرجع جزء من الصعود. وبأول أيام الأزمات الكبيرة ممكن ينزل الذهب لأن الناس تبيع كلشي حتى توفر سيولة."),
 "البنوك المركزية": ("البنوك المركزية من أكبر مشترين الذهب بالعالم، وتحتفظ بيه ضمن احتياطياتها. شراؤها المستمر يدعم الطلب على المدى الطويل.",
                     "بس أثر هالمشتريات بطيء وما يبين على حركة اليوم. هو يعطي أرضية للسعر على المدى البعيد أكثر مما يحرك الشموع."),
}

def article(x, b, news=None):
    """مقالة قصيرة عن الخبر: شنو صار، ليش، وضع السوق عدنا، وشنو نراقب بعده."""
    from office2 import ev_name
    th = x["themes"][:2]; P = []
    what = {"down": "أخبار اليوم تحچي عن ضغط على سعر الذهب", "up": "أخبار اليوم تحچي عن تحسن بسعر الذهب"}.get(x["dir"], "الذهب بواجهة الأخبار الاقتصادية اليوم")
    P.append(f"{what}. بحسب {x['source']} (نُشر الساعة {b['time']} بتوقيت بغداد)" + (f"، السبب الرئيسي هو {' و'.join(WHY[k] for k in th)}." if th else "."))
    nums = [m for m in re.findall(r"\d[\d.,]*\s?(?:%|دولار[اً]?)", x["title"])][:2]
    if nums: P[-1] += f" والخبر يذكر: {' و'.join(nums)}."
    for k in th: P.append("📌 ليش هذا يهم؟\n" + " ".join(DEEP[k]) if k == th[0] else " ".join(DEEP[k]))
    if news and news.get("count"):
        P.append(f"📰 شنو تكول باقي المصادر؟\nمن {news['count']} خبر قريناه خلال آخر 24 ساعة: {news['down']} تحچي عن نزول و{news['up']} عن صعود." + (f" وأكثر سبب ينذكر: {news['themes'][0][0]}." if news.get("themes") else ""))
    rep = jread(OFF1 / "report.json", {}) or {}; fr = rep.get("frames", {})
    ctx = f"📊 وضع السوق عدنا:\n{b['mine']}."
    if fr: ctx += f" الاتجاه على فريم 4 ساعات {fr['H4']['trend']}، وعلى اليومي {fr['D1']['trend']}."
    P.append(ctx)
    ev = [v for v in rep.get("events", []) if v.get("importance", 0) >= 2][:2]
    if ev: P.append("⏰ شنو نراقب بعدين؟\n" + "\n".join(f"• {ev_name(v['name'])} ({v['time'].split()[1]} الساعة {v['time'].split()[2]})" for v in ev))
    P.append("💡 الخلاصة: الخبر يشرح ليش تحرك السعر، بس ما يكلك وين يروح بعدين. قبل أي صفقة حدد وقف الخسارة، وخلي مخاطرتك صغيرة.")
    return "\n\n".join(P)

def caption(x, b, tail, news=None):
    return f"""📰 {b['head']}، {b['sub']} | {b['date']}

{article(x, b, news)}

🔗 المصدر ({b['source']}):
{real_link(x['link'])}

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail}"""
