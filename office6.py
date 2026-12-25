# -*- coding: utf-8 -*-
"""المكتب السادس: مسؤول عن كل منتجاتك على MQL5 (روبوتات، أدوات، مؤشرات).
كل يوم ينشر منتج واحد من الموافق عليهم. من يخلصون يرجع من البداية: نفس الصورة ونص مصاغ من جديد (word6.py).
ما ينشر أي منتج إلا بعد موافقتك عليه من اللوحة.
py office6.py sync            = يستورد الحزمة ويقارنها بالسوق
py office6.py publish <id>    = ينشر منتج موافق عليه
py office6.py auto            = المهمة المجدولة: ينشر المنتج الموافق الجاي"""
import word6
import sys, re, json, time, shutil, hashlib, pathlib, subprocess, datetime as dt
from common import ROOT, OFF2, jread, jwrite, now, log, settings, busy, BUSY
import common

PACK = pathlib.Path(common.P("PACK", r"C:\Users\user\alatabi1\Desktop\facebook\بوستات الروبوتات\products.json"))
MARKET = pathlib.Path(common.P("MARKET", r"C:\Users\user\New folder\MarketMonitor\state.json"))
OFF6 = ROOT / "6 - منتجات MQL5"
STORE, STATE = OFF6 / "المنتجات.json", OFF6 / "الموافقات.json"
GAP = 14      # أقل مسافة بالأيام قبل ما يرجع نفس المنتج (حتى لو الموافق عليهم قليلين)
HERE = pathlib.Path(__file__).resolve().parent

def folder(pid): return OFF6 / "البوستات" / str(pid)
def sha(p): return hashlib.sha1(pathlib.Path(p).read_bytes()).hexdigest()

def posted(pj): return bool(pj.get("fb_post_id") or pj.get("tg_only"))      # بوست التلكرام بس (خطة الفيديو فقط) ينحسب منشور

def sync():
    """ينسخ التصاميم لذاكرة المكتب. البوست المنشور ما يتغير، والتصميم الجديد يحتاج موافقة جديدة."""
    P = jread(PACK, None)
    if not P: return jread(STORE, []) or []
    P = P if isinstance(P, list) else P["products"]; out = []
    for p in sorted(P, key=lambda x: x["order"]):
        src, pid = pathlib.Path(p["image"]), int(p["id"]); f = folder(pid); pj = jread(f / "post.json", {}) or {}
        if not src.exists(): continue
        f.mkdir(parents=True, exist_ok=True); img = f / "صورة 1.png"
        if not img.exists() or sha(img) != sha(src): shutil.copy2(src, img)
        if not posted(pj) and not pj.get("history"):
            jwrite(f / "post.json", dict(pj, mode="product", images=[img.name], caption=p["caption"], status=pj.get("status") or "بانتظار موافقتك", kind=p["name"]))
        out.append({k: p.get(k) for k in ("order", "id", "name", "kind", "kind_ar", "style", "hook", "what", "how", "features", "who", "warning", "caption", "price", "free", "link")})
    jwrite(STORE, out); return out

def sig(pid):
    """بصمة الصورة ومعلومات المنتج: إذا تغيرت تبطل الموافقة. إعادة الصياغة من نفس المعلومات ما تحتاج موافقة جديدة."""
    p = next(x for x in jread(STORE, []) if str(x["id"]) == str(pid))
    return hashlib.sha1((sha(folder(pid) / "صورة 1.png") + p["caption"]).encode()).hexdigest()

def approve(pid, yes=True):
    S = jread(STATE, {}) or {}
    if yes: S[str(pid)] = dict(sig=sig(pid), at=now().strftime("%Y-%m-%d %H:%M"))
    else: S.pop(str(pid), None)
    jwrite(STATE, S)

def approved(pid, S=None):
    a = (S if S is not None else jread(STATE, {}) or {}).get(str(pid)); return bool(a) and a["sig"] == sig(pid)

def market():
    m = jread(MARKET, {}) or {}; return m.get("products", {}), m.get("checked", "")

def problem(p, M):
    """يقارن المنتج بصفحة السوق (مراقب السوق يقراها كل 6 ساعات)."""
    if not M: return ""
    m = M.get(str(p["id"]))
    if not m: return "ما موجود بالسوق هسه"
    free, n = "free" in m["price"].lower(), re.search(r"\d+", m["price"].replace(",", ""))
    if free != bool(p["free"]): return f"السعر تغير بالسوق: {m['price']}"
    if n and n.group() not in re.findall(r"\d+", p["price"]): return f"السعر تغير بالسوق: {m['price']}"
    return ""

def old_posts():
    """منتجات نزلت قبل بالتصميم القديم (بوست العصر أو الإضافي): {id: تاريخ}."""
    out = {}
    for f in sorted(OFF2.rglob("post.json")):
        pj = jread(f, {}) or {}
        if pj.get("fb_post_id"):
            for i in re.findall(r"market/product/(\d+)", pj.get("caption", "")): out[i] = pj.get("date") or pj.get("published_at", "")[:10]
    return out

def items():
    S = jread(STATE, {}) or {}; M, checked = market(); old = old_posts(); out = []
    for p in jread(STORE, []) or []:
        f = folder(p["id"]); pj = jread(f / "post.json", {}) or {}
        times = len(pj.get("history", [])) + posted(pj)
        out.append(dict(p, caption=pj.get("caption", ""), times=times, next=word6.caption(p, p["caption"], times), image=str(f / "صورة 1.png"), approved=approved(p["id"], S), problem=problem(p, M),
                        fb=pj.get("fb_post_id") or "", ig=pj.get("ig_media_id") or "", posted_at=pj.get("published_at", "") if posted(pj) else "",
                        deleted=bool(pj.get("deleted_fb_id")) and not pj.get("fb_post_id"), old=old.get(str(p["id"]), "")))
    have = {str(p["id"]) for p in out}
    return dict(items=out, checked=checked, new=[m["name"] for i, m in M.items() if i not in have])

def queue():
    """الموافق عليهم بالتسلسل: الأقل نشراً أول، والأنواع متداخلة (روبوت، أداة، مؤشر). اللي نزل بالتصميم القديم يجي آخر الدورة الأولى."""
    I = items()["items"]; n = {k: [p["id"] for p in I if p["kind"] == k] for k in {p["kind"] for p in I}}
    mix = lambda p: (n[p["kind"]].index(p["id"]) + .5) / len(n[p["kind"]]); today = now().date()
    rest = lambda p: not p["posted_at"] or (today - dt.date.fromisoformat(p["posted_at"][:10])).days >= GAP
    return sorted([p for p in I if p["approved"] and not p["problem"] and rest(p)], key=lambda p: (p["times"], not p["times"] and bool(p["old"]), mix(p), p["order"]))

def renew(p):
    """يجهز الدورة الجاية: البوست القديم ينحفظ بالسجل، ونص جديد بنفس الصورة."""
    f = folder(p["id"]) / "post.json"; pj = jread(f); h = pj.get("history", [])
    if posted(pj): h = h + [dict(fb=pj.get("fb_post_id"), ig=pj.get("ig_media_id"), at=pj.get("published_at", ""), caption=pj["caption"])]
    jwrite(f, dict(mode="product", images=pj["images"], caption=word6.caption(p, p["caption"], len(h)), status="جاهز للنشر", kind=p["name"], history=h))

def publish(pid):
    p = next((x for x in items()["items"] if str(x["id"]) == str(pid)), None)
    if not p: raise SystemExit("ما لكيت هالمنتج")
    if not p["approved"]: raise SystemExit(f"{p['name']} بعدك ما وافقت عليه")
    if p["problem"]: raise SystemExit(f"{p['name']}: {p['problem']}")
    if p["posted_at"][:10] == str(now().date()): raise SystemExit(f"{p['name']} منشور اليوم، ما نعيده بنفس اليوم")
    if p["posted_at"]: renew(p)
    for step in (("office3.py", "publish", f"product-{pid}"), ("office3.py", "track")):
        r = subprocess.run([sys.executable, *step], cwd=HERE, env={**__import__("os").environ, "PYTHONIOENCODING": "utf-8"}, capture_output=True, text=True, encoding="utf-8")
        if r.returncode: raise SystemExit((r.stderr or r.stdout)[-300:])

def auto():
    st = settings(); s = st["products"]
    if not s["on"] or not st["auto_publish"]: return
    import run_all
    if run_all.missed("products", st): log("المكتب 6", "فات وقت بوست المنتج بأكثر من 3 ساعات، تخطيناه"); return
    sync(); last = max([p["posted_at"][:10] for p in items()["items"] if p["posted_at"]] or [""])
    if last and (now().date() - dt.date.fromisoformat(last)).days < s["every"]: return
    q = queue()
    if not q: log("المكتب 6", f"ماكو منتج جاهز اليوم: إما تنتظر موافقتك، أو كلهم نزلوا قبل أقل من {GAP} يوم"); return
    for _ in range(60):
        if not busy(): break
        time.sleep(10)
    BUSY.touch()
    try: publish(q[0]["id"])
    finally: BUSY.unlink(missing_ok=True)

if __name__ == "__main__":
    a = sys.argv[1:] or ["sync"]
    try:
        if a[0] == "sync": print(len(sync()))
        elif a[0] == "publish": publish(a[1])
        elif a[0] == "auto": auto()
    except SystemExit as e: log("المكتب 6", f"ما انتشر: {e}"); sys.exit(1)
    except Exception as e: log("المكتب 6", f"خطأ: {type(e).__name__}: {str(e)[:200]}"); sys.exit(1)
