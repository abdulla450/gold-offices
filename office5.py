# -*- coding: utf-8 -*-
"""المكتب الخامس (التخطيط والاستطلاعات): اختياري، يشتغل بس إذا بوستات الوسط مفعلة.
ياخذ من المكتب 1 (السعر والمؤشرات والأخبار الاقتصادية) ومن المكتب 3 (شنو عجب المتابعين وتعليقاتهم)
ويتابع أخبار الذهب على النت، وبعدين يقرر نوع بوست الوسط: شارت / أخبار / مؤشر / استطلاع.
الاستخدام: py office5.py plan noon | plan afternoon | news"""
import sys, re, datetime as dt, urllib.request, urllib.parse, email.utils, xml.etree.ElementTree as ET
from common import ROOT, OFF1, OFF2, OFF3, COMMON, BAGHDAD, MODES, jread, jwrite, now, log, settings

OFF5 = ROOT / "5 - التخطيط والاستطلاعات"
KINDS = dict(video="فيديو من قناتي (بالتسلسل)", pulse="شارت الذهب", news="نبض الأخبار", indicator="مؤشر اليوم", poll="استطلاع",
             topic="موضوع عن الذهب", robot="روبوت أو أداة من منتجاتي", program="برنامج محلل الذهب")
AFTERNOON = ("news", "topic", "robot", "program")      # العصر ما ياخذ من القناة
QUERIES = ["الذهب الفيدرالي when:1d", "سعر الذهب أونصة when:1d", "الذهب الدولار when:1d"]
# مصادر اقتصادية معروفة فقط، حتى ما ياخذ من مواقع مجهولة
TRUSTED = ["بلومبرغ", "CNN", "FXStreet", "Forbes", "الاقتصاد", "العربية", "رويترز", "Reuters", "الجزيرة", "سكاي نيوز",
           "FxNewsToday", "Investing", "الطاقة", "مباشر", "أرقام", "الشرق الأوسط", "العربي الجديد", "البيان", "الخليج", "DailyForex"]
THEMES = {"الدولار": r"دولار ?(ال)?(أ|ا)مريك|للدولار|الدولار|العمل[ةه] الأم[ير]+ك", "الفيدرالي والفائدة": r"فيدرالي|الفائد[ةه]|باول",
          "عوائد السندات": r"عوائد|سندات", "التضخم": r"تضخم|أسعار المستهلك", "الوظائف الأمريكية": r"وظائف|بطال[ةه]",
          "الحرب والتوترات": r"حرب|توتر|جيوسياسي|هجوم|هدن[ةه]|إيران|روسيا|أوكرانيا", "البنوك المركزية": r"بنوك المركزي|البنك المركزي|احتياطيات"}
DOWN = r"خسار[ةه]|[يت]?تراجع|انخفاض|[يت]نخفض|انخفض|هبوط|[يت]هبط|هبط|خسائر|[يت]خسر|[يت]فقد|[يت]سقط|ضغوط|الضغط|للضعف"
UP = r"ارتفاع|[يت]رتفع|ارتفع|صعود|[يت]صعد|[يت]?قفز|مكاسب|[يت]ربح|[يت]تعافى|تعافي"

def direction(t):
    """اتجاه الذهب بالعنوان: أول كلمة اتجاه يم كلمة الذهب، ويتجاهل حركة الدولار والعوائد والنفط."""
    t = t[max(0, t.find("ذهب") - 24):]
    if re.match(r".*(نفط|فض[ةه])", t[:24]): t = t[t.find("ذهب"):]
    for m in re.finditer(f"({DOWN})|({UP})", t):
        rest = t[m.end():]; noun = not re.match("[يت]", m.group(0)) or m.group(0) == "تراجع"
        other = r"(في\s+)?(ال|لل)?(دولار|عوائد|عائد|تضخم|فائد|عمل[ةه])"
        if re.match(r"\w*\s+(?!\d)" + other, rest) or (noun and re.match(r"\w*\s+(?!ال?ذهب|أسعار)\S+\s+" + other, rest)):
            continue
        return "down" if m.group(1) else "up"
    return "flat"

def gather():
    """أخبار آخر 24 ساعة من المصادر المعروفة: اتجاهها وشنو الأسباب اللي تذكرها."""
    items, seen = [], set()
    for q in QUERIES:
        u = "https://news.google.com/rss/search?" + urllib.parse.urlencode(dict(q=q, hl="ar", gl="AE", ceid="AE:ar"))
        try:
            raw = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=25).read()
            for it in ET.fromstring(raw).findall(".//item"):
                title, src = it.findtext("title") or "", it.findtext("source") or ""
                title = re.sub(r"\s+-\s+" + re.escape(src) + r"$", "", title).strip()
                when = email.utils.parsedate_to_datetime(it.findtext("pubDate"))
                key = re.sub(r"\W+", "", title)[:45]
                if key in seen or "ذهب" not in title or not any(s in src for s in TRUSTED): continue
                if dt.datetime.now(dt.timezone.utc) - when > dt.timedelta(hours=24): continue
                seen.add(key)
                items.append(dict(title=title, source=src, time=when.astimezone(BAGHDAD).strftime("%Y-%m-%d %H:%M"),
                                  link=it.findtext("link"), dir=direction(title), themes=[k for k, r in THEMES.items() if re.search(r, title)]))
        except Exception as e:
            log("المكتب 5", f"ما كدرت أقرا الأخبار: {type(e).__name__}")
    items.sort(key=lambda x: x["time"], reverse=True)
    th = {k: sum(k in i["themes"] for i in items) for k in THEMES}
    out = dict(at=now().strftime("%Y-%m-%d %H:%M"), count=len(items), sources=len({i["source"] for i in items}),
               down=sum(i["dir"] == "down" for i in items), up=sum(i["dir"] == "up" for i in items),
               themes=sorted(((k, v) for k, v in th.items() if v), key=lambda x: -x[1])[:4], items=items[:40])
    jwrite(OFF5 / "أخبار الذهب.json", out)
    return out

# ------------------------------------------------------------------ الاستطلاعات
EVERGREEN = [
    ("شنو أكثر شي يضيّع فلوس المتداول؟", ["الطمع باللوت الكبير", "التداول بدون وقف خسارة", "الانتقام بعد الخسارة"]),
    ("على شنو تعتمد أكثر بقرارك؟", ["المؤشرات", "الدعم والمقاومة", "الأخبار"]),
    ("شكد تخاطر بالصفقة الوحدة من حسابك؟", ["1% أو أقل", "بين 2% و5%", "أكثر من 5%"]),
    ("أي وقت تتداول ذهب أكثر؟", ["الصبح (آسيا)", "الظهر (لندن)", "المسا (نيويورك)"]),
    ("شنو أصعب شي بالتداول؟", ["الصبر", "الالتزام بالخطة", "إدارة الخسارة"]),
]
LET = ["أ", "ب", "ج"]

def make_poll(rep, d):
    from office2 import ev_name, ev_time
    today = f"{d:%d/%m}"; t = now().strftime("%H:%M")
    big = next((e for e in rep["events"] if e["importance"] == 3 and e["time"].split()[1] == today and e["time"].split()[2] > t), None)
    if big:
        q, o = f"شتتوقع يسوي الذهب بعد خبر «{ev_name(big['name'])}» الساعة {ev_time(big)}؟", ["يصعد", "ينزل", "يبقى بمكانه"]
    elif d.weekday() % 2 == 0:
        p = rep["price"]; lv = rep["levels"]; L = sorted(lv[k] for k in ("r2", "r1", "pivot", "s1", "s2"))
        a = next((x for x in L if x > p), None); b = next((x for x in reversed(L) if x <= p), None)
        if a and b: q, o = "الذهب اليوم يوصل لأي مستوى أول؟", [f"{a:,.0f}$ فوق", f"{b:,.0f}$ جوّا", "ولا واحد بيهم"]
        else: q, o = EVERGREEN[d.toordinal() % len(EVERGREEN)]
    else:
        q, o = EVERGREEN[d.toordinal() % len(EVERGREEN)]
    return dict(question=q, options=o)

def tally():
    """يعد أصوات كل استطلاع من التعليقات: الحرف (أ/ب/ج) أو نص الخيار. صوت واحد لكل شخص."""
    polls = jread(OFF5 / "الاستطلاعات.json", []) or []
    reg = {(p["date"], p["mode"]): p["id"] for p in jread(OFF3 / "المنشورات.json", []) or []}
    com = jread(OFF3 / "كل التعليقات.json", []) or []
    norm = lambda s: re.sub(r"[إأآ]", "ا", s)
    for p in polls:
        pid = reg.get((p["date"], p["mode"])); votes, voted = [0] * len(p["options"]), set()
        for c in com:
            if not pid or c.get("post_id") != pid: continue
            who = c["who"] if c["who"] != "متابع" else c.get("id", id(c))
            if who in voted: continue
            t = norm(c["text"].strip())
            hit = next((i for i, l in enumerate(LET[:len(votes)]) if re.match(rf"{norm(l)}(?!\w)", t)), None)
            if hit is None: hit = next((i for i, o in enumerate(p["options"]) if norm(o.split()[0]) in t.split()), None)
            if hit is not None: votes[hit] += 1; voted.add(who)
        p["votes"] = votes; p["posted"] = bool(pid)
    jwrite(OFF5 / "الاستطلاعات.json", polls)
    return polls

def last_result():
    done = [p for p in tally() if p.get("posted") and sum(p["votes"]) >= 3 and p["date"] < str(now().date())]
    if not done: return None
    p = done[-1]; n = sum(p["votes"]); i = max(range(len(p["votes"])), key=lambda k: p["votes"][k])
    return f"📊 نتيجة آخر استطلاع ({p['question']}): {round(100*p['votes'][i]/n)}% اختاروا «{p['options'][i]}» من {n} صوت."

def sunday_poll(d):
    q, o = EVERGREEN[(d.toordinal() // 7) % len(EVERGREEN)]; p = dict(question=q, options=o); last = last_result()
    polls = [x for x in (jread(OFF5 / "الاستطلاعات.json", []) or []) if not (x["date"] == str(d) and x["mode"] == "sunpoll")]
    jwrite(OFF5 / "الاستطلاعات.json", polls + [dict(date=str(d), mode="sunpoll", **p)])
    return dict(kind="poll", poll=p, last=last)

def take_video(d, mode):
    """الفيديو الجاي من القناة. إذا اليوم مختار من قبل لنفس البوست وما انتشر، يرجع نفسه حتى ما يضيع التسلسل."""
    import channel
    P = jread(OFF5 / "الخطة.json", {}) or {}; old = P.get(str(d), {}).get(mode) or {}
    if old.get("video"): return old
    v = channel.next_video(); ctx = dict(kind="video", video=v, why=f"فيديو {v['index']} من {v['total']}: {v['title']}", at=now().strftime("%Y-%m-%d %H:%M"))
    P.setdefault(str(d), {})[mode] = ctx; jwrite(OFF5 / "الخطة.json", P)
    log("المكتب 5", f"بوست {MODES[mode][1]}: {ctx['why']}")
    return ctx

def change(mode, pick="auto"):
    """زر «غيّر البوست»: نسخة ثانية للبوست اللي بعده ما انتشر. الظهر = الفيديو اللي بعده، العصر = نوع أو موضوع ثاني."""
    d = now().date(); st = settings(); P = jread(OFF5 / "الخطة.json", {}) or {}; old = P.get(str(d), {}).get(mode) or {}
    if (jread(OFF2 / str(d) / MODES[mode][0] / "post.json", {}) or {}).get("fb_post_id"): raise SystemExit("البوست منشور من قبل")
    if pick not in ("auto", "video") and pick in KINDS:
        k = pick; v = old.get("v", d.toordinal()) + 1; ctx = dict(kind=k, v=v, why=f"إنت اخترته: {KINDS[k]}")
        if k == "news":
            n = gather(); ctx["news"] = dict({x: n[x] for x in ("count", "sources", "down", "up", "themes")}, names=[x for x, _ in __import__("collections").Counter(re.sub(r"\s*[-–].*$", "", i["source"]) for i in n["items"]).most_common(6)])
        if k == "poll":
            rep = jread(OFF1 / "report.json"); ctx["poll"] = make_poll(rep, d); ctx["last"] = last_result()
        if old.get("video"):
            import channel; channel.unmark(old["video"]["title"])          # الفيديو يرجع للتسلسل
    elif st[mode].get("kind") == "video" or mode == "lesson" or pick == "video":
        import channel
        skip = old.get("skipped", []) + ([old["video"]["title"]] if old.get("video") else [])
        if old.get("video"): channel.unmark(old["video"]["title"])          # يرجع للتسلسل وينزل بالموعد الجاي
        v = channel.next_video(skip=skip)
        ctx = dict(kind="video", video=v, skipped=skip[-30:], why=f"إنت بدلته: فيديو {v['index']} من {v['total']}: {v['title']}")
    else:
        want = st[mode].get("kind", "auto"); kinds = [want] if want in AFTERNOON else list(AFTERNOON)
        if old.get("kind") == "news" or "news" not in kinds or gather()["count"] < 6: kinds = [k for k in kinds if k != "news"] or kinds
        cur = old.get("kind"); k = kinds[(kinds.index(cur) + 1) % len(kinds)] if cur in kinds and len(kinds) > 1 else (cur if cur in kinds else kinds[0])
        v = old.get("v", d.toordinal()) + 1
        ctx = dict(kind=k, v=v, why=f"إنت بدلته: {KINDS[k]}")
        if k == "news":
            n = gather(); ctx["news"] = dict({x: n[x] for x in ("count", "sources", "down", "up", "themes")}, names=[x for x, _ in __import__("collections").Counter(re.sub(r"\s*[-–].*$", "", i["source"]) for i in n["items"]).most_common(6)])
    ctx.update(locked=True, at=now().strftime("%Y-%m-%d %H:%M")); P.setdefault(str(d), {})[mode] = ctx; jwrite(OFF5 / "الخطة.json", P)
    log("المكتب 5", f"بوست {MODES[mode][1]} انبدل: {ctx['why']}")
    return ctx

# ------------------------------------------------------------------ القرار
def plan(mode):
    d = now().date(); st = settings()
    if st[mode].get("kind") == "video":
        try: return dict(take_video(d, mode), scores={})
        except SystemExit as e: log("المكتب 7", f"{e}، فبوست {MODES[mode][1]} صار نوع ثاني")   # ما نعيد فيديو منشور
    old = (jread(OFF5 / "الخطة.json", {}) or {}).get(str(d), {}).get(mode) or {}
    if old.get("locked"): return old                       # إنت اخترته بزر «غيّر البوست»، فما نغيره
    rep = jread(OFF1 / "report.json"); news = gather()
    file = OFF5 / "الخطة.json"; P = jread(file, {}) or {}
    feed = jread(COMMON / "gold_feed.json"); D = feed["tf"]["D1"]
    rng = D[-1][2] - D[-1][3]; avg = sum(b[2] - b[3] for b in D[-15:-1]) / 14
    used = {m: (P.get(str(d), {}).get(m) or {}).get("kind") for m in MODES if m != mode}
    yest = {v.get("kind") for v in P.get(str(d - dt.timedelta(days=1)), {}).values()}
    polls = jread(OFF5 / "الاستطلاعات.json", []) or []
    recent_poll = any(p["date"] >= str(d - dt.timedelta(days=1)) and p["date"] != str(d) for p in polls)
    H4 = rep["frames"]["H4"]["indicators"]
    days = lambda k, n: sum(k in {v.get("kind") for v in P.get(str(d - dt.timedelta(days=i)), {}).values()} for i in range(1, n + 1))
    if mode == "afternoon":
        promo = days("robot", 3) + days("program", 3)          # إعلان واحد كل كم يوم، حتى ما تصير الصفحة إعلانات
        S = {
            "news": ((2 + min(news["count"], 14) / 7) if news["count"] >= 6 and news["themes"] else 0, f"{news['count']} خبر من {news['sources']} مصدر موثوق"),
            "topic": (3.1, "موضوع تعليمي عن الذهب"),
            "robot": (-1 if st["products"]["on"] else 3.4 - 2.5 * promo, "تعريف بواحد من روبوتاتك وأدواتك"),
            "program": (3.3 - 2.5 * promo - 1.5 * days("program", 6), "تعريف ببرنامج محلل الذهب"),
        }
    else: S = {
            "pulse": (4 if rng > avg else 2, f"حركة اليوم {rng:.0f}$ ومعدل اليوم {avg:.0f}$"),
            "news": ((1.5 + min(news["count"], 12) / 6) if news["count"] >= 4 and news["themes"] else 0, f"{news['count']} خبر من {news['sources']} مصدر"),
            "indicator": (2.6 + (1 if any(r["now"] != "محايد" for r in H4 if "ارتداد" in r["indicator"]) else 0), "درس يفيد المبتدئين"),
            "poll": (0.5 if recent_poll else 3.2, "ما سوينا استطلاع من يومين" if not recent_poll else "أمس سوينا استطلاع"),
        }
    met = [p for p in (jread(OFF3 / "آخر متابعة.json", {}) or {}).get("posts", []) if p.get("kind") in S and p.get("views") is not None]
    rows = {}
    for k, (sc, why) in S.items():
        mine = [p["views"] + 5 * (p.get("comments") or 0) for p in met if p["kind"] == k]
        if len(mine) >= 3 and len(met) >= 6:   # نتعلم من النتائج بس لما تكفي
            m = sum(mine) / len(mine); a = sum(p["views"] + 5 * (p.get("comments") or 0) for p in met) / len(met)
            sc += max(-1.5, min(1.5, 1.5 * (m / a - 1))) if a else 0; why += "، وتفاعل المتابعين محسوب"
        if k in used.values(): sc = -1; why = "مستخدم ببوست ثاني اليوم"
        elif k in yest: sc -= 1
        rows[k] = dict(score=round(sc, 2), why=why)
    want = st[mode].get("kind", "auto")
    if want in S and not (want == "news" and rows["news"]["score"] == 0 and news["count"] < 4):
        kind, why = want, "إنت اخترته من اللوحة"
    else:
        kind = max(rows, key=lambda k: rows[k]["score"]); why = rows[kind]["why"]
    ctx = dict(kind=kind, why=why, scores=rows, at=now().strftime("%Y-%m-%d %H:%M"))
    if kind == "poll":
        ctx["poll"] = make_poll(rep, d); ctx["last"] = last_result()
        polls = [p for p in (jread(OFF5 / "الاستطلاعات.json", []) or []) if not (p["date"] == str(d) and p["mode"] == mode)]
        jwrite(OFF5 / "الاستطلاعات.json", polls + [dict(date=str(d), mode=mode, **ctx["poll"])])
    if kind == "news":
        ctx["news"] = dict({k: news[k] for k in ("count", "sources", "down", "up", "themes")}, names=[x for x, _ in __import__("collections").Counter(re.sub(r"\s*[-–].*$", "", i["source"]) for i in news["items"]).most_common(6)])
    P.setdefault(str(d), {})[mode] = ctx; jwrite(file, P)
    log("المكتب 5", f"بوست {MODES[mode][1]}: {KINDS[kind]} ({why})")
    return ctx

if __name__ == "__main__":
    a = sys.argv[1:] or ["news"]
    if a[0] == "change":
        print(change(a[1], a[2] if len(a) > 2 else "auto")["why"])
    elif a[0] == "plan":
        c = plan(a[1]); print(c["kind"], c["why"], c.get("scores", "مثبت بزر غيّر البوست"))
    else:
        n = gather(); tally(); print(n["count"], n["sources"], n["down"], n["up"], n["themes"])
