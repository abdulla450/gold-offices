# -*- coding: utf-8 -*-
"""المكتب الثالث: ينشر بوست اليوم على صفحة الفيسبوك ويتابع المشاهدات والتفاعل والتعليقات.
الاستخدام:  py office3.py publish morning|evening   |   py office3.py track
المفتاح (Page token) يحفظه المستخدم بنفسه عن طريق save-fb-token.ps1، وما ينكتب بأي ملف."""
import os, re, sys, json, subprocess, urllib.request, urllib.parse, urllib.error, uuid, mimetypes
import datetime as dt, time
from pathlib import Path
from common import ROOT, MODES, LABELS, OFF2, OFF3, now, jread, jwrite, log, settings, follow, FOLLOW, SHARE, CHANNEL, NEWS_CHANNEL, route

API = "https://graph.facebook.com/v27.0"

def secret(name):
    v = os.environ.get(name)
    if v:
        return v
    try:  # المهمة المجدولة أو جلسة قديمة: نقرأ متغير المستخدم من الريجستري
        out = subprocess.run(["reg", "query", r"HKCU\Environment", "/v", name],
                             capture_output=True, text=True).stdout
        for line in out.splitlines():
            if name in line:
                return line.split("REG_SZ", 1)[1].strip()
    except Exception:
        pass
    return None

TOKEN, PAGE = secret("FB_PAGE_TOKEN"), secret("FB_PAGE_ID")

class FBError(Exception):
    pass

FB_STATE = OFF3 / "حالة فيسبوك.json"
def key_tag(): return __import__("hashlib").sha256(TOKEN.encode()).hexdigest()[:10] if TOKEN else ""      # بصمة حتى نعرف إن المفتاح تبدل

def fb_down():
    """المفتاح انرفض بآخر 3 ساعات: ما نلح على ميتا، ونجرب مرة كل 3 ساعات بس."""
    x = jread(FB_STATE, {}) or {}
    if x.get("key", "") != key_tag(): return False      # مفتاح جديد: نجربه فوراً
    try: return not x.get("ok", True) and (now() - __import__("datetime").datetime.fromisoformat(x["at"])).total_seconds() < 3 * 3600
    except Exception: return False

def page_ok():
    """المفتاح الحالي لنفس الصفحة الموافق عليها بالإعدادات (fb_page_ok)."""
    return bool(PAGE) and str(PAGE) == str(settings().get("fb_page_ok"))

def ours(pid): return str(pid or "").startswith(f"{PAGE}_")      # بوست من الصفحة الحالية، مو من صفحة قديمة

def call(method, path, params=None, files=None):
    if method != "GET" and not page_ok(): raise FBError("النشر مقفول: مفتاح صفحة جديدة وبعدها ما انفحصت (fb_page_ok)")
    if fb_down(): raise FBError("190: مفتاح الصفحة موقوف من ميتا، نجرب مرة كل 3 ساعات")
    try: r = _call(method, path, params, files)
    except FBError as e:
        if str(e).startswith("190:"): jwrite(FB_STATE, dict(ok=False, at=now().isoformat(), why=str(e)[:200], key=key_tag()))
        raise
    if not (jread(FB_STATE, {}) or {}).get("ok", True): jwrite(FB_STATE, dict(ok=True, at=now().isoformat()))
    return r

def _call(method, path, params=None, files=None):
    params = dict(params or {}); params["access_token"] = TOKEN
    url = f"{API}/{path}"
    if method == "GET":
        req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params))
    elif files:
        b = uuid.uuid4().hex; body = b""
        for k, v in params.items():
            body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        for k, p in files.items():
            body += (f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{k}{p.suffix or '.png'}"\r\n'
                     f'Content-Type: {mimetypes.guess_type(str(p))[0] or "image/png"}\r\n\r\n').encode()
            body += p.read_bytes() + b"\r\n"
        body += f"--{b}--\r\n".encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    else:
        req = urllib.request.Request(url, data=urllib.parse.urlencode(params).encode())
    try:
        with urllib.request.urlopen(req, timeout=600 if files else 120) as r:      # رفع الفيديو ياخذ وقت
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read()).get("error", {})
        except Exception:
            err = {}
        raise FBError(f"{err.get('code')}: {err.get('message', e)}")

# ------------------------------------------------------------------ النشر
def post_dir(mode, d):
    """مجلد البوست. التنبيهات شكلها alert-1632-move."""
    if mode.startswith("product-"): return ROOT / "6 - منتجات MQL5" / "البوستات" / mode[8:]
    if mode.startswith("tg-"): return OFF2 / str(d) / "تلكرام" / mode[3:]
    if mode.startswith("extra-"): return OFF2 / str(d) / "إضافي" / mode[6:]
    if mode.startswith("short-"): return OFF2 / str(d) / "شورت" / mode[6:]
    if mode.startswith("own-"): return OFF2 / str(d) / "بوستاتي" / mode[4:]
    return OFF2 / str(d) / "تنبيهات" / mode[6:] if mode.startswith("alert-") else OFF2 / str(d) / MODES[mode][0]

def vfile(post):
    """ملف الفيديو الجاهز للبوست (شرح البرنامج). خانة video ببوستات دروس القناة هي عنوان الدرس، مو ملف."""
    v = post.get("video")
    return v if isinstance(v, str) and v.lower().endswith((".mp4", ".mov")) else None

def user_asked(mode, post):
    """بوست طلبه صاحب الصفحة بنفسه (من البوت أو «انشر هسه»): ما تنطبق عليه قاعدة الفيديو فقط."""
    return mode.startswith("own-") or os.environ.get("GO_BY_USER") == "1" or bool(post.get("by_user"))

def video_only(mode, post):
    """خطة الأسبوعين: المنصات (فيسبوك، إنستغرام، التيك توك) فيديو فقط. بوست الصور يروح للتلكرام بس."""
    p = settings().get("plan2") or {}
    return bool(p.get("on") and p.get("video_only", True)) and not vfile(post) and not user_asked(mode, post)

def tg_only(mode, f):
    """بوست صور والمنصات فيديو فقط: ينتشر بالتلكرام بس وينحسب منشور. ما يلمس فيسبوك ولا إنستغرام ولا التيك توك ولا قوائم الانتظار."""
    import sorter
    pj = jread(f); pj["caption"] = follow(pj["caption"]); jwrite(f, pj)
    if settings().get("share_telegram", True) and route(mode, pj)["tg"] and TG_READY and not pj.get("no_telegram"):
        try: publish_tg(mode)
        except Exception as e:
            pj = jread(f, {}) or pj
            pj.update(status="فشل النشر", error=str(e)[:300], failed_at=now().strftime("%Y-%m-%d %H:%M")); jwrite(f, pj)
            sorter.record(mode, pj, "فشل النشر", str(e)[:120], f.parent); raise
    pj = jread(f, {}) or pj
    if pj.get("cancelled"): return      # الفرز أو الجودة وقفوه
    pj.update(tg_only=True, status="منشور بالتلكرام", published_at=now().strftime("%Y-%m-%d %H:%M")); pj.pop("error", None); jwrite(f, pj)
    sorter.record(mode, pj, "منشور", "تلكرام بس: باقي المنصات فيديو فقط", f.parent)
    log("المكتب 3", f"بوست {mode}: صور، انتشر بالتلكرام بس (المنصات فيديو فقط)"); print("انتشر بالتلكرام بس:", mode)
    story_of(mode, pj, f.parent)

def story_of(mode, pj, folder, room=0):
    """بوست الصور يصير ستوري لفيسبوك وإنستغرام (إذا الستوريات شغالة). أي خطأ هنا ما يوقف النشر."""
    try:
        if not (settings().get("stories") or {}).get("on") or not pj.get("caption"): return
        import storymake, stories
        if room and sum(1 for x in stories.waiting() if x.get("kind") in stories.NEWS) >= room: return
        r = storymake.make(mode, pj, folder / "ستوري.jpg")
        if r: stories.add(r[0], r[1], urgent=r[2], title=r[3], source=mode)
    except Exception as e: log("الستوريات", f"ما سويت ستوري لبوست {mode}: {str(e)[:150]}")

def publish(mode):
    """النشر الكامل. البوست الملغي من اللوحة ما ينتشر؛ وإذا فشل النشر بفيسبوك ينكتب «فشل النشر» والسبب حتى يبين باللوحة ويه زر الإلغاء."""
    import common
    if common.cloud_live(): raise SystemExit("النشر هسه بالسحابة، والحاسبة احتياط. حتى ما ينتشر البوست مرتين ما ننشر من هنا")
    f = post_dir(mode, now().date()) / "post.json"; pj = jread(f, {}) or {}
    if pj.get("cancelled"):
        log("المكتب 3", f"بوست {mode} ملغي من اللوحة، ما انتشر"); raise SystemExit("البوست ملغي من اللوحة")
    if pj.get("tg_only"): print("منشور بالتلكرام من قبل"); return
    import sorter
    if pj and not pj.get("fb_post_id") and not sorter.gate(mode, pj, f.parent):      # مكتب الفرز: المكرر والبعيد عن الذهب ما ينتشر
        raise SystemExit("مكتب الفرز وقف البوست: " + pj.get("sorter_reason", ""))
    import quality
    if pj and not pj.get("fb_post_id") and not quality.gate(mode, pj, f.parent):      # مكتب الجودة: وعود أرباح، صور ناقصة، روابط غلط
        raise SystemExit("مكتب الجودة وقف البوست: " + "، ".join(pj.get("quality_issues", [])))
    if pj and not pj.get("fb_post_id") and video_only(mode, pj): return tg_only(mode, f)      # خطة الأسبوعين: الصور للتلكرام بس
    try:
        r = _publish(mode)
        pj = jread(f, {}) or {}
        if pj.get("fb_post_id"): sorter.record(mode, pj, "منشور", folder=f.parent)
        return r
    except Exception as e:
        pj = jread(f, {}) or {}
        if pj and not pj.get("fb_post_id"):
            pj.update(status="فشل النشر", error=str(e)[:300], failed_at=now().strftime("%Y-%m-%d %H:%M")); jwrite(f, pj)
            sorter.record(mode, pj, "فشل النشر", str(e)[:120], f.parent)
            if pj.get("caption"):      # عطل فيسبوك ما يوقف التلكرام والتيك توك
                share(mode, pj, ig=False); pj = jread(f, {}) or {}
                if pj.get("tg_message_id"):
                    log("المكتب 3", f"بوست {mode}: فيسبوك عطلان، انتشر بالباقي")
                    sorter.record(mode, pj, "منشور", "بدون فيسبوك", f.parent)      # حتى ما يتكرر
                    if pj.get("kind") == "appvid" and pj.get("part"):
                        import extra; extra.mark_part(pj["part"])
        raise

def cancel(mode):
    """إلغاء بوست ما انتشر (من زر اللوحة): ما ينعاد ولا ينتشر بوقته."""
    f = post_dir(mode, now().date()) / "post.json"; pj = jread(f, {}) or {}
    if not pj: raise SystemExit("ماكو بوست")
    if pj.get("fb_post_id"): raise SystemExit("البوست منشور، ما ينلغي من هنا")
    pj.update(cancelled=True, status="ملغي"); jwrite(f, pj); log("المكتب 3", f"بوست {mode} انلغى من اللوحة")
    if pj.get("kind") == "video" and isinstance(pj.get("video"), str) and not vfile(pj):
        import channel; channel.unmark(pj["video"])       # فيديو القناة يرجع للخطة لأنه ما انتشر

def _publish(mode):
    d = now().date()
    folder = post_dir(mode, d)
    post = jread(folder / "post.json")
    if not post:
        raise SystemExit(f"ماكو بوست جاهز بـ {folder}")
    if post.get("fb_post_id"):
        print("البوست منشور من قبل:", post["fb_post_id"]); return
    if not (TOKEN and PAGE):
        log("المكتب 3", "ماكو مفتاح فيسبوك بعد، البوست جاهز بالمجلد للنشر اليدوي")
        raise SystemExit("ماكو مفتاح فيسبوك (FB_PAGE_TOKEN / FB_PAGE_ID). شغّل save-fb-token.ps1 أول.")
    post["caption"] = follow(post["caption"])
    if vfile(post):      # فيديو (شرح البرنامج): يرتفع كفيديو، وبعدين نلكه رقم البوست مالته بالصفحة
        vid = call("POST", f"{PAGE}/videos", {"description": post["caption"], "title": post.get("title", "")},
                   files={"source": folder / vfile(post)})["id"]
        r = {"id": fb_video_post(vid)}
        post.update(fb_video_id=vid, fb_post_id=r["id"], published_at=now().strftime("%Y-%m-%d %H:%M"), status="منشور")
    else:
        ids = []
        for name in post["images"]:
            r = call("POST", f"{PAGE}/photos", {"published": "false"}, files={"source": folder / name})
            ids.append(r["id"])
        params = {"message": post["caption"]}
        if post.get("link"): params["link"] = post["link"]            # خبر من مصدر: بوست كتابة ويه رابط الخبر
        for i, mid in enumerate(ids):
            params[f"attached_media[{i}]"] = json.dumps({"media_fbid": mid})
        r = call("POST", f"{PAGE}/feed", params)
        post.update(fb_photo_ids=ids, fb_post_id=r["id"], published_at=now().strftime("%Y-%m-%d %H:%M"), status="منشور")
    jwrite(folder / "post.json", post)
    reg = jread(OFF3 / "المنشورات.json", [])
    reg.append(dict(id=r["id"], date=str(d), mode=mode.split("-")[0], kind=post.get("kind", mode), published_at=post["published_at"]))
    jwrite(OFF3 / "المنشورات.json", reg)
    log("المكتب 3", f"انتشر بوست {mode}: {r['id']}")
    if post.get("kind") == "appvid" and post.get("part"):      # جزء فيديو الشرح ينحسب منتشر هسه بس
        import extra; extra.mark_part(post["part"])
    print("انتشر:", r["id"])
    share(mode, post)

def share(mode, post, ig=True):
    """باقي المنصات بعد فيسبوك. ig=False إذا مفتاح ميتا عطلان (إنستغرام بنفس المفتاح)."""
    R = route(mode, post)      # أخبار لو تعليم: كل واحد بقناته ومفاتيحه
    if ig and settings().get("share_instagram", True) and R["instagram"] and (post["images"] or vfile(post)):      # إنستغرام يحتاج صورة أو فيديو
        try:
            publish_ig(mode)
        except (FBError, KeyError, TimeoutError) as e:
            if ig_limit(e): ig_later(mode, now().date(), e); log("المكتب 3", f"إنستغرام: الحد خالص، بوست {mode} صار بقائمة الانتظار")
            else: log("المكتب 3", f"إنستغرام فشل لبوست {mode}: {e} (عيده بـ: py office3.py publish_ig {mode})")
            print("إنستغرام فشل:", e)
    if settings().get("share_telegram", True) and R["tg"] and TG_READY and not post.get("no_telegram"):
        try:
            publish_tg(mode)
        except Exception as e:
            log("المكتب 3", f"تليغرام فشل لبوست {mode}: {e} (عيده بـ: py office3.py publish_tg {mode})")
            print("تليغرام فشل:", e)
    if settings().get("share_tiktok", True) and R["tiktok"] and (post["images"] or vfile(post)) and not post.get("no_tiktok"):
        try:
            import tt
            if tt.KEY: tt.publish_tt(mode)
        except Exception as e:
            import tt
            if tt.is_limit(e):
                tt.later(mode, now().date(), e); log("المكتب 3", f"التيك توك: الحد اليومي خالص، بوست {mode} صار بقائمة الانتظار وينتشر وحده من ينفتح الحد")
            else: log("المكتب 3", f"التيك توك فشل لبوست {mode}: {e} (عيده بـ: py tt.py publish {mode})")
            print("التيك توك فشل:", e)
    if post.get("youtube") and vfile(post) and settings().get("share_youtube", True) and not post.get("yt_post_id") and not post.get("yt_pending") and os.environ.get("GO_NO_YT") != "1":      # ريلز شرح البرنامج: يوتيوب شورتس عن طريق Buffer
        try:
            import tt
            if tt.KEY: tt.publish_yt(mode)
        except Exception as e:
            log("المكتب 3", f"يوتيوب فشل لبوست {mode}: {e} (عيده بـ: py tt.py publish_yt {mode})")
            print("يوتيوب فشل:", e)

# ------------------------------------------------------------------ إنستغرام (نفس البوست بالحساب المربوط)
def ig_account():
    r = call("GET", PAGE, {"fields": "instagram_business_account"})
    ig = (r.get("instagram_business_account") or {}).get("id")
    if not ig:
        raise FBError("الصفحة ما تشوف حساب إنستغرام. المفتاح يحتاج صلاحيتين instagram_basic و instagram_content_publish")
    return ig

def ig_caption(text):
    """إنستغرام: 2200 حرف و30 هاشتاك كحد أعلى."""
    out, tags = [], 0
    for w in text.split(" "):
        if w.startswith("#"):
            tags += 1
            if tags > 30:
                continue
        out.append(w)
    return " ".join(out)[:2200]

def ig_wait(cid, tries=30, what="الصورة"):
    for _ in range(tries):
        r = call("GET", cid, {"fields": "status_code,status"}); st = r.get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise FBError(f"إنستغرام رفض {what} ({st}: {r.get('status', '')})")
        time.sleep(4)
    raise TimeoutError(f"إنستغرام تأخر بتجهيز {what}")

def fb_video_post(vid, tries=10):
    """رقم بوست الفيديو بالصفحة (حتى المتابعة والحذف يشتغلون مثل الصور). إذا ما لكيناه نرجع رقم الفيديو."""
    for _ in range(tries):
        for p in call("GET", f"{PAGE}/posts", {"fields": "id,attachments{target{id}}", "limit": 10}).get("data", []):
            if any((a.get("target") or {}).get("id") == vid for a in (p.get("attachments") or {}).get("data", [])):
                return p["id"]
        time.sleep(6)
    return vid

def fb_video_source(vid, tries=40):
    """رابط ملف الفيديو العام على فيسبوك بعد ما يخلص تجهيزه (إنستغرام يسحب منه)."""
    for _ in range(tries):
        r = call("GET", vid, {"fields": "status,source"})
        if (r.get("status") or {}).get("video_status") == "ready" and r.get("source"):
            return r["source"]
        if (r.get("status") or {}).get("video_status") == "error":
            raise FBError("فيسبوك ما كدر يجهز الفيديو")
        time.sleep(6)
    raise TimeoutError("فيسبوك تأخر بتجهيز الفيديو")

def publish_ig(mode, d=None):
    d = d or now().date()
    folder = post_dir(mode, d)
    post = jread(folder / "post.json")
    if not post:
        raise SystemExit(f"ماكو بوست جاهز بـ {folder}")
    if post.get("ig_media_id"):
        print("منشور بإنستغرام من قبل:", post["ig_media_id"]); return
    ig = ig_account()
    if vfile(post):      # ريلز من نفس الفيديو المرفوع لفيسبوك
        cid = ig_upload(ig, folder / vfile(post), ig_caption(post["caption"]))
        return ig_done(mode, folder, post, call("POST", f"{ig}/media_publish", {"creation_id": cid})["id"])
    pids = (post.get("fb_photo_ids") if ours(post.get("fb_post_id")) else None) or [call("POST", f"{PAGE}/photos", {"published": "false"},
                                              files={"source": folder / n})["id"] for n in post["images"]]
    urls = []
    for pid in pids:   # رابط الصورة العام على سيرفرات فيسبوك، إنستغرام يسحبها منه
        imgs = call("GET", pid, {"fields": "images"})["images"]
        urls.append(max(imgs, key=lambda i: i["width"])["source"])
    cap = ig_caption(post["caption"])
    if len(urls) == 1:
        cid = call("POST", f"{ig}/media", {"image_url": urls[0], "caption": cap})["id"]
    else:
        kids = []
        for u in urls[:10]:
            k = call("POST", f"{ig}/media", {"image_url": u, "is_carousel_item": "true"})["id"]
            ig_wait(k); kids.append(k)
        cid = call("POST", f"{ig}/media", {"media_type": "CAROUSEL", "children": ",".join(kids), "caption": cap})["id"]
    ig_wait(cid)
    ig_done(mode, folder, post, call("POST", f"{ig}/media_publish", {"creation_id": cid})["id"])

def ig_upload(ig, src, cap):
    """يرفع الفيديو مباشرة لإنستغرام ويرجع رقمه وهو جاهز للنشر. الملف الأصلي أول، وإذا انرفض نجرب نسخة بمواصفات ريلز."""
    err = None
    for make in (lambda: src, lambda: ig_video(src)):
        try:
            f = make(); cid = call("POST", f"{ig}/media", {"media_type": "REELS", "upload_type": "resumable", "caption": cap, "share_to_feed": "true"})["id"]
            req = urllib.request.Request(f"https://rupload.facebook.com/ig-api-upload/{API.rsplit('/', 1)[1]}/{cid}", data=f.read_bytes(),
                                         headers={"Authorization": f"OAuth {TOKEN}", "offset": "0", "file_size": str(f.stat().st_size), "Content-Type": "application/octet-stream"})
            for n in range(6):      # خدمة الرفع ترجع 400 عشوائي بعد ~34 ثانية، ونفس الطلب ينجح بالإعادة (انقاس 22/12)
                try: up = json.loads(urllib.request.urlopen(req, timeout=900).read()); break
                except urllib.error.HTTPError as e: why = f"رفع الفيديو لإنستغرام فشل: {e.read()[:200]!r}"
                except OSError as e: why = f"رفع الفيديو لإنستغرام انقطع: {e}"
                time.sleep(4)
            else: raise FBError(why)
            if not up.get("success"): raise FBError(f"رفع الفيديو لإنستغرام فشل: {up}")
            ig_wait(cid, tries=90, what="الفيديو"); return cid
        except (FBError, TimeoutError) as e:
            if ig_limit(e): raise
            err = e
    raise err

def ig_video(src):
    """نسخة بمواصفات ريلز إنستغرام: صوت 128k، moov بالبداية، بدون edit lists، GOP مغلق."""
    out = src.with_name(src.stem + "_انستا.mp4")
    if out.exists() and out.stat().st_mtime >= src.stat().st_mtime:
        return out
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-c:v", "libx264", "-profile:v", "high",
                        "-pix_fmt", "yuv420p", "-r", "30", "-g", "60", "-flags", "+cgop", "-crf", "21", "-maxrate", "8M",
                        "-bufsize", "16M", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
                        "-movflags", "+faststart", "-use_editlist", "0", str(out)], capture_output=True, text=True)
    if r.returncode or not out.exists():
        raise FBError(f"تجهيز الفيديو لإنستغرام فشل: {r.stderr[-200:]}")
    return out

IG_WAIT = OFF3 / "إنستغرام بالانتظار.json"

def ig_limit(e): return bool(re.search(r"request limit|rate limit|^4:|^17:|^32:|^613:|too many", str(e), re.I))

def ig_later(mode, d, why):
    """حد الطلبات خالص: البوست ينحفظ وينتشر بإنستغرام بعدين بالترتيب."""
    Q = jread(IG_WAIT, []) or []
    if not any(q["mode"] == mode and q["date"] == str(d) for q in Q):
        Q.append(dict(mode=mode, date=str(d), at=now().strftime("%Y-%m-%d %H:%M"), why=str(why)[:150], tries=0))
    jwrite(IG_WAIT, Q)

def ig_queue():
    """يكمل بوستات إنستغرام اللي وكفت بسبب الحد، الأقدم أول، ويوكف عند أول حد."""
    Q, keep = jread(IG_WAIT, []) or [], []
    if fb_down() or not page_ok(): return len(Q)      # المفتاح واكف: ينتظرون بدون ما تنحسب محاولة
    for i, q in enumerate(Q):
        d = dt.date.fromisoformat(q["date"])
        try:
            pj = jread(post_dir(q["mode"], d) / "post.json", {}) or {}
            if pj.get("ig_media_id") or not pj.get("fb_post_id") or pj.get("cancelled") or video_only(q["mode"], pj): continue
            publish_ig(q["mode"], d)
        except Exception as e:
            if ig_limit(e): keep += Q[i:]; break
            q["tries"] += 1; q["why"] = str(e)[:150]
            if q["tries"] < 4: keep.append(q)
            else: log("المكتب 3", f"إنستغرام: شلت بوست {q['mode']} من الانتظار بعد 4 محاولات: {e}")
    jwrite(IG_WAIT, keep)
    return len(keep)

def ig_done(mode, folder, post, mid):
    post.update(ig_media_id=mid); jwrite(folder / "post.json", post)
    reg = jread(OFF3 / "المنشورات.json", [])
    for x in reg:
        if x.get("id") == post.get("fb_post_id"):
            x["ig_media_id"] = mid
    jwrite(OFF3 / "المنشورات.json", reg)
    log("المكتب 3", f"انتشر بإنستغرام بوست {mode}: {mid}")
    print("انتشر بإنستغرام:", mid)

# ------------------------------------------------------------------ تليغرام
TG_TOKEN = secret("TG_BOT_TOKEN")
RELAY, RELAY_KEY = secret("TG_RELAY_URL"), secret("TG_RELAY_KEY")
TG_READY = bool((RELAY and RELAY_KEY) or TG_TOKEN)

class TGError(Exception):
    pass

def tg_call(method, params=None, files=None):
    params = dict(params or {})
    headers = {}
    if RELAY and RELAY_KEY:
        url = f"{RELAY.rstrip('/')}/tg/{method}"
        headers["x-relay-key"] = RELAY_KEY; headers["x-offices"] = "2"      # الجسر يرفض النسخ القديمة (حاسبة ثانية تنشر أخبار بقناة التعليم)
        headers["User-Agent"] = "GoldOffices/1.0"
    else:
        url = f"https://api.telegram.org/bot{TG_TOKEN}/{method}"
    if files:
        b = uuid.uuid4().hex; body = b""
        for k, v in params.items():
            body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        for k, p in files.items():
            p = Path(p)
            fname = k + p.suffix      # اسم إنكليزي، الأسماء العربية تخرب الإرسال
            mime = mimetypes.guess_type(str(p))[0] or "application/octet-stream"
            body += (f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{fname}"\r\n'
                     f'Content-Type: {mime}\r\n\r\n').encode()
            body += p.read_bytes() + b"\r\n"
        body += f"--{b}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={b}"
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    else:
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        req = urllib.request.Request(url, data=urllib.parse.urlencode(params).encode(), headers=headers, method="POST")
    
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            res = json.loads(r.read())
            if not res.get("ok", True):
                raise TGError(f"{res.get('error_code', 400)}: {res.get('description', 'Unknown error')}")
            return res.get("result")
    except urllib.error.HTTPError as e:
        try:
            err_body = json.loads(e.read())
        except Exception:
            err_body = {}
        if e.code == 429:
            retry_after = err_body.get("parameters", {}).get("retry_after", 1)
            time.sleep(min(retry_after, 60))
            try:
                with urllib.request.urlopen(req, timeout=120) as r2:
                    res2 = json.loads(r2.read())
                    if not res2.get("ok", True):
                        raise TGError(f"{res2.get('error_code', 400)}: {res2.get('description', 'Unknown error')}")
                    return res2.get("result")
            except urllib.error.HTTPError as e2:
                try:
                    err_body2 = json.loads(e2.read())
                except Exception:
                    err_body2 = {}
                raise TGError(f"{err_body2.get('error_code', e2.code)}: {err_body2.get('description', str(e2))}") from None
            except (urllib.error.URLError, OSError):
                raise TGError("تعذر الاتصال بخدمة تليغرام") from None
        raise TGError(f"{err_body.get('error_code', e.code)}: {err_body.get('description', str(e))}") from None
    except (urllib.error.URLError, OSError):
        raise TGError("تعذر الاتصال بخدمة تليغرام") from None

def tg_len(s):
    return len(str(s).encode("utf-16le")) // 2

def tg_split(text, limit=4096):
    if not text:
        return []
    if tg_len(text) <= limit:
        return [text]
    parts = []
    while tg_len(text) > limit:
        low, high = 1, len(text)
        best = 0
        while low <= high:
            mid = (low + high) // 2
            if tg_len(text[:mid]) <= limit:
                best = mid
                low = mid + 1
            else:
                high = mid - 1
        chunk = text[:best]
        idx = chunk.rfind("\n")
        if idx != -1 and idx > 0:
            cut = idx + 1
        else:
            idx = chunk.rfind(" ")
            if idx != -1 and idx > 0:
                cut = idx + 1
            else:
                cut = best
        parts.append(text[:cut])
        text = text[cut:]
    if text:
        parts.append(text)
    return [p for p in parts if p]

def publish_tg(mode):
    d = now().date()
    folder = post_dir(mode, d)
    post = jread(folder / "post.json")
    if not post:
        raise SystemExit(f"ماكو بوست جاهز بـ {folder}")
    if post.get("tg_message_id"):
        print("منشور بتليغرام من قبل:", post["tg_message_id"]); return
    import sorter
    if mode.startswith("tg-") and not sorter.gate(mode, post, folder): return      # خبر تلكرام مكرر أو بعيد عن الذهب
    import quality
    if mode.startswith("tg-") and not quality.gate(mode, post, folder): return
    if not TG_READY:
        raise TGError("ماكو مفتاح تليغرام (TG_BOT_TOKEN). شغّل relay\\setup-relay.ps1 أول.")
    channel = route(mode, post)["telegram"]          # الأخبار لقناة الأخبار، والتعليم والإعلانات للقناة التعليمية
    
    caption = follow(post.get("caption", "")).replace(FOLLOW, SHARE)
    if route(mode, post)["cat"] == "news": caption = caption.replace(CHANNEL, NEWS_CHANNEL)      # بقناة الأخبار نشارك رابطها هي
    link = post.get("link")
    if link and link not in caption:
        caption += "\n\n🔗 " + link
        
    quiet = {"disable_notification": "true"} if mode.startswith(("tg-", "extra-")) and not 8 <= now().hour < 23 else {}      # بوستات الليل بدون صوت
    images = post.get("images", [])[:10]; short = tg_len(caption) <= 1024      # حد تلكرام للكتابة تحت الصورة
    sent = []      # كل اللي انرسل للقناة، حتى ينعاد للمشتركين الخاصين
    def done(r):      # نحفظ الرقم بعد أول إرسال مباشرة، حتى الإعادة ما تكرر الصور
        sent.extend(r if isinstance(r, list) else [r])
        mid = (r[0] if isinstance(r, list) else r)["message_id"]
        post.update(tg_message_id=mid); jwrite(folder / "post.json", post)
        reg = jread(OFF3 / "المنشورات.json", [])
        for x in reg:
            if post.get("fb_post_id") and x.get("id") == post["fb_post_id"]:
                x["tg_message_id"] = mid
        jwrite(OFF3 / "المنشورات.json", reg)
    if vfile(post):      # فيديو: sendVideo ويه الغلاف، والكتابة تحته إذا تلزم
        files = {"video": folder / vfile(post)}
        if post.get("cover") and (folder / post["cover"]).exists(): files["thumbnail"] = folder / post["cover"]
        done(tg_call("sendVideo", dict(chat_id=channel, supports_streaming="true", **quiet, **({"caption": caption} if short else {})), files=files))
        images = ["فيديو"]      # حتى الكتابة الطويلة تنرسل بعده بدون معاينة رابط
    elif len(images) == 1:
        done(tg_call("sendPhoto", dict(chat_id=channel, **quiet, **({"caption": caption} if short else {})), files={"photo": folder / images[0]}))
    elif images:
        media = [{"type": "photo", "media": f"attach://p{i}"} for i in range(len(images))]
        if short: media[0]["caption"] = caption
        done(tg_call("sendMediaGroup", {"chat_id": channel, "media": json.dumps(media), **quiet}, files={f"p{i}": folder / n for i, n in enumerate(images)}))
    if not images or not short:
        for part in tg_split(caption):
            r = tg_call("sendMessage", {"chat_id": channel, "text": part, **quiet, **({"link_preview_options": json.dumps({"is_disabled": True})} if images else {})})
            if not post.get("tg_message_id"): done(r)
            else: sent.append(r)
    log("المكتب 3", f"انتشر بتلكرام بوست {mode}: {post['tg_message_id']}")
    if mode.startswith("tg-"): sorter.record(mode, post, "منشور", folder=folder)
    print("انتشر بتلكرام:", post["tg_message_id"])
    if route(mode, post)["cat"] == "news":      # الأخبار توصل هم برسالة خاصة للمشتركين اللي وافق عليهم صاحب الصفحة
        try:
            import subs; subs.fanout(sent, bool(quiet))
        except Exception as e: log("المشتركين", f"خطأ بإرسال الخبر للمشتركين: {type(e).__name__}: {str(e)[:150]}")
    if post.get("kind") == "tgnews": story_of(mode, post, folder, room=3)      # خبر التلكرام يصير ستوري هم (إذا الستوريات شغالة والطابور مو مليان أخبار)

# ------------------------------------------------------------------ المتابعة
def insight(pid, metric):
    try:
        r = call("GET", f"{pid}/insights", {"metric": metric})
        return r["data"][0]["values"][0]["value"] if r.get("data") else None
    except FBError:
        return None

_PAGE_POSTS = []
def on_page():
    """أرقام البوستات الموجودة فعلاً بالصفحة (آخر 100). None إذا ما كدرنا نقراها، فما نعتبر شي انمسح."""
    if not _PAGE_POSTS:
        try: _PAGE_POSTS.append({x["id"] for x in call("GET", f"{PAGE}/published_posts", {"fields": "id", "limit": 100}).get("data", [])})
        except FBError: return None
    return _PAGE_POSTS[0]

def gone(p):
    """البوست انمسح من فيسبوك: نشيله من السجل ونرجعه «ما منشور»، حتى تكدر تغيره أو تعيده، والفيديو يرجع للتسلسل."""
    reg = [x for x in jread(OFF3 / "المنشورات.json", []) if x["id"] != p["id"]]; jwrite(OFF3 / "المنشورات.json", reg)
    d = dt.date.fromisoformat(p["date"]); m = p["mode"]
    for f in (OFF2 / str(d)).rglob("post.json") if (OFF2 / str(d)).exists() else []:
        pj = jread(f, {})
        if pj.get("fb_post_id") == p["id"]:
            pj.update(fb_post_id=None, deleted_fb_id=p["id"], status="انمسح من فيسبوك"); jwrite(f, pj)
    for f in (ROOT / "6 - منتجات MQL5" / "البوستات").glob("*/post.json") if m == "product" else []:
        pj = jread(f, {})
        if pj.get("fb_post_id") == p["id"]:            # منتج انمسح: يحتاج موافقة جديدة حتى ما يرجع ينتشر وحده
            pj.update(fb_post_id=None, deleted_fb_id=p["id"], status="انمسح من فيسبوك"); jwrite(f, pj)
            import office6
            office6.approve(f.parent.name, False)
    video = None
    for f in (OFF2 / str(d)).rglob("post.json") if (OFF2 / str(d)).exists() else []:
        pj = jread(f, {})                                  # اسم الفيديو من البوست نفسه (أول سطر: 🎬 الاسم | ...)
        if pj.get("deleted_fb_id") == p["id"] and pj.get("kind") == "video":
            video = pj.get("video") or pj["caption"].splitlines()[0].lstrip("🎬 ").split(" | ")[0].strip()
    for f in (ROOT / "5 - التخطيط والاستطلاعات" / "الخطة.json", ROOT / "5 - التخطيط والاستطلاعات" / "البوستات الإضافية.json"):
        for k, ctx in (jread(f, {}) or {}).get(str(d), {}).items():
            if not video and (k == m or m == "extra") and ctx.get("kind") == "video" and ctx.get("video"): video = ctx["video"]["title"]
    if video and p.get("kind") == "video":
        import channel
        channel.unmark(video)
        f = ROOT / "5 - التخطيط والاستطلاعات" / "الخطة.json"; P = jread(f, {}) or {}
        if m in P.get(str(d), {}): P[str(d)][m].pop("video", None); P[str(d)][m].pop("locked", None); jwrite(f, P)
    log("المكتب 3", f"بوست {LABELS.get(m, m)} ({p['date']}) انمسح من فيسبوك، رجعته ما منشور" + (f"، والفيديو «{video}» رجع للتسلسل" if video and p.get("kind") == "video" else ""))

def track():
    if not (TOKEN and PAGE):
        raise SystemExit("ماكو مفتاح فيسبوك. شغّل save-fb-token.ps1 أول.")
    reg = jread(OFF3 / "المنشورات.json", [])
    seen = set(jread(OFF3 / "تعليقات مقروءة.json", []))
    cutoff = str(now().date() - dt.timedelta(days=14))
    rows, new_comments, missing = [], [], []
    last = {x["id"]: x for x in (jread(OFF3 / "آخر متابعة.json", {}) or {}).get("posts", [])}
    for p in [x for x in reg if x["date"] >= cutoff]:
        if p.get("archived"):
            if p["id"] in last: rows.append(last[p["id"]])
            continue
        if not ours(p["id"]):      # بوست الصفحة القديمة: نخلي آخر أرقامه ولا نعتبره ممسوح
            if p["id"] in last: rows.append(last[p["id"]])
            continue
        try:
            f = call("GET", p["id"], {"fields": "reactions.summary(total_count).limit(0),comments.summary(total_count).limit(0),shares,permalink_url"})
        except FBError as e:
            if "does not exist" in str(e) and on_page() is not None and p["id"] not in on_page():
                missing.append(p); continue                                 # انمسح من الصفحة (متأكدين من قائمة بوستات الصفحة نفسها)
            rows.append(dict(p, error=str(e))); continue
        row = dict(p, reactions=f.get("reactions", {}).get("summary", {}).get("total_count", 0),
                   comments=f.get("comments", {}).get("summary", {}).get("total_count", 0),
                   shares=f.get("shares", {}).get("count", 0), link=f.get("permalink_url", ""),
                   views=insight(p["id"], "post_media_view"), viewers=insight(p["id"], "post_total_media_view_unique"))
        rows.append(row)
        try:
            cs = call("GET", f"{p['id']}/comments", {"fields": "id,message,from,created_time,comment_count", "filter": "stream", "limit": 100})
            for c in cs.get("data", []):
                if c["id"] not in seen:
                    new_comments.append(dict(id=c["id"], post_id=p["id"], post=f"{p['date']} {LABELS[p['mode']]}",
                                             who=(c.get("from") or {}).get("name", "متابع"), text=c.get("message", ""),
                                             time=c.get("created_time", "")[:16].replace("T", " "),
                                             replied=c.get("comment_count", 0) > 0))
                    seen.add(c["id"])
        except FBError:
            pass
    if len(missing) > 5:
        rreg = jread(OFF3 / "المنشورات.json", [])
        mids = {x["id"] for x in missing}
        for x in rreg:
            if x.get("id") in mids: x["archived"] = True
        jwrite(OFF3 / "المنشورات.json", rreg)
        for p in missing:
            if p["id"] in last: rows.append(last[p["id"]])
        log("المكتب 3", f"{len(missing)} بوست اختفى من الصفحة بنفس الجولة: اعتبرتها مؤرشفة، وما غيرت أي شي")
    else:
        for p in missing: gone(p)
    try:
        pg = call("GET", PAGE, {"fields": "name,followers_count,fan_count"})
    except FBError:
        pg = {}
    hist = jread(OFF3 / "تاريخ الصفحة.json", {})
    hist[str(now().date())] = dict(followers=pg.get("followers_count"), likes=pg.get("fan_count"))
    jwrite(OFF3 / "تاريخ الصفحة.json", hist)
    jwrite(OFF3 / "تعليقات مقروءة.json", sorted(seen))
    allc = jread(OFF3 / "كل التعليقات.json", [])
    jwrite(OFF3 / "كل التعليقات.json", (new_comments + allc)[:500])
    jwrite(OFF3 / "آخر متابعة.json", dict(at=now().strftime("%Y-%m-%d %H:%M"), page=pg, posts=rows, new_comments=new_comments))
    report(pg, rows, new_comments, hist)
    log("المكتب 3", f"متابعة: {len(rows)} بوست، {len(new_comments)} تعليق جديد")

def report(pg, rows, comments, hist):
    days = sorted(hist)
    grow = ""
    if len(days) >= 2 and hist[days[-1]]["followers"] is not None and hist[days[0]]["followers"] is not None:
        grow = f" (من {days[0]}: {hist[days[-1]]['followers'] - hist[days[0]]['followers']:+d})"
    L = [f"# تقرير صفحة الفيسبوك — {now():%Y-%m-%d %H:%M}", "",
         f"**المتابعين:** {pg.get('followers_count', '؟')}{grow} · **الإعجابات:** {pg.get('fan_count', '؟')}", "",
         "## البوستات (آخر 14 يوم)", "| اليوم | النوع | مشاهدات | مشاهدين | تفاعل | تعليقات | مشاركات |", "|---|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: r.get("published_at", ""), reverse=True):
        if r.get("error"):
            L.append(f"| {r['date']} | {r['mode']} | خطأ: {r['error']} | | | | |"); continue
        L.append(f"| {r['date']} | {LABELS[r['mode']]} | {r['views'] if r['views'] is not None else '-'} | "
                 f"{r['viewers'] if r['viewers'] is not None else '-'} | {r['reactions']} | {r['comments']} | {r['shares']} |")
    ok = [r for r in rows if not r.get("error")]
    if ok:
        best = max(ok, key=lambda r: (r["views"] or 0) + 5 * (r["reactions"] + 3 * r["comments"] + 5 * r["shares"]))
        m = [r for r in ok if r["mode"] == "morning"]; e = [r for r in ok if r["mode"] == "evening"]
        avg = lambda xs: round(sum((x["views"] or 0) for x in xs) / len(xs)) if xs else 0
        L += ["", "## الخلاصة",
              f"- أقوى بوست: {best['date']} ({LABELS[best['mode']]}) — {best.get('link','')}",
              f"- معدل مشاهدات الصباح: {avg(m)} · المسا: {avg(e)}"]
    L += ["", f"## تعليقات جديدة ({len(comments)})"]
    L += [f"- [{c['post']}] **{c['who']}** ({c['time']}): {c['text']}{'  ✅ عليه رد' if c['replied'] else '  ⏳ يحتاج رد'}" for c in comments] or ["- ماكو تعليقات جديدة"]
    L += ["", "> الرد على التعليقات يبقى بيدك، المكتب ما يرد بالنيابة عنك."]
    (OFF3 / "تقرير المتابعة.md").write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))

def quick_comments(days=7):
    """فحص سريع كل نص ساعة: تعليقات جديدة على كل بوستات الصفحة (حتى الريلز اللي نزلت من جلسات ثانية)، حتى البوت يدز مسودة الرد بسرعة."""
    if not (TOKEN and PAGE): return 0
    seen = set(jread(OFF3 / "تعليقات مقروءة.json", [])); since = now() - dt.timedelta(days=days); new = []
    reg = {x["id"]: x for x in jread(OFF3 / "المنشورات.json", []) or []}
    try: posts = call("GET", f"{PAGE}/published_posts", {"fields": "id,created_time,message", "since": int(since.timestamp()), "limit": 50}).get("data", [])
    except FBError as e: log("المكتب 3", f"فحص التعليقات: {str(e)[:120]}"); return 0
    for p in posts:
        try: cs = call("GET", f"{p['id']}/comments", {"fields": "id,message,from,created_time,comment_count", "filter": "stream", "limit": 100}).get("data", [])
        except FBError: continue
        r = reg.get(p["id"]); label = f"{r['date']} {LABELS.get(r['mode'], r['mode'])}" if r else (p.get("created_time", "")[:10] + " " + (p.get("message") or "ريل").split("\n")[0][:40])
        for c in cs:
            if c["id"] in seen: continue
            seen.add(c["id"])
            if str((c.get("from") or {}).get("id", "")) == str(PAGE): continue      # ردود الصفحة نفسها
            new.append(dict(id=c["id"], post_id=p["id"], post=label, who=(c.get("from") or {}).get("name", "متابع"), text=c.get("message", ""),
                            time=c.get("created_time", "")[:16].replace("T", " "), replied=c.get("comment_count", 0) > 0))
    jwrite(OFF3 / "تعليقات مقروءة.json", sorted(seen))
    if new:
        jwrite(OFF3 / "كل التعليقات.json", (new + (jread(OFF3 / "كل التعليقات.json", []) or []))[:500])
        try:
            import health; health.comments(maxnew=5)      # مسودة رد من Gemini، والبوت يدزها ويه ✅ (ما ينشر بدون موافقة)
        except Exception as e: log("المكتب 3", f"مسودة الرد: {type(e).__name__}")
        log("المكتب 3", f"فحص التعليقات: {len(new)} تعليق جديد")
    return len(new)

if __name__ == "__main__":
    a = sys.argv[1:] or ["track"]
    if a[0] == "comments":
        print(quick_comments()); sys.exit(0)
    if a[0] == "publish":
        publish(a[1] if len(a) > 1 else "morning")
    elif a[0] == "publish_ig":
        publish_ig(a[1] if len(a) > 1 else "morning")
    elif a[0] == "publish_tg":
        publish_tg(a[1] if len(a) > 1 else "morning")
    elif a[0] == "check_ig":
        print(call("GET", ig_account(), {"fields": "username,followers_count,media_count"}))
    elif a[0] == "check_tg":
        if not TG_READY:
            print("ماكو مفتاح تليغرام")
        else:
            ch = settings().get("telegram_channel", "@goldanalyzerpro")
            me = tg_call("getMe")
            chat = tg_call("getChat", {"chat_id": ch})
            member = tg_call("getChatMember", {"chat_id": ch, "user_id": me["id"]})
            print(f"Bot: @{me.get('username')}, Channel: {chat.get('title')}, Status: {member.get('status')}")
    elif a[0] == "check":
        print(call("GET", PAGE, {"fields": "name,followers_count"}) if TOKEN and PAGE else "ماكو مفتاح")
    else:
        track()
