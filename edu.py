# -*- coding: utf-8 -*-
"""تعليم كل 3 ساعات. بكل موعد (00، 03، 06 ... 21): إذا انتشر بوست تعليمي قبل شوية (درس، شورت، موضوع، منتج) ما يسوي شي،
وإذا الموعد فارغ ينشر «معلومة من درس»: نقطتين من حلقة بالقناة ويه رابطها. ما تنعاد معلومة قبل ما تخلص كلها.
py edu.py = الموعد هسه | py edu.py dry <مجلد> [كم] = يسوي الصور والنص بدون نشر | py edu.py stock = المخزون"""
import re, sys, html, pathlib, datetime as dt
from common import OFF2, OFF3, ROOT, DAYS, SITE, FOLLOW, TELEGRAM, now, jread, jwrite, log, settings, category
from mid import UP, GOLD

DONE = ROOT / "5 - التخطيط والاستطلاعات" / "معلومات الدروس.json"
HOST = 470
GAP = 100            # دقيقة: بوست تعليمي أحدث من هذا يعني الموعد معبّى
POSES = ["dana_point.png", "dana_think.png", "dana_explain.png", "dana_thumb.png", "dana_phone.png"]
PRE = {"إضافي": "extra-", "تلكرام": "tg-", "تنبيهات": "alert-", "شورت": "short-", "بوستاتي": "own-"}

def recent():
    """دقايق من آخر بوست تعليمي وصل للناس."""
    n = now().replace(tzinfo=None); best = 1e9
    fs = [(PRE.get(f.relative_to(OFF2 / str(d)).parts[0], ""), f) for d in (n.date(), n.date() - dt.timedelta(days=1)) if (OFF2 / str(d)).exists() for f in (OFF2 / str(d)).rglob("post.json")]
    fs += [("product-", f) for f in (ROOT / "6 - منتجات MQL5" / "البوستات").glob("*/post.json")]
    for pre, f in fs:
        p = jread(f, {}) or {}
        if not (p.get("tg_message_id") or p.get("fb_post_id")) or category(pre + "x" if pre else p.get("mode", ""), p) != "edu": continue
        for k in ("published_at", "failed_at"):
            try: best = min(best, abs((n - dt.datetime.strptime(p[k], "%Y-%m-%d %H:%M")).total_seconds()) / 60)
            except Exception: pass
    return best

def tips():
    """[(المفتاح، الدرس، رقم الجزء، النقاط)]: جزء أول من كل الدروس، وبعدين الثاني، حتى المواضيع تتنوع."""
    import channel
    out = []
    for i, v in enumerate(channel.catalog()):
        pts = channel.lesson(v)
        P = [p for p in pts["points"] if len(p[0] + p[1]) > 24 and (p[0] or re.search(r"\d", p[1]) or len(p[1]) > 60)]      # عنوان بدون شرح ما يعلّم شي
        for j in range(0, len(P), 2):
            c = P[j:j + 2]
            if len(c) == 1 and (j or len(c[0][0] + c[0][1]) < 60): continue      # نقطة قصيرة وحدها ما تسوى بوست
            out.append((j // 2, i, f"{v['id']}-{j // 2}", pts, c))
    return [x[2:] for x in sorted(out, key=lambda x: x[:2])]

def slide(v, pts, page, chip, pose):
    e = html.escape; fs = 72 if len(v["title"]) < 24 else 58 if len(v["title"]) < 38 else 48; big = sum(len(h + b) for h, b in pts) < 170
    rows = "".join(f"""<div class=card style="padding:34px 38px;margin-top:26px;border-right:8px solid {GOLD}">{f'<div style="font-size:{44 if big else 39}px;font-weight:900;line-height:1.35;color:#ffe6a3">{e(h)}</div>' if h else ''}
<div style="font-size:{41 if big else 35}px;font-weight:{700 if h else 800};line-height:1.55;margin-top:{8 if h else 0}px">{e(b)}</div></div>""" for h, b in pts)
    idea = f'<div style="font-size:35px;font-weight:800;color:#fff;margin-top:32px;line-height:1.5;width:560px">{e(v["idea"])}</div>' if v.get("idea") else ""
    return [page(f"""<img class=host src={pose} style="height:{HOST}px"><div style="position:absolute;top:165px;right:64px;left:64px"><div style="font-size:32px;font-weight:800;color:{UP}">● معلومة من درس</div>
<h2 class=g style="font-size:{fs}px;text-wrap:balance">{e(v['title'])}</h2>{rows}{idea}</div>""", 1, 1, chip)]

def caption(v, pts, tail):
    L = "\n\n".join(f"🔹 {h + ': ' if h else ''}{b}" for h, b in pts); idea = f"💡 {v['idea']}\n\n" if v.get("idea") else ""
    import channel; full = "" if channel.abdullah(v) else f"▶️ الدرس كامل بالفيديو: {v['link']}\n"      # ما نحيل على فيديو يقدمه عبدالله
    return f"""🎓 معلومة من درس: {v['title']}

{L}

{idea}{full}📺 اشترك بالقناة: https://www.youtube.com/@GoldAnalyzerPro

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail}"""

def make(out, x, i=0):
    import office2
    _, v, pts = x; d = now().date(); out.mkdir(parents=True, exist_ok=True)
    pose = POSES[i % len(POSES)]      # وقفة مختلفة عن البوست اللي قبله
    imgs = office2.render(slide(v, pts, office2.page, f"درس اليوم · {DAYS[d.weekday()]} {d:%d/%m}", pose), out, [pose])
    jwrite(out / "post.json", dict(mode="extra", date=str(d), images=imgs, caption=caption(v, pts, settings()["hashtags"].strip()), status="جاهز للنشر", kind="tip", title=f"معلومة من درس: {v['title']}"))

def pick(n=1):
    import channel
    S = jread(DONE, {}) or {}; done = S.get("done", []); T = tips(); left = [x for x in T if x[0] not in done]
    if not left: done, left = [], T                       # خلصت كلها: نبدي من جديد
    last = ((jread(channel.QUEUE, {}) or {}).get("last") or {}).get("title")
    left.sort(key=lambda x: x[1]["title"] == last)        # درس اليوم نفسه يتأخر
    out = []
    for x in left:
        if channel.public(x[1]["id"]): out.append(x)
        if len(out) == n: break
    return out, done

def main():
    st = settings()
    if not (st["edu3"]["on"] and st["auto_publish"]): return
    if recent() < GAP: return print("الموعد معبّى")
    import series                                          # بالتبديل: سلسلة دانة، بعدها معلومة من درس
    if series.ITEMS and (jread(series.STATE, {}) or {}).get("at", "") <= (jread(DONE, {}) or {}).get("at", ""): return series.main()
    got, done = pick()
    if not got: return log("المكتب 6", "ماكو معلومة تعليمية جاهزة")
    x = got[0]; key = f"{now():%H%M%S}"; make(OFF2 / str(now().date()) / "إضافي" / key, x, len(done))
    jwrite(DONE, dict(done=done + [x[0]], at=now().strftime("%Y-%m-%d %H:%M")))      # قبل النشر حتى ما تنعاد
    import office3
    try: office3.publish("extra-" + key)
    except (Exception, SystemExit) as e: print(e)         # فيسبوك واكف: publish نفسها كملت التلكرام والتيك توك
    log("المكتب 6", f"معلومة من درس: {x[1]['title']}")

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["dry"]:
        for i, x in enumerate(pick(int(a[2]) if len(a) > 2 else 1)[0]): make(pathlib.Path(a[1]) / str(i), x, i); print(x[0], x[1]["title"])
    elif a[:1] == ["stock"]: print(len(tips()), "معلومة، انتشر", len((jread(DONE, {}) or {}).get("done", [])))
    else: main()
