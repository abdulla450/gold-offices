# -*- coding: utf-8 -*-
"""سلاسل دانة: حقيقة لو خرافة، لا تضغط، بالغلط.
py series.py dry <مجلد> = تجربة | py series.py stock = المخزون | py series.py = نشر"""
import sys, html, pathlib, datetime as dt
from common import OFF2, ROOT, DAYS, SITE, FOLLOW, TELEGRAM, now, jread, jwrite, log, settings

CODE = pathlib.Path(__file__).resolve().parent
ITEMS = jread(CODE / "series.json", [])
STATE = ROOT / "5 - التخطيط والاستطلاعات" / "سلاسل دانة.json"

KIND = {
    "truth": dict(label="حقيقة لو خرافة؟", emoji="🤔", colour="#38bdf8", q_pose="dana_shrug_big.png"),
    "press": dict(label="لا تضغط!", emoji="🛑", colour="#ef4444", q_pose="dana_stop_big.png", a_pose="dana_warn_big.png"),
    "oops": dict(label="بالغلط…", emoji="😅", colour="#f5c451", q_pose="dana_oops_big.png", a_pose="dana_idea_big.png"),
}

def slides(x, chip, page):
    e = html.escape; k = x["k"]; info = KIND[k]; col = info["colour"]
    q_pose = info["q_pose"]
    a_pose = "dana_cross_big.png" if k == "truth" and x["v"].startswith("خرافة") else ("dana_thumb_big.png" if k == "truth" else info["a_pose"])
    
    b1 = f"""<img class=host src={q_pose} style="height:620px">
<div style="position:absolute;top:165px;right:64px;left:64px">
 <div style="display:inline-block;border:6px solid {col};border-radius:24px;padding:10px 32px;font-size:64px;font-weight:900;transform:rotate(-3deg);background:{col}22">{e(info['label'])}</div>
 <div class=card style="padding:36px 44px;margin-top:26px">
  <div style="font-size:62px;font-weight:900;line-height:1.4;text-wrap:balance">{e(x['q'])}</div>
 </div>
</div>
<div style="position:absolute;bottom:150px;right:64px;width:430px;text-align:right;font-size:40px;font-weight:900;color:#ffe6a3">{"جاوب قبل ما تسحب ⬅" if k=="truth" else "ليش؟ اسحب ⬅" if k=="press" else "شصار؟ اسحب ⬅"}</div>"""

    b2 = f"""<img class=host src={a_pose} style="height:470px">
<div style="position:absolute;top:165px;right:64px;left:64px">
 <div style="font-size:66px;font-weight:900;color:{col};margin-bottom:16px">{e(x['v'])}</div>
 <div class=card style="padding:24px 34px;margin-bottom:16px">
  <div style="font-size:38px;font-weight:700;line-height:1.55">{e(x['a'])}</div>
 </div>
 <div class=card style="padding:22px 32px;border-right:8px solid {col};margin-bottom:16px">
  <div style="font-size:28px;font-weight:800;color:#ffe6a3">الحساب</div>
  <div style="font-size:36px;font-weight:900;color:#ffe6a3;margin-top:6px">{e(x['calc'])}</div>
 </div>
 <div style="font-size:34px;font-weight:800;color:#fff;margin-top:10px">💡 {e(x['tip'])}</div>
</div>
<div style="position:absolute;bottom:150px;right:64px;width:520px;text-align:right">
 <div style="font-size:38px;font-weight:900;color:#ffe6a3">اتعلّم قبل ما تتندّم</div>
 <div style="font-size:40px;font-weight:900;color:#f9a8d4;margin-top:4px">مع دانة خليك ويانا</div>
</div>"""

    return [page(b1, 1, 2, chip), page(b2, 2, 2, chip)]

def caption(x, tail):
    info = KIND[x["k"]]
    return f"""{info['emoji']} {info['label']}
{x['q']}

{x['v']}
{x['a']}

🧮 {x['calc']}
💡 {x['tip']}

اتعلّم قبل ما تتندّم.
مع دانة خليك ويانا.

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail}"""

def make(out, x):
    import office2
    d = now().date(); info = KIND[x["k"]]
    q_pose = info["q_pose"]
    a_pose = "dana_cross_big.png" if x["k"] == "truth" and x["v"].startswith("خرافة") else ("dana_thumb_big.png" if x["k"] == "truth" else info["a_pose"])
    chip = f"{info['label']} · {DAYS[d.weekday()]} {d:%d/%m}"
    p = slides(x, chip, office2.page)
    out.mkdir(parents=True, exist_ok=True)
    imgs = office2.render(p, out, [q_pose, a_pose])
    tail_text = settings()["hashtags"].strip()
    cap = caption(x, tail_text)
    (out / "نص البوست.txt").write_text(cap, encoding="utf-8")
    jwrite(out / "post.json", dict(
        mode="extra", date=str(d), images=imgs, caption=cap,
        status="جاهز للنشر", kind="tip", title=f"{info['label']}: {x['q']}", series=x["k"]
    ))

def pick():
    S = jread(STATE, {}) or {}; done = S.get("done", [])
    left = [(i, x) for i, x in enumerate(ITEMS) if i not in done]
    if not left: done, left = [], [(i, x) for i, x in enumerate(ITEMS)]
    i, x = left[0]
    return i, x, done

def mark(i, done):
    jwrite(STATE, dict(done=done + [i], at=now().strftime("%Y-%m-%d %H:%M")))

def main():
    a = sys.argv[1:]
    if a[:1] == ["dry"]:
        folder = pathlib.Path(a[1]) if len(a) > 1 else pathlib.Path("dry_out")
        for sub_i, k in enumerate(["truth", "press", "oops"]):
            item = next((x for x in ITEMS if x["k"] == k), None)
            if item: make(folder / str(sub_i), item); print(k, folder / str(sub_i))
    elif a[:1] == ["stock"]:
        S = jread(STATE, {}) or {}; done = S.get("done", [])
        print(len(ITEMS), "عنصر، تم نشر", len(done))
    else:
        st = settings()
        if not st.get("auto_publish", True): return
        i, x, done = pick()
        key = f"{now():%H%M%S}"
        out = OFF2 / str(now().date()) / "إضافي" / key
        make(out, x)
        mark(i, done)
        import office3
        try: office3.publish("extra-" + key)
        except (Exception, SystemExit) as e: print(e)
        log("المكتب 6", f"سلاسل دانة: {KIND[x['k']]['label']} - {x['q']}")

if __name__ == "__main__":
    main()
