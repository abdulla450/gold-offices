# -*- coding: utf-8 -*-
"""مزيج ستوريات الذهب اليومية (فيسبوك وتليجرام وانستغرام)."""
import sys
import os
import pathlib
import random
import datetime as dt
import json
from common import ROOT, jread, jwrite, log, now, settings
import storymake
import stories
import storyday
import edu
import myth
import phrases

BOX = ROOT / "11 - الستوريات"
OUT = BOX / "اليومي"
STATE = BOX / "المزيج.json"
SLOTS = ["10:30", "11:45", "13:00", "14:15", "15:30", "16:45", "18:00", "19:15", "20:30"]

def make_updown_q(st):
    return ("quiz", dict(
        question="الذهب اليوم: يصعد لو ينزل؟",
        options=["يصعد", "ينزل"]
    ), "سؤال اليوم")

def make_updown_a(st):
    try:
        r = storyday.today()
        if not r or r[0].get("closed"):
            return None
        t = r[0]
        c = round(t.get("change", 0))
        if abs(c) < 1:
            title = "الذهب لحد هسه ثابت تقريباً"
        elif c > 0:
            title = f"لحد هسه: صعد {c}$"
        else:
            title = f"لحد هسه: نزل {abs(c)}$"
        ounce = t.get("ounce", 0)
        points = [f"الأونصة هسه {round(ounce):,}$", "السعر يتغير كل دقيقة، هذا مو توقع"]
        data = dict(
            label="جواب سؤال الصبح",
            title=title,
            points=points,
            punch="منو جاوب صح؟ اكتبلنا"
        )
        return ("tip", data, title)
    except Exception:
        return None

def make_tip(st):
    try:
        T = edu.tips()
        if not T:
            return None
        idx = st.get("tip_i", 0) % len(T)
        key, pts, chunk = T[idx]
        st["tip_i"] = (idx + 1) % len(T)
        title = pts.get("title") if isinstance(pts, dict) and pts.get("title") else (chunk[0][0] if chunk and chunk[0][0] else "معلومة مهمة")
        points = [f"{h}: {t}" if h else t for h, t in chunk][:2]
        return ("tip", dict(label="معلومة من درس", title=title, points=points, punch=phrases.pick("edu", "story")), title)
    except Exception:
        return None

def make_tip2(st):
    try:
        T = edu.tips()
        if not T:
            return None
        idx = st.get("tip_i", 0) % len(T)
        key, pts, chunk = T[idx]
        st["tip_i"] = (idx + 1) % len(T)
        title = pts.get("title") if isinstance(pts, dict) and pts.get("title") else (chunk[0][0] if chunk and chunk[0][0] else "معلومة مهمة")
        points = [f"{h}: {t}" if h else t for h, t in chunk][:2]
        return ("tip", dict(label="لا تضغط! قبل ما تعرف هاي", title=title, points=points, punch=phrases.pick("edu", "story")), title)
    except Exception:
        return None

def make_number(st):
    try:
        myths_file = myth.kit() / "myths.json"
        myths = jread(myths_file, []) or []
        if not myths:
            return None
        idx = st.get("num_i", 0) % len(myths)
        m = myths[idx]
        st["num_i"] = (idx + 1) % len(myths)
        title = m.get("title", "")
        points = [m.get("say_fact", "")]
        punch = m.get("lesson", "")
        return ("tip", dict(label="رقم من تجاربنا", title=title, points=points, punch=punch), title)
    except Exception:
        return None

def make_myth_q(st):
    try:
        myths_file = myth.kit() / "myths.json"
        myths = jread(myths_file, []) or []
        if not myths:
            return None
        idx = st.get("myth_i", 0) % len(myths)
        m = myths[idx]
        today_str = str(now().date())
        st.setdefault("days", {}).setdefault(today_str, {"done": []})["myth"] = idx
        question = "حقيقة لو خرافة؟ " + m.get("claim", "")
        title = m.get("claim", "")
        return ("quiz", dict(question=question, options=["حقيقة", "خرافة"]), title)
    except Exception:
        return None

def make_myth_a(st):
    try:
        today_str = str(now().date())
        day_info = st.setdefault("days", {}).get(today_str, {})
        myth_idx = day_info.get("myth")
        if myth_idx is None:
            return None
        myths_file = myth.kit() / "myths.json"
        myths = jread(myths_file, []) or []
        if not myths or myth_idx >= len(myths):
            return None
        m = myths[myth_idx]
        st["myth_i"] = myth_idx + 1
        label = f"الجواب: {m.get('verdict', '')}"
        title = m.get("claim", "")
        points = [m.get("say_fact", "")]
        punch = "اتعلّم قبل ما تتندّم"
        return ("tip", dict(label=label, title=title, points=points, punch=punch), title)
    except Exception:
        return None

def make_reel(st):
    return ("tip", dict(
        label="ريل جديد بصفحتنا",
        title="دروس ذهب قصيرة بدقيقة",
        points=["كل يوم ريل جديد: درس أو سعر الذهب", "ادخل على الصفحة وشوف آخر ريل"],
        punch=phrases.pick("edu", "story")
    ), "دروس ذهب قصيرة بدقيقة")

def make_invite(st):
    return ("tip", dict(
        label="تابعنا بالتلكرام",
        title="الدروس والأخبار توصلك أول بأول",
        points=["قناة التعليم: دروس وشروحات ببلاش", "قناة الأخبار: أخبار الذهب ومواعيد الأخبار القوية"],
        punch="الروابط تحت"
    ), "الدروس والأخبار توصلك أول بأول")

def plan_for(day):
    rng = random.Random(day.toordinal())
    if day.weekday() < 5:
        middle = ["tip", "number", "myth_q", "myth_a", "reel", "invite", "tip2"]
        while True:
            rng.shuffle(middle)
            sub = middle[:6]
            if "myth_q" in sub and "myth_a" in sub:
                q = sub.index("myth_q")
                a = sub.index("myth_a")
                if a - q >= 2:
                    break
        final = ["updown_q"] + sub + ["updown_a"]
        slots_to_use = SLOTS[:7] + [SLOTS[8]]
        return list(zip(slots_to_use, final))
    else:
        base = ["tip", "number", "myth_q", "myth_a", "reel", "invite", "tip2", "tip"]
        while True:
            rng.shuffle(base)
            sub = base[:8]
            if "myth_q" in sub and "myth_a" in sub:
                q = sub.index("myth_q")
                a = sub.index("myth_a")
                if a - q >= 2:
                    break
            else:
                break
        final = sub + ["number"]
        return list(zip(SLOTS[:9], final))

def hm_to_mins(hm):
    h, m = map(int, hm.split(":"))
    return h * 60 + m

def run(dry=None):
    try:
        if not dry and not (settings().get("stories", {}).get("on")):
            return
        if not dry:
            import office3
            if office3.fb_down(): return      # فيسبوك وإنستغرام موقوفين (190): ما نرسم ستوريات تخيس بالوارد
        today = now().date()
        st = jread(STATE, {}) or {}
        days = st.setdefault("days", {})

        if dry is not None:
            dry_path = pathlib.Path(dry)
            dry_path.mkdir(parents=True, exist_ok=True)
            st_copy = json.loads(json.dumps(st))
            rendered_files = []
            p = plan_for(today)
            for i, (t_str, typ) in enumerate(p):
                func = globals().get(f"make_{typ}")
                if func:
                    res = func(st_copy)
                    if res:
                        kind, data, title = res
                        out = dry_path / f"{now():%Y%m%d}-{i}-{typ}.jpg"
                        r_out = storymake.card(kind, data, out)
                        if r_out:
                            rendered_files.append(str(r_out))
            for f in rendered_files:
                print(f)
            return

        today_str = str(today)
        d = days.setdefault(today_str, {"done": []})
        plan = plan_for(today)
        current_hm = now().strftime("%H:%M")
        now_mins = hm_to_mins(current_hm)

        for i, (t_str, typ) in enumerate(plan):
            if i in d["done"] or str(i) in d["done"]:
                continue
            if t_str > current_hm:
                continue
            slot_mins = hm_to_mins(t_str)
            if now_mins - slot_mins > 90:
                d["done"].append(i)
                continue

            func = globals().get(f"make_{typ}")
            if not func:
                d["done"].append(i)
                break

            res = func(st)
            if res is None:
                d["done"].append(i)
                break

            kind, data, title = res
            out = OUT / f"{now():%Y%m%d}-{i}-{typ}.jpg"
            OUT.mkdir(parents=True, exist_ok=True)
            rendered = storymake.card(kind, data, out)
            if rendered:
                stories.add(rendered, kind, title=title, source="mix-" + typ)
                d["done"].append(i)
                log("الستوريات", f"ستوري المزيج {typ} جاهز")
            else:
                d["done"].append(i)
            break

        sorted_days = sorted(k for k in days if k[:2] == "20")
        if len(sorted_days) > 14:
            for old_d in sorted_days[:-14]:
                days.pop(old_d, None)
        jwrite(STATE, st)
    except Exception as e:
        log("الستوريات", f"خطأ بستوري المزيج: {type(e).__name__}: {str(e)[:150]}")

def main():
    args = sys.argv[1:]
    if not args:
        return
    cmd = args[0]
    if cmd == "run":
        run()
    elif cmd == "dry":
        folder = args[1] if len(args) > 1 else str(OUT)
        run(dry=folder)
    elif cmd == "plan":
        today = now().date()
        for t_str, typ in plan_for(today):
            print(f"{t_str} - {typ}")

if __name__ == "__main__":
    main()
