# -*- coding: utf-8 -*-
"""الرادار: جمع الأخبار، تقييم المصادر، اكتشاف كلمات البحث، ومتابعة الأسواق والبنوك."""
import re
import json
import html
import datetime as dt
import email.utils
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import collections
from common import OFF1, now, jread, jwrite, log

# القاموس المساعد لجلب المحتوى مع معالجة الأخطاء
_last_google = [0.0]
import time as _t
_START = _t.time(); BUDGET = 600          # التشغيلة كلها 10 دقايق كحد أعلى، حتى ما تبلع التشغيلة اللي بعدها

def fetch(url, timeout=20):
    if _t.time() - _START > BUDGET: raise TimeoutError("خلص وقت التشغيلة، المصدر ينقرا المرة الجاية")
    timeout = min(timeout, max(3, BUDGET - (_t.time() - _START)))
    if "news.google.com" in url:          # مهلة صغيرة بين طلبات غوغل حتى ما يرد «طلبات كثيرة»
        import time
        wait = 1.2 - (time.time() - _last_google[0])
        if wait > 0: time.sleep(wait)
        _last_google[0] = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")

def safe_fetch(source_name, url, errors_list, timeout=20):
    try:
        return fetch(url, timeout)
    except Exception as e:
        err_msg = str(e)[:120]
        errors_list.append({"source": source_name, "error": err_msg})
        return None

def normalize_title(title):
    if not title:
        return ""
    t = title.lower()
    t = re.sub(r'[^\w\s]', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t

# 1. Markets
SYMS = {
    "gold": ("GC=F", "الذهب"),
    "dxy": ("DX-Y.NYB", "مؤشر الدولار"),
    "us10y": ("^TNX", "عائد السندات 10 سنوات"),
    "silver": ("SI=F", "الفضة"),
    "oil": ("CL=F", "النفط"),
    "spx": ("^GSPC", "S&P 500"),
    "btc": ("BTC-USD", "البتكوين")
}

def markets():
    res = {}
    for k, (sym, name) in SYMS.items():
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&range=5d"
            html_txt = fetch(url)
            data = json.loads(html_txt)
            quote = data["chart"]["result"][0]["indicators"]["quote"][0]
            closes = [c for c in quote.get("close", []) if c is not None]
            if len(closes) >= 2:
                last = closes[-1]
                prev = closes[-2]
                chg_pct = round(100 * (last / prev - 1), 2)
                res[k] = {"name": name, "last": round(last, 2), "prev": round(prev, 2), "chg_pct": chg_pct}
            elif len(closes) == 1:
                last = closes[-1]
                res[k] = {"name": name, "last": round(last, 2), "prev": round(last, 2), "chg_pct": 0.0}
            else:
                res[k] = {"name": name, "last": 0, "prev": 0, "chg_pct": 0.0}
        except Exception:
            res[k] = {"name": name, "last": 0, "prev": 0, "chg_pct": 0.0}
    return res

# Google News URL helper
def gnews_url(query, days=2):
    has_arabic = bool(re.search(r'[\u0600-\u06ff]', query))
    if has_arabic:
        hl, gl, ceid = "ar", "AE", "AE:ar"
    else:
        hl, gl, ceid = "en-US", "US", "US:en"
    q_str = f"{query} when:{days}d"
    params = {"q": q_str, "hl": hl, "gl": gl, "ceid": ceid}
    return f"https://news.google.com/rss/search?{urllib.parse.urlencode(params)}"

def parse_rss(xml_text, default_source, group_name, bank_name=None, max_items=25, gold_filter=False):
    if not xml_text:
        return []
    xml_text = xml_text.lstrip('\ufeff').strip()
    items = []
    try:
        root = ET.fromstring(xml_text)
        rss_items = root.findall('.//item')
        gold_regex = re.compile(r'ذهب|الذهب|gold|XAU|bullion|المعدن الأصفر|precious', re.IGNORECASE)
        for item in rss_items[:max_items * 2]:
            title_elem = item.find('title')
            link_elem = item.find('link')
            pub_elem = item.find('pubDate')
            source_elem = item.find('source')
            
            raw_title = title_elem.text if title_elem is not None and title_elem.text else ""
            link = link_elem.text if link_elem is not None and link_elem.text else ""
            pub_date = pub_elem.text if pub_elem is not None and pub_elem.text else ""
            
            src = default_source
            if source_elem is not None and source_elem.text:
                src = source_elem.text.strip()
            
            if " - " in raw_title and source_elem is None:
                parts = raw_title.rsplit(" - ", 1)
                if len(parts) == 2 and len(parts[1]) < 30:
                    raw_title = parts[0]
                    src = parts[1]
            elif source_elem is not None and source_elem.text:
                src_text = source_elem.text.strip()
                if raw_title.endswith(f" - {src_text}"):
                    raw_title = raw_title[:-len(f" - {src_text}")].strip()
            
            title = html.unescape(raw_title).strip()
            
            if gold_filter:
                if not gold_regex.search(title):
                    continue
            
            published = ""
            if pub_date:
                try:
                    dt_obj = email.utils.parsedate_to_datetime(pub_date)
                    if dt_obj:
                        if dt_obj.tzinfo:
                            dt_obj = dt_obj.astimezone(dt.timezone.utc)
                        published = dt_obj.strftime("%Y-%m-%d %H:%M")
                except Exception:
                    pass
            if not published:
                published = now().strftime("%Y-%m-%d %H:%M")
                
            item_dict = {
                "title": title,
                "link": link,
                "source": src,
                "published": published,
                "group": group_name,
                "query": default_source
            }
            if bank_name:
                item_dict["bank"] = bank_name
            items.append(item_dict)
            if len(items) >= max_items:
                break
    except Exception:
        pass
    return items

# 3. Bank targets
BANK_NAMES = {"Goldman Sachs": r"goldman|غولدمان|جولدمان", "JPMorgan": r"j\.?p\.? ?morgan|جي بي مورغان|جيه بي مورجان",
              "UBS": r"\bUBS\b|يو بي إس", "Citi": r"\bciti(group)?\b|سيتي", "Bank of America": r"bank of america|bofa|بنك أوف أمريكا"}
LOCAL_PRICE = re.compile(r"عيار|جنيه|ريال|درهم|دينار|الجرام|الغرام|بالصاغة|ليرة", re.IGNORECASE)   # أسعار المحلات، مو أخبار سوق

def bank_views(items):
    gold_regex = re.compile(r'ذهب|الذهب|gold|XAU|bullion|المعدن الأصفر|precious', re.IGNORECASE)
    bullish_regex = re.compile(r'raise|raises|lifts|bullish|upside|rally|يرفع|صعود|ارتفاع', re.IGNORECASE)
    bearish_regex = re.compile(r'cut|cuts|lower|bearish|downside|يخفض|هبوط|تراجع', re.IGNORECASE)
    
    bank_items_map = collections.defaultdict(list)
    
    for item in items:
        if item.get("group") != "banks":
            continue
        title = item.get("title", "")
        if not gold_regex.search(title):
            continue
        if not re.search(BANK_NAMES.get(item.get("bank", ""), "^$"), title, re.IGNORECASE):
            continue      # لازم اسم البنك بالعنوان نفسه، مو بس طلع بالبحث

        targets = []
        for m in re.finditer(r'\$\s?([2-9],?\d{3})', title):
            val_str = m.group(1).replace(',', '')
            try:
                val = int(val_str)
                if 1500 <= val <= 15000:
                    targets.append(val)
            except ValueError:
                pass
        for m in re.finditer(r'([2-9],?\d{3})\s?(?:\$|دولار)', title):
            val_str = m.group(1).replace(',', '')
            try:
                val = int(val_str)
                if 1500 <= val <= 15000:
                    targets.append(val)
            except ValueError:
                pass
        
        seen_t = set()
        unique_targets = []
        for t in targets:
            if t not in seen_t:
                seen_t.add(t)
                unique_targets.append(t)
        
        stance = "neutral"
        if bullish_regex.search(title):
            stance = "bullish"
        elif bearish_regex.search(title):
            stance = "bearish"
            
        bank_name = item.get("bank", "Unknown")
        
        view_entry = {
            "bank": bank_name,
            "title": title,
            "link": item.get("link", ""),
            "source": item.get("source", ""),
            "published": item.get("published", ""),
            "targets": unique_targets,
            "stance": stance
        }
        bank_items_map[bank_name].append(view_entry)
        
    result_list = []
    for bank_name, views in bank_items_map.items():
        views.sort(key=lambda x: x["published"], reverse=True)
        for v in views[:4]:
            result_list.append(v)
            
    result_list.sort(key=lambda x: x["published"], reverse=True)
    return result_list

# 4. Source scoring
SEED_SOURCES = [
    "reuters", "رويترز", "bloomberg", "بلومبرغ", "cnbc", "fxstreet", "kitco",
    "financial times", "wall street journal", "world gold council", "مجلس الذهب",
    "federal reserve", "الفيدرالي", "imf", "صندوق النقد", "bureau of labor",
    "وزارة العمل", "treasury", "الخزانة", "العربية", "الشرق", "سكاي نيوز",
    "cnn", "forbes", "marketwatch", "investing.com"
]

def is_seed_source(name):
    lower_name = name.lower()
    for seed in SEED_SOURCES:
        if seed.lower() in lower_name:
            return True
    return False

def check_price_agreement(title, chg_pct):
    if abs(chg_pct) < 0.15:
        return None
    rose_regex = re.compile(r'rises|rose|gains|jumps|higher|يرتفع|ارتفع|يصعد|صعد|مكاسب', re.IGNORECASE)
    fell_regex = re.compile(r'falls|fell|drops|slips|lower|declines|ينخفض|انخفض|يتراجع|تراجع|يهبط|هبط', re.IGNORECASE)
    
    is_rose = bool(rose_regex.search(title))
    is_fell = bool(fell_regex.search(title))
    
    if is_rose and not is_fell:
        news_dir = 1
    elif is_fell and not is_rose:
        news_dir = -1
    else:
        return None
        
    market_dir = 1 if chg_pct > 0 else (-1 if chg_pct < 0 else 0)
    if market_dir == 0:
        return None
        
    return (news_dir * market_dir) > 0

# 5. Search-term discovery
STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "with", "by", "from", "up", "about", "into", "over", "after", "is", "are", "was", "were", "be", "been", "being", "have", "has", "had", "do", "does", "did", "will", "would", "shall", "should", "may", "might", "must", "can", "could", "of", "it", "its", "this", "that", "these", "those", "as", "if", "than", "so", "not", "no", "yes", "all", "each", "every", "other", "some", "such", "only", "own", "same", "too", "very", "s", "t", "don", "shouldn", "now",
    "في", "من", "على", "عن", "إلى", "البحث", "مع", "هذا", "هذه", "ذلك", "التي", "الذي", "أن", "إن", "لا", "ما", "هو", "هي", "تم", "قد", "كان", "كانت", "يكون", "سوف", "بأن", "حيث", "كل", "لم", "لن", "بل", "أم", "أو", "ولا", "لو", "الوكالة", "أخبار", "تقرير", "اليوم", "أمس", "غدا",
    "gold", "الذهب", "ذهب", "price", "أسعار", "سعر"
}

def extract_bigrams(titles):
    bigram_counts = collections.defaultdict(set)
    for title in titles:
        words = re.findall(r'\b\w+\b', title.lower())
        filtered_words = []
        for w in words:
            if len(w) < 3 or w.isdigit() or w in STOPWORDS:
                continue
            filtered_words.append(w)
        
        seen_in_title = set()
        for i in range(len(filtered_words) - 1):
            bg = f"{filtered_words[i]} {filtered_words[i+1]}"
            seen_in_title.add(bg)
        for bg in seen_in_title:
            bigram_counts[bg].add(title)
            
    valid_bigrams = []
    for bg, t_set in bigram_counts.items():
        if len(t_set) >= 3:
            valid_bigrams.append((bg, len(t_set)))
    valid_bigrams.sort(key=lambda x: x[1], reverse=True)
    return [bg for bg, count in valid_bigrams]

# 6. Run function
def run():
    errors = []
    source_changes = []
    term_changes = []
    
    radar_dir = OFF1 / "الرادار"
    radar_dir.mkdir(parents=True, exist_ok=True)
    
    seen_file = radar_dir / "سجل الرادار.json"
    sources_file = radar_dir / "المصادر.json"
    terms_file = radar_dir / "كلمات البحث.json"
    snapshot_file = radar_dir / "الرادار.json"
    
    seen_items = jread(seen_file, []) or []
    seen_titles_set = set(seen_items)
    
    sources_reg = jread(sources_file, {}) or {}
    terms_reg = jread(terms_file, {}) or {}
    
    markets_data = markets()
    gold_chg_pct = markets_data.get("gold", {}).get("chg_pct", 0.0)
    
    all_raw_items = []
    
    def fetch_and_parse(url, default_source, group_name, bank_name=None, max_items=25, gold_filter=False):
        xml_txt = safe_fetch(default_source, url, errors)
        if xml_txt:
            return parse_rss(xml_txt, default_source, group_name, bank_name, max_items, gold_filter)
        return []

    # Official direct RSS
    all_raw_items.extend(fetch_and_parse("https://www.federalreserve.gov/feeds/press_all.xml", "الفيدرالي", "official"))
    all_raw_items.extend(fetch_and_parse("https://www.federalreserve.gov/feeds/speeches.xml", "الفيدرالي", "official"))
    
    # Official Google News (when:14d)
    official_gnews = [
        ("site:bls.gov", "وزارة العمل الأمريكية"),
        ("site:imf.org", "صندوق النقد الدولي"),
        ("site:home.treasury.gov", "الخزانة الأمريكية"),
        ("site:gold.org", "مجلس الذهب العالمي")
    ]
    for q, src_name in official_gnews:
        url = gnews_url(q, days=14)
        all_raw_items.extend(fetch_and_parse(url, src_name, "official", max_items=25))
        
    # Banks Google News (when:14d)
    banks_queries = [
        ("Goldman Sachs gold", "Goldman Sachs"),
        ("JPMorgan gold forecast", "JPMorgan"),
        ("UBS gold forecast", "UBS"),
        ("Citi gold forecast", "Citi"),
        ("Bank of America gold forecast", "Bank of America"),
        ("غولدمان ساكس الذهب", "Goldman Sachs")
    ]
    for q, bank_name in banks_queries:
        url = gnews_url(q, days=14)
        all_raw_items.extend(fetch_and_parse(url, bank_name, "banks", bank_name=bank_name, max_items=25))
        
    # News direct RSS
    all_raw_items.extend(fetch_and_parse("https://www.fxstreet.com/rss/news", "FXStreet", "news", gold_filter=True))
    
    # News Google News (when:2d)
    news_queries = ["gold price", "أسعار الذهب"]
    active_terms = [t for t, info in terms_reg.items() if info.get("status") == "active"]
    for term in active_terms:
        q = f"{term} الذهب" if re.search(r'[\u0600-\u06ff]', term) else f"{term} gold"
        news_queries.append(q)
        
    for q in news_queries:
        url = gnews_url(q, days=2)
        all_raw_items.extend(fetch_and_parse(url, "Google News", "news", max_items=25))
        
    gold_regex = re.compile(r'ذهب|الذهب|gold|XAU|bullion|المعدن الأصفر|precious', re.IGNORECASE)
    
    trial_active_terms = [t for t, info in terms_reg.items() if info.get("status") in ("trial", "active")]
    term_new_hits = collections.defaultdict(int)
    
    for term in trial_active_terms:
        q = f"{term} الذهب" if re.search(r'[\u0600-\u06ff]', term) else f"{term} gold"
        url = gnews_url(q, days=2)
        term_items = fetch_and_parse(url, "Google News", "news", max_items=25)
        for item in term_items:
            all_raw_items.append(item)
            title = item.get("title", "")
            if gold_regex.search(title):
                norm_t = normalize_title(title)
                if norm_t and norm_t not in seen_titles_set:
                    term_new_hits[term] += 1

    for term in trial_active_terms:
        if term not in terms_reg:
            terms_reg[term] = {"status": "trial", "added": now().strftime("%Y-%m-%d"), "runs": 0, "hits": 0}
        terms_reg[term]["runs"] += 1
        terms_reg[term]["hits"] += term_new_hits[term]

    unique_items_map = {}
    for item in all_raw_items:
        t_norm = normalize_title(item.get("title", ""))
        if t_norm and t_norm not in unique_items_map:
            unique_items_map[t_norm] = item
            
    all_items = list(unique_items_map.values())
    
    n_new = 0
    n_sources_set = set()
    current_time_str = now().strftime("%Y-%m-%d %H:%M")
    
    for item in all_items:
        src = item.get("source", "Unknown")
        n_sources_set.add(src)
        title = item.get("title", "")
        norm_t = normalize_title(title)
        is_gold = bool(gold_regex.search(title))
        
        if src not in sources_reg:
            initial_status = "trusted" if is_seed_source(src) else "trial"
            sources_reg[src] = {
                "status": initial_status,
                "seen": 0,
                "gold": 0,
                "first": current_time_str,
                "last": current_time_str,
                "agree": 0,
                "checked": 0
            }
            
        src_info = sources_reg[src]
        src_info["last"] = current_time_str
        
        if norm_t and norm_t not in seen_titles_set:
            n_new += 1
            src_info["seen"] += 1
            if is_gold:
                src_info["gold"] += 1
            seen_titles_set.add(norm_t)
            seen_items.append(norm_t)
            
        if item.get("group") == "news":
            agree_res = check_price_agreement(title, gold_chg_pct)
            if agree_res is not None:
                src_info["checked"] += 1
                if agree_res:
                    src_info["agree"] += 1

    if len(seen_items) > 3000:
        seen_items = seen_items[-3000:]
        
    for src, info in list(sources_reg.items()):
        old_status = info["status"]
        seen = info["seen"]
        gold = info["gold"]
        checked = info["checked"]
        agree = info["agree"]
        is_seed = is_seed_source(src)
        
        gold_ratio = (gold / seen) if seen > 0 else 0
        agree_ratio = (agree / checked) if checked > 0 else 0
        
        new_status = old_status
        if old_status == "trial":
            if seen >= 15 and gold_ratio >= 0.6 and (checked < 5 or agree_ratio >= 0.6):
                new_status = "trusted"
            elif seen >= 15 and (gold_ratio < 0.25 or (checked >= 8 and agree_ratio < 0.45)):
                new_status = "dropped"
        elif old_status == "trusted" and not is_seed:
            if seen >= 15 and (gold_ratio < 0.25 or (checked >= 8 and agree_ratio < 0.45)):
                new_status = "dropped"
                
        if new_status != old_status:
            info["status"] = new_status
            source_changes.append({"source": src, "from": old_status, "to": new_status})
            log("الرادار", f"المصدر {src} تحول من {old_status} إلى {new_status}")

    valid_items = [i for i in all_items if sources_reg.get(i.get("source"), {}).get("status") != "dropped"]

    news_gold_titles = [i.get("title", "") for i in valid_items if i.get("group") == "news" and gold_regex.search(i.get("title", "")) and not LOCAL_PRICE.search(i.get("title", ""))]
    new_bigrams = extract_bigrams(news_gold_titles)
    
    added_terms_count = 0
    total_trial_active = sum(1 for info in terms_reg.values() if info.get("status") in ("trial", "active"))
    
    for bg in new_bigrams:
        if added_terms_count >= 3 or total_trial_active >= 12:
            break
        if bg not in terms_reg:
            terms_reg[bg] = {
                "status": "trial",
                "added": now().strftime("%Y-%m-%d"),
                "runs": 0,
                "hits": 0
            }
            added_terms_count += 1
            total_trial_active += 1
            term_changes.append({"term": bg, "action": "added", "status": "trial"})
            log("الرادار", f"كلمة بحث جديدة تحت التجربة: {bg}")

    for term, info in list(terms_reg.items()):
        status = info["status"]
        runs = info["runs"]
        hits = info["hits"]
        hit_rate = (hits / runs) if runs > 0 else 0
        
        new_s = status
        if status == "trial" and runs >= 6:
            if hit_rate >= 1.0:
                new_s = "active"
            else:
                new_s = "dropped"
        elif status == "active" and runs >= 30:
            if hit_rate < 0.3:
                new_s = "dropped"
                
        if new_s != status:
            info["status"] = new_s
            term_changes.append({"term": term, "from": status, "to": new_s})
            log("الرادار", f"كلمة البحث {term} تحولت من {status} إلى {new_s}")

    official_items = [i for i in valid_items if i.get("group") == "official"]
    official_items.sort(key=lambda x: x["published"], reverse=True)
    official_snapshot = official_items[:12]

    banks_snapshot = bank_views(valid_items)

    news_gold_items = []
    for i in valid_items:
        if i.get("group") == "news" and gold_regex.search(i.get("title", "")) and not LOCAL_PRICE.search(i.get("title", "")):
            src = i.get("source", "Unknown")
            item_copy = dict(i)
            item_copy["status"] = sources_reg.get(src, {}).get("status", "trial")
            news_gold_items.append(item_copy)
    news_gold_items.sort(key=lambda x: x["published"], reverse=True)
    news_snapshot = news_gold_items[:25]

    trusted_count = sum(1 for info in sources_reg.values() if info.get("status") == "trusted")
    trial_count = sum(1 for info in sources_reg.values() if info.get("status") == "trial")
    dropped_count = sum(1 for info in sources_reg.values() if info.get("status") == "dropped")
    
    top_sources = []
    for src, info in sources_reg.items():
        seen = info.get("seen", 0)
        gold = info.get("gold", 0)
        checked = info.get("checked", 0)
        agree = info.get("agree", 0)
        
        gold_r = (gold / seen) if seen > 0 else 0
        agree_r = (agree / checked) if checked > 0 else gold_r
        score = round(100 * (0.5 * gold_r + 0.5 * agree_r))
        
        top_sources.append({
            "name": src,
            "status": info.get("status", "trial"),
            "seen": seen,
            "score": score
        })
    top_sources.sort(key=lambda x: x["seen"], reverse=True)
    top_sources = top_sources[:12]

    terms_summary = {t: info["status"] for t, info in terms_reg.items()}

    snapshot = {
        "at": current_time_str,
        "markets": markets_data,
        "official": official_snapshot,
        "banks": banks_snapshot,
        "news": news_snapshot,
        "sources": {
            "trusted": trusted_count,
            "trial": trial_count,
            "dropped": dropped_count,
            "top": top_sources
        },
        "terms": terms_summary,
        "source_changes": source_changes,
        "term_changes": term_changes,
        "errors": errors
    }

    jwrite(seen_file, seen_items)
    jwrite(sources_file, sources_reg)
    jwrite(terms_file, terms_reg)
    jwrite(snapshot_file, snapshot)

    log("الرادار", f"قريت {n_new} مادة جديدة من {len(n_sources_set)} مصدر")

    return snapshot

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "show":
        snap = jread(OFF1 / "الرادار" / "الرادار.json", {})
        if not snap:
            print("ماكو لقطة مخزنة للرادار. شغل السكربت بدون وسيط أولاً.")
            sys.exit(0)
    else:
        snap = run()
        
    print(f"--- تقرير الرادار ({snap.get('at', '')}) ---")
    print("الأسواق:")
    for k, m in snap.get("markets", {}).items():
        print(f"  {m['name']}: {m['last']} ({m['chg_pct']}%)")
    
    print(f"المجموعات: رسمي ({len(snap.get('official', []))}), بنوك ({len(snap.get('banks', []))}), أخبار ({len(snap.get('news', []))})")
    print(f"الأخطاء: {len(snap.get('errors', []))}")
