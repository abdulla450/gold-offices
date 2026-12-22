# -*- coding: utf-8 -*-
"""لوحة تحكم مكاتب الذهب: تفتح بالمتصفح على http://127.0.0.1:8765
تعرض الحالة والأرقام والتعليقات، وتعدل الأوقات وعدد البوستات وتفاصيلها.
تشغيل: pyw -3 panel.py  (أو الاختصار «لوحة مكاتب الذهب»)"""
import office5, office6
import json, sys, subprocess, threading, webbrowser, urllib.parse, mimetypes, pathlib, os
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from common import (MT5, OFF1, POSES, LABELS, LEVELS, WEEKEND, MODES, ROOT, OFF2, OFF3, FONTS, SETTINGS, settings, jread, jwrite, now, log, CODE, DAYS, SITE)

PORT = 8765
PYW = __import__("common").P("PYW", r"C:\Windows\pyw.exe")
RUN = str(CODE / "run_all.py")
SLIDES = ["الغلاف (ثابت)", "الاتجاه والمؤشرات", "سلم الدعم والمقاومة", "دقة المؤشرات", "الأخبار والأسواق", "الختام والروابط"]

def ps(script):
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                       capture_output=True, text=True, encoding="utf-8", errors="replace",
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.returncode, (r.stdout + r.stderr).strip()

def tasks():
    code, out = ps("Get-ScheduledTask -TaskName 'Gold Offices*' | ForEach-Object { $i = $_ | Get-ScheduledTaskInfo; "
                   "[pscustomobject]@{name=$_.TaskName; state=[string]$_.State; next=if($i.NextRunTime){$i.NextRunTime.ToString('yyyy-MM-dd HH:mm')}else{''}; "
                   "last=if($i.LastRunTime -and $i.LastRunTime.Year -gt 2000){$i.LastRunTime.ToString('yyyy-MM-dd HH:mm')}else{''}} } | ConvertTo-Json -Compress")
    try:
        t = json.loads(out) if out else []
        return t if isinstance(t, list) else [t]
    except Exception:
        return []

def apply_schedule(st):
    """يطبق الأوقات على مهام ويندوز."""
    import common
    if common.cloud_live(): return 0, "ok"      # النشر بالسحابة: ما نرجع نشغل مهام الحاسبة
    q = lambda s: s.replace("'", "''")
    lines = ["$ErrorActionPreference='Stop'",
             "$set=try{(Get-ScheduledTask -TaskName 'Gold Offices - Morning Post' -ErrorAction Stop).Settings}catch{New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 2)}",
             f"function Mk($n,$a,$t,$w){{ $act=New-ScheduledTaskAction -Execute '{PYW}' -Argument ('-3 \"{q(RUN)}\" '+$a) -WorkingDirectory '{q(str(CODE))}'; "
             "if($w){$tr=New-ScheduledTaskTrigger -Weekly -DaysOfWeek $w -At $t}else{$tr=New-ScheduledTaskTrigger -Daily -At $t}; Register-ScheduledTask -TaskName $n -Action $act -Trigger $tr -Settings $set -Force | Out-Null }"]
    for mode, (_, _, name) in MODES.items():
        lines.append(f"Mk '{name}' '{mode}' '{st[mode]['time']}'" + (f" '{({5: 'Saturday', 6: 'Sunday'})[WEEKEND[mode]]}'" if mode in WEEKEND else ""))
        lines.append(f"{'Enable' if st[mode]['on'] else 'Disable'}-ScheduledTask -TaskName '{name}' | Out-Null")
    lines.append("Get-ScheduledTask -TaskName 'Gold Offices - Tracking*' | Unregister-ScheduledTask -Confirm:$false")
    for i, t in enumerate(st["track_times"], 1):
        lines.append(f"Mk 'Gold Offices - Tracking {i}' 'track' '{t}'")
    lines += [f"$act=New-ScheduledTaskAction -Execute '{PYW}' -Argument '-3 \"{q(str(CODE / 'office6.py'))}\" auto' -WorkingDirectory '{q(str(CODE))}'",
              f"$tr=New-ScheduledTaskTrigger -Daily -At '{st['products']['time']}'",
              "Register-ScheduledTask -TaskName 'Gold Offices - Products' -Action $act -Trigger $tr -Settings $set -Force | Out-Null",
              f"{'Enable' if st['products']['on'] else 'Disable'}-ScheduledTask -TaskName 'Gold Offices - Products' | Out-Null"]
    sh = st.get("short") or dict(on=True, time="11:00")        # الشورت اليومي
    lines += [f"$act=New-ScheduledTaskAction -Execute '{PYW}' -Argument '-3 \"{q(str(CODE / 'shortd.py'))}\" run' -WorkingDirectory '{q(str(CODE))}'",
              f"$tr=New-ScheduledTaskTrigger -Daily -At '{sh['time']}'",
              "Register-ScheduledTask -TaskName 'Gold Offices - Short' -Action $act -Trigger $tr -Settings $set -Force | Out-Null",
              f"{'Enable' if sh['on'] else 'Disable'}-ScheduledTask -TaskName 'Gold Offices - Short' | Out-Null"]
    lines += [f"$act=New-ScheduledTaskAction -Execute '{PYW}' -Argument '-3 \"{q(str(CODE / 'owner.py'))}\" poll' -WorkingDirectory '{q(str(CODE))}'",
              "$tr=New-ScheduledTaskTrigger -Once -At (Get-Date).Date -RepetitionInterval (New-TimeSpan -Minutes 5)",
              "Register-ScheduledTask -TaskName 'Gold Offices - Owner Bot' -Action $act -Trigger $tr -Settings $set -Force | Out-Null"]      # بوتك الخاص: مسودات الردود + تقرير الاثنين
    lines += [f"$act=New-ScheduledTaskAction -Execute '{PYW}' -Argument '-3 \"{q(str(CODE / 'alerts.py'))}\"' -WorkingDirectory '{q(str(CODE))}'",
              "$tr=New-ScheduledTaskTrigger -Once -At (Get-Date).Date -RepetitionInterval (New-TimeSpan -Minutes 5)",
              "Register-ScheduledTask -TaskName 'Gold Offices - Alerts' -Action $act -Trigger $tr -Settings $set -Force | Out-Null",
              f"{'Enable' if st['alerts']['on'] else 'Disable'}-ScheduledTask -TaskName 'Gold Offices - Alerts' | Out-Null"]
    lines += [f"$act=New-ScheduledTaskAction -Execute '{PYW}' -Argument '-3 \"{q(str(CODE / 'tgnews.py'))}\"' -WorkingDirectory '{q(str(CODE))}'",
              f"$tr=New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddMinutes(2) -RepetitionInterval (New-TimeSpan -Minutes {st['tg_news']['every']})",
              "Register-ScheduledTask -TaskName 'Gold Offices - Telegram News' -Action $act -Trigger $tr -Settings $set -Force | Out-Null",
              f"{'Enable' if st['tg_news']['on'] else 'Disable'}-ScheduledTask -TaskName 'Gold Offices - Telegram News' | Out-Null"]
    lines += [f"$act=New-ScheduledTaskAction -Execute '{PYW}' -Argument '-3 \"{q(str(CODE / 'tt.py'))}\" queue' -WorkingDirectory '{q(str(CODE))}'",
              "$tr=New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddMinutes(20) -RepetitionInterval (New-TimeSpan -Hours 2)",
              "Register-ScheduledTask -TaskName 'Gold Offices - TikTok Queue' -Action $act -Trigger $tr -Settings $set -Force | Out-Null",
              f"{'Enable' if (st.get('share_tiktok', True) or st.get('share_instagram', True)) else 'Disable'}-ScheduledTask -TaskName 'Gold Offices - TikTok Queue' | Out-Null"]
    lines += [f"$act=New-ScheduledTaskAction -Execute '{PYW}' -Argument '-3 \"{q(str(CODE / 'radar.py'))}\"' -WorkingDirectory '{q(str(CODE))}'",
              "$tr=New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddMinutes(10) -RepetitionInterval (New-TimeSpan -Minutes 30)",
              "Register-ScheduledTask -TaskName 'Gold Offices - Radar' -Action $act -Trigger $tr -Settings $set -Force | Out-Null"]      # مكتب الرادار كل نص ساعة
    lines += [f"$act=New-ScheduledTaskAction -Execute '{PYW}' -Argument '-3 \"{q(str(CODE / 'brain.py'))}\"' -WorkingDirectory '{q(str(CODE))}'",
              "$tr=New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddMinutes(15) -RepetitionInterval (New-TimeSpan -Minutes 30)",
              "Register-ScheduledTask -TaskName 'Gold Offices - Brain' -Action $act -Trigger $tr -Settings $set -Force | Out-Null"]      # العقل بعد الرادار بخمس دقايق
    lines += [f"$act=New-ScheduledTaskAction -Execute '{PYW}' -Argument '-3 \"{q(str(CODE / 'health.py'))}\"' -WorkingDirectory '{q(str(CODE))}'",
              "$tr=New-ScheduledTaskTrigger -Once -At (Get-Date).Date.AddMinutes(25) -RepetitionInterval (New-TimeSpan -Hours 1)",
              "Register-ScheduledTask -TaskName 'Gold Offices - Health' -Action $act -Trigger $tr -Settings $set -Force | Out-Null"]      # المتابعة وصحة النظام كل ساعة
    lines.append("'ok'")
    return ps("; ".join(lines))

def valid_time(t):
    try:
        h, m = t.strip().split(":"); h, m = int(h), int(m)
        return 0 <= h < 24 and 0 <= m < 60 and f"{h:02d}:{m:02d}"
    except Exception:
        return False

_vp = {"t": 0}
def vplan():
    """خطة المكتب 7: تتحدث بالخلفية كل 20 دقيقة (تقرا القناة من النت)، واللوحة تقرا آخر نسخة."""
    import office7, threading, time
    if time.time() - _vp["t"] > 1200:
        _vp["t"] = time.time()
        threading.Thread(target=lambda: office7.plan(10) if True else None, daemon=True).start()
    return jread(office7.STATE, {}) or {}

def short_info():
    """الشورت اليومي: اليوم، المخزن، وتجربة الشكلين."""
    try:
        import shortd
        pj = jread(OFF2 / str(now().date()) / "شورت" / "يومي" / "post.json", {}) or {}
        stock = sorted(p.name for p in shortd.STOCK.glob("0*") if (p / "post.json").exists()) if shortd.STOCK.exists() else []
        return dict(today=dict(title=pj.get("title"), status=pj.get("status"), variant=pj.get("variant")) if pj else None,
                    stock=stock, ab=shortd.ab_stats(), made=len((jread(shortd.STATE, {}) or {}).get("done", [])))
    except Exception as e:
        return dict(error=str(e)[:150])

def owner_info():
    """بوتك الخاص: مربوط لو لا، ورابط الربط."""
    s = jread(OFF3 / "بوت صاحب الصفحة.json", {}) or {}
    link = f"https://t.me/{s['bot']}?start={s['code']}" if s.get("bot") and s.get("code") and not s.get("chat_id") else ""
    return dict(bound=bool(s.get("chat_id")), link=link, sent=len(s.get("sent", {})), done=len(s.get("done", {})), weekly=s.get("weekly"))

def state():
    st = settings()
    tr = jread(OFF3 / "آخر متابعة.json", {}) or {}
    reg = jread(OFF3 / "المنشورات.json", []) or []
    metrics = {p["id"]: p for p in tr.get("posts", [])}
    posts = [dict(p, **metrics.get(p["id"], {})) for p in reversed(reg)][:40]
    today = OFF2 / str(now().date())
    def card(sub):
        pj = jread(today / sub / "post.json")
        if not pj:
            return None
        return dict(status="منشور" if pj.get("fb_post_id") else pj.get("status", ""), caption=pj.get("caption", ""),
                    images=[f"/file?p={urllib.parse.quote(str(today / sub / i))}&v={int((today / sub / i).stat().st_mtime) if (today / sub / i).exists() else 0}" for i in pj.get("images", [])],
                    fb=pj.get("fb_post_id", ""), error=pj.get("error", "") if pj.get("status") == "فشل النشر" else "")
    logf = ROOT / "سجل التشغيل.txt"
    logs = logf.read_text(encoding="utf-8").splitlines()[-40:][::-1] if logf.exists() else []
    hist = jread(OFF3 / "تاريخ الصفحة.json", {}) or {}
    ledger = jread(OFF2 / "سجل الصدق.json", {}) or {}
    return dict(settings=st, slides=SLIDES, days=DAYS[:5], tasks=tasks(), page=tr.get("page", {}), tracked_at=tr.get("at", ""),
                posts=posts, comments=(jread(OFF3 / "كل التعليقات.json", []) or [])[:60], logs=logs,
                today={m: card(v[0]) for m, v in MODES.items()}, modes={m: v[1] for m, v in MODES.items()}, weekend=WEEKEND, labels=LABELS, levels={k: v[1] for k, v in LEVELS.items()},
                gold=gold(), report=report(), version=VERSION, products=products(), extras=extras(), extra_kinds=__import__('extra').NAMES,
                queue=jread(office5.OFF5 / "فيديوهات القناة.json", {}) or {}, vplan=vplan(), sort=__import__("sorter").today(), radar=jread(OFF1 / "الرادار" / "الرادار.json", {}) or {}, brain=jread(OFF1 / "العقل" / "العقل.json", {}) or {}, health=jread(OFF3 / "صحة النظام.json", {}) or {}, planner=__import__("planner").today(), short=short_info(), owner=owner_info(), quality=__import__("quality").today(),
                alerts=((jread(office5.OFF5 / "التنبيهات.json", {}) or {}).get("hist", []))[-12:][::-1], weekday=now().weekday(),
                kinds=office5.KINDS, aft_kinds=list(office5.AFTERNOON), changeable=list(CHANGEABLE), plan=(jread(office5.OFF5 / "الخطة.json", {}) or {}).get(str(now().date()), {}),
                news=jread(office5.OFF5 / "أخبار الذهب.json", {}) or {}, polls=(jread(office5.OFF5 / "الاستطلاعات.json", []) or [])[-8:][::-1], followers=hist, ledger=ledger,
                key=bool(os.environ.get("FB_PAGE_TOKEN")) or key_in_registry(), now=now().strftime("%Y-%m-%d %H:%M"))

def gold():
    """سعر الذهب من MetaTrader وعمره بالدقايق. إذا مسدود ناخذ سعر آخر تقرير."""
    import time
    f = jread(MT5 / "gold_feed.json", {}) or {}; r = jread(OFF1 / "report.json", {}) or {}
    age = (time.time() - f["gmtTime"]) / 60 if f.get("gmtTime") else 1e6
    return dict(price=round(f["bid"], 2) if age < 20 else r.get("price"), age=round(age))

def report():
    r = jread(OFF1 / "report.json", {}) or {}
    return dict(made=r["made"], levels=r["levels"], frames={k: dict(trend=v["trend"], votes=v["votes"]) for k, v in r["frames"].items()}) if r else None

def products():
    d = office6.items()
    for p in d["items"]:
        f = pathlib.Path(p["image"]); p["image"] = f"/file?p={urllib.parse.quote(str(f))}&v={int(f.stat().st_mtime) if f.exists() else 0}"
    return d

def extras():
    """بوستات اليوم الإضافية، الأحدث أول."""
    import extra
    d = now().date(); X = (jread(extra.STATE, {}) or {}).get(str(d), {}); out = []
    for key in sorted(X, reverse=True):
        f = extra.folder(key, d); pj = jread(f / "post.json", {}) or {}
        if not pj: continue
        out.append(dict(key=key, at=X[key].get("at", ""), kind=X[key].get("kind"), why=X[key].get("why", ""), caption=pj.get("caption", ""), fb=pj.get("fb_post_id") or "", error=pj.get("error", "") if pj.get("status") == "فشل النشر" else "",
                        status="منشور" if pj.get("fb_post_id") else pj.get("status", ""), images=[f"/file?p={urllib.parse.quote(str(f / i))}&v={int((f / i).stat().st_mtime) if (f / i).exists() else 0}" for i in pj.get("images", []) or ([pj["cover"]] if pj.get("cover") else [])],
                        video=f"/file?p={urllib.parse.quote(str(f / pj['video']))}" if pj.get("video") else ""))
    return out

def key_in_registry():
    r = subprocess.run(["reg", "query", r"HKCU\Environment", "/v", "FB_PAGE_ID"], capture_output=True,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    return r.returncode == 0

RUNNING = {}
CHANGEABLE = ("noon", "afternoon", "lesson")

def run_bg(mode):
    if RUNNING.get(mode):
        return False
    def go():
        RUNNING[mode] = True
        try:
            subprocess.run([sys.executable, str(CODE / "office6.py"), "publish", mode[8:]] if mode.startswith("product-") else [sys.executable, str(CODE / "extra.py"), *mode[6:].split(":")] if mode.startswith("extra-") else [sys.executable, str(CODE / "change.py"), mode[7:]] if mode.startswith("change-") else [sys.executable, str(CODE / "office5.py"), "news"] if mode == "news" else [sys.executable, RUN, mode, "--force"], cwd=CODE,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        finally:
            RUNNING[mode] = False
    threading.Thread(target=go, daemon=True).start()
    return True

_POSE = {}
def pose(name):
    """صورة عبدالله مقصوصة ومصغرة للواجهة."""
    if name not in ("think", "explain", "phone", "point", "warn", "thumb", "win", "cross"): return None
    if name not in _POSE:
        import io
        from PIL import Image
        im = Image.open(POSES / f"abdullah_{name}.png").convert("RGBA"); im = im.crop(im.getbbox()); im.thumbnail((520, 640))
        b = io.BytesIO(); im.save(b, "PNG"); _POSE[name] = b.getvalue()
    return _POSE[name]

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, body, ctype="application/json; charset=utf-8"):
        b = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(b)
    def j(self, obj, code=200): self.send(code, json.dumps(obj, ensure_ascii=False))

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/":
            return self.send(200, (CODE / "panel.html").read_text(encoding="utf-8"), "text/html; charset=utf-8")
        if u.path == "/api/state":
            return self.j(dict(state(), running=[k for k, v in RUNNING.items() if v]))
        if u.path in ("/ui.js", "/ui.css"):
            return self.send(200, (CODE / u.path[1:]).read_text(encoding="utf-8"), ("text/javascript" if u.path.endswith("js") else "text/css") + "; charset=utf-8")
        if u.path.startswith("/pose/"):
            f = pose(u.path[6:])
            if f: return self.send(200, f, "image/png")
        if u.path.startswith("/font/"):
            f = FONTS / pathlib.Path(u.path).name
            if f.exists(): return self.send(200, f.read_bytes(), "font/woff2")
        if u.path == "/file":
            p = pathlib.Path(urllib.parse.parse_qs(u.query).get("p", [""])[0]).resolve()
            if ROOT.resolve() in p.parents and p.exists():
                return self.send(200, p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream")
        self.send(404, "not found", "text/plain")

    def do_POST(self):
        if self.headers.get("Origin") not in ORIGINS:
            return self.j(dict(ok=False, msg="مرفوض"), 403)
        n = int(self.headers.get("Content-Length", 0)); data = json.loads(self.rfile.read(n) or b"{}")
        u = urllib.parse.urlparse(self.path).path
        if u == "/api/settings":
            st = settings()
            for mode in MODES:
                t = valid_time(data[mode]["time"])
                if not t: return self.j(dict(ok=False, msg=f"وقت غلط: {data[mode]['time']}"))
                st[mode] = dict(on=bool(data[mode]["on"]), time=t)
                if mode in ("noon", "afternoon"):
                    k = data[mode].get("kind", "auto"); st[mode]["kind"] = k if k in office5.KINDS else "auto"
            tt = [valid_time(x) for x in data["track_times"] if x.strip()]
            if not all(tt) or len(tt) > 8: return self.j(dict(ok=False, msg="أوقات المتابعة لازم تكون مثل 15:00، وأكثرها 8"))
            st["track_times"] = sorted(set(tt))
            st["days"] = sorted({int(d) for d in data["days"] if 0 <= int(d) <= 4})
            al = data["alerts"]
            st["alerts"] = dict(on=bool(al["on"]), move=bool(al["move"]), econ=bool(al["econ"]), pre=bool(al.get("pre", True)), news=bool(al.get("news", True)), news_style=int(al.get("news_style", 0)) if int(al.get("news_style", 0)) in range(6) else 0, news_max=min(max(int(al.get("news_max", 6)), 1), 20), level=al["level"] if al["level"] in LEVELS else "mid", max=min(max(int(al["max"]), 1), 8))
            if data.get("products"):
                pr = data["products"]; t = valid_time(pr["time"])
                if not t: return self.j(dict(ok=False, msg="وقت بوست المنتجات غلط"))
                st["products"] = dict(on=bool(pr["on"]), time=t, every=min(max(int(pr["every"]), 1), 14))
            if data.get("short"):
                t = valid_time(data["short"].get("time", "11:00"))
                if not t: return self.j(dict(ok=False, msg="وقت الشورت اليومي غلط"))
                st["short"] = dict(on=bool(data["short"]["on"]), time=t)
            if data.get("tg_news"): st["tg_news"] = dict(on=bool(data["tg_news"]["on"]), every=int(data["tg_news"]["every"]) if int(data["tg_news"]["every"]) in (30, 60, 120) else 30)
            if data.get("routes"):
                old = st.get("routes") or {}
                st["routes"] = {c: dict((old.get(c) or {}), **{k: bool(data["routes"][c].get(k, True)) for k in ("tg", "instagram", "tiktok")}) for c in ("news", "edu")}
            st["auto_publish"] = bool(data["auto_publish"])
            st["share_instagram"] = bool(data.get("share_instagram", True)); st["share_telegram"] = bool(data.get("share_telegram", True)); st["share_tiktok"] = bool(data.get("share_tiktok", True))
            st["morning_slides"] = sorted({int(x) for x in data["morning_slides"]} | {1})
            st["hashtags"] = data["hashtags"].strip()[:400]
            st["extra_line"] = data["extra_line"].strip()[:600]
            jwrite(SETTINGS, st)
            code, out = apply_schedule(st)
            log("اللوحة", "انحفظت الإعدادات" + ("" if code == 0 else " (بس المهام ما تحدثت)"))
            return self.j(dict(ok=code == 0, msg="انحفظت وتحدثت الأوقات ✅" if code == 0 else "انحفظت بس صار خطأ بتحديث المهام: " + out[-300:]))
        if u == "/api/run":
            mode = data.get("mode")
            import extra
            if mode not in (*(f"product-{p['id']}" for p in jread(office6.STORE, []) or []), *MODES, "track", "news", *(f"change-{m}" for m in CHANGEABLE), *(f"change-{m}:{k}" for m in CHANGEABLE for k in ("auto", *extra.KINDS)), *(f"extra-change:{k}" for k in ("auto", *extra.KINDS)), "extra-change", "extra-publish", "extra-build:auto", *(f"extra-build:{k}" for k in extra.KINDS)): return self.j(dict(ok=False, msg="؟"))
            ok = run_bg(mode)
            return self.j(dict(ok=ok, msg="بدأ التشغيل، الحالة تتحدث وحدها" if ok else "هو شغال هسه"))
        if u == "/api/product":
            ids = {str(p["id"]) for p in jread(office6.STORE, []) or []}; i, a = str(data.get("id")), data.get("action")
            if a == "sync": return self.j(dict(ok=True, msg=f"تحدثت التصاميم: {len(office6.sync())} منتج"))
            if a == "approve-all":
                for x in ids: office6.approve(x)
                return self.j(dict(ok=True, msg=f"وافقت على {len(ids)} منتج ✅"))
            if i not in ids or a not in ("approve", "unapprove"): return self.j(dict(ok=False, msg="؟"))
            office6.approve(i, a == "approve"); return self.j(dict(ok=True, msg="انحفظت موافقتك ✅" if a == "approve" else "انلغت الموافقة"))
        if u == "/api/cancel":                 # زر «إلغاء البوست» للبوست اللي فشل نشره
            mode = str(data.get("mode", ""))
            if not (mode in MODES or (mode.startswith(("extra-", "alert-", "product-")) and "/" not in mode and ".." not in mode)): return self.j(dict(ok=False, msg="؟"))
            import office3
            try: office3.cancel(mode)
            except SystemExit as e: return self.j(dict(ok=False, msg=str(e)))
            return self.j(dict(ok=True, msg="انلغى البوست، ما راح ينتشر"))
        if u == "/api/open":
            os.startfile(str(ROOT)); return self.j(dict(ok=True))
        self.j(dict(ok=False), 404)

def tailnet():
    """عنوان الحاسبة بشبكة Tailscale الخاصة (أجهزة صاحب الحساب بس)، حتى تنفتح اللوحة من الموبايل. ماكو = None."""
    try:
        ip = subprocess.run(["tailscale", "ip", "-4"], capture_output=True, text=True, timeout=10, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.split()
        return ip[0] if ip and ip[0].startswith("100.") else None
    except Exception: return None

TS = tailnet()
ORIGINS = {None, f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"} | ({f"http://{TS}:{PORT}"} if TS else set())

class Server(ThreadingHTTPServer):
    allow_reuse_address = False      # على ويندوز True يخلي لوحتين يشتغلن سوة على نفس المنفذ

def stamp():
    """نسخة الكود: آخر تعديل على ملفات المكاتب."""
    return int(max(f.stat().st_mtime for f in CODE.glob("*.py")))

VERSION = stamp()

def replace_old():
    """إذا اللوحة المفتوحة نسخة قديمة من الكود، نسدها (هي بس) حتى تفتح الجديدة. ترجع True إذا انسدت."""
    import urllib.request, time
    try: s = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/api/state", timeout=25).read())
    except Exception: return False
    if "logs" not in s or s.get("version") == VERSION or s.get("running"): return False      # مو لوحتنا، أو نفس النسخة، أو ديشتغل بيها شي
    ps(f"$i=(Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort {PORT} -State Listen).OwningProcess; "
       "$p=Get-CimInstance Win32_Process -Filter \"ProcessId=$i\"; if($p.Name -like 'py*' -and $p.CommandLine -match 'panel'){ Stop-Process -Id $i -Force }")
    time.sleep(1.5); return True

if __name__ == "__main__":
    try:
        srv = Server(("127.0.0.1", PORT), H)
    except OSError:   # اللوحة شغالة من قبل: إذا قديمة نحدثها، وإلا بس نفتحها
        try:
            if not replace_old(): raise OSError
            srv = Server(("127.0.0.1", PORT), H)
        except OSError:
            webbrowser.open(f"http://127.0.0.1:{PORT}"); sys.exit()
    if TS:                         # نفس اللوحة على شبكة Tailscale: تنفتح من أجهزتك بس
        try: threading.Thread(target=Server((TS, PORT), H).serve_forever, daemon=True).start()
        except OSError: pass
    threading.Timer(0.8, lambda: webbrowser.open(f"http://127.0.0.1:{PORT}")).start()
    srv.serve_forever()
