# -*- coding: utf-8 -*-
"""المكتب 8: المراجعة والجودة. كل بوست يمر عليه قبل النشر (بعد مكتب الفرز):
- الكلام فارغ ← يوقف.
- وعود أرباح (ربح مضمون، بدون خسارة...) ← يوقف.
- إعلان أو منتج أو روبوت بدون تحذير مخاطر ← يضيف سطر التحذير بنفسه.
- الصور أو الفيديو مفقودة أو صغيرة ← يوقف.
- رابط مكسور الشكل ← يوقف.
ويسجل كلشي بـ «سجل الجودة.json». البوست اللي يوكفه ينكتب عليه السبب ويبين باللوحة."""
import re
from common import OFF3, now, jread, jwrite, log, category

LEDGER = OFF3 / "سجل الجودة.json"
PROMISE = re.compile(r"ربح(?:ك)? مضمون|أرباح مضمونة|ارباح مضمونة|مضمون ?100|بدون (?:أي )?خسار|ما (?:راح )?(?:تخسر|يخسر)|لا يخسر|اربح يومي|أرباح يومية مضمونة|"
                     r"guaranteed (?:profit|return)|risk[- ]free|no[- ]loss|never lose", re.I)
RISK_RE = re.compile(r"تحذير|مخاطر|المخاطرة|خطر|risk", re.I)
RISK_LINE = "⚠️ التداول فيه مخاطرة عالية وممكن تخسر جزء أو كل رأس مالك. جرّب على حساب تجريبي أول، وهذا مو نصيحة مالية."
AD_KINDS = {"robot", "program", "appvid", "appreel"}
URL = re.compile(r"https?://\S+")
GOOD_URL = re.compile(r"^https?://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/\S*)?$")

def is_ad(mode, post):
    return mode.startswith("product-") or mode == "promo" or post.get("kind") in AD_KINDS

def review(mode, post, folder):
    """يرجع (ok, مشاكل, تصليحات). يصلح التحذير بالبوست نفسه."""
    issues, fixes = [], []
    cap = (post.get("caption") or "").strip()
    if not cap and not post.get("images"): issues.append("البوست فارغ")
    for m in PROMISE.finditer(cap):
        near = cap[max(0, m.start() - 60):m.end() + 40]
        if re.search(r"سند|السندات|bond|treasur|فائدة البنك|وديعة", near, re.I): continue      # شرح عائد السندات، مو وعد
        issues.append(f"وعد أرباح: «{m.group(0)}»"); break
    if is_ad(mode, post) and cap and not RISK_RE.search(cap):
        post["caption"] = cap + "\n\n" + RISK_LINE; fixes.append("ضفت تحذير المخاطر")
    if cap and not post.get("phrase") and not mode.startswith("own-") and not re.search(r"^👇", post["caption"], re.M):      # جملة تفاعل بالدور حسب نوع البوست
        try:
            import phrases
            post["caption"] = phrases.add_end(post["caption"], phrases.ctx_of(mode, post), video=bool(post.get("video") or post.get("reel") or mode.startswith("short-"))); post["phrase"] = True; fixes.append("ضفت جملة تفاعل")
        except Exception as e: log("الجودة", f"جملة التفاعل ما انضافت: {e}")
    for name in post.get("images") or []:
        f = folder / name
        if not f.exists() or f.stat().st_size < 5000: issues.append(f"الصورة {name} مفقودة أو تالفة"); continue
        try:
            from PIL import Image
            with Image.open(f) as im:
                if min(im.size) < 500: issues.append(f"الصورة {name} صغيرة ({im.size[0]}×{im.size[1]})")
        except Exception: pass
    v = post.get("video")
    if isinstance(v, str) and v.lower().endswith((".mp4", ".mov")) and not (folder / v).exists(): issues.append("ملف الفيديو مفقود")
    for u in URL.findall(cap) + ([post["link"]] if post.get("link") else []):
        u = u.rstrip(".,،)»\"'")
        if not GOOD_URL.match(u): issues.append(f"رابط شكله غلط: {u[:60]}")
    return not issues, issues, fixes

def record(mode, post, ok, issues, fixes):
    L = jread(LEDGER, []) or []
    L.append(dict(date=str(now().date()), at=now().strftime("%Y-%m-%d %H:%M"), mode=mode, kind=post.get("kind"),
                  title=(post.get("title") or (post.get("caption") or "").split("\n")[0])[:90], ok=ok, issues=issues, fixes=fixes))
    jwrite(LEDGER, L[-2000:])

def gate(mode, post, folder):
    """يتنادى قبل النشر. يرجع True إذا يمشي البوست."""
    if post.get("quality_ok"): return True            # موافقة يدوية على بوست وقفه المكتب
    ok, issues, fixes = review(mode, post, folder)
    record(mode, post, ok, issues, fixes)
    if fixes: jwrite(folder / "post.json", post)
    if ok:
        if fixes: log("الجودة", f"بوست {mode}: {'، '.join(fixes)}")
        return True
    post.update(status="أوقفته الجودة", quality_issues=issues, cancelled=True); jwrite(folder / "post.json", post)
    log("الجودة", f"وقفت بوست {mode}: {'، '.join(issues)}")
    return False

def today():
    d = str(now().date()); L = [e for e in jread(LEDGER, []) or [] if e["date"] == d]
    return dict(checked=len(L), stopped=sum(not e["ok"] for e in L), fixed=sum(bool(e["fixes"]) for e in L),
                items=[e for e in reversed(L) if not e["ok"] or e["fixes"]][:12])

if __name__ == "__main__":
    import json; print(json.dumps(today(), ensure_ascii=False, indent=1))
