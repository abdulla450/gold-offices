# -*- coding: utf-8 -*-
"""تطبيق المتابعة (للمشاهدة فقط): يلخص حالة المكاتب بملف واحد ويرفعه للجسر، والتطبيق يقراه. ما ينشر ولا يغيّر شي.
python watch.py        # يرفع
python watch.py show   # يعرض بس"""
import sys, json, datetime as dt, urllib.request
import common, office3
from common import ROOT, OFF1, OFF2, OFF3, MODES, WEEKEND, BAGHDAD, COMMON, jread, now, settings, category, log

PLACE = {"تلكرام": "tg-", "تنبيهات": "alert-", "إضافي": "extra-", "شورت": "short-", "بوستاتي": "own-"}
FOLD = {v[0]: k for k, v in MODES.items()}
AD = {"robot", "program", "appvid", "appreel", "product", "promo"}
BADS = ("فشل النشر", "أوقفه الفرز", "أوقفته الجودة")

def title(p, mode):
    if p.get("title"): return p["title"]
    if isinstance(p.get("video"), str) and not office3.vfile(p): return p["video"]
    return next((x.strip() for x in (p.get("caption") or "").split("\n") if x.strip()), mode)[:110]

def item(p, mode, d, at):
    cat = category(mode, p); kind = "ad" if cat == "edu" and (p.get("kind") in AD or mode.startswith("product-")) else "alert" if mode.startswith("alert-") else cat
    ch = common.route(mode, p)["telegram"].lstrip("@"); fb, tg = p.get("fb_post_id"), p.get("tg_message_id")
    links = {"fb": fb and f"https://www.facebook.com/{fb}", "ig": bool(p.get("ig_media_id")), "tg": tg and f"https://t.me/{ch}/{tg}", "tt": p.get("tt_link") or bool(p.get("tt_post_id"))}
    bad = p.get("status") in BADS; some = any(links.values())
    return dict(at=at, date=str(d), title=title(p, mode), type=kind, state="skip" if p.get("status") == "أوقفه الفرز" else "part" if bad and some else "bad" if bad else "done" if some else "cancel" if p.get("cancelled") else "ready",
                why=(p.get("sorter_reason") or "، ".join(p.get("quality_issues") or []) or (p.get("error") or "")[:160]) if bad else "", links={k: v for k, v in links.items() if v})

def posts(days=2):
    out = []
    for i in range(days):
        d = now().date() - dt.timedelta(days=i)
        for f in (OFF2 / str(d)).rglob("post.json") if (OFF2 / str(d)).exists() else []:
            r = f.parent.relative_to(OFF2 / str(d)).parts; p = jread(f, {}) or {}
            mode = PLACE[r[0]] + r[1] if r[0] in PLACE and len(r) > 1 else FOLD.get(r[0], r[0])
            k = r[1] if len(r) > 1 else ""; t = (p.get("published_at") or p.get("failed_at") or "")[11:16]
            at = t or (f"{k[:2]}:{k[2:4]}" if k[:4].isdigit() else (settings().get(mode) or {}).get("time", ""))
            out.append(item(p, mode, d, at))
    for f in (ROOT / "6 - منتجات MQL5" / "البوستات").glob("*/post.json"):
        p = jread(f, {}) or {}; t = p.get("published_at") or ""
        if t[:10] >= str(now().date() - dt.timedelta(days=days - 1)): out.append(item(p, "product-" + f.parent.name, t[:10], t[11:16]))
    return sorted((x for x in out if x["state"] not in ("cancel", "ready")), key=lambda x: (x["date"], x["at"]), reverse=True)

def upcoming():
    st, n, out = settings(), now(), []
    for i in (0, 1):
        d = n.date() + dt.timedelta(days=i); plan = (jread(ROOT / "5 - التخطيط والاستطلاعات" / "الخطة.json", {}) or {}).get(str(d), {})
        L = [(st[m]["time"], ("بوست " if m not in WEEKEND else "") + MODES[m][1], plan.get(m, {}).get("why", "")) for m in MODES if st[m]["on"] and (WEEKEND[m] == d.weekday() if m in WEEKEND else d.weekday() in st["days"])]
        p2 = st.get("plan2") or {}; sh = st.get("short") or {}; ar = st.get("appreels") or {}
        if p2.get("on"): L += [(s["time"], "ريل اليوم", "") for s in p2.get("slots", []) if s.get("source", "auto") != "off"]      # خطة الريلين
        else:
            if sh.get("on"): L.append((sh["time"], "الشورت اليومي", ""))
            if ar.get("on", True): L.append((ar.get("time", "19:30"), "ريل شرح البرنامج", ""))
            try:
                import paper
                L += [(t, "ريل الكولاج", "") for t in paper.slots()]
            except Exception: pass
        if st["products"]["on"]: L.append((st["products"]["time"], "منتج MQL5", ""))
        out += [dict(date=str(d), at=t.zfill(5), title=a, why=w) for t, a, w in L if i or t.zfill(5) > f"{n:%H:%M}"]
    return sorted(out, key=lambda x: (x["date"], x["at"]))[:12]

def econ():
    import events
    c = jread(COMMON / "gold_calendar.json", {}) or {}; t0 = now().replace(hour=0, minute=0).timestamp()
    if not c.get("events"): return []
    return [dict(t=int(u), name=events.ev_name(e["name"]), imp=e["imp"], forecast=events.val(e, "forecast"), prev=events.val(e, "prev"), actual=events.val(e, "actual")) for u, e in events.load(c) if t0 <= u < t0 + 2 * 86400][:16]

def age(at):
    try: return (now().replace(tzinfo=None) - dt.datetime.strptime(at[:16].replace("T", " "), "%Y-%m-%d %H:%M")).total_seconds() / 60
    except Exception: return 1e6

def build():
    H = jread(OFF3 / "صحة النظام.json", {}) or {}; B = jread(OFF1 / "العقل" / "العقل.json", {}) or {}; R = jread(OFF1 / "الرادار" / "الرادار.json", {}) or {}
    F = jread(COMMON / "gold_feed.json", {}) or {}; st = settings(); P = posts(); td = str(now().date()); T = [p for p in P if p["date"] == td]; up = upcoming()
    try: office3.call("GET", office3.PAGE, {"fields": "id"}); fb = office3.page_ok()
    except Exception: fb = False
    prob = [] if fb else [dict(level="bad", title="فيسبوك وإنستغرام واكفين", text="مفتاح الصفحة ما يشتغل ويحتاج تجديد. التلكرام والتيك توك مستمرين.")]
    prob += [dict(level=c["level"], title=c["name"], text=c["text"]) for c in H.get("checks", []) if c["level"] != "ok" and not (c["name"] == "النشر اليوم" and not any(p["state"] in ("bad", "part") for p in T))]
    prob += [dict(level="warn" if p["state"] == "part" else "bad", title=("انتشر ناقص: " if p["state"] == "part" else "ما انتشر: ") + p["title"][:70], text=p["why"]) for p in T if p["state"] in ("bad", "part")][:6]
    cnt = lambda *k: sum(p["type"] in k and p["state"] in ("done", "part") for p in T)
    Q = [x for x in jread(OFF3 / "سجل الجودة.json", []) or [] if x["date"] == td]; Z = [x for x in jread(OFF3 / "سجل الفرز.json", []) or [] if x["date"] == td]
    zs, qs = sum(x.get("status") == "أوقفه الفرز" or bool(x.get("why")) and x.get("status") != "فشل النشر" for x in Z), sum(not x["ok"] for x in Q)
    shorts = sum(1 for x in (ROOT / "8 - الشورت اليومي" / "جاهزة").glob("*") if x.is_dir() and not x.name.startswith("_"))
    lv = lambda at: "bad" if not at else "warn" if age(at) > 90 else "ok"
    off = [(1, "الرادار", lv(R.get("at")), f"{len(R.get('news') or [])} خبر و{len(R.get('banks') or [])} رأي بنك"),
           (2, "عقل التحليل", lv(B.get("at")), f"{B.get('bias', '')} بثقة {B.get('confidence', 0)}%"),
           (3, "الفرز والتوزيع", "ok", f"{len(Z)} مفروز اليوم، وقف {zs}"),
           (4, "التصميم والإنتاج", "ok" if shorts > 3 else "warn", f"{shorts} شورت جاهز"),
           (5, "نشر الأخبار", "ok" if st["alerts"]["on"] else "warn", f"{cnt('news', 'alert')} خبر وتنبيه اليوم"),
           (6, "التعليم والإعلانات", "ok", f"{cnt('edu')} تعليم و{cnt('ad')} إعلان اليوم"),
           (7, "التخطيط", "ok", f"الجاي {up[0]['title']} {up[0]['at']}" if up else "ماكو موعد جاي"),
           (8, "الجودة", "warn" if qs else "ok", f"فحص {len(Q)}، وقف {qs}"),
           (9, "المتابعة", "bad" if not fb else H.get("level") or "warn", "كلشي سليم" if fb and not prob else f"{len(prob)} ملاحظة")]
    res = H.get("results") or {}; hist = jread(OFF3 / "تاريخ الصفحة.json", {}) or {}
    lg = (ROOT / "سجل التشغيل.txt").read_text(encoding="utf-8").splitlines()[-25:] if (ROOT / "سجل التشغيل.txt").exists() else []
    return dict(v=1, at=int(now().timestamp()), gold=dict(price=round((F["bid"] + F["ask"]) / 2, 2) if F.get("bid") else None, at=F.get("gmtTime"), bias=B.get("bias"), confidence=B.get("confidence"),
                spark=[b[4] for b in ((F.get("tf") or {}).get("M15") or [])[-96:]]), problems=prob, posts=P[:60], next=up, events=econ(), offices=[dict(k=k, name=n, level=l, text=t) for k, n, l, t in off],
                week=res.get("published") or {}, views=(res.get("facebook") or {}).get("views"), followers=[dict(date=d, n=v.get("followers")) for d, v in sorted(hist.items())][-14:],
                best=[dict(date=b["date"], views=b.get("views"), link=b.get("link")) for b in res.get("best") or []], log=[x[:200] for x in reversed(lg)], controls=ctl())

def ctl():
    try:
        import control; return control.current()
    except Exception: return {}

def push(s):
    if not office3.TG_READY: return
    req = urllib.request.Request(office3.RELAY.rstrip("/") + "/status", data=json.dumps(s, ensure_ascii=False).encode(), method="PUT", headers={"content-type": "application/json", "x-relay-key": office3.RELAY_KEY, "user-agent": "gold-offices"})
    urllib.request.urlopen(req, timeout=20).read()

if __name__ == "__main__":
    try:
        s = build()
        if "show" in sys.argv[1:]: print(json.dumps(s, ensure_ascii=False, indent=1))
        else: push(s); print("انرفع")
    except Exception as e:
        log("المتابعة", f"تطبيق المتابعة: {type(e).__name__}: {str(e)[:150]}"); raise
