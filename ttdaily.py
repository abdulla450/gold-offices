# -*- coding: utf-8 -*-
"""فيديو التيك توك اليومي: واحد باليوم وبس (قرار المستخدم 27/12/2026). الميزان 3D بمبلغ يتغير كل يوم،
أو فيديو جاهز وافق عليه المستخدم إذا موجود بمجلد «جاهزة» باسم التاريخ (YYYY-MM-DD.mp4 + .txt).
py ttdaily.py prepare | run | status | test"""
import datetime as dt, os, shutil, subprocess, sys, tempfile
from pathlib import Path
from common import COMMON, P, ROOT, jread, jwrite, log, now, settings

HOME = ROOT / "12 - تيك توك اليومي"; STATE = HOME / "الحالة.json"; READY = HOME / "جاهزة"; KIT = ROOT / "_assets" / "tiktok_daily"
AMOUNTS = [500, 1000, 300, 2000, 200]; START = dt.date(2026, 12, 28)
def on(): return (settings().get("tt_daily") or {}).get("on", False)
def folder(d): return HOME / "فيديوهات" / str(d)
def amounts(d):
    i = (d - START).days % len(AMOUNTS); return AMOUNTS[i:] + AMOUNTS[:i]

def build(d, out, amount):
    try: import faster_whisper, numpy
    except ImportError: subprocess.run([sys.executable, "-m", "pip", "install", "-q", "faster-whisper", "numpy"], check=False)
    w = Path(tempfile.mkdtemp()) / "kit"; shutil.copytree(KIT, w); env = dict(os.environ, PYTHONIOENCODING="utf-8")
    if sys.platform != "win32": env.setdefault("HYPERFRAMES", "npx|--yes|hyperframes@0.10.70")
    r = subprocess.run([sys.executable, "make_daily.py", "--history", str(COMMON / "gold_history.json"), "--amount", str(amount), "--out", str(out), "--cache", str(HOME / "أصوات"),
        "--tts", str(P("GEMINI_TTS", str(Path.home() / ".claude/skills/gemini-tts/scripts/gemini_tts.py")))], cwd=w, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1200)
    shutil.rmtree(w.parent, ignore_errors=True); print(r.stdout[-900:])
    return r.returncode, (r.stdout + r.stderr).strip()[-250:]

def prepare(d=None):
    d = d or now().date(); f = folder(d); v = f / "فيديو.mp4"; t = v.with_suffix(".txt")
    if v.exists() and t.exists(): return v
    f.mkdir(parents=True, exist_ok=True); r = READY / f"{d}.mp4"
    if r.exists() and r.with_suffix(".txt").exists(): shutil.copy2(r, v); shutil.copy2(r.with_suffix(".txt"), t); return v
    for a in amounts(d)[:2]:      # إذا مبلغ اليوم ما ضبط (صوت أو رندر) نجرب اللي بعده
        try: c, why = build(d, v, a)
        except subprocess.TimeoutExpired: c, why = 9, "طوّل أكثر من 20 دقيقة"
        if c == 0: log("تيك توك اليومي", f"جهز فيديو {a}$"); return v
        v.unlink(missing_ok=True); t.unlink(missing_ok=True); log("تيك توك اليومي", f"ما جهز فيديو {a}$ (رمز {c}): {why}")
        if c == 3: break
    return None

def run():
    import tt
    d = now().date(); st = jread(STATE, {}) or {}; day = st.get(str(d)) or {}
    if not on() or d < START: return print("مطفي أو بعده ما بدا")
    if day.get("id") or day.get("trying"): return print("اليوم انتشر أو انحسب من قبل")      # فيديو واحد باليوم، ولا مرتين حتى لو انقطعت الجولة
    v = prepare(d)
    if not v: raise SystemExit("ماكو فيديو لليوم")
    vid = tt.upload_file(v); st[str(d)] = dict(trying=now().strftime("%H:%M")); jwrite(STATE, st)
    try:
        pid = tt.create(dict(caption=v.with_suffix(".txt").read_text(encoding="utf-8")), [{"video": {"id": vid}}], video=True)
        r = tt.wait(pid, 300); st[str(d)] = dict(id=pid, status=r["status"], link=r.get("externalLink"), at=now().strftime("%H:%M"), error=(r.get("error") or {}).get("message"))
    except tt.TTError as e: st[str(d)] = dict(trying=now().strftime("%H:%M"), error=str(e)[:200])
    jwrite(STATE, st); x = st[str(d)]
    log("تيك توك اليومي", f"انتشر: {x['link'] or x['id']}" if x.get("status") == "sent" else f"ما تأكد النشر: {x.get('error') or x.get('status')}"); print(x)
    old = d - dt.timedelta(days=7)
    for f in (HOME / "فيديوهات").iterdir():      # نخلي آخر أسبوع بس حتى ما يكبر المستودع
        if f.is_dir() and f.name < str(old): shutil.rmtree(f, ignore_errors=True)

def test():
    """فحص السحابة: يبني فيديو كامل وما ينشر."""
    out = ROOT / "cloud" / "فحص تيك توك.mp4"; c, why = build(now().date(), out, amounts(now().date())[0])
    if c: raise RuntimeError(f"رمز {c}: {why}")
    return why

if __name__ == "__main__":
    c = (sys.argv[1:] or ["status"])[0]
    if c == "prepare": on() and now().date() >= START and prepare()
    elif c == "run": run()
    elif c == "test": print(test())
    else: print("شغال" if on() else "مطفي", "| اليوم:", (jread(STATE, {}) or {}).get(str(now().date())), "| مبلغ باچر:", amounts(now().date() + dt.timedelta(days=1))[0])
