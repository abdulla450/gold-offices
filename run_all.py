# -*- coding: utf-8 -*-
"""يشغّل المكاتب الثلاثة بالترتيب. تستخدمه المهام المجدولة.
py run_all.py morning | noon | afternoon | evening | recap | lesson | sunpoll | prep | track"""
import os, sys, subprocess, pathlib, time
from common import BUSY, busy, COMMON, WEEKEND, jread, now, log, settings

HERE = pathlib.Path(__file__).resolve().parent

def step(*args):
    r = subprocess.run([sys.executable, *args], cwd=HERE, capture_output=True, text=True,
                       encoding="utf-8", env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"})
    if r.returncode:
        log("المشغّل", f"فشل {' '.join(args)}: {(r.stderr or r.stdout).strip()[-400:]}")
    return r.returncode == 0

def fresh_feed():
    """بيانات MT5 لازم تكون حديثة (أقل من 20 دقيقة). إذا مسدود ننتظره 3 دقايق وبعدين ناخذ السعر من النت."""
    for _ in range(4):
        f = jread(COMMON / "gold_feed.json")
        if f and time.time() - f["gmtTime"] < 1200:
            return True
        time.sleep(60)
    return use_web("MetaTrader مسدود")

def use_web(why):
    try:
        import web
        r = web.build(); os.environ["GO_SOURCE"] = "web"        # كل المكاتب بعدها تقرا من مجلد النت
        log("المشغّل", f"{why}، كملنا بسعر النت: {r['price']:.2f}"); return True
    except Exception as e:
        log("المشغّل", f"{why}، وسعر النت هم ما اشتغل: {type(e).__name__}: {str(e)[:150]}"); return False

def missed(mode, st):
    """إذا الحاسبة چانت مطفية: البوست اللي تأخر أكثر من 3 ساعات ما ننشره حتى ما ينزلن كلهن سوة."""
    h, m = map(int, st[mode]["time"].split(":")); n = now(); late = n.hour * 60 + n.minute - (h * 60 + m)
    return late > 180 or late < -5        # السالب = بوست البارحة

def main(mode):
    st = settings(); mids = any(st[m]["on"] for m in ("noon", "afternoon", "sunpoll"))
    if mode == "track":
        step("office3.py", "track")
        if mids: step("office5.py", "news")     # أخبار وعد الاستطلاعات
        return
    force = "--force" in sys.argv   # تشغيل يدوي من اللوحة
    if not st[mode]["on"] and not force:
        log("المشغّل", f"بوست {mode} مطفي من الإعدادات"); return
    if mode in WEEKEND:
        if now().weekday() != WEEKEND[mode]:
            log("المشغّل", f"بوست {mode} يومه بالعطلة بس، ما ننشره اليوم"); return
    elif now().weekday() not in st["days"] and not force:
        log("المشغّل", "اليوم مو من أيام النشر بالإعدادات، ما ننشر"); return
    video = mode in ("noon", "afternoon") and st[mode].get("kind") == "video"      # درس القناة ما يحتاج سعر حي
    if mode not in WEEKEND and not video and not fresh_feed():      # بالعطلة السوق مسكّر والسعر ما يتحدث
        log("المشغّل", f"ماكو سعر حديث، فما ننشر بوست {mode}. افتح MetaTrader وتأكد من النت"); return
    if mode in WEEKEND and mode not in ("lesson", "quiz", "promo"):      # لازم شمعة الجمعة
        import weekend
        if not weekend.ready("recap", now().date()): use_web("MetaTrader چان مسدود قبل إغلاق الجمعة")
    if not force and missed(mode, st):
        log("المشغّل", f"بوست {mode} فات وقته بأكثر من 3 ساعات (الحاسبة چانت مطفية)، تخطيناه"); return
    for _ in range(60):                   # بوست ثاني ديشتغل: ننتظر دورنا
        if not busy(): break
        time.sleep(10)
    BUSY.touch()
    try: go(mode, st)
    finally: BUSY.unlink(missing_ok=True)

def go(mode, st):
    ok = step("office1.py")
    if ok and mode in ("noon", "afternoon"):
        step("office5.py", "plan", mode)          # إذا فشل (ماكو نت) ينزل الشارت
    if ok and step("office2.py", mode):
        if st["auto_publish"]:
            step("office3.py", "publish", mode)
            step("office3.py", "track")
        else:
            log("المشغّل", f"بوست {mode} جاهز بس النشر التلقائي مطفي، انشره من اللوحة")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "morning")
