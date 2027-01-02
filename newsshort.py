import sys
import os
import re
import json
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

from common import ROOT, OFF2, P, jread, jwrite, log, now, settings
import office3
import tt
import pricereel
import phrases

STATE = ROOT / "3 - النشر والمتابعة" / "شورتات أخبار اليوتيوب.json"

def cfg():
    d = {
        "on": False,
        "morning": "09:40",
        "evening": "21:40",
        "live_max": 2,
        "quiet_from": 23,
        "quiet_to": 8,
        "voice": True
    }
    s = settings().get("yt_news") or {}
    d.update(s)
    return d

def load_state():
    if STATE.exists():
        try:
            return jread(STATE)
        except Exception:
            pass
    return {"days": {}}

def save_state(st):
    days = st.get("days", {})
    if len(days) > 14:
        sorted_keys = sorted(days.keys())
        for k in sorted_keys[:-14]:
            del days[k]
    jwrite(STATE, st)

def is_published(post):
    if not post:
        return False
    if post.get("fb_post_id") or post.get("tg_message_id"):
        return True
    status = post.get("status", "")
    if status and status.startswith("منشور"):
        return True
    return False

def get_post_time(folder, post):
    pub_at = post.get("published_at")
    if pub_at:
        try:
            return datetime.strptime(pub_at, "%Y-%m-%d %H:%M")
        except Exception:
            pass
    try:
        return datetime.fromtimestamp(folder.stat().st_mtime)
    except Exception:
        return now()

def clean_text(text):
    if not text:
        return ""
    # remove URLs
    text = re.sub(r'https?://\S+|t\.me/\S+', '', text)
    # remove hashtags
    text = re.sub(r'#\S+', '', text)
    # remove emojis
    emoji_pattern = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d\u2B00-\u2BFF\u2300-\u23FF]")      # الإيموجي بس، بدون ما يمس الأرقام والحروف
    text = emoji_pattern.sub(r'', text)
    
    # replace $ by دولار
    text = text.replace('$', ' دولار')
    
    # round prices to whole numbers
    def round_num(match):
        num_str = match.group(0).replace(',', '')
        try:
            val = float(num_str)
            return str(int(round(val))) if abs(val) >= 100 else match.group(0)      # الأسعار بس تتدور، النسب تبقى
        except Exception:
            return match.group(0)
    
    text = re.sub(r'\b\d{1,3}(?:,\d{3})*(?:\.\d+)?\b', round_num, text)
    return text.strip()

def script(kind, post):
    caption = post.get("caption", "")
    lines = caption.splitlines()
    informative = []
    for line in lines[1:]:      # السطر الأول عنوان وتاريخ
        cleaned = re.sub(r"\s*\([^)]*\)", "", clean_text(line)).strip()      # الأقواس (نسب وتفاصيل) ما تنكرا
        if not cleaned or re.search(r"\d+/\d+/\d+", cleaned):
            continue
        has_num = bool(re.search(r'\d', cleaned))
        has_keyword = any(k in cleaned for k in ["الاتجاه", "توقع", "صح", "غلط"])
        if has_num or has_keyword:
            informative.append(cleaned)
        if len(informative) >= 3:
            break
            
    if len(informative) < 2:
        for line in lines[1:]:
            cleaned = clean_text(line)
            if cleaned and cleaned not in informative:
                informative.append(cleaned)
            if len(informative) >= 3:
                break

    body_lines = informative[:3]

    if kind == "morning":
        first = "صباح الخير، هذا تحليل الذهب لليوم."
    elif kind == "evening":
        first = "هاي نتيجة توقع الصبح."
    else:
        first = None

    last = "مع دانة خليك ويانا."

    parts = []
    if first:
        parts.append(first)
    parts.extend(body_lines)
    parts.append(last)

    return "\n<short pause>\n".join(parts)

def generate_tts(text, kit):
    tts_script = P("GEMINI_TTS", str(Path.home()/".claude/skills/gemini-tts/scripts/gemini_tts.py"))
    if not Path(tts_script).exists():
        return None
    txt_path = kit / "script.txt"
    txt_path.write_text(text, encoding="utf-8")
    wav_path = kit / "voice.wav"
    style = "warm, lively, clear studio voice, brisk natural pace, very clear on numbers"
    cmd = [
        sys.executable, tts_script, "say",
        "--file", str(txt_path),
        "--voice", "Sulafat",
        "--style", style,
        "--out", str(wav_path)
    ]
    try:
        subprocess.run(cmd, capture_output=True, timeout=240, check=True)
        if wav_path.exists() and wav_path.stat().st_size > 1000:
            return wav_path
    except Exception as e:
        log("المكتب 3", f"خطأ توليد الصوت الشورت: {e}")
    return None

def get_audio_duration(wav_path):
    try:
        res = subprocess.run([
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(wav_path)
        ], capture_output=True, text=True, check=True, timeout=10)
        return float(res.stdout.strip())
    except Exception:
        return 0.0

def frame(kit, img_path, hook, sub, pose, out_png):
    assets_dir = kit / "assets"
    font1 = (assets_dir / "cairo1.woff2").absolute().as_uri()
    font3 = (assets_dir / "cairo3.woff2").absolute().as_uri()
    logo_uri = (assets_dir / "brand_logo.png").absolute().as_uri()
    img_uri = Path(img_path).absolute().as_uri()
    
    pose_img_tag = ""
    if pose:
        pose_path = assets_dir / pose
        if pose_path.exists():
            pose_uri = pose_path.absolute().as_uri()
            pose_img_tag = f'<img src="{pose_uri}" class="pose-img">'

    sub_left = 450 if pose_img_tag else 60
    html = f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<style>
@font-face {{
  font-family: 'Cairo';
  src: url('{font1}') format('woff2'), url('{font3}') format('woff2');
  font-weight: 400 900;
}}
* {{
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}}
body {{
  width: 1080px;
  height: 1920px;
  background: linear-gradient(135deg, #0b1530 0%, #050a18 100%);
  font-family: 'Cairo', sans-serif;
  color: #ffffff;
  position: relative;
  overflow: hidden;
}}
.brand-row {{
  position: absolute;
  top: 40px;
  left: 0;
  right: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 16px;
}}
.brand-logo {{
  width: 64px;
  height: 64px;
  object-fit: contain;
}}
.brand-name {{
  font-size: 38px;
  font-weight: 700;
  color: #f5c542;
}}
.hook-container {{
  position: absolute;
  top: 150px;
  left: 60px;
  right: 60px;
  text-align: center;
  background: rgba(11, 21, 48, 0.85);
  border: 3px solid #f5c542;
  border-radius: 20px;
  padding: 24px 32px;
  box-shadow: 0 10px 30px rgba(0,0,0,0.5);
}}
.hook-text {{
  font-size: 64px;
  font-weight: 900;
  color: #f5c542;
  line-height: 1.2;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}}
.main-img-container {{
  position: absolute;
  top: 360px;
  left: 40px;
  width: 1000px;
  height: 1020px;
  display: flex;
  justify-content: center;
  align-items: center;
}}
.main-img {{
  max-width: 1000px;
  max-height: 1020px;
  object-fit: contain;
  border-radius: 24px;
  box-shadow: 0 15px 40px rgba(0,0,0,0.6), 0 0 20px rgba(245, 197, 66, 0.2);
  border: 2px solid rgba(245, 197, 66, 0.3);
}}
.sub-container {{
  position: absolute;
  top: 1410px;
  left: {sub_left}px;
  right: 60px;
  text-align: center;
}}
.sub-text {{
  font-size: 40px;
  font-weight: 600;
  color: #ffffff;
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  text-shadow: 0 2px 8px rgba(0,0,0,0.8);
}}
.pose-img {{
  position: absolute;
  bottom: 118px;
  left: 30px;
  height: 430px;
  object-fit: contain;
  z-index: 10;
}}
.bottom-band {{
  position: absolute;
  bottom: 40px;
  left: 0;
  right: 0;
  text-align: center;
  font-size: 34px;
  font-weight: 600;
  color: #ffffff;
  background: rgba(5, 10, 24, 0.9);
  padding: 16px;
  border-top: 2px solid rgba(245, 197, 66, 0.3);
  border-bottom: 2px solid rgba(245, 197, 66, 0.3);
}}
</style>
</head>
<body>
  <div class="brand-row">
    <img src="{logo_uri}" class="brand-logo">
    <div class="brand-name">محلل الذهب</div>
  </div>
  
  <div class="hook-container">
    <div class="hook-text">{hook}</div>
  </div>
  
  <div class="main-img-container">
    <img src="{img_uri}" class="main-img">
  </div>
  
  <div class="sub-container">
    <div class="sub-text">{sub}</div>
  </div>
  
  {pose_img_tag}
  
  <div class="bottom-band">
    قناتنا بالتلكرام: <bdi>t.me/goldanalyzerpro</bdi>
  </div>
</body>
</html>
"""
    html_path = kit / "temp_frame.html"
    html_path.write_text(html, encoding="utf-8")
    
    chrome = P("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe")
    cmd = [
        chrome,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        "--window-size=1080,1920",
        "--virtual-time-budget=3000",
        "--allow-file-access-from-files",
        f"--screenshot={out_png}",
        html_path.absolute().as_uri()
    ]
    try:
        subprocess.run(cmd, capture_output=True, timeout=60, check=True)
    except Exception as e:
        log("المكتب 3", f"خطأ لقطة الشاشة الشورت: {e}")
        raise

def video(frames, durs, audio_wav_or_None, out_mp4, kit):
    assets_dir = kit / "assets"
    music_path = assets_dir / "music.mp3"
    
    n = len(frames)
    durs = [d + (0.4 if i < n - 1 else 0) for i, d in enumerate(durs)]      # كل انتقال ياكل 0.4 ثانية
    total_dur = sum(durs) - 0.4 * (n - 1)
    
    cmd = ["ffmpeg", "-y"]
    for i, f in enumerate(frames):
        cmd.extend(["-i", str(f)])      # صورة وحدة، والزوم يولّد فريمات المدة
        
    has_voice = audio_wav_or_None is not None and Path(audio_wav_or_None).exists()
    if has_voice:
        cmd.extend(["-i", str(audio_wav_or_None)])
    has_music = music_path.exists()
    if has_music:
        cmd.extend(["-i", str(music_path)])
        
    filter_parts = []
    for i in range(n):
        d = durs[i]
        fps = 30
        frames_count = int(round(d * fps))
        zp = f"[{i}:v]scale=2160:3840,zoompan=z='min(zoom+0.0008,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames_count}:s=1080x1920:fps=30,setsar=1[v{i}]"
        filter_parts.append(zp)
        
    current_v = "v0"
    cum_time = durs[0]
    for i in range(1, n):
        dur_i = durs[i]
        xfade_offset = max(0, cum_time - 0.4)
        next_v = f"vx{i}"
        filter_parts.append(f"[{current_v}][v{i}]xfade=transition=fade:duration=0.4:offset={xfade_offset:.2f}[{next_v}]")
        current_v = next_v
        cum_time += dur_i - 0.4
        
    final_video_label = "v_final"
    filter_parts.append(f"[{current_v}]fade=t=out:st={max(0, total_dur - 0.5):.2f}:d=0.5[{final_video_label}]")
    
    music_idx = n + 1 if has_voice else n
    
    if has_voice and has_music:
        filter_parts.append(f"[{n}:a]volume=1.0[a_voice]")
        filter_parts.append(f"[{music_idx}:a]aloop=loop=-1:size=2000000000,volume=0.12[a_music]")
        filter_parts.append(f"[a_voice][a_music]amix=inputs=2:duration=first[a_mixed]")
        filter_parts.append(f"[a_mixed]afade=t=out:st={max(0, total_dur - 0.5):.2f}:d=0.5[a_final]")
    elif has_voice:
        filter_parts.append(f"[{n}:a]volume=1.0[a_v]")
        filter_parts.append(f"[a_v]afade=t=out:st={max(0, total_dur - 0.5):.2f}:d=0.5[a_final]")
    elif has_music:
        filter_parts.append(f"[{music_idx}:a]aloop=loop=-1:size=2000000000,volume=0.35[a_m]")
        filter_parts.append(f"[a_m]afade=t=out:st={max(0, total_dur - 0.5):.2f}:d=0.5[a_final]")

    filter_complex = ";".join(filter_parts)
    cmd.extend(["-filter_complex", filter_complex, "-map", f"[{final_video_label}]"])
    if has_voice or has_music:
        cmd.extend(["-map", "[a_final]"])
    cmd.extend([
        "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-t", str(total_dur),
        "-movflags", "+faststart",
        str(out_mp4)
    ])
    
    try:
        subprocess.run(cmd, capture_output=True, timeout=300, check=True)
    except Exception as e:
        log("المكتب 3", f"خطأ رندر الفيديو الشورت: {e}")
        raise
        
    if not out_mp4.exists() or out_mp4.stat().st_size < 100000:
        raise RuntimeError("فشل إنشاء فيديو الشورت أو حجمه صغير جداً")

def get_live_candidates(day):
    day_str = day.strftime("%Y-%m-%d")
    candidates = []
    
    alerts_dir = OFF2 / day_str / "تنبيهات"
    if alerts_dir.exists():
        for sub in alerts_dir.iterdir():
            if sub.is_dir():
                pj = sub / "post.json"
                if pj.exists():
                    try:
                        post = jread(pj)
                        kind = post.get("kind")
                        if kind in ("move", "econ", "news"):
                            if is_published(post):
                                ptime = get_post_time(sub, post)
                                if now() - ptime <= timedelta(minutes=90):
                                    priority = 1 if kind == "move" else (2 if kind == "econ" else 3)
                                    candidates.append((priority, ptime, sub, post))
                    except Exception:
                        pass

    tg_dir = OFF2 / day_str / "تلكرام"
    if tg_dir.exists():
        for sub in tg_dir.iterdir():
            if sub.is_dir():
                pj = sub / "post.json"
                if pj.exists():
                    try:
                        post = jread(pj)
                        if post.get("kind") == "tgnews":
                            caption = post.get("caption", "")
                            first_line = caption.splitlines()[0] if caption else ""
                            if "الذهب" in first_line:
                                if is_published(post):
                                    ptime = get_post_time(sub, post)
                                    if now() - ptime <= timedelta(minutes=90):
                                        candidates.append((4, ptime, sub, post))
                    except Exception:
                        pass

    candidates.sort(key=lambda x: (x[0], -x[1].timestamp()))
    return [(c[2], c[3]) for c in candidates]

def find_newest_source(source_type):
    d = now().date()
    for i in range(20):
        day_obj = d - timedelta(days=i)
        day_str = day_obj.strftime("%Y-%m-%d")
        if source_type in ("morning", "evening"):
            sub_name = "صباح" if source_type == "morning" else "مساء"
            p_dir = OFF2 / day_str / sub_name
            pj = p_dir / "post.json"
            if p_dir.exists() and pj.exists():
                try:
                    post = jread(pj)
                    if is_published(post):
                        return p_dir, post, day_obj
                except Exception:
                    pass
        elif source_type == "live":
            cands = []
            live_dir = OFF2 / day_str / "تنبيهات"
            tg_dir = OFF2 / day_str / "تلكرام"
            for d_path in [live_dir, tg_dir]:
                if d_path.exists():
                    for sub in d_path.iterdir():
                        if sub.is_dir():
                            pj = sub / "post.json"
                            if pj.exists():
                                try:
                                    post = jread(pj)
                                    if is_published(post):
                                        kind = post.get("kind")
                                        if kind in ("move", "econ", "news") or (kind == "tgnews" and "الذهب" in (post.get("caption", "").splitlines()[0] if post.get("caption") else "")):
                                            prio = 1 if kind == "move" else (2 if kind == "econ" else (3 if kind == "news" else 4))
                                            ptime = get_post_time(sub, post)
                                            cands.append((prio, ptime, sub, post))
                                except Exception:
                                    pass
            if cands:
                cands.sort(key=lambda x: (x[0], -x[1].timestamp()))
                best = cands[0]
                return best[2], best[3], day_obj
    return None, None, None

def build(kind, src_folder, post, day, publish=True, out_dir=None):
    name = kind + ("-" + src_folder.name if kind == "live" else "")
    mode = "short-يوتيوب-" + name
    if out_dir is None:
        folder = office3.post_dir(mode, day)
    else:
        folder = Path(out_dir) / kind
    folder.mkdir(parents=True, exist_ok=True)
    
    kit = pricereel.work()
    
    if kind == "morning":
        hook = "تحليل الذهب الصباحي"
        pose = "dana_point.png"
    elif kind == "evening":
        hook = "صدق توقع الصبح؟"
        pose = "dana_think.png"
    else:
        caption = post.get("caption", "")
        first_line = (caption.splitlines()[0] if caption else "تنبيه ذهب").split("|")[0]
        if "،" in first_line and len(first_line.split("،")[0]) >= 8: first_line = first_line.split("،")[0]      # العنوان: أول جملة بس
        cleaned_first = clean_text(first_line)
        if len(cleaned_first) > 40:
            words = cleaned_first.split()
            short_w = []
            char_count = 0
            for w in words:
                if char_count + len(w) + 1 > 40:
                    break
                short_w.append(w)
                char_count += len(w) + 1
            hook = " ".join(short_w) if short_w else cleaned_first[:40]
        else:
            hook = cleaned_first
        pose = None

    caption = post.get("caption", "")
    lines = caption.splitlines()
    sub_line = ""
    inf_lines = []
    for line in lines[1:]:      # السطر الأول عنوان البوست
        cl = clean_text(line).split("|")[0].strip(" -·:")
        if cl and cl != hook and len(cl) >= 12 and not re.search(r"\d+/\d+/\d+", cl) and "http" not in line and not line.startswith(("⚠️", "📢")):
            inf_lines.append(cl)
    if inf_lines:
        sub_line = inf_lines[0]
        if len(sub_line) > 80:
            words = sub_line.split()
            sw = []
            cc = 0
            for w in words:
                if cc + len(w) + 1 > 80:
                    break
                sw.append(w)
                cc += len(w) + 1
            sub_line = " ".join(sw) if sw else sub_line[:80]
    else:
        sub_line = "تابع آخر تحديثات أسعار الذهب والتحليلات اليومية."

    img_names = post.get("images", [])
    selected_images = []
    for img_name in img_names:
        img_path = src_folder / img_name
        if img_path.exists():
            selected_images.append(img_path)
    if not selected_images:
        for f in src_folder.glob("*.png"):
            selected_images.append(f)
    if not selected_images:
        logo_path = kit / "assets" / "brand_logo.png"
        if logo_path.exists():
            selected_images.append(logo_path)
            
    selected_images = selected_images[:4]
    if not selected_images:
        raise RuntimeError("لا توجد صور كافية لإنشاء الشورت")

    voice_wav = None
    voice_dur = 0.0
    c = cfg()
    if kind in ("morning", "evening") and c.get("voice", True):
        scr_text = script(kind, post)
        voice_wav = generate_tts(scr_text, kit)
        if voice_wav:
            voice_dur = get_audio_duration(voice_wav)

    frames_png = []
    for i, img_path in enumerate(selected_images):
        p_png = kit / f"frame_{i}.png"
        frame(kit, img_path, hook, sub_line, pose, p_png)
        frames_png.append(p_png)

    n_img = len(frames_png)
    if voice_wav and voice_dur > 0:
        total_dur = max(voice_dur + 0.8, n_img * 2.5)
        dur_per_frame = total_dur / n_img
        durs = [dur_per_frame] * n_img
    else:
        total_dur = 9.0
        dur_per_frame = total_dur / n_img
        durs = [dur_per_frame] * n_img

    out_mp4 = folder / "فيديو.mp4"
    video(frames_png, durs, voice_wav, out_mp4, kit)

    end_phrase = phrases.pick("price" if kind != "live" else "news", "end")
    post_data = {
        "mode": mode,
        "kind": "ytnews",
        "video": "فيديو.mp4",
        "yt_only": True,
        "title": hook,
        "yt_title": (hook + " " + f"{day.day}/{day.month}")[:90],
        "caption": f"{hook}\n\n{sub_line}\n\n{end_phrase}\n\n⚠️ معلومة، مو توصية شراء أو بيع.",
        "source": str(src_folder),
        "created": now().isoformat()
    }
    jwrite(folder / "post.json", post_data)

    if publish:
        tt.publish_yt(mode, day)
        log("المكتب 3", f"شورت أخبار يوتيوب {name} انتشر")

    return folder

def run():
    c = cfg()
    if not c.get("on", False):
        return
    day = now().date()
    day_str = day.strftime("%Y-%m-%d")
    t_str = now().strftime("%H:%M")
    hour = now().hour
    
    st = load_state()
    if "days" not in st:
        st["days"] = {}
    if day_str not in st["days"]:
        st["days"][day_str] = {"morning": None, "evening": None, "live": []}
        
    day_st = st["days"][day_str]
    
    if t_str >= c["morning"] and day_st.get("morning") is None:
        m_dir = OFF2 / day_str / "صباح"
        pj = m_dir / "post.json"
        if m_dir.exists() and pj.exists():
            try:
                post = jread(pj)
                if is_published(post):
                    try:
                        build("morning", m_dir, post, day, publish=True)
                        day_st["morning"] = "short-يوتيوب-morning"
                    except Exception as e:
                        log("المكتب 3", f"فشل شورت صباح: {e}")
                        day_st["morning"] = "فشل"
                    save_state(st)
                    return
            except Exception as e:
                log("المكتب 3", f"خطأ قراءة صباح: {e}")

    if t_str >= c["evening"] and day_st.get("evening") is None:
        e_dir = OFF2 / day_str / "مساء"
        pj = e_dir / "post.json"
        if e_dir.exists() and pj.exists():
            try:
                post = jread(pj)
                if is_published(post):
                    try:
                        build("evening", e_dir, post, day, publish=True)
                        day_st["evening"] = "short-يوتيوب-evening"
                    except Exception as e:
                        log("المكتب 3", f"فشل شورت مساء: {e}")
                        day_st["evening"] = "فشل"
                    save_state(st)
                    return
            except Exception as e:
                log("المكتب 3", f"خطأ قراءة مساء: {e}")

    quiet_from = c.get("quiet_from", 23)
    quiet_to = c.get("quiet_to", 8)
    in_quiet = (hour >= quiet_from or hour < quiet_to)
    
    if not in_quiet and len(day_st.get("live", [])) < c.get("live_max", 2):
        cands = get_live_candidates(day)
        processed_live = day_st.get("live", [])
        for src_folder, post in cands:
            if src_folder.name not in processed_live:
                try:
                    build("live", src_folder, post, day, publish=True)
                    processed_live.append(src_folder.name)
                except Exception as e:
                    log("المكتب 3", f"فشل شورت لايف {src_folder.name}: {e}")
                    processed_live.append(src_folder.name)
                day_st["live"] = processed_live
                save_state(st)
                return

def main():
    if len(sys.argv) < 2:
        print("Usage: python newsshort.py [run|sample|status]")
        return
    cmd = sys.argv[1]
    if cmd == "run":
        run()
    elif cmd == "status":
        st = load_state()
        print(json.dumps(st, ensure_ascii=False, indent=2))
    elif cmd == "sample":
        out_dir = sys.argv[2] if len(sys.argv) > 2 else "sample_output"
        out_path = Path(out_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        
        for stype in ["morning", "evening", "live"]:
            src_folder, post, day = find_newest_source(stype)
            if src_folder and post and day:
                try:
                    res_folder = build(stype, src_folder, post, day, publish=False, out_dir=out_path)
                    v_path = res_folder / "فيديو.mp4"
                    dur = get_audio_duration(v_path)
                    print(f"Built {stype}: {v_path} (duration: {dur}s)")
                except Exception as e:
                    print(f"Failed to build sample {stype}: {e}")
            else:
                print(f"No published source found for sample {stype}")
    else:
        print(f"Unknown command: {cmd}")

if __name__ == "__main__":
    main()
