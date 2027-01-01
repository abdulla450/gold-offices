# -*- coding: utf-8 -*-
"""فحص السحابة: يبني كلشي وما ينشر أي شي. النتيجة تنحفظ بفرع test بالمستودع الخاص."""
import subprocess, sys, shutil, time
from common import CODE, CHROME, ROOT, OFF2, OFF3, now, jread, jwrite
import office3, tt

out = []
def step(name, fn):
    t = time.time()
    try: r = fn(); out.append(dict(name=name, ok=True, info=str(r)[-400:], s=round(time.time() - t)))
    except BaseException as e: out.append(dict(name=name, ok=False, info=f"{type(e).__name__}: {e}"[-600:], s=round(time.time() - t)))
    print(name, "ok" if out[-1]["ok"] else "FAILED")

def py(*a):
    def f():
        r = subprocess.run([sys.executable, *a], cwd=CODE, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=700)
        if r.returncode: raise RuntimeError((r.stderr or r.stdout)[-500:])
        return r.stdout
    return f

d = OFF2 / str(now().date())
for m in ("صباح", "عصر"): shutil.rmtree(d / m, ignore_errors=True)
step("web", py("web.py")); step("office1", py("office1.py")); step("morning cards", py("office2.py", "morning")); step("afternoon plan", py("office5.py", "plan", "afternoon")); step("afternoon cards", py("office2.py", "afternoon"))
step("brain", py("brain.py")); step("radar", py("radar.py")); step("news dry", py("tgnews.py", "dry"))
def econ():
    import econ_web
    n = len(econ_web.fetch())
    if not n: raise RuntimeError("مصدر نتائج الأحداث ما يجاوب من السحابة")
    return n
step("econ results", econ); step("events dry", py("events.py", "dry"))
step("edu tip dry", py("edu.py", "dry", "/tmp/edu", "1"))
step("watchdog dry", py("watchdog.py", "dry")); step("plan", py("tick.py", "plan")); step("jobs", py("tick.py", "status")); step("reels plan", py("reels2.py", "status"))
step("facebook key", lambda: bool(office3.call("GET", office3.PAGE, {"fields": "id"})))
step("telegram", lambda: bool(office3.tg_call("getMe")))
step("buffer key", py("tt.py", "check"))
step("ffmpeg reel", lambda: office3.ig_video(next(ROOT.glob("8 - */جاهزة/*/فيديو.mp4"))))
step("chrome", lambda: subprocess.run([CHROME, "--version"], capture_output=True, text=True).stdout)
def story_test():
    import storymake
    T = ROOT / "cloud" / "فحص ريل السعر"; T.mkdir(parents=True, exist_ok=True)
    a = storymake.make("extra-1", dict(kind="tip", caption="🎓 معلومة من درس: اللوت وحجم العقد\n\n🔹 شنو هو اللوت وشنو هو حجم العقد: بالذهب بالعادة 100 أونصة\n🔹 أحجام اللوت: كامل وميني ومايكرو\n💡 حركة دولار وحدة بلوت 0.01 تساوي دولار"), T / "story_tip.jpg")
    b = storymake.make("sunpoll", dict(kind="poll", caption="🗳 استطلاع\n\nشنو أكثر شي يضيّع فلوس المتداول؟\n\nأ) الطمع\nب) بدون وقف"), T / "story_quiz.jpg")
    import storyday
    r = storyday.today(); m = r and storymake.mithqal(r[0], T / "story_mithqal.jpg")
    import storymix; storymix.run(dry=str(T / "storymix"))
    if not (a and b and m): raise RuntimeError(f"الستوري ما انرسم (مثقال: {bool(m)}, سعر: {bool(r)})")
    return a[1:], b[1:]
def price_test():
    import pricereel
    return pricereel.selftest(ROOT / "cloud" / "فحص ريل السعر")
def tt_test():
    import ttdaily
    return ttdaily.test()
step("tiktok daily", tt_test); step("story render", story_test); step("price reel", price_test)
def myth_test():
    import myth
    return myth.selftest(ROOT / "cloud" / "فحص ريل الخرافة")
step("myth reel", myth_test)
jwrite(ROOT / "cloud" / "نتيجة الفحص.json", out)
print("result:", sum(x["ok"] for x in out), "/", len(out))
