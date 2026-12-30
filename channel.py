# -*- coding: utf-8 -*-
"""فيديوهات القناة للمكتب الخامس: ياخذ فيديو بالتسلسل، يقرأ تعليماته من وصفه، ويسلمها للمكتب الثاني.
الترتيب: أساسيات التداول 1-32، بعدها المؤشرات والاستراتيجيات، وبعدها أي فيديو جديد ينزل بالقناة (يتعرف عليه وحده).
ما ياخذ الشورتات ولا أي فيديو مو عام."""
import re, html, json, pathlib, urllib.request, urllib.error
from common import ROOT, jread, jwrite, now, log

import common
KIT = pathlib.Path(common.P("YT_KIT", r"C:\Users\user\alatabi1\Desktop\youtube channal"))
SERIES = KIT / "أساسيات التداول"
FEED = "https://www.youtube.com/feeds/videos.xml?channel_id=UCcTr_R-XEnVb1Da2LC260hQ"
CHANNEL = "https://www.youtube.com/@GoldAnalyzerPro"
SEEN = ROOT / "5 - التخطيط والاستطلاعات" / "جديد القناة.json"
QUEUE = ROOT / "5 - التخطيط والاستطلاعات" / "فيديوهات القناة.json"
EXTRA = [   # العنوان بالقناة، المجلد، رابط احتياطي
 ("شرح مؤشر RSI", "فيديو شرح RSI", "oP6bzhc6y8c"), ("شرح المتوسطات المتحركة", "فيديو شرح المتوسطات المتحركة", "dga89bM9F-w"),
 ("شرح مؤشر MACD", "فيديو شرح MACD", "hGqqUEByo_s"), ("شرح مؤشر DeMarker", "فيديو شرح DeMarker", "u4GWumg_TXk"),
 ("شرح مؤشر البولنجر باند", "فيديو شرح البولنجر باند", "XkJR9zHBKoI"), ("استراتيجية MACD و RSI و DeMarker", "فيديو شرح استراتيجية S1", "1ZrlpxRB54E")]
# عبدالله انلغى من كل المنشورات (أمر المستخدم 30/12/2026): ما نختار أي فيديو يقدمه. المسموح = القديمة اللي بدون مقدم، وأي فيديو ينزل من 31/12/2026
NO_HOST = {"1ZrlpxRB54E", "3DtK_KpGA2E", "XkJR9zHBKoI", "dga89bM9F-w", "hGqqUEByo_s", "oP6bzhc6y8c", "u4GWumg_TXk", "MlMF9Ttl2LE"}
def abdullah(v): return v["id"] not in NO_HOST and v.get("published", "") < "2026-12-31"

STOP = r"لمحة عن|لمحة نهاية|✨|———|الحلقة (القادمة|الجاية|الجايه)|الدرس (السابق|القادم)|موقع برنامج|https?://|تنبيه المخاطر"

def get(u, raw=False):
    d = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=25).read()
    return d if raw else d.decode("utf-8")

def points(desc):
    """التعليمات = النقاط اللي تبدي بـ - أو • بالوصف. يرجع [(عنوان، شرح)]."""
    out = []; desc = re.split(r"بهالحلقة نشرح:?|اختبرنا الإشارات|وبعدها الجزء الأهم", desc, maxsplit=1)[-1]
    for l in re.split(STOP, desc)[0].splitlines():
        m = re.match(r"\s*[-•▪◆]\s+(.+)", l)
        if not m: continue
        t = re.sub(r"\s+", " ", m.group(1)).strip(" .")
        h, _, b = t.partition(": ")
        if not b or len(h) > 60 or h.count("(") != h.count(")"): h, b = "", t
        out.append((h.strip(), b.strip()))
    return out

def trim(b, n=150):
    """يقص عند نهاية جملة حتى ما تنقطع الفكرة بالنص."""
    if len(b) <= n: return b
    cut = max(b.rfind(x, 40, n) for x in ("، ", ". ", "؛ ", " (", " = "))
    if cut > 40:
        b = b[:cut].rstrip("،.؛ (=")
        return b + ")" if b.count("(") > b.count(")") else b
    return b[:b.rfind(" ", 0, n)] + "…"

PROMISE = r"^(شلون|وين|ليش|كل نمط|قواعد|ثلاث|أربع|أمثلة|مثال حقيقي|مراجعة|نافذة|خانات|معنى|أشهر|سؤال|طريقة|تجربة حقيقية$|إحصائية)"   # يعلن عن موضوع وما يعلّم
def choose(p, k=6):
    """أحسن النقاط: اللي تعلّم شي فعلاً (شرح أو رقم)، وبترتيب الفيديو."""
    def score(x):
        h, b = x; t = (h + " " + b).strip(); num = bool(re.search(r"\d", re.sub(r"(ميتاتريدر|MetaTrader|MT) ?5|S1", "", b)))
        return (2 if h and len(b) >= 18 else 0) + (2 if num else 0) + (0 if len(b) > 190 else 1) - (3 if not h and not num and re.match(PROMISE, t) else 0) - (2 if len(b) < 16 else 0)
    r = sorted(range(len(p)), key=lambda i: -score(p[i])); keep = [i for i in r if score(p[i]) >= 1][:k]
    if len(keep) < 3: keep = r[:3]
    return [(p[i][0], trim(p[i][1])) for i in sorted(keep)]

def extras(desc):
    """الخلاصة وسؤال الحلقة من نفس الوصف."""
    m = re.search(r"(?:الخلاصة|القاعدة الذهبية):\s*(.+)", desc); q = re.search(r"سؤال الحلقة:\s*(.+)", desc)
    idea = trim(re.split(r"(?<=[.])\s", m.group(1))[0].strip(" ."), 170) if m else ""
    return idea, re.sub(r"\s*(اكتب|جاوب)[^.؟]*بالتعليقات\.?$", "", q.group(1)).strip() if q else ""

def feed_items():
    try: x = get(FEED)
    except Exception: return []
    out = []
    for e in re.findall(r"<entry>(.*?)</entry>", x, re.S):
        g = lambda t: html.unescape((re.search(rf"<{t}>(.*?)</{t}>", e, re.S) or [0, ""])[1])
        out.append(dict(id=g("yt:videoId"), title=g("title"), desc=g("media:description"), published=g("published"), short="/shorts/" in e))
    return out

def public(i):
    try: get(f"https://www.youtube.com/oembed?url=https://youtu.be/{i}&format=json"); return True
    except urllib.error.HTTPError: return False

def catalog():
    """كل فيديوهات القناة بالترتيب."""
    seen = {x["id"]: x for x in jread(SEEN, []) or []}; seen.update({x["id"]: x for x in feed_items() if not x["short"]})
    fd = sorted(seen.values(), key=lambda z: z["published"]); jwrite(SEEN, fd)      # اليوتيوب يعرض آخر 15 بس، فنحفظ كل جديد
    by = {x["title"].strip(): x for x in fd}; out = []
    for f in sorted(p for p in SERIES.iterdir() if re.match(r"\d\d - ", p.name)):
        t = (f / "روابط النشر.txt"); m = re.search(r"https://youtu\.be/([\w-]+)", t.read_text(encoding="utf-8")) if t.exists() else None
        if m: out.append(dict(id=m.group(1), title=f.name[5:], folder=str(f), series="أساسيات التداول", n=int(f.name[:2])))
    for i, (t, d, v) in enumerate(EXTRA, 1):
        out.append(dict(id=by[t]["id"] if t in by else v, title=t, folder=str(KIT / d), series="المؤشرات والاستراتيجيات", n=i))
    known = {x["id"] for x in out} | {x[2] for x in EXTRA}; titles = {x["title"] for x in out}
    for x in sorted(fd, key=lambda z: z["published"]):
        if x["id"] not in known and x["title"].strip() not in titles and len(points(x["desc"])) >= 3:   # الأوصاف القصيرة = مو درس
            out.append(dict(id=x["id"], title=x["title"].strip(), folder=None, desc=x["desc"], series="جديد القناة", n=0, published=x["published"]))
    return out

def lesson(v):
    """التعليمات + صورة الفيديو."""
    f = pathlib.Path(v["folder"]) if v.get("folder") else None; desc, th = v.get("desc", ""), None
    if f:
        c = [f / "عنوان ووصف يوتيوب.txt", f / "عنوان ووصف - جاهز للنشر.txt"]
        desc = next((p.read_text(encoding="utf-8") for p in c if p.exists() and len(points(p.read_text(encoding="utf-8"))) >= 3), "")
        th = next((p for p in (f / "الصورة المصغرة 1280x720 - الشعار الجديد.png", f / "الصورة المصغرة 1280x720.png") if p.exists()), None)
    if not th:
        th = QUEUE.parent / "صور الفيديوهات" / f"{v['id']}.jpg"; th.parent.mkdir(parents=True, exist_ok=True)
        if not th.exists():
            try: th.write_bytes(get(f"https://i.ytimg.com/vi/{v['id']}/maxresdefault.jpg", True))
            except Exception: th.write_bytes(get(f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg", True))
    idea, q = extras(desc)
    if v["series"] == "أساسيات التداول":
        from weekend import IDEAS
        idea = IDEAS[v["n"] - 1]
    return dict(v, points=choose(points(desc)), idea=idea, question=q, thumb=str(th), link=f"https://youtu.be/{v['id']}")

def unmark(title):
    q = jread(QUEUE, {}) or {}
    q["done"] = [k for k in q.get("done", []) if not k.endswith("|" + title)]; jwrite(QUEUE, q)

def next_video(peek=False, skip=()):
    """الفيديو الجاي حسب خطة المكتب 7 (أساسيات، مؤشر، استراتيجية بالتناوب). يتخطى الخاص واللي ماكو بيه تعليمات.
    اللي انتشر ما ينعاد: إذا خلصت كلها يوكف لحد ما ينزل فيديو جديد بالقناة."""
    import office7
    q = jread(QUEUE, {}) or {}; done = q.get("done", []); C = catalog()
    key = lambda v: f"{v['series']}|{v['title']}"
    left = [v for v in office7.order(C, done, (q.get("last") or {}).get("title")) if v["title"] not in skip and not abdullah(v)]
    if not left: raise SystemExit("خلصت كل فيديوهات القناة، أنتظر فيديو جديد")
    for v in left:
        L = lesson(v)
        if len(L["points"]) >= 3 and public(v["id"]):
            if not peek: jwrite(QUEUE, dict(done=done + [key(v)], last=dict(title=v["title"], link=L["link"], at=now().strftime("%Y-%m-%d %H:%M")), total=len(C)))
            return dict(L, index=len(done) + 1, total=len(C), related=office7.related(v, [u for u in C if not abdullah(u)]))
        done = done + [key(v)]; log("المكتب 5", f"تخطيت فيديو (مو عام أو بدون تعليمات): {v['title']}")
    raise SystemExit("ماكو فيديو عام جاهز بالقناة")
