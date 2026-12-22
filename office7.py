# المكتب 7: خطة فيديوهات القناة التعليمية + الفيديو المرتبط
#   - يرتب فيديوهات القناة بخطة متناوبة: درس أساسيات، بعده مؤشر، بعده استراتيجية (وأدوات)، وكل قائمة تمشي بتسلسلها.
#   - الاستراتيجية ما تنزل إلا بعد ما تنزل المؤشرات اللي تعتمد عليها.
#   - اللي انتشر ما ينعاد: لما تخلص كل الفيديوهات ينتظر فيديو جديد بالقناة.
#   - لكل فيديو يلكه «فيديو مرتبط» (نفس المؤشر أو نفس الموضوع) وينذكر ويّاه بالبوست.
# py office7.py        -> يطبع الخطة الجاية
import re, sys
from common import ROOT, jread, jwrite, log

TRACKS = [("basics", "أساسيات التداول"), ("indicator", "المؤشرات"), ("strategy", "الاستراتيجيات"), ("tools", "أدوات وبرامج")]
TNAME = dict(TRACKS)
TOPICS = {   # الموضوع -> كلمات تدل عليه
    "RSI": r"\bRSI\b|القوة النسبية", "MACD": r"\bMACD\b|ماكد", "DeMarker": r"DeMarker|ديماركر",
    "MA": r"المتوسط|\bEMA\b|\bSMA\b|\bMA\b", "Bollinger": r"بولنجر|بولينجر|البولنجر|Bollinger",
    "ATR": r"\bATR\b", "Stochastic": r"ستوكاستك|Stochastic", "ADX": r"\bADX\b",
    "risk": r"المخاطر|وقف الخسارة|حجم الصفقة|اللوت|الرافعة|الهامش", "candles": r"الشموع|الشمعة|شموع",
    "levels": r"الدعم|المقاومة|المستويات", "trend": r"الترند|الاتجاه", "psych": r"سيكولوجية|نفسية|الانضباط",
    "news": r"الأخبار|الفائدة|التضخم|الفيدرالي", "platform": r"ميتاتريدر|المنصة|الوسيط",
}
INDICATORS = {"RSI", "MACD", "DeMarker", "MA", "Bollinger", "ATR", "Stochastic", "ADX"}
STATE = ROOT / "5 - التخطيط والاستطلاعات" / "خطة فيديوهات القناة.json"

def track(v):
    t = v["title"]
    if v.get("series") == "أساسيات التداول": return "basics"
    if "استراتيجية" in t: return "strategy"
    if "مؤشر" in t or "المتوسطات" in t: return "indicator"
    return "tools"

def topics(v, text=None):
    s = v["title"] + " " + (text if text is not None else v.get("desc", ""))
    return {k for k, r in TOPICS.items() if re.search(r, s, re.I)}

def needs(v):
    """المؤشرات اللي لازم تنزل قبل هالاستراتيجية (من عنوانها)."""
    return topics(v, "") & INDICATORS if track(v) == "strategy" else set()

BASICS_FIRST = 20       # الاستراتيجيات والأدوات تبدي بعد ما ينزل درس الأساسيات 20 (تنفيذ الصفقة)

def basics_done(C, done):
    return max([v.get("n", 0) for v in C if v.get("series") == "أساسيات التداول" and key(v) in done] or [0])

def key(v): return f"{v['series']}|{v['title']}"

def order(C, done, last_title=None):
    """الفيديوهات الجاية بالترتيب، بدون اللي انتشر. التناوب يبدي من القائمة اللي بعد آخر فيديو انتشر."""
    done = set(done); left = {t: [v for v in C if track(v) == t and key(v) not in done] for t, _ in TRACKS}
    have = set().union(*(topics(v, "") & INDICATORS for v in C if key(v) in done and track(v) == "indicator")) if done else set()
    last = next((track(v) for v in C if v["title"] == last_title), None)
    names = [t for t, _ in TRACKS]; i = (names.index(last) + 1) % len(names) if last else 0
    bn = basics_done(C, done)
    out, miss = [], 0
    while any(left.values()) and miss < len(names) * 2:
        t = names[i % len(names)]; i += 1
        ready = t in ("basics", "indicator") or bn >= BASICS_FIRST or not (left["basics"] or left["indicator"])
        pick = None if not ready else next((v for v in left[t] if needs(v) <= have), None) if t == "strategy" else (left[t][0] if left[t] else None)
        if not pick:
            miss += 1
            if t == "strategy" and left[t] and not any(left[x] for x in names if x != "strategy"):
                pick = left[t][0]                  # ما بقى غيرها: تنزل حتى لو مؤشرها مو بالقناة
            else: continue
        miss = 0; left[t].remove(pick); out.append(pick)
        if t == "indicator": have |= topics(pick, "") & INDICATORS
        if t == "basics": bn = max(bn, pick.get("n", 0))
    return out

def related(v, C):
    """أقرب فيديو للموضوع: نفس المؤشر (مؤشر <-> استراتيجيته)، أو نفس الموضوع، أو الدرس اللي جنبه بالأساسيات."""
    mi, mo = topics(v, "") & INDICATORS, topics(v) - INDICATORS; best, score = None, 0   # المؤشر من العنوان بس
    for u in C:
        if u["id"] == v["id"]: continue
        si = mi & topics(u, "") & INDICATORS; so = mo & (topics(u) - INDICATORS)
        sh = si | so; s = 3 * len(si) + len(so)
        if track(v) != track(u) and sh & INDICATORS: s += 2          # مؤشر ويه الاستراتيجية اللي تستعمله
        if v.get("series") == u.get("series") == "أساسيات التداول" and abs(v.get("n", 0) - u.get("n", 0)) == 1: s += 2
        if s > score: best, score = u, s
    return dict(title=best["title"], link=f"https://youtu.be/{best['id']}") if best and score >= 2 else None

def line(rel):
    return f"📌 فيديو مرتبط: {rel['title']}\n{rel['link']}\n" if rel else ""

def plan(n=8):
    """للوحة: الجاي بالخطة + المرتبط بكل واحد."""
    import channel
    C = channel.catalog(); q = jread(channel.QUEUE, {}) or {}
    nxt = order(C, q.get("done", []), (q.get("last") or {}).get("title"))
    rows = [dict(title=v["title"], track=TNAME[track(v)], link=f"https://youtu.be/{v['id']}", related=related(v, C)) for v in nxt[:n]]
    st = dict(next=rows, left=len(nxt), total=len(C), done=len(C) - len(nxt), last=q.get("last"))
    jwrite(STATE, st); return st

if __name__ == "__main__":
    st = plan(12)
    print(f"انتشر {st['done']} من {st['total']}، باقي {st['left']}")
    for i, r in enumerate(st["next"], 1):
        print(i, r["track"], "|", r["title"], "|", (r["related"] or {}).get("title", "—"))
