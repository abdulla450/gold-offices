# -*- coding: utf-8 -*-
"""موزع الريلين اليوميين (خطة 25/12): كل موعد ينشر ريل واحد بكل المنصات، 4 تعليمية مقابل 1 إعلاني.
المصادر: شورت الدرس (shortd)، ريلز الكولاج (paper)، ريلز شرح البرنامج (appreels). اليوتيوب بالموعد اللي مكتوب عليه youtube بس.
py reels2.py run HH:MM | status"""
import os, sys, datetime as dt
from common import OFF2, ROOT, jread, jwrite, log, now, settings

STATE = ROOT / "cloud" / "خطة الريلين.json"      # {"n": كم ريل انتشر، "lesson": كم درس، "promo": كم إعلان، "log": [...]}
IDS = ("fb_post_id", "tg_message_id", "tt_post_id", "yt_post_id", "ig_media_id", "ig_post_id")

def plan(): return settings().get("plan2") or {}

def kind_at(n):
    every = max(2, int(plan().get("promo_every", 5)))
    return "promo" if n % every == every - 1 else "lesson"

def posted(folder):
    pj = jread(folder / "post.json", {}) or {}
    return any(pj.get(k) for k in IDS), pj.get("title", "")

def short_sub():
    """الشورت اليومي ممكن ينزل مرتين باليوم: يومي ثم يومي-2."""
    for sub in ("يومي", "يومي-2"):
        if not (OFF2 / str(now().date()) / "شورت" / sub / "post.json").exists(): return sub

def src_short():
    sub = short_sub()
    if not sub: return False, ""
    try:
        import shortd, office3
        mode = shortd.today(sub)
        if os.environ.get("GO_NO_YT") != "1":      # ريل موعد اليوتيوب يروح شورتس مهما كان مصدره
            f = OFF2 / str(now().date()) / "شورت" / sub / "post.json"; pj = jread(f, {}) or {}
            if pj and not pj.get("youtube"): pj.update(youtube=True, yt_title=pj.get("title", "")); jwrite(f, pj)
        office3.publish(mode)
    except (Exception, SystemExit) as e: log("الريلين", f"شورت الدرس: {str(e)[:150]}")
    ok, title = posted(OFF2 / str(now().date()) / "شورت" / sub)
    if ok:
        try:
            import shortd; shortd.stock(3)      # بالسحابة ماكو حلقات: يفشل بهدوء، والمخزون ينعبى من الحاسبة
        except (Exception, SystemExit): pass
    return ok, title

def src_paper(kind):
    try:
        import paper
        ids = {p["id"] for p in paper.parts_list() if p.get("id") and paper.cat(p) == kind}
        if not ids: return False, ""
        ok, text = paper.publish_next(only=ids)
        if ok:
            try: paper.tell(text)
            except Exception: pass
        else: log("الريلين", f"كولاج {kind}: {text.splitlines()[0] if text else 'ماكو'}")
        return ok, (text.splitlines()[0] if text else "")
    except (Exception, SystemExit) as e:
        log("الريلين", f"كولاج {kind}: {str(e)[:150]}"); return False, ""

def src_app():
    try:
        import appreels, office3
        if (appreels.folder() / "post.json").exists(): return False, ""      # ريل البرنامج واحد باليوم
        mode = appreels.today()
        if not mode: return False, ""
        try: office3.publish(mode)
        finally: appreels.settle()
    except (Exception, SystemExit) as e: log("الريلين", f"ريل البرنامج: {str(e)[:150]}")
    import appreels
    return posted(appreels.folder())

def src_price():
    """ريل سعر الذهب (يجهزه pricereel.py قبل الموعد، من الاثنين للجمعة). ما ينحسب بدور 4 دروس و1 إعلان."""
    try:
        import pricereel, office3
        f = pricereel.folder()
        if now().weekday() >= 5 or not (f / "post.json").exists() or posted(f)[0]: return False, ""
        if os.environ.get("GO_NO_YT") != "1":      # موعد عليه youtube: ريل السعر يروح شورتس هم
            pj = jread(f / "post.json", {}) or {}
            if not pj.get("youtube"): pj.update(youtube=True, yt_title=pj.get("title") or "سعر الذهب اليوم"); jwrite(f / "post.json", pj)
        office3.publish(pricereel.MODE)
    except (Exception, SystemExit) as e: log("الريلين", f"ريل السعر: {str(e)[:150]}")
    import pricereel
    return posted(pricereel.folder())

L = [("lesson", "شورت الدرس", src_short), ("lesson", "كولاج تعليمي", lambda: src_paper("lesson"))]
P = [("promo", "ريل البرنامج", src_app), ("promo", "كولاج إعلاني", lambda: src_paper("promo"))]

def order(kind, st):
    """مصدرين لكل نوع يتناوبون، وبعدهم مصادر النوع الثاني حتى الموعد ما يبقى فارغ."""
    a = L if st.get("lesson", 0) % 2 == 0 else L[::-1]; b = P if st.get("promo", 0) % 2 == 0 else P[::-1]
    return a + b if kind == "lesson" else b + a

def run(t):
    p = plan(); slot = next((s for s in p.get("slots", []) if s.get("time") == t), None)
    if not p.get("on") or not settings().get("auto_publish", True): return log("الريلين", "الخطة مطفية أو النشر التلقائي واكف")
    if not slot or slot.get("source", "auto") == "off": return
    try:
        import myth
        if myth.at(now().date(), t): return log("الريلين", f"موعد {t}: ريل «حقيقة لو خرافة؟» موافق عليه بهالموعد، ما ينزل شورت")
    except Exception: pass
    if not slot.get("youtube"): os.environ["GO_NO_YT"] = "1"      # شورت واحد باليوم لليوتيوب
    st = jread(STATE, {}) or {}; kind = kind_at(st.get("n", 0))
    if slot.get("source") == "price":      # موعد ريل السعر: إذا ما جاهز (عطلة، سعر قديم، الصوت غلط) ينزل درس بمكانه
        ok, title = src_price()
        if ok:
            st["log"] = (st.get("log", []) + [dict(at=now().strftime("%Y-%m-%d %H:%M"), slot=t, kind="price", source="ريل السعر", title=title, youtube=bool(slot.get("youtube")))])[-60:]
            jwrite(STATE, st); log("الريلين", f"موعد {t}: ريل السعر"); print("انتشر: ريل السعر"); return
        if slot.get("only"): return log("الريلين", f"موعد {t}: ريل السعر مو جاهز، والبديل موقف بطلب المستخدم")
        kind = "lesson"
    srcs = [L[0]] if slot.get("source") == "short" else order(kind, st)      # "short": دروس الشورت الجاهزة بس (الكولاج والإعلانات موقوفة بطلب المستخدم)
    if slot.get("source") == "short": kind = "lesson"
    for k, name, fn in srcs:
        ok, title = fn()
        if ok:
            st = jread(STATE, {}) or {}; st["n"] = st.get("n", 0) + 1; st[k] = st.get(k, 0) + 1
            st["log"] = (st.get("log", []) + [dict(at=now().strftime("%Y-%m-%d %H:%M"), slot=t, kind=k, source=name, title=title, youtube=bool(slot.get("youtube")))])[-60:]
            jwrite(STATE, st); log("الريلين", f"موعد {t}: {name}: {title}"); print("انتشر:", name, title); return
    log("الريلين", f"موعد {t}: ماكو ريل جاهز"); print("ماكو ريل جاهز")

def status():
    """المواعيد الجاية خلال 24 ساعة: النوع المتوقع وأول مصدر. ما ينشر وما يكتب شي."""
    p = plan(); st = jread(STATE, {}) or {}; n = now(); out = []
    for s in p.get("slots", []):
        h, m = map(int, s["time"].split(":")); at = n.replace(hour=h, minute=m, second=0, microsecond=0)
        out.append((at if at > n else at + dt.timedelta(days=1), s))
    c = dict(n=st.get("n", 0), lesson=st.get("lesson", 0), promo=st.get("promo", 0))
    print("الخطة:", "شغالة" if p.get("on") else "مطفية", "| انتشر لحد هسه:", c["n"])
    for at, s in sorted(out, key=lambda x: x[0]):
        if s.get("source", "auto") == "off": print(f"{at:%m-%d %H:%M} | محجوز (مو من هذا الموزع)"); continue
        if s.get("source") == "price" and at.weekday() < 5: print(f"{at:%m-%d %H:%M} | ريل سعر الذهب | يوتيوب: {'إي' if s.get('youtube') else 'لا'}"); continue
        if s.get("source") == "short": print(f"{at:%m-%d %H:%M} | شورت درس جاهز | يوتيوب: {'إي' if s.get('youtube') else 'لا'}"); continue
        k = "lesson" if s.get("source") == "price" else kind_at(c["n"]); first = order(k, c)[0]
        print(f"{at:%m-%d %H:%M} | {'تعليمي' if k == 'lesson' else 'إعلاني'} | أول مصدر: {first[1]} | يوتيوب: {'إي' if s.get('youtube') else 'لا'}")
        c["n"] += 1; c[k] += 1

if __name__ == "__main__":
    a = sys.argv[1:] or ["status"]
    if a[0] == "run" and len(a) > 1: run(a[1])
    else: status()
