# -*- coding: utf-8 -*-
"""يحول بوست الصور (اللي صار للتلكرام بس) إلى ستوري 1080x1920 بقالب story.py من عدة الريل. النص الطويل ينقص حتى ما يطلع برة التصميم."""
import os
import sys
import pathlib
import re
from common import ROOT, OFF2, COMMON, P, jread, jwrite, log, now, settings
import pricereel

LIMITS = dict(title=46, point=64, punch=70, question=60, option=34)

def clean(s):
    if not s:
        return ""
    s = str(s).strip()
    while s and not s[0].isalnum():
        s = s[1:].strip()
    s = re.sub(r'\s+', ' ', s)
    return s

EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d\u2B00-\u2BFF]")
PUNCH = dict(news="التفاصيل بقناة الأخبار", analysis="التحليل الكامل بقناة الأخبار", product="الرابط والتفاصيل بقناة التعليم", tip="الدرس كامل بقناة التعليم")

def fit(data, story_kind):
    """يخلي النص بحجم القالب: بدون إيموجي، خلاصة دائماً (حتى ما يطلع شريط فارغ)، وإذا السطور هواي تنشال آخر نقطة."""
    import math
    for k in ("title", "punch"): data[k] = EMOJI.sub("", data.get(k) or "").strip()
    data["points"] = [x for x in (EMOJI.sub("", p).strip(" ·") for p in data.get("points", [])) if x]
    if not data["punch"]: data["punch"] = PUNCH.get(story_kind, PUNCH["tip"])
    size = lambda: math.ceil(len(data["title"]) / 22) * 1.2 + sum(math.ceil(len(p) / 34) + .6 for p in data["points"]) + math.ceil(len(data["punch"]) / 34) + .8
    while size() > 9.4 and len(data["points"]) > 1: data["points"].pop()
    return data

def cut(s, n):
    if not s:
        return ""
    s = str(s).strip()
    if len(s) <= n:
        return s
    target = n - 1
    sub = s[:target]
    idx = sub.rfind(' ')
    if idx > 0:
        sub = sub[:idx]
    return sub.strip() + "…"

def date_text():
    days = ["الإثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]
    dt = now()
    day_name = days[dt.weekday()]
    return f"{day_name} {dt.day}/{dt.month}/{dt.year}"

def plan(mode, post):
    caption = post.get("caption") or ""
    raw_lines = [l.strip() for l in caption.splitlines() if l.strip()]
    
    lines = []
    for l in raw_lines:
        if "http" in l or l.startswith("#") or l.startswith("⚠️") or l.startswith("📢"):
            continue
        lines.append(l)
        
    cat = post.get("kind") or ""
    
    if mode.startswith("alert-") or mode.startswith("tg-") or cat == "news":
        label = "خبر الذهب"
        story_kind = "news"
        urgent = mode.startswith("alert-")
    elif mode in ("morning", "evening", "recap", "prep"):
        label = "تحليل الذهب"
        story_kind = "analysis"
        urgent = False
    elif mode.startswith("product-") or cat in ("robot", "program"):
        label = "من أدواتنا"
        story_kind = "product"
        urgent = False
    else:
        label = "معلومة من درس"
        story_kind = "tip"
        urgent = False
        
    option_pattern = re.compile(r'^([أبجد1234ABCD][)\-\.])\s*(.*)$')
    has_question = any(l.endswith("؟") for l in lines)
    option_lines = []
    for l in lines:
        cleaned_l = clean(l)
        if option_pattern.match(cleaned_l):
            option_lines.append(cleaned_l)
            
    if has_question and len(option_lines) >= 2:
        q_line = next(l for l in lines if l.endswith("؟"))
        question = cut(clean(q_line), LIMITS["question"])
        options = []
        for ol in option_lines[:4]:
            m = option_pattern.match(ol)
            opt_text = m.group(2) if m else ol
            options.append(cut(clean(opt_text), LIMITS["option"]))
        if len(options) <= 2 or (len(options) == 3 and all(len(o) <= 15 for o in options)):      # قالب السؤال يوسع خيارات قصيرة بس
            return ("quiz", dict(question=question, options=options, date_text=date_text()), "quiz", False)
        return ("tip", fit(dict(label="سؤال اليوم", title=question, points=options[:3], punch="جاوبنا بالرد على الستوري", date_text=date_text()), "tip"), "quiz", False)
        
    if not lines:
        return None
    if "صح لو خطأ" in lines[0] and len(lines) > 1:      # سؤال صح/خطأ
        return ("quiz", dict(question=cut(clean(lines[1]).strip("«»\" "), LIMITS["question"] + 20), options=["صح", "خطأ"], date_text=date_text()), "quiz", False)
    CTA = ("👇", "⬅️", "احفظ", "جاوب", "اكتب", "اسحب", "أهم التعليمات", "📌", "▶️", "🎓", "📊", "✈️")      # سطور دعوة أو عناوين فرعية، مو معلومة
    body = [l for l in lines[1:] if not l.startswith("💡") and not any(c in l[:14] for c in CTA) and not l.rstrip().endswith(("؟", ":"))]
        
    title_raw = lines[0]
    title = clean(title_raw.split(" | ")[0])      # بعد العلامة | يجي التاريخ أو اسم السلسلة
    for pre in ("معلومة من درس: ", "درس اليوم: ", label + ": "):      # العنوان ما يكرر الشارة اللي فوقه
        if title.startswith(pre): title = title[len(pre):]
    if ": " in title:
        parts = title.split(": ", 1)
        if len(parts[0]) <= 8:      # «مصطلح: ...»، «خرافة: ...»
            title = parts[1]
            
    point_markers = ("🔹", "✅", "•", "-")
    points = []
    for l in lines[1:]:
        cleaned = clean(l)
        orig = l.strip()
        is_point = False
        if orig.startswith(point_markers):
            is_point = True
        elif re.match(r'^\d+[\.\)]', orig):
            is_point = True
        if is_point:
            if cleaned:
                points.append(re.sub(r"^\d+[\.\)]\s*", "", cleaned))
                
    punch = next((clean(l) for l in lines[1:] if l.startswith("💡")), "")
    
    if story_kind == "news":
        news_body_lines = [clean(l) for l in body if clean(l)][:2]
        new_points = []
        limit = LIMITS["point"]
        for p in news_body_lines:
            if len(p) <= limit:
                new_points.append(p)
            else:
                sub = p[:limit]
                best_end = -1
                for i, char in enumerate(sub):
                    if char in ('.', '،', '؛', ':'):
                        if (i + 1) >= 40:
                            if (i + 1) > best_end:
                                best_end = i + 1
                if best_end != -1:
                    shortened = sub[:best_end].strip()
                else:
                    idx = sub.rfind(' ')
                    if idx > 0:
                        shortened = sub[:idx].strip()
                    else:
                        shortened = sub.strip()
                new_points.append(shortened.rstrip("،؛: "))
        if len(new_points) == 2 and len(new_points[1]) < 25:
            new_points.pop()
        points = new_points
        punch = ""
    else:
        if not points:
            points = [clean(l) for l in body[:3] if clean(l)]
        points = points[:3]
    
    if not title or (not points and not punch):
        return None
        
    data = dict(
        label=label,
        title=cut(title, LIMITS["title"]),
        points=[p if story_kind == "news" else cut(p, LIMITS["point"]) for p in points],
        punch=cut(punch, LIMITS["punch"]) if punch else "",
        date_text=date_text()
    )
    return ("tip", fit(data, story_kind), story_kind, urgent)

_cached_work = None

def get_kit_work():
    global _cached_work
    if _cached_work is None or not _cached_work.exists():
        _cached_work = pricereel.work()
    return _cached_work

def make(mode, post, out):
    r = plan(mode, post)
    if not r:
        return None
        
    w = get_kit_work()
    old_cwd = os.getcwd()
    sys.path.insert(0, str(w))
    
    try:
        os.environ["CHROME"] = str(P("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe"))
        os.chdir(str(w))
        import story
        story.render(r[0], r[1], str(out))
    except Exception as e:
        log("الستوريات", f"فشل رندر الستوري ({mode}): {e}")
        return None
    finally:
        os.chdir(old_cwd)
        if str(w) in sys.path:
            sys.path.remove(str(w))
            
    if not out.exists() or out.stat().st_size < 30 * 1024:
        return None
        
    title_or_q = r[1].get("title") or r[1].get("question", "")
    return (out, r[2], r[3], title_or_q)

def price(today, line, out):
    w = get_kit_work()
    old_cwd = os.getcwd()
    sys.path.insert(0, str(w))
    
    try:
        os.environ["CHROME"] = str(P("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe"))
        os.chdir(str(w))
        import story
        story.render("price", dict(today, line=line), str(out))
    except Exception as e:
        log("الستوريات", f"فشل رندر ستوري السعر: {e}")
        return None
    finally:
        os.chdir(old_cwd)
        if str(w) in sys.path:
            sys.path.remove(str(w))
            
    if not out.exists() or out.stat().st_size < 30 * 1024:
        return None
    return out

def mithqal(today, out):
    w = get_kit_work()
    old_cwd = os.getcwd()
    sys.path.insert(0, str(w))
    
    try:
        os.environ["CHROME"] = str(P("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe"))
        os.chdir(str(w))
        import story
        story.render("mithqal", dict(today), str(out))
    except Exception as e:
        log("الستوريات", f"فشل رندر ستوري المثقال: {e}")
        return None
    finally:
        os.chdir(old_cwd)
        if str(w) in sys.path:
            sys.path.remove(str(w))
            
    if not out.exists() or out.stat().st_size < 30 * 1024:
        return None
    return out

def card(kind, data, out):
    if kind == "tip":
        data = fit(dict(data), "tip")
        if not data.get("date_text"):
            data["date_text"] = date_text()
    elif kind == "quiz":
        data = dict(data)
        if not data.get("date_text"):
            data["date_text"] = date_text()

    w = get_kit_work()
    old_cwd = os.getcwd()
    sys.path.insert(0, str(w))
    
    try:
        os.environ["CHROME"] = str(P("CHROME", r"C:\Program Files\Google\Chrome\Application\chrome.exe"))
        os.chdir(str(w))
        import story
        story.render(kind, dict(data), str(out))
    except Exception as e:
        log("الستوريات", f"فشل رندر ستوري ({kind}): {e}")
        return None
    finally:
        os.chdir(old_cwd)
        if str(w) in sys.path:
            sys.path.remove(str(w))
            
    if not out.exists() or out.stat().st_size < 30 * 1024:
        return None
    return out
