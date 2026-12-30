# -*- coding: utf-8 -*-
"""المكتب اليومي لشورت يوتيوب / ريلز / تيك توك."""
import os, sys, shutil, subprocess, pathlib, re, html, functools
from datetime import datetime, date
from common import ROOT, OFF2, OFF3, P, CHROME, FONTS, now, jread, jwrite, log, follow, settings, SITE
import common

VIDEOS = pathlib.Path(P("YT_VIDEOS", r"C:\Users\user\alatabi1\Desktop\youtube channal"))
STORE = ROOT / "8 - الشورت اليومي"
STOCK = STORE / "جاهزة"
STATE = STORE / "سجل الشورت.json"
OUTRO = pathlib.Path(P("OUTRO", r"C:\Users\user\alatabi1\Desktop\youtube channal\لمحة نهاية الفيديو\لمحة النهاية 9x16.mp4"))
NOWIN = dict(creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def get_link(folder):
    t = folder / "روابط النشر.txt"
    if t.exists():
        text = t.read_text(encoding="utf-8")
        m = re.search(r"https?://(?:www\.)?youtu\.be/[\w-]+", text)
        if m: return m.group(0)
        m2 = re.search(r"https?://(?:www\.)?youtube\.com/watch\?v=([\w-]+)", text)
        if m2: return f"https://youtu.be/{m2.group(1)}"
    return "https://www.youtube.com/@GoldAnalyzerPro"

def live_link(folder):
    """حلقات المؤشرات القديمة انعادت بالشعار الجديد: رابطها الحالي بقائمة channel.EXTRA."""
    try:
        import channel
        for _t, fd, vid in channel.EXTRA:
            if fd == folder.name: return f"https://youtu.be/{vid}"
    except Exception: pass
    return get_link(folder)

def catalog():
    """1) catalog() -> list of episodes"""
    items = []
    # a) أساسيات التداول
    basics_dir = VIDEOS / "أساسيات التداول"
    if basics_dir.exists():
        def nn_sort(p):
            m = re.match(r"^(\d+)", p.name)
            return int(m.group(1)) if m else 999
        subdirs = sorted([p for p in basics_dir.iterdir() if p.is_dir()], key=nn_sort)
        for f in subdirs:
            mp4s = [p for p in f.glob("*.mp4") if not p.name.startswith("شورت")]
            if not mp4s: continue
            vid = mp4s[0]
            title = re.sub(r"^\d+\s*-\s*", "", f.name).strip()
            items.append(dict(
                id=f.name,
                title=title,
                series="basics",
                video=str(vid),
                folder=str(f),
                link=get_link(f)
            ))

    # b) فيديو شرح *
    if VIDEOS.exists():
        ind_dirs = sorted([p for p in VIDEOS.iterdir() if p.is_dir() and p.name.startswith("فيديو شرح ")], key=lambda p: p.name)
        for f in ind_dirs:
            mp4s = [p for p in f.glob("*.mp4") if not p.name.startswith("شورت")]
            if not mp4s: continue
            chosen = None
            for p in mp4s:
                if "الشعار الجديد" in p.name:
                    chosen = p
                    break
            if not chosen:
                chosen = max(mp4s, key=lambda p: p.stat().st_size)
            title = "شرح " + f.name[len("فيديو شرح "):].strip()
            items.append(dict(
                id=f.name,
                title=title,
                series="indicators",
                video=str(chosen),
                folder=str(f),
                link=live_link(f)
            ))
    return items

def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True, **NOWIN)
    return float(r.stdout.strip())

@functools.lru_cache(maxsize=8)
def pauses(video):
    r = subprocess.run(["ffmpeg", "-i", str(video), "-vn", "-af", "silencedetect=noise=-32dB:d=0.35", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", **NOWIN)
    text = r.stderr or ""
    ends = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", text)]
    return sorted(ends)

def window(video, k):
    d = dur(video)
    p_list = pauses(video)
    fractions = [0.30, 0.55, 0.15, 0.75, 0.42]
    t_target = fractions[k % 5] * d

    valid_pauses = [p for p in p_list if 12 <= p <= d - 70]
    if valid_pauses:
        start = min(valid_pauses, key=lambda p: abs(p - t_target))
    else:
        start = max(12.0, min(t_target, d - 70))

    later_pauses = [p for p in p_list if p > start + 30 and p <= min(start + 45, d - 25)]
    if later_pauses:
        end = later_pauses[0]
    else:
        end = min(start + 40, d - 25)
        if end - start < 30:
            end = min(start + 30, d - 25)
    return round(start, 2), round(end, 2)

def render(ep, k, out_dir, variant="A"):
    """3) render(ep, k, out_dir, variant="A") -> Path of فيديو.mp4"""
    out_dir = pathlib.Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    src = out_dir / "_src"
    src.mkdir(exist_ok=True)

    if FONTS.exists():
        for f in FONTS.glob("*.woff2"):
            shutil.copy2(f, src / f.name)

    sub_text = "من سلسلة أساسيات التداول" if ep["series"] == "basics" else "شرح المؤشرات والاستراتيجيات"
    
    if variant == "B":
        html_content = f"""<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
<meta charset="utf-8">
<style>
@font-face {{
  font-family: 'Cairo';
  src: url('cairo1.woff2') format('woff2');
  font-weight: 100 900;
  font-style: normal;
}}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
  width: 1080px;
  height: 1920px;
  background: linear-gradient(to bottom, #f5c75b 540px, #0b0f17 540px);
  font-family: 'Cairo', sans-serif;
  color: #fff;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: space-between;
  padding: 80px 60px;
  overflow: hidden;
  position: relative;
}}
.top {{
  height: 520px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  width: 100%;
}}
.chip {{
  font-size: 34px;
  font-weight: 800;
  color: #1c1200;
  margin-bottom: 20px;
}}
.title {{
  font-size: 78px;
  font-weight: 900;
  line-height: 1.25;
  color: #1c1200;
  max-width: 960px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}}
.middle-box {{
  width: 1080px;
  height: 624px;
  position: absolute;
  top: 552px;
  left: 0;
  border-top: 8px solid #f5c75b;
  border-bottom: 8px solid #f5c75b;
}}
.bottom {{
  height: 600px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  width: 100%;
  margin-top: auto;
}}
.b1 {{
  font-size: 50px;
  font-weight: 900;
  color: #ffffff;
  margin-bottom: 16px;
}}
.b2 {{
  font-size: 40px;
  font-weight: 900;
  color: #f5c75b;
  margin-bottom: 14px;
}}
.b3 {{
  font-size: 32px;
  font-weight: 600;
  color: #94a3b8;
}}
</style>
</head>
<body>
<div class="top">
  <div class="chip">⏱ بأقل من دقيقة</div>
  <div class="title">{html.escape(ep['title'])}</div>
</div>
<div class="middle-box"></div>
<div class="bottom">
  <div class="b1">تابعنا حتى ما يفوتك درس 👇</div>
  <div class="b2" dir="ltr">@GoldAnalyzerPro</div>
  <div class="b3">الحلقة كاملة على يوتيوب</div>
</div>
</body>
</html>
"""
    else:
        html_content = f"""<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
<meta charset="utf-8">
<style>
@font-face {{
  font-family: 'Cairo';
  src: url('cairo1.woff2') format('woff2');
  font-weight: 100 900;
  font-style: normal;
}}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
  width: 1080px;
  height: 1920px;
  background: linear-gradient(135deg, #0b0f17 0%, #17130a 100%);
  font-family: 'Cairo', sans-serif;
  color: #fff;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: space-between;
  padding: 80px 60px;
  overflow: hidden;
  position: relative;
}}
.top {{
  height: 520px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  width: 100%;
}}
.chip {{
  background: rgba(245, 199, 91, 0.15);
  color: #f5c75b;
  border: 2px solid #f5c75b;
  padding: 8px 30px;
  border-radius: 40px;
  font-size: 32px;
  font-weight: 800;
  margin-bottom: 24px;
}}
.title {{
  font-size: 72px;
  font-weight: 900;
  line-height: 1.25;
  color: #ffffff;
  max-width: 960px;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  margin-bottom: 20px;
}}
.subtitle {{
  font-size: 34px;
  font-weight: 600;
  color: #94a3b8;
}}
.middle-box {{
  width: 1080px;
  height: 624px;
  position: absolute;
  top: 552px;
  left: 0;
  border-top: 8px solid #f5c75b;
  border-bottom: 8px solid #f5c75b;
}}
.bottom {{
  height: 600px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  width: 100%;
  margin-top: auto;
}}
.b1 {{
  font-size: 46px;
  font-weight: 800;
  color: #ffffff;
  margin-bottom: 16px;
}}
.b2 {{
  font-size: 40px;
  font-weight: 900;
  color: #f5c75b;
  margin-bottom: 14px;
}}
.b3 {{
  font-size: 30px;
  font-weight: 600;
  color: #94a3b8;
}}
</style>
</head>
<body>
<div class="top">
  <div class="chip">درس من قناتنا</div>
  <div class="title">{html.escape(ep['title'])}</div>
  <div class="subtitle">{sub_text}</div>
</div>
<div class="middle-box"></div>
<div class="bottom">
  <div class="b1">الحلقة كاملة على قناتنا باليوتيوب</div>
  <div class="b2" dir="ltr">@GoldAnalyzerPro</div>
  <div class="b3">اشترك وفعّل الجرس 🔔</div>
</div>
</body>
</html>
"""

    hp = src / "frame.html"
    hp.write_text(html_content, encoding="utf-8")
    png = src / "frame.png"
    subprocess.run([
        CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
        "--force-device-scale-factor=1", "--window-size=1080,1920",
        "--virtual-time-budget=4000", f"--screenshot={png}", hp.as_uri()
    ], check=True, capture_output=True, timeout=120, **NOWIN)

    start, end = window(str(ep["video"]), k)
    seg_dur = end - start
    outro_dur = dur(OUTRO)
    total_dur = seg_dur + outro_dur - 0.4

    out_mp4 = out_dir / "فيديو.mp4"

    fc = (
        f"[1:v]scale=1080:608,setsar=1,fade=t=in:st=0:d=0.3[vid];"
        f"[0:v]scale=1080:1920,fps=30[bg];"
        f"[bg][vid]overlay=0:560:shortest=1,setsar=1,format=yuv420p,fps=30,trim=duration={seg_dur}[v1];"
        f"[2:v]scale=1080:1920,fps=30,setsar=1,format=yuv420p[v2];"
        f"[v1][v2]xfade=transition=fade:duration=0.4:offset={seg_dur - 0.4}[v_out];"
        f"[1:a]afade=t=in:st=0:d=0.2,afade=t=out:st={seg_dur - 0.6:.3f}:d=0.6,apad=whole_dur={total_dur:.3f},"
        f"loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,aformat=channel_layouts=stereo[a_out]"
    )

    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-loop", "1", "-framerate", "30", "-i", str(png),
        "-ss", str(start), "-to", str(end), "-i", str(ep["video"]),
        "-i", str(OUTRO),
        "-filter_complex", fc,
        "-map", "[v_out]", "-map", "[a_out]",
        "-t", f"{total_dur:.3f}",
        "-c:v", "libx264", "-profile:v", "high", "-pix_fmt", "yuv420p",
        "-r", "30", "-crf", "21", "-g", "60",
        "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
        "-movflags", "+faststart",
        str(out_mp4)
    ]

    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", **NOWIN)
    if res.returncode != 0:
        err_text = (res.stderr or res.stdout or "")[-300:]
        raise SystemExit(f"ffmpeg error: {err_text}")

    return out_mp4

def caption(ep):
    """4) caption(ep) -> str"""
    txt = f"""🎬 {ep['title']} | مقطع من درسنا

لو عجبك المقطع، الحلقة كاملة على يوتيوب 👇
{ep['link']}

📊 برنامج محلل الذهب: {SITE}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

#الذهب #تداول_الذهب #محلل_الذهب"""
    return follow(txt)

def get_unpublished_stock_count():
    if not STOCK.exists(): return 0
    count = 0
    for d in STOCK.iterdir():
        if d.is_dir() and not d.name.startswith("_"):
            pj = jread(d / "post.json", {})
            if pj and not pj.get("fb_post_id"):
                count += 1
    return count

def ab_stats():
    """3) ab_stats() -> dict"""
    res = {
        "A": {"posts": 0, "views": 0, "mean": 0},
        "B": {"posts": 0, "views": 0, "mean": 0},
        "winner": None
    }
    track_data = jread(OFF3 / "آخر متابعة.json", {}) or {}
    posts_track = track_data.get("posts", [])
    views_map = {}
    for r in posts_track:
        rid = r.get("id")
        if rid:
            v = r.get("views")
            views_map[str(rid)] = int(v) if v is not None else 0

    current_dt = now().replace(tzinfo=None)
    post_paths = list(OFF2.glob("*/شورت/يومي/post.json"))
    if not post_paths and OFF2.exists():
        post_paths = list(OFF2.rglob("*/شورت/يومي/post.json"))

    data_by_var = {"A": {"posts": [], "views": []}, "B": {"posts": [], "views": []}}

    for p in post_paths:
        pj = jread(p, {})
        if not pj: continue
        var = pj.get("variant")
        fb_id = pj.get("fb_post_id")
        pub_str = pj.get("published_at")
        if var not in ("A", "B") or not fb_id or not pub_str:
            continue
        try:
            pub_dt = datetime.strptime(str(pub_str).strip(), "%Y-%m-%d %H:%M")
        except Exception:
            continue
        if (current_dt - pub_dt).total_seconds() < 86400:
            continue

        views = views_map.get(str(fb_id), 0)
        data_by_var[var]["posts"].append(1)
        data_by_var[var]["views"].append(views)

    for var in ["A", "B"]:
        p_count = len(data_by_var[var]["posts"])
        total_views = sum(data_by_var[var]["views"])
        mean_views = (total_views / p_count) if p_count > 0 else 0
        res[var] = {
            "posts": p_count,
            "views": total_views,
            "mean": mean_views
        }

    if res["A"]["posts"] >= 4 and res["B"]["posts"] >= 4:
        if res["A"]["mean"] > res["B"]["mean"]:
            res["winner"] = "A"
        elif res["B"]["mean"] > res["A"]["mean"]:
            res["winner"] = "B"
        else:
            res["winner"] = "A"
    else:
        res["winner"] = None

    return res

def pick_variant(state):
    """2) pick_variant(state) -> "A" or "B" """
    if "ab" not in state or not isinstance(state["ab"], dict):
        state["ab"] = {"A": {"n": 0}, "B": {"n": 0}, "count": 0}
    for var in ["A", "B"]:
        if var not in state["ab"] or not isinstance(state["ab"][var], dict):
            state["ab"][var] = {"n": 0}
        elif "n" not in state["ab"][var]:
            state["ab"][var]["n"] = 0
    if "count" not in state["ab"]:
        state["ab"]["count"] = 0

    stats = ab_stats()
    if stats["A"]["posts"] < 4 or stats["B"]["posts"] < 4:
        n_a = state["ab"]["A"]["n"]
        n_b = state["ab"]["B"]["n"]
        v = "B" if n_b < n_a else "A"
    else:
        winner = stats["winner"] or "A"
        other = "B" if winner == "A" else "A"
        if state["ab"]["count"] % 5 == 4:
            v = other
        else:
            v = winner

    state["ab"][v]["n"] += 1
    state["ab"]["count"] += 1
    return v

def stock(n=3):
    """5) stock(n=3): keep STOCK filled"""
    STOCK.mkdir(parents=True, exist_ok=True)
    cat = catalog()
    if not cat:
        raise SystemExit("ماكو حلقات بالقatalog لإنشاء الشورتات")
    state = jread(STATE, {"next": 1, "uses": {}, "done": []})
    if "next" not in state: state["next"] = 1
    if "uses" not in state: state["uses"] = {}

    while get_unpublished_stock_count() < n:
        uses = state["uses"]
        ep = min(cat, key=lambda e: (uses.get(e["id"], 0), cat.index(e)))
        k = uses.get(ep["id"], 0)
        s, e_time = window(str(ep["video"]), k)

        n_idx = state["next"]
        folder_name = f"{n_idx:03d} - {ep['title']}"
        folder = STOCK / folder_name

        tmp = STOCK / f"_{n_idx:03d}.tmp"; shutil.rmtree(tmp, ignore_errors=True)
        v = pick_variant(state)
        render(ep, k, tmp, variant=v)                     # نسوي بمجلد مؤقت، وإذا نجح بس نسميه، حتى الفاشل ما ينحسب
        shutil.rmtree(tmp / "_src", ignore_errors=True)

        cap = caption(ep)
        post_data = dict(
            mode="short",
            kind="short",
            video="فيديو.mp4",
            caption=cap,
            title=ep["title"],
            episode=ep["id"],
            k=k,
            start=s,
            end=e_time,
            variant=v,
            status="جاهز للنشر"
        )
        jwrite(tmp / "post.json", post_data)
        tmp.rename(folder)

        uses[ep["id"]] = k + 1
        state["next"] = n_idx + 1
        jwrite(STATE, state)

    print(f"Stock filled: {n} short(s) ready.")

def today(sub="يومي"):
    """6) today(): prepare today's post (no publishing)"""
    raise SystemExit("الشورتات المخزونة مقصوصة من حلقات عبدالله، وملغية بأمر المستخدم (30/12/2026)")
    d = now().date()
    target = OFF2 / str(d) / "شورت" / sub
    if (target / "post.json").exists():
        return "short-" + sub

    STOCK.mkdir(parents=True, exist_ok=True)
    ready = lambda: sorted([p for p in STOCK.iterdir() if p.is_dir() and not p.name.startswith("_") and (p / "post.json").exists()], key=lambda p: p.name)
    stock_folders = ready()
    if not stock_folders:
        stock(1)
        stock_folders = ready()
    if not stock_folders:
        raise SystemExit("ماكو شورتات جاهزة في الـ STOCK")

    oldest = stock_folders[0]
    target.mkdir(parents=True, exist_ok=True)

    if (oldest / "فيديو.mp4").exists():
        shutil.copy2(oldest / "فيديو.mp4", target / "فيديو.mp4")
    pj = jread(oldest / "post.json", {})
    pj["date"] = str(d)
    jwrite(target / "post.json", pj)

    state = jread(STATE, {"next": 1, "uses": {}, "done": []})
    if "done" not in state: state["done"] = []
    state["done"].append(dict(
        date=str(d),
        title=pj.get("title"),
        episode=pj.get("episode"),
        k=pj.get("k", 0),
        variant=pj.get("variant", "A")
    ))
    jwrite(STATE, state)

    shutil.rmtree(oldest)
    return "short-" + sub

def main():
    """7) CLI"""
    args = sys.argv[1:]
    cmd = args[0] if args else "help"
    if cmd == "stock":
        n = int(args[1]) if len(args) > 1 else 3
        stock(n)
        print(f"Stock {n} completed.")
    elif cmd == "prepare":
        m = today()
        print(m)
    elif cmd == "run":
        st = settings()
        short_cfg = st.get("short", {})
        if not short_cfg.get("on", True):
            log("الشورت اليومي", "معطل من الإعدادات")
            return
        try:
            mode = today()
            if st.get("auto_publish", True):
                import office3
                office3.publish(mode)
            stock(3)
        except Exception as e:
            log("الشورت اليومي", f"خطأ: {e}")
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)
    elif cmd == "list":
        cat = catalog()
        state = jread(STATE, {"uses": {}})
        uses = state.get("uses", {})
        for ep in cat:
            u = uses.get(ep["id"], 0)
            print(f"[{u}] {ep['series']} - {ep['title']} (id: {ep['id']})")
    elif cmd == "ab":
        stats = ab_stats()
        import json
        print(json.dumps(stats, ensure_ascii=False, indent=1))
    else:
        print("Usage: py shortd.py [stock|prepare|run|list|ab]")

if __name__ == "__main__":
    main()
