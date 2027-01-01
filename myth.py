# -*- coding: utf-8 -*-
"""ريل «حقيقة لو خرافة؟» الأسبوعي (طلب المستخدم 1/1/2027): ادعاء شائع، والجواب من نتائج اختباراتنا الحقيقية على الذهب.
ينبني الجمعة بالليل، يوصل لصاحب الصفحة بالبوت ويه الأزرار، وما ينشر إلا إذا ضغط ✅ (السبت 13:30 بدل شورت الدرس).
py myth.py make [--force] | status | at YYYY-MM-DD HH:MM"""
import os, sys, json, shutil, pathlib, subprocess, tempfile, datetime as dt
from common import ROOT, OFF2, jread, jwrite, log, now, settings, P

OFF = ROOT / "13 - ريل حقيقة لو خرافة"; STATE = OFF / "الحالة.json"; NAME = "ريل حقيقة لو خرافة"

def conf(): return dict(dict(on=True, day=4, time="21:00", outro=False, slot="13:30"), **(settings().get("myth") or {}))

def kit():
    a = pathlib.Path(P("MYTH_KIT", r"C:\Users\user\New folder\MythReel"))
    return a if (a / "build.py").exists() else ROOT / "_assets" / "myth_reel"

def work():
    w = pathlib.Path(tempfile.gettempdir()) / "myth_reel_work"
    shutil.rmtree(w, ignore_errors=True); shutil.copytree(kit(), w)
    for n in ("out", "data", "hf/index.html", "hf/assets", "hf/.hyperframes", "__pycache__", "voice_full.wav", "voice.txt"):
        p = w / n
        if p.is_dir(): shutil.rmtree(p, ignore_errors=True)
        elif p.exists(): p.unlink()
    return w

def nxt(st):
    """الادعاء الجاي: اللي ما انعرض، وإذا خلصوا نبدي من جديد بنفس الترتيب."""
    ms = json.loads((kit() / "myths.json").read_text(encoding="utf-8")); used = st.get("used", [])
    left = [m for m in ms if m["id"] not in used]
    if not left: st["used"] = []; left = ms
    return left[0]

def make(force=False):
    c = conf(); n = now()
    if not c["on"]: return print("ريل حقيقة لو خرافة مطفي")
    if n.weekday() != int(c["day"]) and not force: return
    st = jread(STATE, {}) or {}
    if st.get("last") == str(n.date()) and not force: return print("انبنى اليوم من قبل")
    m = nxt(st); w = work()
    import owner, office3
    key = owner.new_own_key(owner.load_state()); folder = office3.post_dir(f"own-{key}", n.date()); folder.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    try:
        import phrases; env["MYTH_PRE"] = phrases.pick("myth", "pre")      # جملة قبل الكشف بالدور
    except Exception: pass
    if "HYPERFRAMES" not in env and sys.platform != "win32": env["HYPERFRAMES"] = "npx|--yes|hyperframes@0.10.70"
    ch = P("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    if ch: env["CHROME"] = str(ch)
    try: import faster_whisper      # noqa
    except ImportError: subprocess.run([sys.executable, "-m", "pip", "install", "-q", "faster-whisper"], check=False)
    cmd = [sys.executable, "build.py", "make", "--id", str(m["id"]), "--out", str(folder / "فيديو.mp4"),
           "--tts", str(P("GEMINI_TTS", str(pathlib.Path.home() / ".claude/skills/gemini-tts/scripts/gemini_tts.py")))]
    if c.get("outro"): cmd += ["--outro", str(P("OUTRO", r"C:\Users\user\alatabi1\Desktop\youtube channal\لمحة نهاية الفيديو\لمحة النهاية 9x16.mp4"))]
    r = subprocess.run(cmd, cwd=str(w), env=env, capture_output=True, text=True, encoding="utf-8", timeout=2400)
    vid = folder / "فيديو.mp4"
    if r.returncode != 0 or not vid.exists():
        why = "الصوت ما طابق الأرقام" if r.returncode == 4 else (r.stderr or r.stdout or "")[-200:]
        log(NAME, f"فشل ريل حقيقة لو خرافة ({m['title']}): {why}"); shutil.rmtree(folder, ignore_errors=True)
        try: owner.send(f"⚠️ ما كدرت أبني ريل «حقيقة لو خرافة؟» هالأسبوع ({m['title']}): {why[:150]}\nأجرّبه مرة ثانية بالجولة الجاية إذا شغّلت: py myth.py make --force")
        except Exception: pass
        return
    cap = (folder / "فيديو.txt").read_text(encoding="utf-8") if (folder / "فيديو.txt").exists() else m["title"]
    title = f"حقيقة لو خرافة؟ {m['title']}"
    jwrite(folder / "post.json", dict(mode="own", kind="myth", myth_id=m["id"], video="فيديو.mp4", caption=cap, title=title, yt_title=title[:100],
                                      youtube=True, allow_repeat=True, status="ينتظر موافقتك"))
    s = owner.load_state(); s.setdefault("own", {})[key] = dict(date=str(n.date()), status="ready", due=None, msg_id=None, kind="myth")
    owner.save_state(s)
    st.setdefault("used", []).append(m["id"]); st.update(last=str(n.date()), key=key, title=m["title"]); jwrite(STATE, st)
    tell(key, m, vid, c["slot"])
    log(NAME, f"ريل «{title}» جاهز، ينتظر موافقة صاحب الصفحة (بوست {key})")

def tell(key, m, vid, slot):
    import owner, office3
    s = owner.load_state(); chat = s.get("chat_id")
    if not chat: return log(NAME, "البوت مو مربوط بصاحب الصفحة، الريل ينتظر بالمجلد")
    kb = {"inline_keyboard": [[{"text": f"✅ انشره {slot}", "callback_data": f"at:{key}:{slot}"}], [{"text": "✅ انشر هسه", "callback_data": f"pub:{key}"}],
                              [{"text": "✏️ غيّر الكلام", "callback_data": f"edit:{key}"}, {"text": "✖ إلغاء", "callback_data": f"del:{key}"}]]}
    text = f"🎬 ريل «حقيقة لو خرافة؟» الأسبوعي جاهز: {m['title']}\nالحكم: {m['verdict']}\n\nما ينشر إلا إذا ضغطت ✅ (بالموعد ياخذ مكان شورت الدرس)."
    try:
        r = office3.tg_call("sendVideo", {"chat_id": chat, "caption": text, "reply_markup": json.dumps(kb, ensure_ascii=False), "supports_streaming": "true"}, files={"video": vid})
        s = owner.load_state(); s["own"][key]["msg_id"] = (r or {}).get("message_id"); owner.save_state(s)
    except Exception as e:
        log(NAME, f"ما وصل الفيديو للبوت: {str(e)[:120]}")
        try: owner.send(text + f"\n(الفيديو ما وصل، تلكاه بالمجلد بوستاتي/{key})", kb)
        except Exception: pass

def at(day, t):
    """هل أكو ريل «حقيقة لو خرافة؟» موافق عليه بهالموعد؟ (reels2 يترك الموعد له)."""
    try:
        import owner
        for e in (owner.load_state().get("own") or {}).values():
            if e.get("kind") == "myth" and e.get("status") in ("scheduled", "published") and str(e.get("due") or "") == f"{day} {t}": return True
    except Exception: pass
    return False

def selftest(outdir):
    """فحص السحابة (بدون نشر وبدون طلب صوت): يبني ريل من الصوت المحفوظ بالكت."""
    outdir = pathlib.Path(outdir); outdir.mkdir(parents=True, exist_ok=True); w = work()
    try: import faster_whisper      # noqa
    except ImportError: subprocess.run([sys.executable, "-m", "pip", "install", "-q", "faster-whisper"], check=False)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", CHROME=str(P("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")))
    if "HYPERFRAMES" not in env and sys.platform != "win32": env["HYPERFRAMES"] = "npx|--yes|hyperframes@0.10.70"
    out = outdir / "reel.mp4"
    r = subprocess.run([sys.executable, "build.py", "make", "--id", "3", "--no-voice", "--out", str(out)], cwd=str(w), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
    if r.returncode or not out.exists(): raise RuntimeError(f"rc {r.returncode}: {(r.stdout or '')[-300:]} | {(r.stderr or '')[-500:]}")
    return (r.stdout or "")[-200:] + f" | {out.stat().st_size // 1024} KB"

def status():
    st = jread(STATE, {}) or {}; c = conf()
    print("شغال" if c["on"] else "مطفي", "| يوم البناء:", ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"][int(c["day"])], c["time"], "| الموعد:", c["slot"])
    print("انعرض:", st.get("used", []), "| آخر واحد:", st.get("title"), st.get("last"))
    try: print("الجاي:", nxt(dict(st))["title"])
    except Exception as e: print("الكت مو موجود:", e)

if __name__ == "__main__":
    a = sys.argv[1:] or ["status"]
    if a[0] == "make": make(force="--force" in a)
    elif a[0] == "at": print(at(a[1], a[2]))
    else: status()
