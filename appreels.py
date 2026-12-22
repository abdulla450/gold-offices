# -*- coding: utf-8 -*-
"""ريلز شرح البرنامج: ريل واحد كل يوم من 28 ريل (كل ريل ميزة من محلل الذهب برو)، بالترتيب، ولا يتكرر.
ينتشر بفيسبوك + إنستغرام + التيك توك + يوتيوب شورتس (Buffer) + قناة التعليم بالتلكرام.
الريل ينحسب منتهي أول ما ينتشر بأي منصة، حتى ما ينعاد باليوم اللي بعده.
py appreels.py prepare | run | list"""
import sys, shutil
from common import ROOT, OFF2, jread, jwrite, log, now, settings

STOCK = ROOT / "9 - ريلز شرح البرنامج"
STATE = STOCK / "الحالة.json"
MODE = "short-برنامج"
IDS = ("fb_post_id", "tg_message_id", "tt_post_id", "yt_post_id", "ig_media_id", "ig_post_id")

def parts(): return sorted(jread(STOCK / "parts.json", []) or [], key=lambda p: p["n"])
def done(): return (jread(STATE, {}) or {}).get("done", [])
def folder(d=None): return OFF2 / str(d or now().date()) / "شورت" / "برنامج"

def mark(rid):
    s = jread(STATE, {}) or {}; L = s.setdefault("done", [])
    if rid not in L: L.append(rid); jwrite(STATE, s)

def today():
    """يجهز ريل اليوم (بدون نشر). يرجع الوضع أو None إذا خلصت الريلز."""
    f = folder()
    if (f / "post.json").exists(): return MODE
    left = [p for p in parts() if p["id"] not in done()]
    if not left:
        log("ريلز البرنامج", "خلصت كل الريلز"); return None
    p = left[0]; src = STOCK / p["file"]; f.mkdir(parents=True, exist_ok=True)
    if src.exists(): shutil.copy2(src, f / "فيديو.mp4")
    elif p.get("url"):      # الفيديوهات بموقع Cloudflare حتى مستودع البيانات يبقى صغير: ننزل ريل اليوم بس
        import urllib.request
        try:
            with urllib.request.urlopen(urllib.request.Request(p["url"], headers={"User-Agent": "GoldOffices/1.0"}), timeout=120) as r: (f / "فيديو.mp4").write_bytes(r.read())
        except Exception as e:
            log("ريلز البرنامج", f"ما كدرت أنزل الريل {p['id']}: {type(e).__name__}"); return None
        if (f / "فيديو.mp4").stat().st_size < 100000: log("ريلز البرنامج", f"ملف الريل {p['id']} ناقص"); (f / "فيديو.mp4").unlink(); return None
    else:
        log("ريلز البرنامج", f"ملف الريل {p['file']} مفقود"); return None
    jwrite(f / "post.json", dict(mode="short", kind="appreel", video="فيديو.mp4", images=[], caption=p["caption"], title=p["title"],
                                 part=p["n"], reel_id=p["id"], youtube=True, yt_title=p.get("yt_title") or p["title"],
                                 status="جاهز للنشر", date=str(now().date())))
    return MODE

def settle():
    """إذا انتشر بأي منصة ينحسب الريل منتهي."""
    pj = jread(folder() / "post.json", {}) or {}
    if pj.get("reel_id") and any(pj.get(k) for k in IDS): mark(pj["reel_id"]); return True
    return False

def run():
    if not (settings().get("appreels") or {}).get("on", True):
        log("ريلز البرنامج", "معطل من الإعدادات"); return
    mode = today()
    if not mode or not settings().get("auto_publish", True): return
    import office3
    try: office3.publish(mode)
    finally:
        if settle(): log("ريلز البرنامج", f"انتشر ريل اليوم: {(jread(folder() / 'post.json', {}) or {}).get('title')}")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "list"
    if cmd == "prepare": print(today())
    elif cmd == "run": run()
    elif cmd == "list":
        D = done()
        for p in parts(): print(p["n"], p["id"], "✓" if p["id"] in D else "-", p["title"])
    else: print(__doc__)
