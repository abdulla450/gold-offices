# -*- coding: utf-8 -*-
"""إعدادات مشتركة للمكاتب الثلاثة."""
import os, json, pathlib, datetime as dt

CODE = pathlib.Path(__file__).resolve().parent
# بحاسبة ثانية: paths.json يم الكود يغير المسارات (يكتبه سكربت النقل). بهاي الحاسبة ما موجود فتبقى نفسها.
PATHS = json.loads((CODE / "paths.json").read_text(encoding="utf-8")) if (CODE / "paths.json").exists() else {}
def P(key, default): return PATHS.get(key, default)
ROOT = pathlib.Path(P("ROOT", r"C:\Users\user\alatabi1\Desktop\كل مشاريعي\مكاتب الذهب"))
def cloud_live():
    """النشر صار بالسحابة: هاي الحاسبة احتياط وما تنشر، حتى ما ينتشر البوست مرتين (الرجوع: cloud/back_to_pc.ps1)."""
    return (CODE.parent / "cloud" / "LIVE").exists()
OFF1 = ROOT / "1 - البحث والتحليل"
OFF2 = ROOT / "2 - البوستات"
OFF3 = ROOT / "3 - النشر والمتابعة"
MT5 = pathlib.Path(P("MT5_FILES", str(pathlib.Path.home() / "AppData/Roaming/MetaQuotes/Terminal/Common/Files")))      # بالسحابة = مجلد النت نفسه
WEB = ROOT / "1 - البحث والتحليل" / "بيانات من النت"
ON_WEB = os.environ.get("GO_SOURCE") == "web"      # run_all و alerts يفعّلونه إذا MetaTrader مسدود
COMMON = WEB if ON_WEB else MT5
POSES = pathlib.Path(P("POSES", r"C:\Users\user\alatabi1\Desktop\youtube channal\شخصية عبدالله - كل الوضعيات\صور شفافة جاهزة (PNG)"))
FONTS = pathlib.Path(P("FONTS", r"C:\Users\user\New folder\BasicsKit\assets\fonts"))
CHROME = P("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
BAGHDAD = dt.timezone(dt.timedelta(hours=3))
SITE = "https://gold-analyzer-pro.pages.dev"
TELEGRAM = "https://t.me/Gold_ap2"        # التواصل (كان drabdosh لحد 21/12/2026)
CHANNEL = "https://t.me/goldanalyzerpro"
FOLLOW = f"📢 تابع قناتنا على التلكرام: {CHANNEL}"
SHARE = f"📢 شارك القناة ويه أصدقائك: {CHANNEL}"        # نفس السطر داخل التلكرام نفسه
PILL = ('<span style="display:inline-flex;align-items:center;gap:10px;direction:ltr;background:#1c93d6;color:#fff;border-radius:30px;padding:5px 20px 5px 14px;font-size:25px;font-weight:800;line-height:1.4;white-space:nowrap;position:relative;z-index:9">'
        '<svg width="26" height="26" viewBox="0 0 24 24" fill="#fff"><path d="M21.9 4.3 18.7 19.2c-.2 1-.9 1.3-1.8.8l-4.8-3.6-2.3 2.3c-.3.3-.5.5-1 .5l.4-5L18.1 6c.4-.4-.1-.6-.6-.2L6.300 12.800 1.500 11.300c-1-.3-1-1 .2-1.500L20.500 2.600c.9-.3 1.700.2 1.400 1.700z"/></svg>t.me/goldanalyzerpro</span>')

def follow(text):
    """يضيف سطر متابعة القناة إذا ما موجود (قبل سطر التواصل أو قبل الهاشتاكات)."""
    text = text.replace("t.me/drabdosh", "t.me/Gold_ap2")          # النصوص القديمة (المنتجات) بالرابط الجديد
    if CHANNEL in text: return text
    L = text.split("\n"); at = next((i for i, x in enumerate(L) if x.startswith("✈️")), None)
    if at is None: at = next((i for i, x in enumerate(L) if x.startswith("#")), len(L))
    return "\n".join(L[:at] + [FOLLOW] + L[at:])
DAYS = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]

def now():
    t = os.environ.get("GO_NOW")              # للتجربة بس: نتصرف كأن الوقت غير
    return dt.datetime.fromisoformat(t).replace(tzinfo=BAGHDAD) if t else dt.datetime.now(BAGHDAD)

def jread(p, default=None):
    p = pathlib.Path(p)
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))

def jwrite(p, obj):
    p = pathlib.Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")

SETTINGS = ROOT / "الإعدادات.json"
DEFAULTS = dict(
    morning=dict(on=True, time="09:00"),
    noon=dict(on=True, time="13:00", kind="video"),   # video = الفيديو الجاي من القناة، auto = المكتب الخامس يختار
    afternoon=dict(on=True, time="17:00", kind="auto"),
    evening=dict(on=True, time="21:00"),
    recap=dict(on=True, time="10:00"), stat=dict(on=True, time="13:00"), lesson=dict(on=True, time="17:00"), quiz=dict(on=True, time="21:00"),      # السبت
    sunind=dict(on=True, time="10:00"), sunpoll=dict(on=True, time="13:00"), promo=dict(on=True, time="17:00"), prep=dict(on=True, time="21:00"),      # الأحد
    track_times=["15:00", "23:30"],
    days=[0, 1, 2, 3, 4],            # الاثنين=0 ... الأحد=6
    auto_publish=True,
    products=dict(on=True, time="19:00", every=1),
    short=dict(on=True, time="11:00"),
    appreels=dict(on=True, time="19:30"),                # ريلز شرح البرنامج: ريل واحد يومياً (appreels.py)                  # الشورت اليومي: مقطع 30-45 ثانية من حلقات القناة (shortd.py)      # المكتب السادس: منتج واحد كل يوم من الموافق عليهم، باستمرار
    alerts=dict(on=True, move=True, econ=True, pre=True, news=True, news_style=0, level="mid", max=4, news_max=6),   # التنبيهات العاجلة
    tg_news=dict(on=True, every=30),      # خبر ذهب كل نص ساعة على التلكرام فقط
    watchdog=dict(on=True),     # منبه الأعطال: رسالة للبوت لكل عطل أو بوست ما نزل (watchdog.py)
    myth=dict(on=True, day=4, time="21:00", outro=False, slot="13:30"),      # ريل «حقيقة لو خرافة؟» الأسبوعي (myth.py): ينبني الجمعة وينشر بس بموافقة البوت
    price_looks=dict(on=False),     # أشكال ريل السعر الخمسة وجمل الافتتاح (pricereel.pick)، تنشغل بعد موافقة المستخدم
    edu3=dict(on=True, every=3),     # بوست تعليمي كل 3 ساعات ليل ونهار (edu.py يعبي المواعيد الفارغة)
    fb_page_ok="1540014652538284", # الرئيسية 1540014652538284 (اختيار المستخدم) مفتوحة بموافقة المستخدم 22/12 الساعة 16:21. البديلة 1579220788603141 انحذفت. الصفحة الموافق عليها للنشر. مفتاح صفحة ثانية = قراءة بس لحد ما يتغير هذا الرقم
    share_tiktok=True,             # نفس البوست ينزل بالتيك توك (عن طريق Buffer)
    share_instagram=True,          # كل بوست بالصفحة ينزل نفسه بإنستغرام
    share_telegram=True,           # كل بوست بالصفحة ينزل نفسه بالتلكرام
    telegram_channel="@goldanalyzerpro",
    plan2=dict(on=False, video_only=True, promo_every=5, review="2027-01-08",      # خطة الأسبوعين (25/12): فيسبوك وإنستغرام والتيك توك فيديو فقط، وريلين باليوم. on=False يرجع كلشي مثل قبل
               slots=[dict(time="13:30", youtube=True, source="auto"), dict(time="20:15", youtube=False, source="auto")]),
    subs=dict(on=True, max=200),      # مشتركو الأخبار الخاصة (subs.py): يضغط Start بالبوت، صاحب الصفحة يوافق، والأخبار توصله برسالة خاصة
    stories=dict(on=False),          # ستوريات فيسبوك وإنستغرام (stories.py): مطفية لحد ما المستخدم يوافق على التصميم. باقي الخيارات بـ stories.DEF
    routes=dict(            # مكتب نشر الأخبار ومكتب نشر التعليم: قناة تلكرام لكل واحد، ومفتاح لكل منصة
        news=dict(telegram="@GoldApro_news", tg=True, instagram=True, tiktok=False),
        edu=dict(telegram="@goldanalyzerpro", tg=True, instagram=True, tiktok=True)),
    morning_slides=[1, 2, 3, 4, 5, 6],
    hashtags="#محلل_الذهب #الذهب #تحليل_الذهب #XAUUSD #تداول_الذهب",
    extra_line="",
)

# كل أنواع البوستات بترتيب اليوم: المجلد، الاسم، اسم مهمة ويندوز
MODES = dict(
    morning=("صباح", "الصباح", "Gold Offices - Morning Post"),
    noon=("ظهر", "الظهر", "Gold Offices - Noon Post"),
    afternoon=("عصر", "العصر", "Gold Offices - Afternoon Post"),
    evening=("مساء", "المسا", "Gold Offices - Evening Update"),
    recap=("حصاد", "حصاد الأسبوع", "Gold Offices - Sat Recap"),
    lesson=("درس", "درس من القناة", "Gold Offices - Sat Lesson"),
    stat=("أرقام", "الذهب بالأرقام", "Gold Offices - Sat Stat"),
    quiz=("سؤال", "صح لو خطأ", "Gold Offices - Sat Quiz"),
    sunind=("مؤشر", "مؤشر الأسبوع", "Gold Offices - Sun Indicator"),
    promo=("البرنامج", "برنامج محلل الذهب", "Gold Offices - Sun Program"),
    sunpoll=("استطلاع", "استطلاع الأحد", "Gold Offices - Sun Poll"),
    prep=("تجهيز", "تجهيز الأسبوع", "Gold Offices - Sun Prep"),
)
WEEKEND = dict(recap=5, stat=5, lesson=5, quiz=5, sunind=6, sunpoll=6, promo=6, prep=6)     # بوستات العطلة ويوم كل واحد

LABELS = {**{m: v[0] for m, v in MODES.items()}, "alert": "تنبيه عاجل", "extra": "بوست إضافي", "short": "الشورت اليومي", "product": "منتج MQL5", "own": "بوستك"}
LEVELS = dict(high=(1.5, "القوية جداً بس (1.5%)"), mid=(1.2, "القوية (1.2%)"), low=(0.8, "حساس (0.8%)"))   # أقل حركة خلال ساعة
BUSY = ROOT / ".busy"

def busy():
    """مكتب ثاني ديشتغل هسه (أقل من 10 دقايق)."""
    import time
    return BUSY.exists() and time.time() - BUSY.stat().st_mtime < 600

# ------------------------------------------------------------------ الفرز: أخبار لو تعليم (الإعلانات ويه التعليم)
EDU_MODES = {"lesson", "quiz", "sunind", "promo"}                                       # بوستات العطلة التعليمية
EDU_KINDS = {"video", "appvid", "appreel", "topic", "indicator", "robot", "program", "tip"}
NEWS_CHANNEL = "https://t.me/GoldApro_news"

def category(mode, post=None):
    """edu = القناة التعليمية، news = قناة الأخبار. أي شي مو معروف إنه تعليم يروح للأخبار، حتى ما يوصل خبر للقناة التعليمية."""
    if mode.startswith(("alert-", "tg-")) or (post or {}).get("kind") == "pricereel": return "news"      # ريل سعر الذهب = خبر
    if mode in EDU_MODES or mode.startswith(("short-", "product-", "own-")): return "edu"
    return "edu" if (post or {}).get("kind") in EDU_KINDS else "news"

def route(mode, post=None):
    c = category(mode, post); r = dict(DEFAULTS["routes"][c]); r.update((settings().get("routes") or {}).get(c) or {})
    if (post or {}).get("kind") == "pricereel": r.update(instagram=True, tiktok=True)      # ريل السعر: قناة الأخبار بالتلكرام، بس ينزل بكل المنصات
    return dict(r, cat=c)

def settings():
    s = dict(DEFAULTS); s.update(jread(SETTINGS, {}) or {})
    return s

def log(office, msg):
    ROOT.mkdir(parents=True, exist_ok=True)
    with open(ROOT / "سجل التشغيل.txt", "a", encoding="utf-8") as f:
        f.write(f"{now():%Y-%m-%d %H:%M} [{office}] {msg}\n")
