# -*- coding: utf-8 -*-
"""التيك توك: نفس بوست الفيسبوك (صور ونص) ينزل بحساب @gold_analizer عن طريق Buffer.
المفتاح يحفظه المستخدم بـ save-buffer-key-clip.ps1، ومفاتيح Buffer تنتهي بعد 30 يوم."""
import sys
import re
import urllib.request
import urllib.error
import json
import time
from common import OFF3, now, jread, jwrite, log, settings, route
import office3

API = "https://api.buffer.com"
UPLOAD = "https://uploads.buffer.com/uploads/url"
ORG = "6b17a4434fb7683e9f85618b"
CH = settings().get("tiktok_channel", "6b17a4e35ead0a865d5453d0")
YT = settings().get("youtube_channel", "6b17a4ba5ead0a865d54525c")
KEY = office3.secret("BUFFER_API_KEY")

class TTError(Exception):
    pass

def req(url, body, extra_headers=None):
    # إرسال طلب HTTP إلى Buffer
    h = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "User-Agent": "GoldOffices/1.0"}
    if extra_headers: h.update(extra_headers)
    try:
        req_obj = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), headers=h, method="POST")
        with urllib.request.urlopen(req_obj, timeout=90) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", errors="ignore")
        if e.code == 401:
            raise TTError("مفتاح Buffer انتهى أو انمسح، سوّي مفتاح جديد وشغّل save-buffer-key-clip.ps1") from None
        raise TTError(f"{e.code}: {msg[:200]}") from None
    except (urllib.error.URLError, OSError):
        raise TTError("ما كدرت أوصل لـ Buffer") from None

def gql(query, variables=None):
    # استعلام GraphQL
    res = req(API, {"query": query, "variables": variables or {}})
    if "errors" in res:
        raise TTError(res["errors"][0].get("message", "GraphQL Error"))
    return res.get("data", {})

def image_urls(post, folder):
    # جلب روابط الصور الأوسع من فيسبوك
    pids = post.get("fb_photo_ids", [])
    if not pids:
        raise TTError("البوست ما منشور بفيسبوك بعد")
    urls = []
    for pid in pids[:35]:
        res = office3.call("GET", pid, {"fields": "images"})
        imgs = res.get("images", [])
        if imgs:
            widest = max(imgs, key=lambda x: x.get("width", 0))
            urls.append(widest["source"])
    return urls

def upload(url, name):
    # رفع الصورة إلى Buffer
    res = req(UPLOAD, {"url": url, "metadata": {"name": name, "organizationId": ORG}}, {"Prefer": "wait=30"})
    status = res.get("status")
    aid = res.get("id")
    if status in ("ready", "processing") and aid:
        return aid
    raise TTError("Buffer ما قبل الصورة")

def title(caption):
    # استخراج عنوان الفيديو لتيك توك (أقل من 90 حرف)
    if not caption: return ""
    lines = [l.strip() for l in caption.splitlines() if l.strip()]
    if not lines: return ""
    line = re.sub(r'^[^\w\u0600-\u06FF]+', '', lines[0])
    if office3.tg_len(line) <= 90: return line
    sub = ""
    for char in line:
        if office3.tg_len(sub + char) > 90: break
        sub += char
    m = re.search(r'\s+\S*$', sub)
    if m and m.start() > 0: sub = sub[:m.start()]
    return sub.strip()

def text(caption, limit=4000):
    # قص النص ليتناسب مع حدود تيك توك (4000 حرف)
    if not caption: return ""
    if office3.tg_len(caption) <= limit: return caption
    sub = ""
    for char in caption:
        if office3.tg_len(sub + char) > limit: break
        sub += char
    idx = sub.rfind('\n')
    if idx != -1: sub = sub[:idx]
    return sub.strip()

def jpg(path, i):
    # التيك توك ما يقبل PNG
    import subprocess, tempfile
    from pathlib import Path
    out = Path(tempfile.mkdtemp()) / f"slide-{i}.jpg"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-frames:v", "1", "-q:v", "2", str(out)], capture_output=True, text=True)
    if r.returncode or not out.exists(): raise TTError("ما كدرت أحول الصورة: " + (r.stderr or "")[-120:])
    return out

def upload_file(path):
    # رفع ملف من الحاسبة (tus بطلب واحد)
    import base64
    b = path.read_bytes(); md = ",".join(f"{k} {base64.b64encode(v.encode()).decode()}" for k, v in (("filename", path.name.encode("ascii", "ignore").decode() or "reel.mp4"), ("organizationId", ORG)))
    r = urllib.request.Request("https://uploads.buffer.com/uploads", data=b, method="POST", headers={"Authorization": f"Bearer {KEY}", "Tus-Resumable": "1.0.0",
        "Upload-Length": str(len(b)), "Upload-Metadata": md, "Content-Type": "application/offset+octet-stream", "User-Agent": "GoldOffices/1.0"})
    try:
        with urllib.request.urlopen(r, timeout=600) as x: res = json.loads(x.read())
    except urllib.error.HTTPError as e: raise TTError(f"{e.code}: رفع الفيديو انرفض") from None
    except (urllib.error.URLError, OSError): raise TTError("ما كدرت أرفع الفيديو لـ Buffer") from None
    if not res.get("id"): raise TTError("Buffer ما قبل الفيديو")
    return res["id"]

POST = '''mutation($input: CreatePostInput!){ createPost(input:$input){ __typename ... on PostActionSuccess { post { id status } } ... on MutationError { message } } }'''

def create(post, assets, video=False):
    cap = post.get("caption", "")
    tik = {"isAiGenerated": True} if video else {"title": title(cap), "isAiGenerated": True}
    inp = {"channelId": CH, "schedulingType": "automatic", "mode": "shareNow", "text": text(cap, 2200 if video else 4000),
           "assets": assets, "metadata": {"tiktok": tik}, "source": "gold-offices"}
    res = gql(POST, {"input": inp}).get("createPost", {})
    if res.get("__typename") != "PostActionSuccess": raise TTError(res.get("message", "خطأ في النشر"))
    return res["post"]["id"]

def wait(pid, secs=180):
    """ننتظر التيك توك يقبل البوست أو يرفضه، حتى ما نحسبه منشور وهو ما نزل."""
    t0 = time.time()
    while time.time() - t0 < secs:
        p = gql("query($i:PostInput!){ post(input:$i){ status externalLink error { message } } }", {"i": {"id": pid}})["post"]
        if p["status"] in ("sent", "error"): return p
        time.sleep(10)
    return dict(status="waiting")

def publish_tt(mode, d=None):
    # نشر البوست بالتيك توك: صور أول، وإذا التيك توك رفض الصور نسوي منها فيديو
    d = d or now().date(); folder = office3.post_dir(mode, d); ppath = folder / "post.json"; post = jread(ppath)
    if not post: raise SystemExit(f"ماكو بوست جاهز بـ {folder}")
    if post.get("tt_post_id"): print("منشور بالتيك توك من قبل:", post["tt_post_id"]); return
    if not KEY: raise TTError("ماكو مفتاح Buffer")
    if office3.vfile(post):      # فيديو جاهز (شرح البرنامج): يرتفع مباشرة بدون محاولة الصور
        pid = create(post, [{"video": {"id": upload_file(folder / office3.vfile(post))}}], video=True)
        r = wait(pid, 300); post["tt_video"] = True
        if r["status"] != "sent": jwrite(ppath, post); raise TTError("التيك توك رفض الفيديو: " + ((r.get("error") or {}).get("message") or r["status"])[:150])
        return tt_done(mode, ppath, post, pid, r)
    if not post.get("images"): return
    r = dict(status="error", error=None)
    if not post.get("tt_video"):
        if post.get("fb_photo_ids") and office3.ours(post.get("fb_post_id")):
            ids = [upload(u, f"{mode}-{i}.jpg") for i, u in enumerate(image_urls(post, folder), 1)]
        else: ids = [upload_file(jpg(folder / n, i)) for i, n in enumerate(post["images"][:35], 1)]      # فيسبوك واكف: نرفع الصور نفسها
        pid = create(post, [{"image": {"id": x}} for x in ids])
        r = wait(pid)
    if r["status"] != "sent":
        why = (r.get("error") or {}).get("message", "") or r["status"]
        if r.get("status") == "waiting": raise TTError("التيك توك بعده ما رد على بوست الصور، شوفه بـ Buffer")
        log("المكتب 3", f"التيك توك رفض بوست الصور ({why[:120]})، أسوي فيديو بداله")
        import extra
        if not (folder / "ريلز.mp4").exists() or (folder / "ريلز.mp4").stat().st_size < 10000: extra.make_reel(folder, post["images"], post.get("caption", ""))
        pid = create(post, [{"video": {"id": upload_file(folder / "ريلز.mp4")}}], video=True)
        r = wait(pid, 300)
        post["tt_video"] = True
        if r["status"] != "sent": jwrite(ppath, post); raise TTError("التيك توك رفض الفيديو هم: " + ((r.get("error") or {}).get("message") or r["status"])[:150])
    tt_done(mode, ppath, post, pid, r)

def tt_done(mode, ppath, post, pid, r):
    post.update(tt_post_id=pid, tt_link=r.get("externalLink")); jwrite(ppath, post)
    pfile = OFF3 / "المنشورات.json"; plist = jread(pfile, [])
    for x in plist:
        if x.get("id") == post.get("fb_post_id"): x["tt_post_id"] = pid
    jwrite(pfile, plist)
    log("المكتب 3", f"انتشر بالتيك توك بوست {mode}" + (" (فيديو)" if post.get("tt_video") else "") + f": {r.get('externalLink') or pid}")
    print("انتشر بالتيك توك:", r.get("externalLink") or pid)

YT_FOOTER = """——————————
🌐 موقع برنامج محلل الذهب: https://gold-analyzer-pro.pages.dev
🤖 روبوتاتي ومؤشراتي على سوق MQL5: https://www.mql5.com/en/users/abdmoh94m/seller
📢 تابع قناتنا على التلغرام: https://t.me/goldanalyzerpro
💬 تلغرام للتواصل: https://t.me/Gold_ap2

⚠️ تنبيه المخاطر: التداول بالذهب والفوركس فيه مخاطرة عالية وقد تخسر رأس مالك بالكامل. هذا الفيديو تعليمي فقط وليس نصيحة استثمارية. النتائج السابقة لا تضمن النتائج المستقبلية."""      # ذيل وصف كل فيديو يوتيوب (قاعدة المستخدم)

def publish_yt(mode, d=None):
    """ريل فيديو عمودي -> يوتيوب شورتس بقناة محلل الذهب عن طريق Buffer."""
    d = d or now().date(); folder = office3.post_dir(mode, d); ppath = folder / "post.json"; post = jread(ppath)
    if not post: raise SystemExit(f"ماكو بوست جاهز بـ {folder}")
    if post.get("yt_post_id"): print("منشور باليوتيوب من قبل:", post["yt_post_id"]); return
    if not KEY: raise TTError("ماكو مفتاح Buffer")
    if not office3.vfile(post): raise TTError("البوست ما بيه فيديو")
    vid = upload_file(folder / office3.vfile(post))
    yt = {"type": "short", "title": (post.get("yt_title") or post.get("title") or "محلل الذهب برو")[:100], "categoryId": "27",
          "privacy": "public", "madeForKids": False, "isAiGenerated": True, "notifySubscribers": True}
    cap = re.sub(r"\n*📢 تابع قناتنا على التلكرام:[^\n]*", "", post.get("caption", "")).strip()      # الذيل الثابت بيه التلكرام
    if "gold-analyzer-pro.pages.dev" not in cap: cap = cap + "\n\n" + YT_FOOTER
    inp = {"channelId": YT, "schedulingType": "automatic", "mode": "shareNow", "text": text(cap, 4900),
           "assets": [{"video": {"id": vid}}], "metadata": {"youtube": yt}, "source": "gold-offices"}
    res = gql(POST, {"input": inp}).get("createPost", {})
    if res.get("__typename") != "PostActionSuccess": raise TTError(res.get("message", "خطأ في النشر"))
    pid = res["post"]["id"]; r = wait(pid, 300)
    post = jread(ppath) or post
    if r["status"] != "sent":
        post["yt_pending"] = pid; jwrite(ppath, post)
        raise TTError("يوتيوب ما نشر الفيديو بعد: " + ((r.get("error") or {}).get("message") or r["status"])[:150])
    post.update(yt_post_id=pid, yt_link=r.get("externalLink")); post.pop("yt_pending", None); jwrite(ppath, post)
    log("المكتب 3", f"انتشر باليوتيوب بوست {mode}: {r.get('externalLink') or pid}")
    print("انتشر باليوتيوب:", r.get("externalLink") or pid)

def check():
    # التحقق من حساب تيك توك وحالته
    q = f'{{ account {{ email }} channels(input:{{organizationId:"{ORG}"}}){{ id service name isDisconnected }} }}'
    for c in gql(q).get("channels", []):
        if c.get("service") == "tiktok":
            print(f"{c.get('name')}: {'مفصول' if c.get('isDisconnected') else 'متصل'}")

# ------------------------------------------------------------------ قائمة الانتظار: التيك توك يسمح بحد فيديوهات باليوم
WAIT = OFF3 / "التيك توك بالانتظار.json"
def is_limit(e): return bool(re.search(r"daily|maximum number|posting limit", str(e), re.I))

def later(mode, d, why=""):
    """بوست رفضه التيك توك لأن الحد اليومي خلص: يبقى بالانتظار ويرجع يتجرب بالترتيب."""
    q = jread(WAIT, []) or []
    if not any(x["mode"] == mode and x["date"] == str(d) for x in q):
        q.append(dict(mode=mode, date=str(d), at=now().strftime("%Y-%m-%d %H:%M"), tries=0)); jwrite(WAIT, q)

def run_queue():
    """كل ساعتين: ينشر اللي بالانتظار بالترتيب، ويوقف أول ما يكول التيك توك الحد بعده خالص."""
    import datetime
    q = sorted(jread(WAIT, []) or [], key=lambda x: x["at"]); left = []
    for i, x in enumerate(q):
        d = datetime.date.fromisoformat(x["date"]); f = office3.post_dir(x["mode"], d) / "post.json"; p = jread(f, {}) or {}
        if not (p.get("fb_post_id") or p.get("tg_message_id")) or p.get("cancelled") or p.get("tt_post_id") or not route(x["mode"], p)["tiktok"] or office3.video_only(x["mode"], p):
            continue                                   # انمسح أو انلغى أو انتشر: يطلع من الانتظار
        try:
            publish_tt(x["mode"], d); log("المكتب 3", f"التيك توك: انتشر من قائمة الانتظار بوست {x['mode']} ({x['date']})")
        except Exception as e:
            if is_limit(e): left += q[i:]; break     # الحد بعده خالص: الباقي ينتظر
            x["tries"] = x.get("tries", 0) + 1
            if x["tries"] < 4: left.append(x)
            else: log("المكتب 3", f"التيك توك: شلت {x['mode']} من الانتظار بعد 4 محاولات: {str(e)[:150]}")
    jwrite(WAIT, left)
    return left

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(1)
    cmd = sys.argv[1]
    try:
        if cmd == "publish" and len(sys.argv) >= 3: publish_tt(sys.argv[2])
        elif cmd == "publish_yt" and len(sys.argv) >= 3: publish_yt(sys.argv[2])
        elif cmd == "check": check()
        elif cmd == "queue":
            try: print("بالانتظار:", len(run_queue()))
            finally:      # نفس المهمة تكمل بوستات إنستغرام اللي وكفها حد الطلبات
                try: print("إنستغرام بالانتظار:", office3.ig_queue())
                except Exception as e: log("المكتب 3", f"قائمة إنستغرام: {e}")
    except TTError as e:
        print(e, file=sys.stderr)
        sys.exit(1)
