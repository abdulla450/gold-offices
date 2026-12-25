# -*- coding: utf-8 -*-
"""ريلزات الكولاج: نشر عدة ريلزات يومياً حسب الطلب أو المواعيد.
py paper.py run | list | status | card | set N"""
import sys, pathlib, datetime as dt, urllib.request, re
from common import ROOT, OFF2, jread, jwrite, log, now, settings

STOCK = ROOT / "10 - ريلز الكولاج"
STATE = STOCK / "الحالة.json"
CONFIG = STOCK / "الإعداد.json"
PARTS = STOCK / "parts.json"

PRIORITY = ["22:00", "16:30", "13:30", "10:30", "20:15", "07:30"]
MAX = 6
IDS = ("fb_post_id", "tg_message_id", "tt_post_id", "yt_post_id", "ig_media_id", "ig_post_id")

def cfg():
    c = {"on": True, "per_day": 2, "from": None, "repeat_days": 7}      # repeat_days: أقل مدة قبل ما ينعاد نفس الريل، 0 = بدون إعادة
    c.update(jread(CONFIG, {}) or {})
    return c

def save_cfg(**kw):
    c = cfg()
    c.update(kw)
    jwrite(CONFIG, c)

def state():
    return jread(STATE, {}) or {}

def save_state(st):
    jwrite(STATE, st)

def mode_of(rid):
    return "short-كولاج-" + rid

def folder(rid, d=None):
    return OFF2 / str(d or now().date()) / "شورت" / ("كولاج-" + rid)

def parts_list():
    return jread(PARTS, []) or []

def done_ids():
    return state().get("done", [])

def left():
    st = state()
    done_set = set(st.get("done", []))
    last_list = st.get("last", [])
    all_parts = parts_list()
    rem = [p for p in all_parts if p.get("id") and p["id"] not in done_set]
    
    norm = [p for p in rem if p["id"] not in last_list]
    skipped = [p for p in rem if p["id"] in last_list]
    skipped.sort(key=lambda p: last_list.index(p["id"]))
    return norm + skipped or again(all_parts, st)

def again(all_parts, st):
    """كل الريلزات انتشرت: ترجع تنعاد من الأقدم، وأي ريل ما ينعاد قبل repeat_days يوم من آخر نشر إله."""
    days = cfg().get("repeat_days") or 0
    if not days:
        return []
    last_at = {e["id"]: e["at"] for e in st.get("log", [])}
    old = str((now() - dt.timedelta(days=days)).date())
    return sorted([p for p in all_parts if p.get("id") and last_at.get(p["id"], "9")[:10] <= old], key=lambda p: last_at[p["id"]])

def slots():
    c = cfg()
    if not c.get("on", True):
        return []
    if not parts_list():
        return []
    per_day = min(max(1, c.get("per_day", 2)), MAX)
    return sorted(PRIORITY[:per_day])

def prepare(p):
    rid = p["id"]
    f = folder(rid)
    f.mkdir(parents=True, exist_ok=True)
    pj_path = f / "post.json"
    vid_path = f / "فيديو.mp4"
    
    if pj_path.exists() and vid_path.exists() and vid_path.stat().st_size > 100000:
        return True
        
    has_pj = pj_path.exists()
    url = p.get("url")
    if not url:
        log("ريلز الكولاج", f"رابط الريل {rid} مفقود")
        return False
        
    part_path = f / "فيديو.mp4.part"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "GoldOffices/1.0"})
        with urllib.request.urlopen(req, timeout=180) as resp:
            part_path.write_bytes(resp.read())
    except Exception as e:
        log("ريلز الكولاج", f"ما كدرت أنزل الريل {rid}: {type(e).__name__} - {e}")
        if part_path.exists():
            part_path.unlink(missing_ok=True)
        return False
        
    if part_path.stat().st_size <= 100000:
        log("ريلز الكولاج", f"ملف الريل {rid} ناقص أو صغير جداً")
        part_path.unlink(missing_ok=True)
        return False
        
    part_path.rename(vid_path)
    
    if not has_pj:
        pj = dict(
            mode="short",
            kind=p.get("kind", "paperreel"),
            video="فيديو.mp4",
            images=[],
            caption=p.get("caption", ""),
            title=p.get("title", ""),
            reel_id=rid,
            part=p.get("n", 0),
            youtube=True,
            yt_title=p.get("yt_title") or p.get("title", ""),
            status="جاهز للنشر",
            date=str(now().date())
        )
        jwrite(pj_path, pj)
        
    return True

def link_list(pj):
    lines = []
    # 1. Facebook
    fb = pj.get("fb_post_id")
    if fb:
        fb_str = str(fb)
        url = fb_str if fb_str.startswith("http") else f"https://www.facebook.com/{fb_str}"
        lines.append(f"فيسبوك: {url}")
    else:
        lines.append("فيسبوك: ما انتشر بعد")
        
    # 2. Instagram
    ig = pj.get("ig_media_id") or pj.get("ig_post_id")
    if ig:
        lines.append("إنستغرام ✓")
    else:
        lines.append("إنستغرام: ما انتشر بعد")
        
    # 3. Telegram
    tg = pj.get("tg_message_id")
    if tg:
        tg_str = str(tg)
        url = tg_str if tg_str.startswith("http") else f"https://t.me/goldanalyzerpro/{tg_str}"
        lines.append(f"تلكرام: {url}")
    else:
        lines.append("تلكرام: ما انتشر بعد")
        
    # 4. TikTok
    tt = pj.get("tt_post_id")
    if tt:
        val = pj.get("tt_link") or "✓"
        lines.append(f"تيك توك: {val}")
    else:
        lines.append("تيك توك: ما انتشر بعد")
        
    # 5. YouTube
    yt = pj.get("yt_post_id")
    if yt:
        val = pj.get("yt_link") or "✓"
        lines.append(f"يوتيوب: {val}")
    else:
        lines.append("يوتيوب: ما انتشر بعد")
        
    return lines

def cleanup(rid):
    st = state()
    pj_path = folder(rid) / "post.json"
    pj = jread(pj_path, {}) if pj_path.exists() else {}
    f = folder(rid, pj.get("date"))
    if not f.exists():
        matches = list(OFF2.glob(f"*/شورت/كولاج-{rid}")) + list(OFF2.glob(f"*/*/شورت/كولاج-{rid}"))
        if matches:
            f = matches[0]
        else:
            return
            
    if all(pj.get(k) for k in ("fb_post_id", "tg_message_id", "tt_post_id", "yt_post_id")) and (pj.get("ig_media_id") or pj.get("ig_post_id")):
        for ext in ("*.mp4", "*.part"):
            for file in f.glob(ext):
                file.unlink(missing_ok=True)

def cat(p): return p.get("cat") or p.get("group") or "promo"      # "cat": "lesson" بملف parts.json = ريل تعليمي

def publish_next(force=False, only=None):
    c = cfg()
    if not force:
        if not c.get("on", True):
            return (False, "معطل من الإعدادات")
        from_str = c.get("from")
        if from_str:
            try:
                dt_from = dt.datetime.fromisoformat(from_str).replace(tzinfo=None)
                if now().replace(tzinfo=None) < dt_from:
                    return (False, "قبل وقت البدء المحدد")
            except Exception:
                pass
        if not settings().get("auto_publish", True):
            return (False, "النشر التلقائي متوقف في الإعدادات العامة")
            
    st = state()
    wait_dict = st.get("wait_until", {})
    l = [p for p in left() if only is None or p["id"] in only]
    if not l:
        return (False, "خلصت كل الريلزات" + ("، والإعادة تبدي بعد ما يعبر أسبوع على أول ريل" if c.get("repeat_days") else ""))
        
    chosen = None
    now_naive = now().replace(tzinfo=None)
    for p in l:
        rid = p["id"]
        w = wait_dict.get(rid)
        if w:
            try:
                dt_w = dt.datetime.fromisoformat(w).replace(tzinfo=None)
                if now_naive < dt_w:
                    continue
            except Exception:
                pass
        chosen = p
        break
        
    if not chosen:
        return (False, "الريلزات الباقية تنتظر إعادة المحاولة")
        
    rid = chosen["id"]
    if not prepare(chosen):
        st = state()
        tries = st.setdefault("tries", {})
        wait_dict = st.setdefault("wait_until", {})
        t_count = tries.get(rid, 0) + 1
        tries[rid] = t_count
        if t_count >= 3:
            wait_dict[rid] = str(now() + dt.timedelta(days=3))
            tries[rid] = 0
        else:
            wait_dict[rid] = str(now() + dt.timedelta(hours=3))
        save_state(st)
        return (False, f"{chosen.get('title', rid)} - فشل تجهيز الفيديو")

    import office3
    err_msg = ""
    try:
        office3.publish(mode_of(rid))
    except (Exception, SystemExit) as e:
        err_msg = str(e)
        
    f_folder = folder(rid)
    pj_path = f_folder / "post.json"
    pj = jread(pj_path, {}) or {}
    
    if any(pj.get(k) for k in IDS):
        st = state()
        done_list = st.setdefault("done", [])
        if rid not in done_list:
            done_list.append(rid)
        last_list = st.get("last", [])
        if rid in last_list:
            last_list.remove(rid)
        st.setdefault("tries", {}).pop(rid, None)
        st.setdefault("wait_until", {}).pop(rid, None)
        log_list = st.setdefault("log", [])
        links = link_list(pj)
        log_list.append(dict(id=rid, at=str(now()), title=chosen.get("title", ""), links=links))
        save_state(st)
        cleanup(rid)
        return (True, f"انتشر ريل الكولاج: {chosen.get('title', '')}\n" + "\n".join(links))
    else:
        st = state()
        tries = st.setdefault("tries", {})
        wait_dict = st.setdefault("wait_until", {})
        t_count = tries.get(rid, 0) + 1
        tries[rid] = t_count
        if t_count >= 3:
            wait_dict[rid] = str(now() + dt.timedelta(days=3))
            tries[rid] = 0
        else:
            wait_dict[rid] = str(now() + dt.timedelta(hours=3))
        save_state(st)
        reason = err_msg[:150] if err_msg else "ما انتشر"
        return (False, f"{chosen.get('title', rid)} - {reason}")

def run():
    ok, text = publish_next()
    first_line = text.split("\n")[0] if text else ""
    log("ريلز الكولاج", first_line)
    
    skip_reasons = [
        "معطل من الإعدادات",
        "قبل وقت البدء المحدد",
        "النشر التلقائي متوقف في الإعدادات العامة",
        "خلصت كل الريلزات",
        "الريلزات الباقية تنتظر إعادة المحاولة"
    ]
    if ok or not any(r in text for r in skip_reasons):
        tell(text)

def tell(text, markup=None):
    try:
        import owner
        return owner.send(text, markup)
    except Exception:
        pass

def card():
    c = cfg()
    on = c.get("on", True)
    per_day = c.get("per_day", 2)
    state_str = "شغالة ✅" if on else "موقفة ⏸"
    
    all_p = parts_list()
    total = len(all_p)
    st = state()
    done_list = st.get("done", [])
    published_count = len(done_list)
    
    sls = slots()
    times_str = "، ".join(sls) if sls else "لا توجد مواعيد حالياً"
    p2 = settings().get("plan2") or {}
    if p2.get("on"):      # خطة الريلين: الكولاج ينزل ضمن موعدين مشتركين، والعدد هنا ما ينطبق هسه
        times_str = "، ".join(s["time"] for s in p2.get("slots", []) if s.get("source", "auto") != "off") + " (خطة الريلين: موعدين لكل الريلز سوة، والعدد أعلاه موقف مؤقتاً. «ريلز هسه» يشتغل)"
    
    l = left()
    next_title = l[0].get("title", "") if l else "ينتظر موعد الإعادة"
    
    text = (
        f"🎬 ريلزات الكولاج\n"
        f"الحالة: {state_str}\n"
        f"عدد النشر باليوم: {per_day}\n"
        f"المواعيد: {times_str}\n"
        f"منشور: {published_count} من {total}" + (f" (وبعدها تنعاد، كل ريل بعد {c['repeat_days']} أيام على الأقل)" if c.get("repeat_days") else "") + "\n"
        f"التالي: {next_title}\n"
        f"اكتب «ريلز 3» حتى أنشر 3 باليوم، أو اضغط زر"
    )
    
    row1 = []
    for i in range(1, 6):
        label = f"• {i} •" if i == per_day else str(i)
        row1.append({"text": label, "callback_data": f"reel:n:{i}"})
        
    on_off_btn = {"text": "⏸ وقف", "callback_data": "reel:off"} if on else {"text": "▶️ شغل", "callback_data": "reel:on"}
    row2 = [on_off_btn, {"text": "🚀 انشر الجاي هسه", "callback_data": "reel:now"}]
    row3 = [{"text": "⏭ أجّل الجاي للآخر", "callback_data": "reel:skip"}, {"text": "📋 القائمة", "callback_data": "reel:list"}]
    
    markup = {"inline_keyboard": [row1, row2, row3]}
    return (text, markup)

def hello():
    """أول مرة بس: البطاقة توصل لصاحب الصفحة حتى يعرف الأوامر."""
    st = state()
    if parts_list() and not st.get("hello") and tell(*card()):
        st["hello"] = str(now())
        save_state(st)

def skip_next():
    l = left()
    if not l:
        return
    p = l[0]
    rid = p["id"]
    st = state()
    last_list = st.setdefault("last", [])
    if rid in last_list:
        last_list.remove(rid)
    last_list.append(rid)
    save_state(st)

def listing():
    all_p = parts_list()
    st = state()
    done_set = set(st.get("done", []))
    lines = []
    for p in all_p:
        pid = p.get("id")
        title = p.get("title", "")
        mark_icon = "✅" if pid in done_set else "▫️"
        lines.append(f"{mark_icon} {title}")
    return "\n".join(lines) if lines else "لا توجد أجزاء"

def match(text):
    if not isinstance(text, str):
        return None
    trans = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    t = text.translate(trans).strip()
    t = " ".join(t.split())
    if not t:
        return None
        
    words = {"ريلز", "ريلزات", "الريلز", "الريلزات"}
    
    if t in words:
        return ("card",)
        
    m = re.match(r"^(\d+)\s*ريلزات?(\s*باليوم)?$", t)
    if m:
        return ("n", int(m.group(1)))
        
    m = re.match(r"^(\d+)\s*باليوم$", t)
    if m:
        return ("n", int(m.group(1)))
        
    m = re.match(r"^انشر\s+(\d+)\s*باليوم$", t)
    if m:
        return ("n", int(m.group(1)))
        
    for w in words:
        if t.startswith(w + " "):
            rem = t[len(w):].strip()
            if rem in {"وقف", "اوقف", "أوقف", "توقف"}:
                return ("off",)
            if rem in {"شغل", "شغّل", "كمل"}:
                return ("on",)
            if rem in {"هسه", "انشر", "انشر هسه"}:
                return ("now",)
            if rem in {"اجل", "أجل", "تخطي"}:
                return ("skip",)
            if rem in {"قائمة", "القائمة"}:
                return ("list",)
            if rem.isdigit():
                return ("n", int(rem))
            m_rem = re.match(r"^(\d+)\s*باليوم$", rem)
            if m_rem:
                return ("n", int(m_rem.group(1)))
            m_rem2 = re.match(r"^(\d+)\s*ريلزات?(\s*باليوم)?$", rem)
            if m_rem2:
                return ("n", int(m_rem2.group(1)))
                
    return None

def handle(cmd):
    if not cmd:
        return ("عذراً، ما فهمت الأمر", card()[1])
    action = cmd[0]
    if action == "card":
        return card()
    elif action == "n":
        k = cmd[1]
        if k <= 0:
            save_cfg(on=False)
            return ("تم إيقاف النشر ⏸", card()[1])
        clamped = False
        if k > MAX:
            k = MAX
            clamped = True
        save_cfg(per_day=k, on=True)
        sls = sorted(PRIORITY[:k])
        times_str = "، ".join(sls)
        clamp_note = " (أكثر شي 6)" if clamped else ""
        text = f"تم ✅ صار {k} باليوم{clamp_note}، المواعيد: {times_str}"
        return (text, card()[1])
    elif action == "off":
        save_cfg(on=False)
        return ("تم إيقاف النشر ⏸", card()[1])
    elif action == "on":
        save_cfg(on=True)
        return ("تم تشغيل النشر ✅", card()[1])
    elif action == "now":
        ok, text = publish_next(force=True)
        return (text, None)
    elif action == "skip":
        skip_next()
        return ("تم تأجيل الريل التالي ⏭", card()[1])
    elif action == "list":
        return (listing(), None)
    return ("عذراً، ما فهمت الأمر", card()[1])

def callback(data):
    if not isinstance(data, str) or not data.startswith("reel:"):
        return None
    parts = data.split(":")
    if len(parts) < 2:
        return None
    act = parts[1]
    if act == "n" and len(parts) >= 3:
        try:
            k = int(parts[2])
            return handle(("n", k))
        except ValueError:
            return None
    elif act == "off":
        return handle(("off",))
    elif act == "on":
        return handle(("on",))
    elif act == "now":
        return handle(("now",))
    elif act == "skip":
        return handle(("skip",))
    elif act == "list":
        return handle(("list",))
    return None

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "run":
        run()
    elif cmd == "list":
        print(listing())
    elif cmd == "status":
        print(card()[0])
    elif cmd == "card":
        text, markup = card()
        tell(text, markup)
    elif cmd == "set":
        k = int(sys.argv[2]) if len(sys.argv) > 2 else 2
        print(handle(("n", k))[0])
    else:
        print(__doc__)
