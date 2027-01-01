# -*- coding: utf-8 -*-
"""ريل «سعر الذهب اليوم»: يجهز فيديو اليوم من عدة الريل الخاصة (ما ينشر؛ النشر من reels2 بموعد 20:15).
رمز 3 أو 4 من المولد = ماكو ريل اليوم، وينزل درس بمكانه. py pricereel.py prepare | force | where"""
import os
import sys
import pathlib
import subprocess
import tempfile
import shutil
import datetime as dt
from common import ROOT, OFF2, OFF3, COMMON, P, jread, jwrite, log, now, settings

MODE = "short-سعر"

def kit():
    a = pathlib.Path(P("PRICE_KIT", r"C:\Users\user\New folder\GoldPriceReel"))
    return a if a.exists() else ROOT / "_assets" / "price_reel"

def work():
    w = pathlib.Path(tempfile.gettempdir()) / "price_reel_work"
    if w.exists():
        shutil.rmtree(w, ignore_errors=True)
    k = kit()
    if k.exists():
        shutil.copytree(k, w)
    else:
        w.mkdir(parents=True, exist_ok=True)
    for name in ["out", "data", "hf/.hyperframes", "hf/assets", "hf/index.html", "__pycache__", "voice_full.wav", "voice.txt", "temp_story.html", "README.md"]:      # hf/hyperframes.json و meta.json لازم يبقون
        p = w / name
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
        elif p.is_file():
            p.unlink(missing_ok=True)
    return w

def folder(d=None):
    return OFF2 / str(d or now().date()) / "شورت" / "سعر"

LOOKS, HOOKS = (1, 2, 3, 4, 5), (1, 2, 3, 4)      # looks.py و daily.HOOKS بعدة الريل
LOOK_NAMES = {1: "الليلي", 2: "الذهبي الفاتح", 3: "الأسود المضيء", 4: "الجريدة", 5: "الزمردي"}
HOOK_NAMES = {1: "خبر", 2: "خمّن", 3: "جواب امبارح", 4: "لا تضغط!"}

def learned_text():
    r = learned(); L = []
    for key, names, title in (("look", LOOK_NAMES, "أشكال ريل السعر"), ("hook", HOOK_NAMES, "جمل الافتتاح")):
        if r[key]: L.append(title + ": " + "، ".join(f"{names.get(k, k)} {v[0]} ({v[1]})" for k, v in sorted(r[key].items(), key=lambda x: -x[1][0])))
    return "\n".join(L)

def history():
    """ريلات السعر اللي انتشرت: [(التاريخ، الشكل، الجملة، المشاهدات أو None)] من الأقدم."""
    views = {r.get("id"): r.get("views") for r in (jread(OFF3 / "آخر متابعة.json", {}) or {}).get("posts", []) if not r.get("error")}
    out = []
    for f in sorted(OFF2.glob("*/شورت/سعر/post.json")):
        j = jread(f, {}) or {}
        if j.get("fb_post_id"): out.append((f.parts[-4], int(j.get("look") or 1), int(j.get("hook") or 1), views.get(j["fb_post_id"])))
    return out

def pick(day=None):
    """يختار شكل اليوم وجملته: كل واحد ياخذ فرصتين أول، بعدين الأقوى بالمشاهدات أغلب الأيام، ومرة من كل 3 أقل واحد انجرب. الشكل ما يتكرر يومين ورا بعض."""
    if not (settings().get("price_looks") or {}).get("on"): return 1, 1
    day = str(day or now().date()); H = [h for h in history() if h[0] < day]; seed = sum(map(ord, day))
    def one(arms, idx, avoid):
        used = {a: [h for h in H if h[idx] == a] for a in arms}
        seen = {a: [h[3] for h in used[a] if h[3] is not None and h[0] < str(now().date() - dt.timedelta(days=1))] for a in arms}
        ok = [a for a in arms if a != avoid] or list(arms)
        new = [a for a in ok if len(seen[a]) < 2]
        if new: return min(new, key=lambda a: (len(used[a]), (a + seed) % len(arms)))
        if seed % 3 == 0: return min(ok, key=lambda a: (max((h[0] for h in used[a]), default=""), a))
        return max(ok, key=lambda a: (sum(seen[a]) / len(seen[a]), -a))
    last = H[-1] if H else (None, None, None, None)
    return one(LOOKS, 1, last[1]), one(HOOKS, 2, None)

def learned():
    """متوسط مشاهدات كل شكل وجملة، للتقرير الأسبوعي."""
    H = [h for h in history() if h[3] is not None]; r = {}
    for idx, name in ((1, "look"), (2, "hook")):
        g = {}
        for h in H: g.setdefault(h[idx], []).append(h[3])
        r[name] = {k: (round(sum(v) / len(v)), len(v)) for k, v in sorted(g.items())}
    return r

def prepare(force=False):
    if now().weekday() >= 5 and not force:
        log("ريل السعر", "عطلة نهاية الأسبوع، لا يوجد ريل سعر جديد")
        return False
    
    out_dir = folder()
    post_file = out_dir / "post.json"
    if post_file.exists() and not force:
        return True
        
    try:
        import faster_whisper
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "faster-whisper"], check=False)
        
    w = work()
    out = out_dir / "فيديو.mp4"
    out_dir.mkdir(parents=True, exist_ok=True)
    
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    chrome_path = P("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    if chrome_path:
        env["CHROME"] = str(chrome_path)
    if "HYPERFRAMES" not in env and sys.platform != "win32":
        env["HYPERFRAMES"] = "npx|--yes|hyperframes@0.10.70"
        
    outro = P("OUTRO", r"C:\Users\user\alatabi1\Desktop\youtube channal\لمحة نهاية الفيديو\لمحة النهاية 9x16.mp4")
    gemini_tts = P("GEMINI_TTS", str(pathlib.Path.home() / ".claude/skills/gemini-tts/scripts/gemini_tts.py"))
    history_path = COMMON / "gold_history.json"
    look, hook = pick(); env["PR_LOOK"], env["PR_HOOK"] = str(look), str(hook)
    
    cmd = [
        sys.executable, "daily.py", "make",
        "--history", str(history_path),
        "--posts", str(OFF2),
        "--outro", str(outro),
        "--out", str(out),
        "--tts", str(gemini_tts)
    ]
    
    try:
        res = subprocess.run(cmd, cwd=str(w), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1300)
    except subprocess.TimeoutExpired:
        log("ريل السعر", "فشل ريل السعر: انتهى الوقت المحدد (Timeout)")
        cleanup_failed(out_dir, out)
        return False
        
    if res.returncode == 3:
        lines = [l.strip() for l in res.stdout.splitlines() if l.strip()]
        last_line = lines[-1] if lines else ""
        log("ريل السعر", "ماكو ريل اليوم: " + last_line)
        cleanup_failed(out_dir, out)
        return False
    elif res.returncode == 4:
        log("ريل السعر", "الصوت ما كال أرقام اليوم صح، ماكو ريل")
        cleanup_failed(out_dir, out)
        return False
    elif res.returncode != 0 or not out.exists() or out.stat().st_size < 200 * 1024:
        msg = (res.stderr or res.stdout or "").strip()
        last_chars = msg[-300:] if len(msg) > 300 else msg
        log("ريل السعر", f"فشل ريل السعر (رمز {res.returncode}): {last_chars}")
        cleanup_failed(out_dir, out)
        return False
        
    txt_path = out.with_suffix(".txt")
    caption_text = ""
    if txt_path.exists():
        caption_text = txt_path.read_text(encoding="utf-8", errors="replace").strip()
        try:
            txt_path.unlink()
        except Exception:
            pass
            
    hashtags = settings().get("hashtags", "")
    caption = caption_text + ("\n\n" + hashtags if hashtags else "")
    
    today_json = w / "data" / "today.json"
    line_json = w / "data" / "line.json"
    if today_json.exists():
        try:
            shutil.copy(today_json, out_dir / "اليوم.json")
        except Exception:
            pass
    if line_json.exists():
        try:
            shutil.copy(line_json, out_dir / "الخط.json")
        except Exception:
            pass
            
    post_data = dict(
        mode="short",
        kind="pricereel",
        video="فيديو.mp4",
        images=[],
        caption=caption,
        title="سعر الذهب اليوم",
        status="جاهز للنشر",
        date=str(now().date()),
        allow_repeat=True,
        look=look, hook=hook
    )
    jwrite(post_file, post_data)
    log("ريل السعر", f"ريل السعر جاهز (الشكل {look}، الجملة {hook})")
    try:      # ستوري السعر من نفس الأرقام (إذا الستوريات شغالة)
        if (settings().get("stories") or {}).get("on") and today_json.exists():
            import json, storymake, stories
            t = json.loads(today_json.read_text(encoding="utf-8")); ln = json.loads(line_json.read_text(encoding="utf-8")) if line_json.exists() else []
            if storymake.price(t, ln, out_dir / "ستوري.jpg"): stories.add(out_dir / "ستوري.jpg", "price", title="سعر الذهب اليوم", source=MODE)
    except Exception as e: log("الستوريات", f"ستوري السعر ما انسوى: {str(e)[:150]}")
    return True

def cleanup_failed(out_dir, out):
    try:
        if out.exists():
            out.unlink()
    except Exception:
        pass
    post_file = out_dir / "post.json"
    if out_dir.exists() and not post_file.exists():
        try:
            if not list(out_dir.iterdir()):
                out_dir.rmdir()
        except Exception:
            pass

def selftest(outdir):
    """فحص السحابة (بدون نشر): يشغل المولد كامل على نسخة من السعر محرّكة شوية، حتى يشتغل حتى بالعطلة. يرجع نص النتيجة."""
    import json, time, datetime as dt
    outdir = pathlib.Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    try: import faster_whisper
    except ImportError: subprocess.run([sys.executable, "-m", "pip", "install", "-q", "faster-whisper"], check=False)
    w = work(); h = json.loads((COMMON / "gold_history.json").read_text(encoding="utf-8"))
    day = now().date()
    while day.weekday() >= 5: day -= dt.timedelta(days=1)
    h["gmtTime"] = int(time.time()); h["bid"] = round(h["bid"] - 17.4, 2)      # سعر تجربة، مو حقيقي
    d0 = int(dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc).timestamp())
    for i, b in enumerate(h["tf"]["H1"][-10:]): b[4] = round(b[4] - i * 1.3, 2); b[0] = d0 + i * 3600      # شموع يوم التجربة نفسه وبأسعار مختلفة، حتى فحص العطلة ما يرفضها
    h["tf"]["D1"][-1][0] = int(dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc).timestamp())
    fx = outdir / "history_test.json"; fx.write_text(json.dumps(h), encoding="utf-8")
    env = dict(os.environ, PYTHONIOENCODING="utf-8", CHROME=str(P("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")))
    if "HYPERFRAMES" not in env and sys.platform != "win32": env["HYPERFRAMES"] = "npx|--yes|hyperframes@0.10.70"
    env.setdefault("PR_HOOK", "2"); env.setdefault("PR_LOOK", "1")      # الفحص يجرب جملة «خمّن» (الرقم يتأخر لحد الجواب)
    out = outdir / "reel.mp4"
    r = subprocess.run([sys.executable, "daily.py", "make", "--history", str(fx), "--posts", str(OFF2), "--outro", str(P("OUTRO", "")), "--out", str(out), "--date", str(day),
                        "--tts", str(P("GEMINI_TTS", str(pathlib.Path.home() / ".claude/skills/gemini-tts/scripts/gemini_tts.py")))],
                       cwd=str(w), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1500)
    fx.unlink(missing_ok=True)
    for n in ("today.json", "line.json", "timing.json"):
        if (w / "data" / n).exists(): shutil.copy(w / "data" / n, outdir / n)
    if r.returncode or not out.exists(): raise RuntimeError(f"rc {r.returncode}: {(r.stdout or '')[-300:]} | {(r.stderr or '')[-500:]}")
    return (r.stdout or "")[-300:] + f" | {out.stat().st_size // 1024} KB | bid {h['bid']}"

if __name__ == "__main__":
    import sys
    args = sys.argv[1:]
    cmd = args[0] if args else "prepare"
    if cmd == "force":
        prepare(force=True)
    elif cmd == "pick":
        print("الشكل، الجملة:", pick(), "| المتعلَّم:", learned())
    elif cmd == "where":
        k = kit()
        print(f"Kit: {k} (Exists: {k.exists()})")
    else:
        prepare()
