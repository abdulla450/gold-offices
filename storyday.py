# -*- coding: utf-8 -*-
"""ستوريات السعر اليومي (سعر المثقال)."""
import sys
import json
import datetime as dt
from common import COMMON, ROOT, DAYS, now, jread, jwrite, log, settings

def today():
    h_path = COMMON / "gold_history.json"
    if not h_path.exists():
        return None
    h = jread(h_path, {}) or {}
    d1 = h.get("tf", {}).get("D1", [])
    h1 = h.get("tf", {}).get("H1", [])
    if len(d1) < 3:
        return None
    bid = h.get("bid", 0.0)
    gmt_time = h.get("gmtTime", 0)
    
    n = now()
    now_ts = n.timestamp()
    feed_age = now_ts - gmt_time
    
    last_d1 = d1[-1]
    last_d1_utc_dt = dt.datetime.fromtimestamp(last_d1[0], tz=dt.timezone.utc)
    d1_date = last_d1_utc_dt.date()
    
    utc_today = dt.datetime.now(dt.timezone.utc).date()
    
    fresh = (feed_age <= 3600) and (n.weekday() < 5) and (d1_date in (utc_today, utc_today - dt.timedelta(days=1)))
    
    if fresh:
        price = bid
        if d1_date == utc_today:
            prev = d1[-2][4]
            prev_bar = d1[-2]
        else:
            prev = d1[-1][4]
            prev_bar = d1[-1]
        date_text = f"{DAYS[n.weekday()]} {n.day}/{n.month}/{n.year}"
        note = ""
    else:
        price = d1[-1][4]
        prev = d1[-2][4]
        prev_bar = d1[-2]
        d = d1_date
        date_text = f"آخر إغلاق · {DAYS[d.weekday()]} {d.day}/{d.month}/{d.year}"
        note = "السوق مسدود، هذا آخر سعر عالمي"
        
    change = price - prev
    if price <= 0 or abs(change / prev) > 0.08:
        return None
        
    prev_bar_utc_dt = dt.datetime.fromtimestamp(prev_bar[0], tz=dt.timezone.utc)
    prev_day = DAYS[prev_bar_utc_dt.weekday()]
    
    g = price / 31.1034768 * 0.875
    
    t = dict(
        date_text=date_text,
        ounce=round(price, 2),
        prev_close=prev,
        change=round(change, 2),
        change_pct=round(change / prev * 100, 2),
        prev_day=prev_day,
        gram21=round(g, 2),
        mithqal21=round(g * 5, 2),
        closed=not fresh
    )
    if note:
        t["note"] = note
        
    line = [[b[0], b[4]] for b in h1[-48:]]
    return t, line

def run(slot):
    try:
        if slot not in ("am", "pm"):
            return
        if not (settings().get("stories") or {}).get("on"):
            return
            
        state_file = ROOT / "11 - الستوريات" / "اليومي.json"
        st = jread(state_file, {}) or {}
        today_str = str(now().date())
        slots_today = st.setdefault(today_str, [])
        if slot in slots_today:
            return
            
        res = today()
        if not res:
            log("الستوريات", "ستوري السعر اليومي: ماكو سعر صالح")
            return
        t, line = res
        
        if slot == "pm" and t.get("closed"):
            return
        if t.get("closed") and st.get("closed_price") == t["ounce"]:      # نفس سعر الإغلاق انتشر من قبل (ثاني يوم عطلة): ما نكرره
            return
            
        out_dir = ROOT / "11 - الستوريات" / "اليومي"
        out_dir.mkdir(parents=True, exist_ok=True)
        out = out_dir / f"{now():%Y%m%d}-{slot}-mithqal.jpg"
        
        import storymake, stories
        if storymake.mithqal(t, out):
            stories.add(out, "mithqal", title="سعر مثقال الذهب", source="daily-" + slot)
            slots_today.append(slot)
            if t.get("closed"): st["closed_price"] = t["ounce"]
            else: st.pop("closed_price", None)
            sorted_dates = sorted(k for k in st if k[:2] == "20")
            if len(sorted_dates) > 10:
                for d_key in sorted_dates[:-10]:
                    st.pop(d_key, None)
            jwrite(state_file, st)
            log("الستوريات", f"ستوري المثقال ({slot}) جاهز: {round(t['mithqal21'])}$")
        else:
            log("الستوريات", "فشل رندر ستوري المثقال")
    except Exception as e:
        log("الستوريات", f"خطأ بستوري السعر اليومي: {type(e).__name__}: {str(e)[:150]}")

def main():
    args = sys.argv[1:]
    if not args:
        return
    cmd = args[0]
    if cmd in ("am", "pm"):
        run(cmd)
    elif cmd == "dry":
        res = today()
        if res:
            t, line = res
            print(json.dumps(t, ensure_ascii=False, indent=2))
        else:
            print("None")

if __name__ == "__main__":
    main()
