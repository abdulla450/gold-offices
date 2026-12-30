# -*- coding: utf-8 -*-
"""البوست الإضافي: بوقت مو محدد، من اللوحة. المكتب الأول يجيب السعر، والخامس يختار الموضوع (أو إنت تختار).
py extra.py build <auto|kind>   = يسوي بوست جديد بدون نشر
py extra.py change              = نسخة ثانية لآخر بوست إضافي ما انتشر
py extra.py publish             = ينشر آخر بوست إضافي جاهز"""
import os, sys, time, shutil, subprocess, collections, re, datetime as dt
from common import OFF2, MT5, jread, jwrite, now, log, DAYS
import common

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = OFF2.parent / "5 - التخطيط والاستطلاعات" / "البوستات الإضافية.json"
KINDS = ["news", "topic", "pulse", "indicator", "poll", "robot", "program", "video", "appvid"]
NAMES = dict(news="أخبار الذهب", topic="موضوع عن الذهب", pulse="شارت الذهب", indicator="مؤشر اليوم", poll="استطلاع",
             robot="روبوت أو أداة من منتجاتي", program="برنامج محلل الذهب", video="فيديو من قناتي (بالتسلسل)",
             appvid="فيديو شرح برنامج محلل الذهب (جزء جزء)")
CHIP = dict(news="أخبار الذهب", topic="موضوع عن الذهب", pulse="نبض الذهب", indicator="مؤشر اليوم", poll="استطلاع",
            robot="من أدواتنا", program="برنامج محلل الذهب", video="درس من القناة", appvid="شرح البرنامج")

FMTS = dict(post="بوست (صور + نص)", reel="ريلز (فيديو عمودي)", story="ستوري (24 ساعة)")
FF = "ffmpeg"
TTS = common.P("EDGE_TTS", r"C:\AI\venvs\audio\Scripts\edge-tts.exe")
GEMINI_TTS = common.P("GEMINI_TTS", os.path.expanduser("~/.claude/skills/gemini-tts/scripts/gemini_tts.py"))
OUTRO = common.P("OUTRO", r"C:\Users\user\alatabi1\Desktop\youtube channal\لمحة نهاية الفيديو\لمحة النهاية 9x16.mp4")
NOWIN = dict(creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))

# ------------------------------------------------------------------ فيديو شرح البرنامج: أجزاء بالتسلسل (يسويها AppVideo_assets\cut_parts.py)
APPVID = common.pathlib.Path(common.P("APP_VIDEOS", str(common.ROOT / "7 - فيديوهات شرح البرنامج")))
PARTS_STATE = OFF2.parent / "5 - التخطيط والاستطلاعات" / "أجزاء شرح البرنامج.json"

def parts():
    p = jread(APPVID / "parts.json", []) or []
    if not p: raise SystemExit("ماكو أجزاء فيديو شرح البرنامج بعد")
    for x in p:      # بحاسبة ثانية أو بالسحابة: الملفات يم parts.json نفسه
        for k in ("wide", "vertical", "cover"):
            if x.get(k) and not os.path.exists(x[k]): x[k] = str(APPVID / re.split(r"[\\/]", x[k])[-1])
    return sorted(p, key=lambda x: x["n"])

def next_part(skip=()):
    """أول جزء ما انتشر بفيسبوك (بالتسلسل 1، 2، 3...)؛ إذا انتشرت كلها نرجع من الجزء الأول. «done» = المنتشر فعلاً بس."""
    P = parts(); st = jread(PARTS_STATE, {}) or {}; done = set(st.get("done", []))
    left = [x for x in P if x["n"] not in done and x["n"] not in skip]
    if not left:
        jwrite(PARTS_STATE, dict(st, done=[])); left = [x for x in P if x["n"] not in skip] or P
    return left[0]

def mark_part(n, on=True):
    st = jread(PARTS_STATE, {}) or {}; done = [x for x in st.get("done", []) if x != n]
    jwrite(PARTS_STATE, dict(st, done=done + ([n] if on else [])))

def folder(key, d): return OFF2 / str(d) / "إضافي" / key

# ------------------------------------------------------------------ ريلز وستوري من نفس صور البوست
def ff(*args):
    r = subprocess.run([FF, "-y", "-v", "error", *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace", **NOWIN)
    if r.returncode: raise SystemExit("ffmpeg: " + r.stderr[-300:])

def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, **NOWIN)
    return float(r.stdout.strip())

def story_frames(out, imgs):
    """كل صورة 1080x1350 بالنص فوق نسخة منها مغبشة ومعتمة، بحجم 1080x1920."""
    files = []
    for i, n in enumerate(imgs, 1):
        f = f"ستوري {i}.png"
        ff("-i", out / n, "-filter_complex",
           "[0]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=40,eq=brightness=-0.18[bg];"
           "[bg][0]overlay=0:(H-h)/2", "-frames:v", "1", out / f)
        files.append(f)
    return files

def narration(cap):
    """النقاط المهمة من نص البوست: بدون روابط وهاشتاكات وإيموجي، حوالي 55 كلمة بالكثير."""
    keep = []
    for line in cap.splitlines():
        if re.search(r"http|#|تيليغرام|تليغرام|حمّله|⚠️", line): continue
        t = re.sub(r"[^\w\s%$.,،؟?!:+\-/«»]", " ", line)
        t = re.sub(r"\s+", " ", t.replace("«", "").replace("»", "")).strip(" -:")
        if len(t.split()) >= 2: keep.append(t.rstrip(".،") + ".")
    words, out = 0, []
    for t in keep:
        if words + len(t.split()) > 55 and out: break
        out.append(t); words += len(t.split())
    return " ".join(out + ["تابعونا حتى يوصلكم تحليل الذهب كل يوم."])

def music(path, secs, sr=44100):
    """موسيقى هادية نسويها بنفسنا: باد ناعم Am-F-C-G مع نقرات خفيفة."""
    import numpy as np, wave
    n = int(secs * sr); t = np.arange(n) / sr; out = np.zeros(n)
    bar = 2.4; chords = [(57, 60, 64), (53, 57, 60), (48, 55, 60), (55, 59, 62)]
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    for b in range(int(secs / bar) + 1):
        s = int(b * bar * sr); e = min(n, int((b + 1.15) * bar * sr))
        if s >= n: break
        tt = t[s:e] - b * bar; env = np.minimum(tt / 0.6, 1) * np.exp(-tt / 3.5)
        for m in chords[b % 4]:
            f = hz(m); out[s:e] += 0.07 * env * (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2.003 * tt))
        f = hz(chords[b % 4][0] - 12); out[s:e] += 0.08 * env * np.sin(2 * np.pi * f * tt)
        for k, m in enumerate((chords[b % 4] * 2)[:4]):          # نقرات خفيفة كل ربع بار
            ps = s + int(k * bar / 4 * sr); pe = min(n, ps + int(0.9 * sr))
            if ps >= n: break
            pt = t[ps:pe] - t[ps]; out[ps:pe] += 0.035 * np.exp(-pt / 0.25) * np.sin(2 * np.pi * hz(m + 12) * pt)
    fade = min(n, int(2.5 * sr)); out[-fade:] *= np.linspace(1, 0, fade); out[:int(0.8 * sr)] *= np.linspace(0, 1, int(0.8 * sr))
    out = out / (np.abs(out).max() + 1e-9) * 0.6
    st = np.stack([out, np.roll(out, int(0.012 * sr))], 1)          # شوية عرض ستيريو
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((st * 32767).astype("<i2").tobytes())

def make_reel(out, imgs, cap):
    """فيديو 1080x1920: كل صورة فوق نسخة مغبشة مع زوم بطيء، صوت عراقي يقرا النقاط، موسيقى هادية، -16 LUFS، وبالآخر لمحة النهاية."""
    src = out / "_src"; src.mkdir(exist_ok=True)
    text = narration(cap); (src / "نص الصوت.txt").write_text(text, encoding="utf-8")
    voice = src / "voice.wav"          # صوت دانة: Sulafat من Gemini، بدون تغيير سرعة (اختيار المستخدم 30/12/2026)
    if not voice.exists():
        r = subprocess.run([sys.executable, GEMINI_TTS, "say", text, "--voice", "Sulafat", "--style", "warm, smooth, playful smile, clear studio voice, unhurried", "--out", str(voice)],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, **NOWIN)
        if r.returncode or not voice.exists(): raise SystemExit("صوت Gemini ما انسوى (يمكن خلص الحد المجاني اليومي): " + (r.stderr or r.stdout or "")[-200:])
    V, n, X = dur(voice), len(imgs), 0.5
    S = max(V + 1.2, 3.5 * n); L = (S + (n - 1) * X) / n; fr = int(round(L * 30)); O = dur(OUTRO)
    total = S + O - X
    music(src / "music.wav", total)
    args, fc = [], []
    for i, nm in enumerate(imgs):
        args += ["-i", out / nm]
        z = "1.0+0.06*on/%d" % fr if i % 2 == 0 else "1.06-0.06*on/%d" % fr      # زوم داخل وطالع بالتناوب
        fc.append(f"[{i}]split[a{i}][b{i}];[a{i}]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=40,eq=brightness=-0.18,loop=loop={fr - 1}:size=1:start=0,setpts=N/30/TB[g{i}];"
                  f"[b{i}]scale=2160:2700,zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={fr}:s=1080x1350:fps=30[f{i}];"
                  f"[g{i}][f{i}]overlay=0:285:shortest=1,setsar=1,format=yuv420p,trim=duration={L:.3f},fps=30,settb=1/30[v{i}]")
    args += ["-i", OUTRO, "-i", voice, "-i", src / "music.wav"]
    fc.append(f"[{n}]scale=1080:1920,fps=30,setsar=1,format=yuv420p,settb=1/30[vo]")
    last, off = "v0", 0.0
    for i in range(1, n + 1):
        nxt = f"v{i}" if i < n else "vo"; off += L - X
        fc.append(f"[{last}][{nxt}]xfade=transition=fade:duration={X}:offset={off:.3f}[x{i}]"); last = f"x{i}"
    fc.append(f"[{n + 1}]adelay=400|400,aresample=44100,aformat=channel_layouts=stereo[vc];[{n + 2}]volume=0.22[mu];"
              f"[mu][vc]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]")
    ff(*args, "-filter_complex", ";".join(fc), "-map", f"[{last}]", "-map", "[a]", "-t", f"{total:.3f}",
       "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
       "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", out / "ريلز.mp4")
    return "ريلز.mp4", round(total, 1), len(text.split()) / V

def price_data():
    """المكتب الأول بسعر هسه: من MetaTrader، وإذا مسدود من النت."""
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    f = jread(MT5 / "gold_feed.json", {}) or {}
    if not f or time.time() - f.get("gmtTime", 0) > 1200:
        try:
            import web; web.build(); env["GO_SOURCE"] = "web"; os.environ["GO_SOURCE"] = "web"
        except Exception as e:
            log("بوست إضافي", f"MetaTrader مسدود وسعر النت ما اشتغل: {e}")
    r = subprocess.run([sys.executable, "office1.py"], cwd=HERE, env=env, capture_output=True, text=True, encoding="utf-8")
    if r.returncode: raise SystemExit("المكتب الأول ما اشتغل: " + (r.stderr or r.stdout)[-200:])

def used_recently(d):
    """الأنواع اللي انتشرت اليوم وأمس (بالجدول والإضافي) حتى ما نكرر."""
    import office5
    P = jread(office5.OFF5 / "الخطة.json", {}) or {}; X = jread(STATE, {}) or {}
    c = collections.Counter()
    for i, w in ((0, 3), (1, 1)):
        day = str(d - dt.timedelta(days=i))
        for v in list(P.get(day, {}).values()) + list(X.get(day, {}).values()): c[v.get("kind")] += w
    return c

def choose(d, after=None):
    """المكتب الخامس يختار: أقل نوع انستخدم، والإعلان مرة باليوم بالكثير."""
    import office5
    used = used_recently(d); n = office5.gather()
    order = [k for k in KINDS if k not in ("video", "appvid")]
    if n["count"] < 6: order.remove("news")
    if used["robot"] + used["program"] >= 3: order = [k for k in order if k not in ("robot", "program")]
    if after in order: order = order[order.index(after) + 1:] + order[:order.index(after) + 1]
    return min(order, key=lambda k: (used[k], order.index(k))), n

def make_ctx(kind, d, n=None, v=None):
    import office5
    ctx = dict(kind=kind, v=v if v is not None else d.toordinal() + 7 + len((jread(STATE, {}) or {}).get(str(d), {})))
    if kind == "news":
        n = n or office5.gather()
        ctx["news"] = dict({k: n[k] for k in ("count", "sources", "down", "up", "themes")},
                           names=[x for x, _ in collections.Counter(re.sub(r"\s*[-–].*$", "", i["source"]) for i in n["items"]).most_common(6)])
        if not n["themes"]: raise SystemExit("ماكو أخبار كافية هسه")
    if kind == "poll":
        rep = jread(OFF2.parent / "1 - البحث والتحليل" / "report.json")
        ctx["poll"] = office5.make_poll(rep, d); ctx["last"] = office5.last_result()
    if kind == "video":
        import channel
        ctx["video"] = channel.next_video()
    if kind == "appvid":
        ctx["part"] = next_part()
    return ctx

def render(key, ctx, d):
    if ctx["kind"] == "appvid":      # فيديو جاهز: ننسخه ويه غلافه، بدون صور
        part = ctx["part"]; out = folder(key, d)
        if out.exists(): shutil.rmtree(out)
        out.mkdir(parents=True)
        shutil.copy(part["vertical"], out / "فيديو.mp4"); shutil.copy(part["cover"], out / "غلاف.jpg")
        jwrite(out / "post.json", dict(mode="extra", date=str(d), images=[], video="فيديو.mp4", cover="غلاف.jpg", caption=part["caption"],
                                       status="جاهز للنشر", kind="appvid", part=part["n"], title=part["title"]))
        return                       # ينحسب منتشر بس من ينشر (office3.publish)
    import office2, mid, aft
    rep = jread(OFF2.parent / "1 - البحث والتحليل" / "report.json"); k = ctx["kind"]
    chip = f"{CHIP[k]} · {DAYS[d.weekday()]} {d:%d/%m}"; mod = aft if k in ("topic", "robot", "program") else mid
    pages = getattr(mod, "slide_" + k)(rep, d, office2.page, chip, ctx); cap = getattr(mod, "caption_" + k)(rep, d, office2.tail(), ctx)
    out = folder(key, d)
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True)
    imgs = office2.render(pages, out, ["dana_think.png", "dana_phone.png", "dana_cross.png", "dana_thumb.png"])
    jwrite(out / "post.json", dict(mode="extra", date=str(d), images=imgs, caption=cap, status="جاهز للنشر", kind=k, **({"video": ctx["video"]["title"]} if k == "video" else {})))
    if k == "poll":
        import office5
        polls = jread(office5.OFF5 / "الاستطلاعات.json", []) or []
        jwrite(office5.OFF5 / "الاستطلاعات.json", polls + [dict(date=str(d), mode=f"extra", **ctx["poll"])])

def save(key, ctx, d, why):
    X = jread(STATE, {}) or {}; slim = {k: v for k, v in ctx.items() if k in ("kind", "v", "video", "part")}
    if "video" in slim: slim["video"] = {"title": ctx["video"]["title"]}
    if "part" in slim: slim["part"] = {"n": ctx["part"]["n"], "title": ctx["part"]["title"]}
    X.setdefault(str(d), {})[key] = dict(slim, why=why, at=now().strftime("%H:%M")); jwrite(STATE, X)

def last(d):
    X = (jread(STATE, {}) or {}).get(str(d), {})
    for key in sorted(X, reverse=True):
        if not (jread(folder(key, d) / "post.json", {}) or {}).get("fb_post_id"): return key, X[key]
    return None, None

def build(want="auto"):
    d = now().date(); n = None
    if want != "appvid": price_data()      # فيديو الشرح ما يحتاج سعر
    if want == "auto": kind, n = choose(d); why = "المكتب الخامس اختاره: أقل نوع انستخدم اليوم وأمس"
    else: kind = want; why = "إنت اخترته"
    key = now().strftime("%H%M%S"); ctx = make_ctx(kind, d, n)
    render(key, ctx, d); save(key, ctx, d, why); log("بوست إضافي", f"جاهز: {NAMES[kind]} ({why})")
    return key

def change(pick="auto"):
    d = now().date(); key, old = last(d)
    if not key: raise SystemExit("ماكو بوست إضافي جاهز حتى أغيره")
    k = old["kind"]
    if pick != "appvid" and not (pick == "auto" and k == "appvid"): price_data()
    if pick != "auto" and pick in KINDS:
        if k == "video" and old.get("video"):
            import channel; channel.unmark(old["video"]["title"])
        ctx = make_ctx(pick, d, v=old.get("v", d.toordinal()) + 1); old["why"] = "إنت اخترته"
    elif k == "video":
        import channel
        channel.unmark(old["video"]["title"]); ctx = dict(kind="video", video=channel.next_video(skip=[old["video"]["title"]]))
    elif k == "appvid":              # ما نقفز لجزء ثاني حتى ما يتخربط التسلسل: نبدله بنوع ثاني
        price_data(); nk, n = choose(d, after=k)
        if nk == "appvid": nk, n = "topic", None
        ctx = make_ctx(nk, d, n, v=old.get("v", d.toordinal()) + 1)
    else:
        nk, n = choose(d, after=k); ctx = make_ctx(nk, d, n, v=old.get("v", d.toordinal()) + 1)
    render(key, ctx, d); save(key, ctx, d, "إنت اخترته" if pick != "auto" else "المكتب الخامس بدله")
    log("بوست إضافي", f"انبدل إلى: {NAMES[ctx['kind']]}")

def publish():
    d = now().date(); key, old = last(d)
    if not key: raise SystemExit("ماكو بوست إضافي جاهز للنشر")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    for step in (("office3.py", "publish", f"extra-{key}"), ("office3.py", "track")):
        r = subprocess.run([sys.executable, *step], cwd=HERE, env=env, capture_output=True, text=True, encoding="utf-8")
        if r.returncode: raise SystemExit((r.stderr or r.stdout)[-300:])

if __name__ == "__main__":
    a = sys.argv[1:] or ["build"]
    try:
        if a[0] == "build": build(a[1] if len(a) > 1 else "auto")
        elif a[0] == "change": change(a[1] if len(a) > 1 else "auto")
        elif a[0] == "publish": publish()
    except SystemExit as e:
        log("بوست إضافي", f"ما صار: {e}"); sys.exit(1)
    except Exception as e:
        log("بوست إضافي", f"خطأ: {type(e).__name__}: {str(e)[:200]}"); sys.exit(1)
