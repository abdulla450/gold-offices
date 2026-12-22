# -*- coding: utf-8 -*-
"""مراقب التنبيهات العاجلة (تابع للمكتب الخامس). يشتغل كل 5 دقايق وينشر وحده إذا:
  move  = الذهب تحرك بقوة خلال ساعة أو أقل
  econ  = طلعت نتيجة خبر أمريكي قوي (فائدة، تضخم، وظائف...) ومرت 10 دقايق حتى نشوف ردة فعل الذهب
الحماية: حد أقصى باليوم، ساعة بين تنبيهات الحركة، وما يعيد نفس الخبر، وما ينشر على سعر قديم."""
import sys, re, html, shutil, time, datetime as dt
from common import (ON_WEB, ROOT, OFF2, COMMON, BAGHDAD, SITE, TELEGRAM, FOLLOW, PILL, DAYS, LEVELS, jread, jwrite, now, log, settings, busy)
import mid, office5
from mid import UP, DN, GOLD

STATE = ROOT / "5 - التخطيط والاستطلاعات" / "التنبيهات.json"
SKIP = ("Auction", "EIA", "Speech", "Press Conference", "n.s.a.", "GDP Sales", "Projections", "Statement", "WASDE", "CFTC")
WHY = (   # شرح مبسط وبدون ضمان
 (("Interest Rate",), "الفائدة الأعلى غالباً تضغط على الذهب، والأقل غالباً تدعمه."),
 (("CPI", "PCE", "PPI"), "التضخم الأعلى من المتوقع غالباً يخلي السوق يتوقع فائدة أعلى، وهذا يضغط على الذهب."),
 (("Nonfarm", "ADP", "Unemployment", "Jobless"), "سوق العمل القوي غالباً يقوّي الدولار، والضعيف غالباً يدعم الذهب."),
 (("",), "الأرقام الأقوى من المتوقع غالباً تقوّي الدولار، والأضعف غالباً تدعم الذهب."))

def val(e, k):
    v = e.get(k)
    if v is None: return "—"
    return f"{v:,.{e.get('digits', 1)}f}" + {1: "%"}.get(e.get("unit"), "") + {1: "K", 2: "M", 3: "B"}.get(e.get("mult"), "")

def bars(feed, tf):
    off = feed["serverTime"] - feed["gmtTime"]
    return [(b[0] - off, *b[1:5]) for b in feed["tf"][tf]]

def find_move(feed, thr):
    """أكبر تغير خلال آخر 60 دقيقة. يتجاهل الفجوات (توقف السوق)."""
    B = bars(feed, "M1"); price = round((feed["bid"] + feed["ask"]) / 2, 2); t = feed["gmtTime"]; best = None
    for b in B:
        age = (t - b[0]) / 60
        if 5 <= age <= 60:
            p = 100 * (price / b[4] - 1)
            if best is None or abs(p) > abs(best["pct"]): best = dict(pct=p, chg=price - b[4], mins=round(age), start=b[4])
    recent = [b for b in B if t - b[0] <= 3600]
    if best is None or len(recent) < 40 or abs(best["pct"]) < thr: return None
    return dict(best, price=price, t=t)

def said(done, t, pre=False):
    """نفس موعد الخبر انتشر من قبل، حتى لو رقم الحدث تغيّر (مصدر التقويم يتبدل)."""
    return any(k.endswith(f"-{t}") and k.startswith("pre-") == pre for k in done)

def find_econ(cal, feed, done):
    off = cal["serverTime"] - cal["gmtTime"]; g = {}
    for e in cal["events"]:
        t = e["t"] - off; age = (feed["gmtTime"] - t) / 60
        if e["imp"] == 3 and e.get("actual") is not None and (3 if ON_WEB else 10) <= age <= (90 if ON_WEB else 45) and not said(done, e['t']) and f"{e['id']}-{e['t']}" not in done \
           and e["name"] != "CPI" and not any(s in e["name"] for s in SKIP): g.setdefault(t, []).append(e)
    if not g: return None
    t = max(g); before = [b for b in bars(feed, "M1") if b[0] < t]
    price = round((feed["bid"] + feed["ask"]) / 2, 2); base = before[-1][4] if before else None
    return dict(t=t, events=g[t][:4], price=price, base=base, chg=price - base if base else 0, pct=100 * (price / base - 1) if base else 0,
                mins=round((feed["gmtTime"] - t) / 60))

def reason(feed):
    """شنو ممكن السبب: خبر اقتصادي طلع هسه، أو شنو تذكر عناوين آخر 3 ساعات."""
    from office2 import ev_name
    cal = jread(COMMON / "gold_calendar.json", {}) or {}
    if cal:
        off = cal["serverTime"] - cal["gmtTime"]
        ev = [e for e in cal["events"] if e["imp"] >= 2 and e.get("actual") is not None and 0 <= feed["gmtTime"] - (e["t"] - off) <= 4500 and not any(s in e["name"] for s in SKIP)]
        if ev:
            e = max(ev, key=lambda x: x["imp"]); return f"طلع قبل شوية خبر «{ev_name(e['name'])}»: {val(e,'actual')} والمتوقع {val(e,'forecast')}"
    try:
        n = office5.gather(); cut = (now() - dt.timedelta(hours=3)).strftime("%Y-%m-%d %H:%M"); c = {}
        for i in n["items"]:
            if i["time"] >= cut:
                for k in i["themes"]: c[k] = c.get(k, 0) + 1
        top = sorted(c, key=c.get, reverse=True)[:2]
        if top: return "أخبار آخر 3 ساعات تذكر: " + " و".join(top)
    except Exception: pass
    return "ماكو خبر واضح لحد هسه، وممكن يكون ضغط بيع أو شراء بالسوق"

def chart(feed, price, h=440):
    b = bars(feed, "M5")[-60:]
    return mid.chart_svg(dict(bars=b, price=price, above=None, below=None, hi=max(x[2] for x in b), lo=min(x[3] for x in b)), H=h, every=1)

def top(label, t):
    return f'<div style="display:flex;align-items:center;gap:20px"><span style="background:#e0294a;color:#fff;font-size:38px;font-weight:900;padding:4px 28px;border-radius:14px">عاجل</span><span style="font-size:32px;font-weight:800;color:#cfd6e4">{label}</span></div>'

def slide_move(x, feed, page, chip):
    up = x["pct"] > 0; c = UP if up else DN
    return page(f"""<div style="position:absolute;top:165px;right:64px;left:64px">{top("حركة قوية بسعر الذهب", x['t'])}
<h1 style="margin-top:18px;font-size:82px">الذهب {'يقفز' if up else 'يهبط'} <span class=n style="color:{c}">{abs(x['chg']):,.0f}$</span></h1>
<div class=sub style="font-size:36px;margin-top:4px">خلال <span class=n>{x['mins']}</span> دقيقة (<span class=n>{x['pct']:+.2f}%</span>)</div>
<div class=card style="margin-top:26px;padding:18px 0 6px;display:flex;justify-content:center">{chart(feed, x['price'], 350)}</div>
<div style="display:flex;gap:18px;margin-top:22px">{"".join(f'<div class=card style="flex:1;padding:18px 8px;text-align:center"><div style="font-size:27px;font-weight:700;color:#cfd6e4">{a}</div><div class=n style="font-size:46px;font-weight:900">{v:,.2f}</div></div>' for a, v in (('چان', x['start']), ('صار', x['price'])))}</div>
<div class=card style="margin-top:20px;padding:22px 30px;font-size:31px;font-weight:800;line-height:1.5;text-wrap:balance;border-right:8px solid {GOLD}">{html.escape(x['why'])}</div>
<div style="font-size:28px;font-weight:700;color:#ffe6a3;margin-top:18px">السبريد يتوسع بهاللحظات. لا تلحك السعر.</div></div>""", 1, 1, chip)

def word(e):
    a, f, p = e.get("actual"), e.get("forecast"), e.get("prev"); ref = f if f is not None else p; w = "المتوقع" if f is not None else "السابق"
    if ref is None: return "", "#cfd6e4"
    return (f"أعلى من {w}", GOLD) if a > ref else (f"أقل من {w}", "#7fb8ff") if a < ref else (f"مثل {w}", "#cfd6e4")

def headline(x):
    f = next((e for e in x["events"] if "Interest Rate" in e["name"]), None)
    if not f: return "طلعت الأرقام الأمريكية", "نتيجة الأخبار الأمريكية"
    a, p = f["actual"], f.get("prev")
    h = f"الفيدرالي يرفع الفائدة إلى {val(f,'actual')}" if p is not None and a > p else f"الفيدرالي يخفض الفائدة إلى {val(f,'actual')}" if p is not None and a < p else f"الفيدرالي يثبّت الفائدة على {val(f,'actual')}" if p is not None else f"قرار الفائدة: {val(f,'actual')}"
    return h, h

def slide_econ(x, feed, page, chip):
    from office2 import ev_name
    rows = ""
    for e in x["events"]:
        w, c = word(e)
        rows += f"""<div style="padding:16px 0;border-bottom:1px solid #ffffff14"><div style="display:flex;justify-content:space-between;align-items:baseline"><span style="font-size:33px;font-weight:900">{html.escape(ev_name(e['name']))}</span><span style="font-size:27px;font-weight:800;color:{c}">{w}</span></div>
<div style="display:flex;gap:34px;font-size:28px;font-weight:700;color:#cfd6e4;margin-top:4px"><span>النتيجة <b class=n style="color:#fff;font-size:38px;font-weight:900">{val(e,'actual')}</b></span><span>المتوقع <b class=n style="color:#fff">{val(e,'forecast')}</b></span><span>السابق <b class=n style="color:#fff">{val(e,'prev')}</b></span></div></div>"""
    few = len(x["events"]) <= 2; c = UP if x["chg"] > 0 else DN
    ch = f'<div class=card style="margin-top:20px;padding:16px 0 4px;display:flex;justify-content:center">{chart(feed, x["price"])}</div>' if few else ""
    return page(f"""<div style="position:absolute;top:165px;right:64px;left:64px">{top("نتيجة خبر أمريكي", x['t'])}
<h2 class=g style="margin-top:16px">{headline(x)[0]}</h2>
<div class=card style="margin-top:20px;padding:12px 32px">{rows}</div>{ch}
<div class=card style="margin-top:20px;padding:20px 32px;display:flex;justify-content:space-between;align-items:center"><span style="font-size:30px;font-weight:800">الذهب بعد {x['mins']} دقيقة</span><span class=n style="font-size:46px;font-weight:900"><span style="color:{c}">{'▲' if x['chg']>0 else '▼'}</span> {x['chg']:+,.2f}$</span></div>
{'' if few else f'<div class=card style="margin-top:20px;padding:24px 32px;font-size:31px;font-weight:800;line-height:1.5;border-right:8px solid {GOLD}">{why_econ(x)}</div>'}</div>""", 1, 1, chip)

def why_econ(x):
    n = " ".join(e["name"] for e in x["events"]); return next(t for ks, t in WHY if any(k in n for k in ks))

def slide_pre(x, feed, page, chip):
    from office2 import ev_name
    rows = "".join(f"""<div style="padding:12px 0;border-bottom:1px solid #ffffff14"><div style="font-size:33px;font-weight:900">{html.escape(ev_name(e['name']))}</div>
<div style="display:flex;gap:40px;font-size:30px;font-weight:700;color:#cfd6e4;margin-top:6px"><span>المتوقع <b class=n style="color:#fff;font-size:40px">{val(e,'forecast')}</b></span><span>السابق <b class=n style="color:#fff;font-size:40px">{val(e,'prev')}</b></span></div></div>""" for e in x["events"])
    t = dt.datetime.fromtimestamp(x["t"], BAGHDAD)
    return page(f"""<div style="position:absolute;top:165px;right:64px;left:64px"><div style="display:flex;align-items:center;gap:20px"><span style="background:{GOLD};color:#1c1200;font-size:38px;font-weight:900;padding:4px 28px;border-radius:14px">استعد</span><span style="font-size:32px;font-weight:800;color:#cfd6e4">خبر أمريكي قوي جاي</span></div>
<h1 class=g style="margin-top:10px;font-size:78px">بعد <span class=n>{x['mins']}</span> دقيقة</h1><div class=sub style="font-size:36px">الساعة <span class=n>{t:%H:%M}</span> بتوقيت بغداد</div>
<div class=card style="margin-top:22px;padding:6px 34px">{rows}</div>
<div class=card style="margin-top:20px;padding:16px 34px;display:flex;justify-content:space-between;align-items:center"><span style="font-size:31px;font-weight:800">سعر الذهب هسه</span><span class=n style="font-size:46px;font-weight:900">${x['price']:,.2f}</span></div>
<div class=card style="margin-top:20px;padding:20px 34px;font-size:29px;font-weight:800;line-height:1.5;border-right:8px solid {GOLD};text-wrap:balance">وقت الخبر السبريد يتوسع والسعر يقفز. إذا عندك صفقة، تأكد من وقف الخسارة قبل لا يطلع.</div></div>""", 1, 1, chip)

def caption(kind, x, tail):
    from office2 import ev_name
    end = f"""

📊 برنامج محلل الذهب: {SITE}
{FOLLOW}
✈️ للتواصل: {TELEGRAM}
⚠️ محتوى تعليمي، مو توصية شراء أو بيع.

{tail}"""
    if kind == "news":
        arrow = {"down": "▼ يتكلم عن نزول الذهب", "up": "▲ يتكلم عن صعود الذهب"}.get(x["dir"], "◆ خبر عن الذهب")
        th = f" · السبب: {'، '.join(x['themes'][:2])}" if x["themes"] else ""
        return f"""📰 خبر جديد عن الذهب من {x['source']}

{arrow}{th}
💰 سعر الذهب هسه: {x['price']:,.2f}$

التفاصيل بالرابط من المصدر نفسه 👇
⚠️ الخبر يوصف اللي صار، مو توصية شراء أو بيع.

{tail}"""
    if kind == "pre":
        t = dt.datetime.fromtimestamp(x["t"], BAGHDAD)
        ev = "\n".join(f"• {ev_name(e['name'])}: المتوقع {val(e,'forecast')} · السابق {val(e,'prev')}" for e in x["events"])
        return f"""⏰ استعد: خبر أمريكي قوي بعد {x['mins']} دقيقة (الساعة {t:%H:%M} بغداد)

{ev}

💰 الذهب هسه: {x['price']:,.2f}$
⚠️ وقت الخبر السبريد يتوسع والسعر يقفز. إذا عندك صفقة تأكد من وقف الخسارة.

ننزل النتيجة وحركة الذهب أول ما يطلع الخبر 🔔{end}"""
    if kind == "move":
        up = x["pct"] > 0
        return f"""🚨 عاجل: الذهب {'يقفز' if up else 'يهبط'} {abs(x['chg']):,.2f}$ خلال {x['mins']} دقيقة

{'📈' if up else '📉'} من {x['start']:,.2f}$ إلى {x['price']:,.2f}$ ({x['pct']:+.2f}%)
📰 {x['why']}

⚠️ وقت الحركة السريعة السبريد يتوسع والوقف ممكن يتنفذ بسعر أسوأ. لا تلحك السعر، وانتظر يهدأ.

چنت بصفقة؟ شنو صار وياك؟ 👇""" + end
    ev = "\n".join(f"• {ev_name(e['name'])}: {val(e,'actual')} (المتوقع {val(e,'forecast')} · السابق {val(e,'prev')}) {word(e)[0]}" for e in x["events"])
    return f"""🚨 عاجل: {headline(x)[1]}

{ev}

💰 الذهب بعد {x['mins']} دقيقة: {x['price']:,.2f}$ ({x['chg']:+,.2f}$ من وقت الخبر)
💡 {why_econ(x)} بس مو قاعدة ثابتة.

شلون شفت حركة الذهب بعد الخبر؟ 👇""" + end

def build(kind, x, feed, key):
    from office2 import page, render, tail
    d = now(); out = OFF2 / str(d.date()) / "تنبيهات" / key
    if out.exists(): shutil.rmtree(out)
    out.mkdir(parents=True); chip = f"{DAYS[d.weekday()]} {d:%d/%m} · {d:%H:%M}"
    if kind == "news":
        import news5, office5
        N = jread(office5.OFF5 / "أخبار الذهب.json", {}); b = news5.brief(x, feed, N); st = settings()["alerts"].get("news_style", 0)
        S = jread(STATE, {}) or {}; style = st if st in news5.STYLES else sum(h.get("kind") == "news" for h in S.get("hist", [])) % 5 + 1      # 0 = يبدل بين الخمسة
        imgs = render([news5.slide(b, style)], out, news5.POSES)
        jwrite(out / "post.json", dict(mode="alert", date=str(d.date()), images=imgs, caption=news5.caption(x, b, tail(), N), status="جاهز للنشر", kind=kind,
               no_telegram=x["key"] in (jread(office5.OFF5 / "أخبار التلكرام.json", {}) or {}).get("seen", []))); return out      # نازل بالتلكرام من قبل
    imgs = render([{"move": slide_move, "econ": slide_econ, "pre": slide_pre}[kind](x, feed, page, chip)], out, [])
    jwrite(out / "post.json", dict(mode="alert", date=str(d.date()), images=imgs, caption=caption(kind, x, tail()), status="جاهز للنشر", kind=kind))
    return out

BIG = ("Reuters", "رويترز", "بلومبرغ", "Bloomberg", "CNN", "FXStreet", "Forbes", "العربية", "سكاي نيوز", "الجزيرة", "الشرق", "Investing")

def find_pre(cal, feed, done):
    """خبر أمريكي قوي بعد 25 إلى 35 دقيقة: تنبيه حتى المتابع يستعد."""
    off = cal["serverTime"] - cal["gmtTime"]; g = {}
    for e in cal["events"]:
        t = e["t"] - off; left = (t - feed["gmtTime"]) / 60
        if e["imp"] == 3 and (8 if ON_WEB else 25) <= left <= (45 if ON_WEB else 35) and not said(done, e['t'], True) and f"pre-{e['id']}-{e['t']}" not in done and e["name"] != "CPI" and not any(s in e["name"] for s in SKIP):
            g.setdefault(t, []).append(e)
    if not g: return None
    t = min(g); ev = [e for e in g[t] if e.get("forecast") is not None or e.get("prev") is not None] or g[t]
    return dict(t=t, events=ev[:3], price=round((feed["bid"] + feed["ask"]) / 2, 2), mins=round((t - feed["gmtTime"]) / 60))

def find_news(S, a):
    """أحدث خبر ذهب من مصدر كبير ما انتشر: نقرا الأخبار كل 15 دقيقة بس."""
    if time.time() - S.get("news_at", 0) < 900: return None
    S["news_at"] = time.time()
    try: n = office5.gather()
    except Exception: return None
    cut = (now() - dt.timedelta(hours=2)).strftime("%Y-%m-%d %H:%M"); seen = set(S.get("news_seen", []))
    recent = [h for h in S["hist"] if h.get("kind") == "news" and h["date"] == str(now().date())]
    for i in n["items"]:
        key = re.sub(r"\W+", "", i["title"])[:45]
        if i["time"] < cut or key in seen or not any(b in i["source"] for b in BIG) or not (i["themes"] or i["dir"] != "flat"): continue
        sig = f"{','.join(i['themes'][:1])}|{i['dir']}"
        if any(h.get("sig") == sig and h["time"] >= (now() - dt.timedelta(minutes=90)).strftime("%H:%M") for h in recent): continue   # نفس القصة
        S["news_seen"] = (S.get("news_seen", []) + [key])[-300:]
        return dict(i, key=key, sig=sig, price=round((jread(COMMON / "gold_feed.json")["bid"]), 2))
    return None

def check(st=None, feed=None, cal=None, S=None):
    """يرجع (النوع، البيانات) إذا اكو شي يستاهل تنبيه، ويحدّث الحالة."""
    a = (st or settings())["alerts"]; feed = feed or jread(COMMON / "gold_feed.json"); cal = cal or jread(COMMON / "gold_calendar.json")
    today = str(now().date())
    big = sum(h["date"] == today and h.get("kind") != "news" for h in S["hist"]) >= a["max"]
    last = S.get("last") or {}
    if a.get("pre", True) and cal and not big:
        x = find_pre(cal, feed, S["done"])
        if x:
            S["done"] = (S["done"] + [f"pre-{e['id']}-{e['t']}" for e in x["events"]])[-200:]
            return "pre", x
    if big: return news_or_none(S, a, today)
    if a["econ"] and cal:
        x = find_econ(cal, feed, S["done"])
        if x:
            S["done"] = (S["done"] + [f"{e['id']}-{e['t']}" for e in cal["events"] if e["t"] - (cal["serverTime"] - cal["gmtTime"]) == x["t"]])[-200:]
            return "econ", x
    if a["move"]:
        x = find_move(feed, LEVELS[a["level"]][0])
        if x:
            if feed["gmtTime"] - last.get("t", 0) < 3600: return None                                    # ساعة بين تنبيه وتنبيه
            if last.get("price") and feed["gmtTime"] - last["t"] < 4 * 3600 and abs(100 * (x["price"] / last["price"] - 1)) < LEVELS[a["level"]][0]: return None   # نفس الحركة
            x["why"] = reason(feed); return "move", x
    return news_or_none(S, a, today)

def news_or_none(S, a, today):
    if not a.get("news", True) or sum(h["date"] == today and h.get("kind") == "news" for h in S["hist"]) >= a.get("news_max", 6): return None
    x = find_news(S, a)
    return ("news", x) if x else None

def x_price(r): return r[1]["price"]

def main():
    st = settings()
    if not st["alerts"]["on"]: return
    feed = jread(COMMON / "gold_feed.json")
    if busy(): return
    if not feed or time.time() - feed["gmtTime"] > 420:
        import os, subprocess, web
        if ON_WEB or not web.market_open(): return
        web.build()                                # MetaTrader مسدود: نكمل بسعر النت (بدون نتائج الأخبار)
        subprocess.run([sys.executable, __file__], env={**os.environ, "GO_SOURCE": "web"}, timeout=600, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)); return
    S = jread(STATE, None) or dict(done=[], hist=[], last={})
    r = check(st, feed, None, S)
    if not r: return
    if ON_WEB and r[0] == "move":
        import web
        if not web.confirm(x_price(r)): return
    kind, x = r; d = now(); key = f"{d:%H%M}-{kind}"
    if kind == "move": S["last"] = dict(t=feed["gmtTime"], price=x["price"])
    en = lambda: "، ".join(__import__('office2').ev_name(e["name"]) for e in x["events"][:2])
    title = {"move": lambda: f"الذهب {x['chg']:+,.0f}$ خلال {x['mins']} دقيقة", "econ": lambda: "نتيجة خبر: " + en(), "pre": lambda: f"بعد {x['mins']} دقيقة: " + en(),
             "news": lambda: f"{x['source']}: خبر عن الذهب"}[kind]()
    S["hist"] = (S["hist"] + [dict(date=str(d.date()), time=f"{d:%H:%M}", kind=kind, title=title, sig=x.get("sig"))])[-120:]
    jwrite(STATE, S)                               # نحفظ أول حتى ما يتكرر إذا النشر فشل
    build(kind, x, feed, key); log("المكتب 5", f"تنبيه عاجل: {title}")
    if st["auto_publish"]:
        import office3
        office3.publish(f"alert-{key}")

if __name__ == "__main__":
    try: main()
    except SystemExit as e: log("المكتب 5", f"التنبيه ما انتشر: {e}")
    except Exception as e: log("المكتب 5", f"خطأ بالتنبيهات: {type(e).__name__}: {str(e)[:200]}")
