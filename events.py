# -*- coding: utf-8 -*-
"""أحداث قناة الأخبار بالتلكرام فقط: جدول اليوم الصبح، ونتائج الأحداث المتوسطة والقوية أول ما تطلع. الأحداث القوية صورها من alerts.py، وهنا نكمل اللي ما نزل.
python events.py        # السحابة تشغله كل جولة
python events.py dry    # يعرض النصوص بس"""
import sys, datetime as dt
from common import COMMON, OFF2, BAGHDAD, DAYS, ROOT, jread, jwrite, now, log, settings
from alerts import STATE, SKIP, val, word, said
from office2 import ev_name

MINE = ROOT / "5 - التخطيط والاستطلاعات" / "الأحداث.json"
END = "\n\n⚠️ محتوى تعليمي، مو توصية شراء أو بيع.\n#الذهب #أخبار_الذهب"

def load(cal):
    """[(الوقت العالمي، الحدث)] بدون المزادات والخطابات."""
    off = cal["serverTime"] - cal["gmtTime"]
    return sorted(((e["t"] - off, e) for e in cal["events"] if e["imp"] >= 2 and e["name"] != "CPI" and "Rig Count" not in e["name"] and not any(s in e["name"] for s in SKIP)), key=lambda x: (x[0], -x[1]["imp"]))

def clock(u): return f"{dt.datetime.fromtimestamp(u, BAGHDAD):%H:%M}"
def nums(e): return "".join(f" · {w} {val(e, k)}" for k, w in (("forecast", "المتوقع"), ("prev", "السابق")) if e.get(k) is not None)

def agenda(cal, n):
    if not 8 <= n.hour < 14: return None
    ev = [(u, e) for u, e in load(cal) if dt.datetime.fromtimestamp(u, BAGHDAD).date() == n.date()]
    if not ev: return None
    L = "\n".join(f"{'🔴' if e['imp'] == 3 else '🟡'} {clock(u)} · {ev_name(e['name'])}{nums(e)}" for u, e in ev)
    return f"📅 أحداث اليوم المؤثرة على الذهب\n{DAYS[n.weekday()]} {n:%d/%m} · بتوقيت بغداد\n\n{L}\n\n🔴 قوي  🟡 متوسط\n🔔 ننزل تنبيه قبل الأحداث القوية، والنتيجة أول ما تطلع." + END, [], "جدول أحداث اليوم"

def results(cal, feed, n, done, alerts_done):
    now_u = n.timestamp(); g = {}
    for u, e in load(cal):
        if e.get("actual") is not None and 3 <= (now_u - u) / 60 <= 180 and f"{e['id']}-{e['t']}" not in done: g.setdefault((u, e["t"]), []).append(e)
    for (u, t), ev in sorted(g.items(), reverse=True):
        if any(e["imp"] == 3 for e in ev):
            if said(alerts_done, t): ev = [e for e in ev if e["imp"] < 3]      # القوية نزلت بصورة، نكمل المتوسطة
            elif (now_u - u) / 60 < 25: continue                              # الصورة أول
        if not ev: continue
        L = "\n".join(f"• {ev_name(e['name'])}: النتيجة {val(e, 'actual')}{nums(e)}" + (f" ({word(e)[0]})" if word(e)[0] else "") for e in ev)
        gold = f"\n\n💰 الذهب هسه: {(feed['bid'] + feed['ask']) / 2:,.2f}$" if feed and abs(now_u - feed["gmtTime"]) < 900 else ""
        return f"📊 نتيجة أخبار الساعة {clock(u)}\n\n{L}{gold}" + END, [f"{e['id']}-{e['t']}" for e in ev], "نتيجة: " + ev_name(ev[0]["name"])
    return None

def pre(cal, feed, n, done, alerts_done):
    now_u = n.timestamp(); ev = [(u, e) for u, e in load(cal) if e["imp"] == 3 and 8 <= (u - now_u) / 60 <= 25 and not said(done + alerts_done, e["t"], True)]
    if not ev: return None
    u = ev[0][0]; ev = [e for x, e in ev if x == u]; L = "\n".join(f"• {ev_name(e['name'])}{nums(e)}" for e in ev)
    return f"⏰ بعد {round((u - now_u) / 60)} دقيقة ({clock(u)} بغداد):\n\n{L}\n\n⚠️ وقت الخبر السبريد يتوسع والسعر يقفز." + END, [f"pre-{e['id']}-{e['t']}" for e in ev], "قبل الخبر: " + ev_name(ev[0]["name"])

def main(dry=False):
    st = settings(); cal = jread(COMMON / "gold_calendar.json"); feed = jread(COMMON / "gold_feed.json"); n = now()
    if not cal or not cal.get("events") or (not dry and not (st["alerts"]["on"] and st["auto_publish"])): return
    S = jread(MINE, None) or dict(agenda="", done=[]); A = (jread(STATE, {}) or {}).get("done", []); out = []
    if S["agenda"] != str(n.date()):
        x = agenda(cal, n)
        if x: S["agenda"] = str(n.date()); out.append(x)
    for f in (pre, results):
        x = f(cal, feed, n, S["done"], A)
        if x: S["done"] = (S["done"] + x[1])[-300:]; out.append(x)
    if dry:
        for x in out: print("-" * 40 + "\n" + x[0])
        return out
    if not out: return
    jwrite(MINE, S)                      # قبل النشر حتى ما يتكرر
    import office3
    for i, (text, _, title) in enumerate(out):
        key = f"{n:%H%M%S}-ev{i}"; d = OFF2 / str(n.date()) / "تلكرام" / key; d.mkdir(parents=True, exist_ok=True)
        jwrite(d / "post.json", dict(mode="tg", date=str(n.date()), images=[], caption=text, status="جاهز للنشر", kind="event", title=title, allow_repeat=True))
        try: office3.publish_tg("tg-" + key); log("المكتب 5", title)
        except (Exception, SystemExit) as e: log("المكتب 5", f"حدث ما انتشر: {title}: {str(e)[:150]}")

if __name__ == "__main__":
    try: main("dry" in sys.argv[1:])
    except Exception as e: log("المكتب 5", f"خطأ بالأحداث: {type(e).__name__}: {str(e)[:200]}")
