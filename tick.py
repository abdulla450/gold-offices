# -*- coding: utf-8 -*-
"""موزع السحابة: يشتغل كل 5 دقايق على GitHub Actions بدل مهام ويندوز. يشوف شنو صار وقته ويشغله مرة وحدة، ويعوّض اللي فات.
python tick.py plan | run | status"""
import os, re, sys, subprocess, time, datetime as dt
import common
from common import CODE, MODES, OFF2, ROOT, jread, jwrite, log, now, settings

STATE = ROOT / "cloud" / "آخر تشغيل.json"
NOW = ROOT / "cloud" / "انشر هسه.json"
MEDIA = {".png", ".jpg", ".jpeg", ".mp4", ".mov", ".webm"}
KEEP_DAYS, BUDGET = 7, 40 * 60
HEAVY = {"run_all.py", "shortd.py", "appreels.py", "office6.py", "tt.py", "owner.py", "edu.py", "paper.py", "reels2.py", "pricereel.py", "ttdaily.py", "myth.py"}      # تحتاج ffmpeg (البوت ممكن ينشر فيديو)

def jobs(st):
    """[(الاسم، الأمر، الوقت أو None، كل كم دقيقة، الإزاحة، المهلة بالثواني)] بترتيب التشغيل."""
    first = [("control", ["control.py"], None, 5, 0, 60), ("web", ["web.py"], None, 5, 0, 300), ("owner", ["owner.py", "poll"], None, 5, 0, 1500)]
    if st["alerts"]["on"]: first.append(("alerts", ["alerts.py"], None, 5, 0, 600))
    if st["alerts"]["on"]: first.append(("events", ["events.py"], None, 5, 0, 300))
    if st["tg_news"]["on"]: first.append(("tgnews", ["tgnews.py"], None, int(st["tg_news"]["every"]), 2, 300))
    daily = [(m, ["run_all.py", m], st[m]["time"], 0, 0, 1500) for m in MODES if st[m]["on"]]
    daily += [(f"track-{t}", ["run_all.py", "track"], t, 0, 0, 600) for t in st["track_times"]]
    if st["products"]["on"]: daily.append(("products", ["office6.py", "auto"], st["products"]["time"], 0, 0, 1500))
    td = st.get("tt_daily") or {}
    if td.get("on"):      # فيديو التيك توك الوحيد باليوم: يتجهز قبل موعده بـ 55 دقيقة (رندر 3D)
        h, m = map(int, td.get("time", "20:15").split(":")); pre = (h * 60 + m - 55) % 1440
        daily += [("tt-make", ["ttdaily.py", "prepare"], f"{pre // 60:02}:{pre % 60:02}", 0, 0, 2500), ("tt-day", ["ttdaily.py", "run"], td.get("time", "20:15"), 0, 0, 2900)]
    p2 = st.get("plan2") or {}
    if p2.get("on"):      # خطة الأسبوعين: الشورت وريلز البرنامج والكولاج يتوزعون على موعدين بس (reels2.py)
        daily += [(f"reel-{s['time']}", ["reels2.py", "run", s["time"]], s["time"], 0, 0, 1500) for s in p2.get("slots", []) if s.get("source", "auto") != "off"]
        for s in p2.get("slots", []):      # ريل السعر يتجهز 35 دقيقة قبل موعده
            if s.get("source") == "price":
                h, m = map(int, s["time"].split(":")); pre = (h * 60 + m - 35) % 1440
                daily.append((f"price-{s['time']}", ["pricereel.py", "prepare"], f"{pre // 60:02}:{pre % 60:02}", 0, 0, 1500))
    else:
        sh = st.get("short") or dict(on=True, time="11:00")
        if sh["on"]: daily.append(("short", ["shortd.py", "run"], sh["time"], 0, 0, 1500))
        ar = st.get("appreels") or dict(on=True, time="19:30")
        if ar.get("on", True): daily.append(("appreels", ["appreels.py", "run"], ar.get("time", "19:30"), 0, 0, 1500))
        try:      # ريلزات الكولاج: العدد باليوم يتغير من البوت (paper.py)
            import paper
            daily += [(f"paper-{t}", ["paper.py", "run"], t, 0, 0, 1500) for t in paper.slots()]
        except Exception as e: log("السحابة", f"ريلز الكولاج: {type(e).__name__}")
    my = st.get("myth") or {}
    if my.get("on"): daily.append(("myth", ["myth.py", "make"], my.get("time", "21:00"), 0, 0, 2700))      # يشتغل بس بيومه (الجمعة)
    e3 = st["edu3"]
    if e3["on"]: daily += [(f"edu-{h:02}", ["edu.py"], f"{h:02}:00", 0, 0, 900) for h in range(0, 24, int(e3["every"]))]      # بعد الثابت بنفس الوقت
    last = []
    if (st.get("yt_news") or {}).get("on"): last.append(("ytnews", ["newsshort.py", "run"], None, 10, 5, 900))      # شورتات أخبار اليوتيوب (صباح، مسا، عاجل)
    sr = st.get("stories") or {}
    if sr.get("on"):      # الستوريات: وحدة بكل جولة إذا حان وقتها، والبوت يدز ستوريات التيك توك مرة باليوم
        last.append(("storymix", ["storymix.py", "run"], None, 10, 5, 600)); last.append(("stories", ["stories.py", "run"], None, 10, 5, 600)); daily.append(("stories-bot", ["stories.py", "bot"], sr.get("bot_time", "18:00"), 0, 0, 300))
        daily += [("story-am", ["storyday.py", "am"], sr.get("am_time", "09:30"), 0, 0, 300), ("story-pm", ["storyday.py", "pm"], sr.get("pm_time", "21:30"), 0, 0, 300)]      # ستوري سعر المثقال: الصبح كل يوم، والمسا بأيام السوق
    if st.get("share_tiktok", True) or st.get("share_instagram", True): last.append(("tt", ["tt.py", "queue"], None, 120, 20, 900))
    last += [("radar", ["radar.py"], None, 30, 10, 660), ("brain", ["brain.py"], None, 30, 15, 300), ("health", ["health.py"], None, 60, 25, 300), ("watchdog", ["watchdog.py"], None, 15, 7, 120), ("comments", ["office3.py", "comments"], None, 30, 12, 300)]
    return first + sorted(daily, key=lambda j: j[2].zfill(5)) + last

def slot(job, n):
    """آخر موعد للمهمة قبل هسه."""
    day = n.replace(hour=0, minute=0, second=0, microsecond=0)
    if job[2]:
        h, m = map(int, job[2].split(":")); s = day.replace(hour=h, minute=m)
        return s if s <= n else s - dt.timedelta(days=1)
    return day + dt.timedelta(minutes=((int((n - day).total_seconds() // 60) - job[4]) // job[3]) * job[3] + job[4])

def due(job, state, n, fresh):
    s = slot(job, n); old = state.get(job[0]); late = (n - s).total_seconds() / 60
    if old and dt.datetime.fromisoformat(old) >= s: return False
    if job[2]: return late <= (10 if fresh else 180)      # أول تشغيل: ما ننشر مواعيد قديمة دفعة وحدة
    return True

def run():
    t0 = time.time(); st = settings(); state = jread(STATE, {}) or {}; fresh = not state; ran = []
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "GO_SOURCE": "web"}
    asked(env)
    for job in jobs(st):
        n = now(); name, cmd, *_, limit = job
        if not due(job, state, n, fresh):
            if fresh: state[name] = slot(job, n).isoformat()
            continue
        if time.time() - t0 > BUDGET: log("السحابة", "خلص وقت الجولة، الباقي بالجولة الجاية"); break
        state[name] = slot(job, n).isoformat(); jwrite(STATE, state)      # قبل التشغيل: حتى لو انقطعت الجولة ما ينشر مرتين
        try:
            r = subprocess.run([sys.executable, *cmd], cwd=CODE, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=limit)
            if r.returncode: log("السحابة", f"فشل {name}: {(r.stderr or r.stdout or '').strip()[-300:]}")
        except subprocess.TimeoutExpired: log("السحابة", f"فشل {name}: طوّل أكثر من {limit // 60} دقيقة")
        ran.append(name)
    clean(state); jwrite(STATE, state)
    if set(ran) - {"web", "owner", "alerts", "events", "control", "watchdog", "comments"}: log("السحابة", "شغلت: " + "، ".join(ran))      # الروتيني كل 5 دقايق ما نكتبه حتى ما يكبر السجل
    try: subprocess.run([sys.executable, "watch.py"], cwd=CODE, env=env, capture_output=True, timeout=90)      # تطبيق المتابعة
    except Exception as e: log("السحابة", f"تطبيق المتابعة ما تحدث: {type(e).__name__}")
    print("ran:", ", ".join(ran) or "-")

def asked(env):
    """بوستات طلب المستخدم نشرها هسه: قائمة أوضاع بملف NOW. كل واحد ينشال من القائمة قبل النشر حتى ما ينتشر مرتين."""
    while q := (jread(NOW, []) or []):
        jwrite(NOW, q[1:])
        try:
            r = subprocess.run([sys.executable, "office3.py", "publish", q[0]], cwd=CODE, env=dict(env, GO_BY_USER="1"), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1500)
            log("السحابة", f"طلب نشر {q[0]}: " + ("تم" if not r.returncode else "فشل: " + (r.stderr or r.stdout or "").strip()[-200:]))
        except subprocess.TimeoutExpired: log("السحابة", f"طلب نشر {q[0]}: طوّل أكثر من 25 دقيقة")

def clean(state):
    """مرة باليوم بعد 4 الفجر: صور وفيديوات البوستات الأقدم من 7 أيام تنمسح (الـ json يبقى). الأحد نصغّر تاريخ المستودع."""
    n = now(); today = str(n.date())
    if sys.platform == "win32" or n.hour < 4 or state.get("_clean") == today: return      # بالحاسبة ما نمسح شي أبداً
    for d in OFF2.iterdir() if OFF2.exists() else []:
        if re.fullmatch(r"\d{4}-\d\d-\d\d", d.name) and (n.date() - dt.date.fromisoformat(d.name)).days > KEEP_DAYS:
            for f in d.rglob("*"):
                if f.is_file() and f.suffix.lower() in MEDIA: f.unlink()
    if n.weekday() == 6: (ROOT / ".squash").touch()
    state["_clean"] = today

def more():
    """كم ثانية ننتظر حتى جولة ثانية بنفس التشغيل (0 = خلصنا). GitHub يتأخر أحياناً، فإذا اكو موعد نشر أو خبر قوي قريب نبقى صاحين."""
    n = now(); t = n.timestamp(); w = []
    for j in jobs(settings()):
        if j[2] and j[0] not in ("track-15:00", "track-23:30"):
            left = (slot(j, n) + dt.timedelta(days=1) - n).total_seconds()
            md = {"stat": 5, "recap": 5, "lesson": 5, "quiz": 5, "sunind": 6, "sunpoll": 6, "promo": 6, "prep": 6}.get(j[0])
            if left <= 40 * 60 and (md is None and (j[0] not in MODES or n.weekday() in settings()["days"]) or md == n.weekday()): w.append(left + 5)
    try:
        import events
        for u, e in events.load(jread(common.COMMON / "gold_calendar.json", {}) or {"events": [], "serverTime": 0, "gmtTime": 0}):
            if e["imp"] == 3 and (0 < u - t <= 45 * 60 or 0 <= t - u <= 30 * 60 and e.get("actual") is None and e.get("forecast") is not None): w.append(max(240, min(u - t + 200, 600)))
    except Exception: pass
    return int(min(w)) if w else 0

def main():
    cmd = (sys.argv[1:] or ["status"])[0]
    if cmd == "run": return run()
    if cmd == "more": return print(more())
    state = jread(STATE, {}) or {}; n = now(); js = jobs(settings())
    if cmd == "plan":
        d = [j for j in js if due(j, state, n, not state)]
        for j in d: print(j[0])
        print("heavy=" + str(int(any(j[1][0] in HEAVY for j in d))))
    else:
        for j in js:
            s = slot(j, n); nxt = s + (dt.timedelta(days=1) if j[2] else dt.timedelta(minutes=j[3]))
            print(f"{j[0]:<12} آخر تشغيل {state.get(j[0], '-')[:16]} | الموعد الجاي {nxt:%m-%d %H:%M}")

if __name__ == "__main__":
    main()
