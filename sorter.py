# مكتب الفرز والتوزيع (المكتب 3 بالترتيب الجديد)
#   كل بوست قبل ما ينتشر يمر من هنا:
#   - التصنيف: أخبار / تعليم / إعلان (الإعلان ينشر ويه التعليم)
#   - الشكل: فيديو / ريلز / صور / نص
#   - الأولوية: عاجل / اليوم / ينتظر
#   - منع التكرار: نفس الخبر بـ 12 ساعة، نفس الموضوع التعليمي بـ 14 يوم
#   - خبر التلكرام لازم يخص الذهب أو اللي يحركه
#   ويسجل كلشي بـ «سجل الفرز.json» حتى يبين باللوحة.
import re, datetime as dt
from common import ROOT, OFF2, OFF3, now, jread, jwrite, log, category

LEDGER = OFF3 / "سجل الفرز.json"
CAT_AR = dict(news="📰 أخبار", edu="🎓 تعليم", ad="📣 إعلان")
FMT_AR = dict(video="🎬 فيديو", reel="🎞 ريلز", images="🖼 صور", text="✉️ نص")
PRI_AR = dict(urgent="🔴 عاجل", today="🟡 اليوم", wait="⚪ ينتظر")
AD_KINDS = {"robot", "program", "appvid", "appreel"}
GOLD = r"ذهب|الذهب|gold|XAU|الدولار|الفائدة|الفيدرالي|التضخم|السندات|العوائد|المعادن|الفضة|الملاذ|البنوك المركزية|الوظائف|باول"
NEWS_WINDOW, EDU_WINDOW = dt.timedelta(hours=12), dt.timedelta(days=14)

def cat3(mode, post):
    if mode.startswith("product-") or mode == "promo" or (post or {}).get("kind") in AD_KINDS: return "ad"
    return category(mode, post)

def fmt(post, folder=None):
    v = post.get("video")
    if isinstance(v, str) and v.lower().endswith((".mp4", ".mov")): return "video"
    if post.get("tt_video") or (folder and (folder / "ريلز.mp4").exists()): return "reel"
    return "images" if post.get("images") else "text"

def priority(mode):
    return "urgent" if mode.startswith("alert-") else "today"

def headline(post):
    return (post.get("title") or (post.get("caption") or "").split("\n")[0]).strip()

def words(s):
    s = re.sub(r"[^\w\s]", " ", s); s = re.sub(r"\b(ال)", "", s)
    return {w for w in s.split() if len(w) > 2}

def same(a, b):
    A, B = words(a), words(b)
    return bool(A and B) and len(A & B) / len(A | B) >= .6

def key(mode, post):
    """شنو اللي ما لازم يتكرر: الخبر بعنوانه، الدرس بفيديوه، الموضوع بسطره الأول. الثابت (الصبح، المسا، المنتجات...) ما يتفحص."""
    k = post.get("kind")
    if k in ("news", "tgnews") or mode.startswith(("tg-", "alert-")) and k in (None, "news"): return "news", headline(post)
    if k == "video" and isinstance(post.get("video"), str) and not fmt(post) == "video": return "edu", post["video"]
    if k in ("topic", "indicator"): return "edu", headline(post)
    return None, None

def check(mode, post):
    """(ok, السبب). يمنع المكرر والخبر البعيد عن الذهب."""
    if post.get("allow_repeat"): return True, ""
    kind, h = key(mode, post)
    if post.get("kind") == "tgnews" and not re.search(GOLD, (post.get("title") or "") + " " + headline(post), re.I):
        return False, "خبر بعيد عن الذهب"
    if not kind or not h: return True, ""
    win = NEWS_WINDOW if kind == "news" else EDU_WINDOW; t0 = now().replace(tzinfo=None) - win
    for e in jread(LEDGER, []) or []:
        if e.get("status") != "منشور" or (e.get("mode") == mode and e.get("date") == str(now().date())): continue   # نفس البوست
        try: at = dt.datetime.strptime(e["at"], "%Y-%m-%d %H:%M")
        except Exception: continue
        if at < t0 or e.get("kind") != kind: continue
        if (same(h, e.get("key", "")) if kind == "news" else h == e.get("key")):
            return False, f"مكرر ويه «{e.get('key', '')[:50]}» ({e['at']})"
    return True, ""

def record(mode, post, status, why="", folder=None):
    kind, h = key(mode, post)
    L = jread(LEDGER, []) or []
    L = [e for e in L if not (e.get("mode") == mode and e.get("date") == str(now().date()))]
    L.append(dict(date=str(now().date()), at=now().strftime("%Y-%m-%d %H:%M"), mode=mode, cat=cat3(mode, post), fmt=fmt(post, folder),
                  pri=priority(mode), kind=kind, key=h or headline(post)[:80], title=headline(post)[:90], status=status, why=why))
    jwrite(LEDGER, L[-2000:])

def gate(mode, post, folder):
    """يتنادى قبل النشر: إذا مكرر أو بعيد عن الذهب يوقف البوست وينكتب السبب."""
    ok, why = check(mode, post)
    if ok: return True
    post.update(status="أوقفه الفرز", sorter_reason=why, cancelled=True); jwrite(folder / "post.json", post)
    record(mode, post, "أوقفه الفرز", why, folder); log("الفرز", f"وقفت بوست {mode}: {why}")
    return False

def today():
    d = str(now().date()); L = [e for e in jread(LEDGER, []) or [] if e.get("date") == d]
    count = {c: sum(e["cat"] == c for e in L) for c in CAT_AR}
    return dict(items=list(reversed(L))[:40], count=count, stopped=sum(e["status"] != "منشور" for e in L),
                cat_ar=CAT_AR, fmt_ar=FMT_AR, pri_ar=PRI_AR)

if __name__ == "__main__":
    import json; print(json.dumps(today(), ensure_ascii=False, indent=1)[:2000])
