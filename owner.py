# -*- coding: utf-8 -*-
"""بوت صاحب الصفحة (المكتب الخاص بالمالك لمراجعة ونشر الردود وتقارير الأسبوع والبوستات الخاصة)."""
import sys
import json
import secrets
import datetime as dt
import os
import shutil
import re
import subprocess
import urllib.request
import urllib.parse
from pathlib import Path
from common import OFF1, OFF2, OFF3, now, jread, jwrite, log, settings, LABELS, BAGHDAD
import office3
import health
import paper
import subs

STATE_FILE = OFF3 / "بوت صاحب الصفحة.json"

def load_state():
    return jread(STATE_FILE, {}) or {}

def save_state(s):
    jwrite(STATE_FILE, s)

def link():
    s = load_state()
    if not s.get("code"):
        s["code"] = secrets.token_hex(4)
    if not s.get("bot"):
        try:
            me = office3.tg_call("getMe")
            if me and isinstance(me, dict):
                s["bot"] = me.get("username")
        except Exception:
            pass
    save_state(s)
    bot = s.get("bot", "")
    code = s.get("code", "")
    return f"https://t.me/{bot}?start={code}"

def send(text, markup=None):
    s = load_state()
    chat_id = s.get("chat_id")
    if not chat_id:
        return None
    params = {
        "chat_id": chat_id,
        "text": text,
        "disable_web_page_preview": True
    }
    if markup:
        params["reply_markup"] = json.dumps(markup, ensure_ascii=False)
    try:
        res = office3.tg_call("sendMessage", params)
        return res
    except Exception as e:
        log("بوت صاحب الصفحة", f"فشل إرسال رسالة: {e}")
        return None

def tg_file(file_id, dest):
    try:
        r = office3.tg_call("getFile", {"file_id": file_id})
        if not r or not isinstance(r, dict):
            return False
        file_size = r.get("file_size", 0)
        if file_size and file_size > 20 * 1024 * 1024:
            send("الفيديو أكبر من 20 ميگا، البوت ما يگدر ينزله. صغّره أو حطه بالمجلد")
            return False
        path = r["file_path"]
        if office3.RELAY and office3.RELAY_KEY:
            url = office3.RELAY.rstrip('/') + "/tgfile/" + path
            headers = {"x-relay-key": office3.RELAY_KEY, "User-Agent": "GoldOffices/1.0"}
            req = urllib.request.Request(url, data=b"", headers=headers, method="POST")
        else:
            url = f"https://api.telegram.org/file/bot{office3.TG_TOKEN}/{path}"
            headers = {"User-Agent": "GoldOffices/1.0"}
            req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=120) as resp:
            Path(dest).parent.mkdir(parents=True, exist_ok=True)
            Path(dest).write_bytes(resp.read())
        return True
    except Exception as e:
        log("بوت صاحب الصفحة", f"خطأ في تنزيل الملف: {e}")
        return False

def new_own_key(s):
    own = s.setdefault("own", {})
    key = now().strftime("%H%M%S")
    while key in own:
        key = str(int(key) + 1).zfill(6)
    return key

def get_newest_waiting_own(s):
    own = s.get("own", {})
    waiting = [(k, v) for k, v in own.items() if v.get("status") in ("draft", "ready")]
    if not waiting:
        return None, None
    waiting.sort(key=lambda x: x[0])
    return waiting[-1]

def send_preview(key, caption, msg_id=None):
    text = f"📝 بوستك جاهز:\n\n{caption[:900]}\n\nينتشر على فيسبوك وإنستغرام وتلكرام وتيك توك\n\nأو اكتب وقت مثل 22:30"
    markup = {
        "inline_keyboard": [
            [{"text": "✅ انشر هسه", "callback_data": f"pub:{key}"}],
            [
                {"text": "⏰ بعد ساعة", "callback_data": f"at:{key}:+60"},
                {"text": "⏰ 5 العصر", "callback_data": f"at:{key}:17:00"},
                {"text": "⏰ 9 المسا", "callback_data": f"at:{key}:21:00"}
            ],
            [
                {"text": "✏️ غيّر الكلام", "callback_data": f"edit:{key}"},
                {"text": "✖ إلغاء", "callback_data": f"del:{key}"}
            ]
        ]
    }
    s = load_state()
    chat_id = s.get("chat_id")
    if not chat_id:
        return None
    if msg_id:
        try:
            res = office3.tg_call("editMessageText", {
                "chat_id": chat_id,
                "message_id": msg_id,
                "text": text,
                "reply_markup": json.dumps(markup, ensure_ascii=False),
                "disable_web_page_preview": True
            })
            if res:
                return msg_id
        except Exception:
            pass
    res = send(text, markup)
    if res and isinstance(res, dict):
        return res.get("message_id")
    return None

def publish_own(key, s=None):
    """s = نفس الحالة اللي بيد poll، حتى ما ترجع حالة قديمة تكتب فوق النشر."""
    s = s if s is not None else load_state()
    entry = s.get("own", {}).get(key)
    if not entry or entry.get("status") in ("published", "cancelled"):
        return
    date_str = entry.get("date")
    if date_str and date_str != str(now().date()):
        return
    folder = office3.post_dir(f"own-{key}", now().date())
    try:
        r1 = subprocess.run([sys.executable, "office3.py", "publish", f"own-{key}"],
                            cwd=str(Path(__file__).resolve().parent),
                            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                            capture_output=True, text=True, encoding="utf-8")
        try:
            subprocess.run([sys.executable, "office3.py", "track"],
                           cwd=str(Path(__file__).resolve().parent),
                           env=dict(os.environ, PYTHONIOENCODING="utf-8"),
                           capture_output=True, text=True, encoding="utf-8")
        except Exception:
            pass
        pj = jread(folder / "post.json", {}) or {}
        fb_post_id = pj.get("fb_post_id")
        if r1.returncode == 0 and fb_post_id:
            entry["status"] = "published"
            save_state(s)
            send(f"✅ انتشر: https://www.facebook.com/{fb_post_id}")
            log("بوت صاحب الصفحة", f"تم نشر بوست خاص {key}: {fb_post_id}")
        else:
            err_msg = (r1.stderr or r1.stdout or "خطأ غير معروف")[-300:]
            entry["status"] = "ready"
            save_state(s)
            send(f"❌ ما انتشر: {err_msg}")
            log("بوت صاحب الصفحة", f"فشل نشر بوست خاص {key}: {err_msg}")
    except Exception as e:
        entry["status"] = "ready"
        save_state(s)
        err_msg = str(e)[-300:]
        send(f"❌ ما انتشر: {err_msg}")
        log("بوت صاحب الصفحة", f"خطأ استثناء في نشر بوست خاص {key}: {e}")

def check_scheduled_own():
    s = load_state()
    own = s.get("own", {})
    current_time = now()
    for key, entry in own.items():
        if entry.get("status") == "scheduled":
            due_str = entry.get("due")
            if due_str:
                try:
                    due_dt = dt.datetime.fromisoformat(due_str)
                    if due_dt.tzinfo is None:
                        due_dt = due_dt.replace(tzinfo=BAGHDAD)
                    if due_dt <= current_time:
                        entry_date = entry.get("date")
                        today_str = str(current_time.date())
                        if entry_date != today_str:
                            old_folder = office3.post_dir(f"own-{key}", dt.date.fromisoformat(entry_date))
                            new_folder = office3.post_dir(f"own-{key}", current_time.date())
                            if old_folder.exists() and not new_folder.exists():
                                new_folder.parent.mkdir(parents=True, exist_ok=True)
                                shutil.move(str(old_folder), str(new_folder))
                            entry["date"] = today_str
                            save_state(s)
                        publish_own(key, s)
                except Exception as e:
                    log("بوت صاحب الصفحة", f"خطأ في معالجة المجدول {key}: {e}")

def drafts_out(maxn=5):
    s = load_state()
    if not s.get("chat_id"):
        return
    comments = jread(OFF3 / "كل التعليقات.json", []) or []
    drafts = jread(OFF3 / "اقتراح ردود.json", {}) or {}
    sent = s.setdefault("sent", {})
    done = s.setdefault("done", {})
    map_ = s.setdefault("map", {})

    n = 0
    for c in comments:
        if c.get("replied"):
            continue
        cid = c.get("id")
        if not cid or cid not in drafts:
            continue
        if cid in sent or cid in done:
            continue

        existing_keys = [int(k) for k in map_.keys() if k.isdigit()]
        next_id = max(existing_keys, default=0) + 1
        key = str(next_id)

        map_[key] = cid
        draft = drafts[cid]
        post_title = c.get("post", "")
        who = c.get("who", "")
        text = c.get("text", "")

        msg_text = f"💬 تعليق جديد على: {post_title}\n👤 {who}: {text}\n\n✍️ الرد المقترح:\n{draft}\n\nالرد ما ينشر إلا إذا ضغطت ✅"
        markup = {
            "inline_keyboard": [[
                {"text": "✅ انشر الرد", "callback_data": "ok:" + key},
                {"text": "⏭ تجاهل", "callback_data": "no:" + key}
            ]]
        }

        res = send(msg_text, markup)
        if res and isinstance(res, dict):
            sent[cid] = {"msg": res.get("message_id"), "key": key}
            n += 1
            if n >= maxn:
                break

    save_state(s)

def weekly_text():
    res = health.results(7)
    pub = res.get("published", {})
    fb = res.get("facebook", {})
    best = res.get("best", [])
    hon = health.honesty()

    fb_c = pub.get("facebook", 0)
    ig_c = pub.get("instagram", 0)
    tg_c = pub.get("telegram", 0)
    tt_c = pub.get("tiktok", 0)

    views = fb.get("views", 0)
    reactions = fb.get("reactions", 0)
    comments = fb.get("comments", 0)
    shares = fb.get("shares", 0)
    current_followers = fb.get("followers")

    tarih = jread(OFF3 / "تاريخ الصفحة.json", {}) or {}
    target_date = now().date() - dt.timedelta(days=7)
    diff_line = ""
    if current_followers is not None and tarih:
        valid_dates = [d for d in tarih.keys() if d <= str(target_date)]
        if valid_dates:
            closest_date = max(valid_dates)
            old_f = tarih[closest_date].get("followers")
            if old_f is not None:
                diff = current_followers - old_f
                diff_str = f"+{diff}" if diff > 0 else str(diff)
                diff_line = f" ({diff_str} مقارنة بالأسبوع الماضي)"

    fol_text = f"👥 المتابعين: {current_followers:,}{diff_line}" if current_followers is not None else ""

    best_lines = []
    for b in best:
        d_b = b.get("date", "")
        m_b = b.get("mode", "")
        lbl = LABELS.get(m_b, m_b)
        v_b = b.get("views", 0)
        lnk = b.get("link", "")
        best_lines.append(f"{d_b} {lbl}: {v_b:,} مشاهدة {lnk}")

    best_str = "\n".join(best_lines) if best_lines else "ماكو بوستات بارزة"

    b24 = hon.get("brain24")
    b24_n = hon.get("brain24_n")
    if b24_n and b24 is not None:
        brain_str = f"العقل صدك {b24}% من {b24_n} توقع (24 ساعة)"
    else:
        brain_str = "العقل بعده يجمع توقعات"

    sort_log = jread(OFF3 / "سجل الفرز.json", []) or []
    since_d = str(now().date() - dt.timedelta(days=7))
    failures = [x for x in sort_log if str(x.get("status", "")).startswith("فشل") and x.get("date", "") >= since_d]
    fail_str = f"⚠️ منشورات فاشلة آخر أسبوع: {len(failures)}" if failures else ""

    tt_wait = len(jread(OFF3 / "التيك توك بالانتظار.json", []) or [])
    ig_wait = len(jread(OFF3 / "إنستغرام بالانتظار.json", []) or [])
    queues_parts = []
    if tt_wait > 0:
        queues_parts.append(f"تيك توك: {tt_wait}")
    if ig_wait > 0:
        queues_parts.append(f"إنستغرام: {ig_wait}")
    queues_str = f"⏳ قوائم الانتظار: {', '.join(queues_parts)}" if queues_parts else ""

    total_fb_posts = max(1, fb_c)
    avg_views = views / total_fb_posts
    if avg_views < 30:
        tip = "المشاهدات قليلة: نركز على الشورت والريلز"
    else:
        tip = "استمر بنفس النسق"

    lines = [
        "📊 تقرير الأسبوع | مكاتب الذهب",
        f"فيسبوك: {fb_c} | إنستغرام: {ig_c} | تلكرام: {tg_c} | تيك توك: {tt_c}",
        f"المشاهدات: {views:,} | تفاعلات: {reactions:,} | تعليقات: {comments:,} | مشاركات: {shares:,}"
    ]
    if fol_text:
        lines.append(fol_text)

    lines.append("")
    lines.append("أفضل البوستات:")
    lines.append(best_str)
    lines.append("")
    lines.append(brain_str)
    if fail_str:
        lines.append(fail_str)
    if queues_str:
        lines.append(queues_str)
    try:      # شنو تعلمنا من ريل السعر (متوسط المشاهدات، وبين القوسين عدد المرات)
        import pricereel
        if (settings().get("price_looks") or {}).get("on") and (lt := pricereel.learned_text()): lines += ["", "📈 " + lt.replace("\n", "\n📈 ")]
    except Exception: pass
    lines.append("")
    lines.append(tip)

    return "\n".join(lines)

def weekly_if_due(force=False):
    s = load_state()
    current_week = now().strftime("%G-W%V")
    is_due = (now().weekday() == 0 and now().hour >= 10 and s.get("weekly") != current_week) or force
    if is_due:
        txt = weekly_text()
        res = send(txt)
        if res or force:
            s["weekly"] = current_week
            save_state(s)
            log("بوت صاحب الصفحة", "انبعث التقرير الأسبوعي")

def poll():
    s = load_state()
    offset = s.get("offset", 0)
    chat_id = s.get("chat_id")
    code = s.get("code")
    map_ = s.setdefault("map", {})
    sent = s.setdefault("sent", {})
    done = s.setdefault("done", {})
    drafts = jread(OFF3 / "اقتراح ردود.json", {}) or {}

    try:
        updates = office3.tg_call("getUpdates", {
            "offset": offset,
            "timeout": 0,
            "allowed_updates": json.dumps(["message", "callback_query"])
        }) or []
    except Exception as e:
        log("بوت صاحب الصفحة", f"خطأ في جلب التحديثات: {e}")
        return

    for u in updates:
        try:
            update_id = u.get("update_id", 0)
            if update_id >= offset:
                offset = update_id + 1

            if "message" in u:
                msg = u["message"]
                chat = msg.get("chat", {})
                if chat.get("type") == "private":
                    text = msg.get("text", "").strip()
                    sender_id = msg.get("from", {}).get("id")
                    if chat_id and sender_id == chat_id:
                        # Owner messages handler
                        video_obj = msg.get("video")
                        doc_obj = msg.get("document")
                        file_id = None
                        is_video = False
                        if video_obj:
                            file_id = video_obj.get("file_id")
                            is_video = True
                        elif doc_obj:
                            mime = doc_obj.get("mime_type", "")
                            fname = doc_obj.get("file_name", "").lower()
                            if mime.startswith("video/") or fname.endswith((".mp4", ".mov")):
                                file_id = doc_obj.get("file_id")
                                is_video = True

                        if is_video and file_id:
                            key = new_own_key(s)
                            date_str = str(now().date())
                            folder = office3.post_dir(f"own-{key}", now().date())
                            success = tg_file(file_id, folder / "فيديو.mp4")
                            if success:
                                caption_text = msg.get("caption", "").strip()
                                s.setdefault("own", {})[key] = {
                                    "date": date_str,
                                    "status": "draft" if not caption_text else "ready",
                                    "due": None,
                                    "msg_id": None
                                }
                                post_data = {
                                    "mode": "own",
                                    "kind": "own",
                                    "video": "فيديو.mp4",
                                    "caption": caption_text,
                                    "title": caption_text.splitlines()[0][:90] if caption_text else "",
                                    "allow_repeat": True,
                                    "status": "مسودة"
                                }
                                jwrite(folder / "post.json", post_data)

                                if not caption_text:
                                    send("وصل الفيديو ✅ هسه ارسل الكلام (السكربت) كرسالة، أو ملف txt")
                                else:
                                    msg_id = send_preview(key, caption_text)
                                    s["own"][key]["msg_id"] = msg_id
                                save_state(s)
                            continue

                        # Text or .txt document
                        text_content = ""
                        if text and not text.startswith("/"):
                            text_content = text
                        elif doc_obj:
                            fname = doc_obj.get("file_name", "").lower()
                            if fname.endswith(".txt"):
                                doc_file_id = doc_obj.get("file_id")
                                if doc_file_id:
                                    temp_txt = OFF3 / "temp_caption.txt"
                                    if tg_file(doc_file_id, temp_txt):
                                        try:
                                            text_content = temp_txt.read_text(encoding="utf-8", errors="replace").strip()
                                        except Exception:
                                            pass
                                        try:
                                            temp_txt.unlink()
                                        except Exception:
                                            pass

                        if subs.match(text):      # «مشتركين»: قائمة مشتركي الأخبار الخاصة
                            send(*subs.card())
                            continue

                        cmd = paper.match(text)      # أوامر ريلزات الكولاج: «ريلز»، «ريلز 3»، «ريلز وقف»...
                        if cmd:
                            s["offset"] = offset
                            save_state(s)      # قبل التنفيذ: حتى لو انقطعت الجولة ما ينعاد الأمر
                            if cmd[0] == "now":
                                send("دا أنشر الريل الجاي هسه، انتظر كم دقيقة ⏳")
                            send(*paper.handle(cmd))
                            continue

                        if text_content:
                            waiting_key, waiting_entry = get_newest_waiting_own(s)
                            if waiting_entry:
                                if re.match(r"^\d{1,2}:\d{2}$", text_content) and waiting_entry.get("status") == "ready":
                                    h, m = map(int, text_content.split(":"))
                                    target_time = now().replace(hour=h, minute=m, second=0, microsecond=0)
                                    if target_time <= now():
                                        target_time += dt.timedelta(days=1)
                                    due_str = target_time.strftime("%Y-%m-%d %H:%M")
                                    waiting_entry["due"] = due_str
                                    waiting_entry["status"] = "scheduled"

                                    entry_date_str = waiting_entry.get("date")
                                    target_date_str = str(target_time.date())
                                    if entry_date_str != target_date_str:
                                        old_folder = office3.post_dir(f"own-{waiting_key}", dt.date.fromisoformat(entry_date_str))
                                        new_folder = office3.post_dir(f"own-{waiting_key}", target_time.date())
                                        if old_folder.exists() and not new_folder.exists():
                                            new_folder.parent.mkdir(parents=True, exist_ok=True)
                                            shutil.move(str(old_folder), str(new_folder))
                                        waiting_entry["date"] = target_date_str

                                    save_state(s)

                                    old_msg_id = waiting_entry.get("msg_id")
                                    folder = office3.post_dir(f"own-{waiting_key}", dt.date.fromisoformat(target_date_str))
                                    pj = jread(folder / "post.json", {}) or {}
                                    caption = pj.get("caption", "")
                                    updated_text = f"📝 بوستك جاهز:\n\n{caption[:900]}\n\nينتشر على فيسبوك وإنستغرام وتلكرام وتيك توك\n\n⏰ ينتشر {due_str}"
                                    if old_msg_id:
                                        try:
                                            office3.tg_call("editMessageText", {
                                                "chat_id": chat_id,
                                                "message_id": old_msg_id,
                                                "text": updated_text,
                                                "disable_web_page_preview": True
                                            })
                                        except Exception:
                                            pass
                                    send(f"تم جدولته للنشر في {due_str} ✅")
                                else:
                                    waiting_entry["status"] = "ready"
                                    folder = office3.post_dir(f"own-{waiting_key}", dt.date.fromisoformat(waiting_entry.get("date")))
                                    pj = jread(folder / "post.json", {}) or {}
                                    pj["caption"] = text_content
                                    pj["title"] = text_content.splitlines()[0][:90] if text_content else ""
                                    jwrite(folder / "post.json", pj)

                                    msg_id = send_preview(waiting_key, text_content, waiting_entry.get("msg_id"))
                                    waiting_entry["msg_id"] = msg_id
                                    save_state(s)
                            continue

                    elif not chat_id and code and text == f"/start {code}":
                        chat_id = chat["id"]
                        s["chat_id"] = chat_id
                        save_state(s)
                        send("تم الربط ✅ هسه توصلك هنا مسودات الردود والتقرير الأسبوعي كل اثنين.")
                    elif chat_id:      # شخص غير صاحب الصفحة: طلب اشتراك بالأخبار الخاصة، يوصل للمالك للموافقة
                        s["offset"] = offset
                        save_state(s)      # قبل الرد حتى ما يتكرر الطلب
                        subs.incoming(msg, send)

            if "callback_query" in u:
                cq = u["callback_query"]
                cq_id = cq.get("id")
                from_id = cq.get("from", {}).get("id")
                if chat_id and from_id == chat_id:
                    data = cq.get("data", "")
                    msg_obj = cq.get("message", {})
                    msg_id = msg_obj.get("message_id")
                    msg_chat_id = msg_obj.get("chat", {}).get("id", chat_id)
                    old_text = msg_obj.get("text", "")

                    if data.startswith("sub:"):      # موافقة أو رفض أو شيل مشترك
                        res = subs.decide(data)
                        try:
                            if data.startswith("sub:rm:"): send(res)
                            else: office3.tg_call("editMessageText", {"chat_id": msg_chat_id, "message_id": msg_id, "text": old_text + "\n\n" + res})
                        except Exception:
                            send(res)
                    elif data.startswith("ok:"):
                        key = data[3:]
                        cid = map_.get(key)
                        if cid and cid not in done:
                            draft = drafts.get(cid, "")
                            try:
                                office3.call("POST", f"{cid}/comments", {"message": draft})
                                done[cid] = "منشور"
                                new_text = old_text + "\n\n✅ انشر الرد على فيسبوك"
                                try:
                                    office3.tg_call("editMessageText", {
                                        "chat_id": msg_chat_id,
                                        "message_id": msg_id,
                                        "text": new_text
                                    })
                                except Exception:
                                    pass
                            except Exception as e:
                                err_str = str(e)[:80]
                                done[cid] = f"فشل: {err_str}"
                                new_text = old_text + f"\n\n❌ ما انشر: {err_str}"
                                try:
                                    office3.tg_call("editMessageText", {
                                        "chat_id": msg_chat_id,
                                        "message_id": msg_id,
                                        "text": new_text
                                    })
                                except Exception:
                                    pass
                    elif data.startswith("no:"):
                        key = data[3:]
                        cid = map_.get(key)
                        if cid and cid not in done:
                            done[cid] = "متجاهل"
                            new_text = old_text + "\n\n⏭ تجاهلته"
                            try:
                                office3.tg_call("editMessageText", {
                                    "chat_id": msg_chat_id,
                                    "message_id": msg_id,
                                    "text": new_text
                                })
                            except Exception:
                                pass
                    elif data.startswith("reel:"):
                        s["offset"] = offset
                        save_state(s)
                        if data == "reel:now":
                            send("دا أنشر الريل الجاي هسه، انتظر كم دقيقة ⏳")
                        r = paper.callback(data)
                        if r:
                            send(*r)
                    elif data.startswith("pub:"):
                        key = data[4:]
                        entry = s.get("own", {}).get(key)
                        if entry and entry.get("status") not in ("published", "cancelled"):
                            publish_own(key, s)
                    elif data.startswith("at:"):
                        parts = data[3:].split(":", 1)
                        if len(parts) == 2:
                            key, arg = parts
                            entry = s.get("own", {}).get(key)
                            if entry and entry.get("status") not in ("published", "cancelled"):
                                if arg == "+60":
                                    due_dt = now() + dt.timedelta(minutes=60)
                                else:
                                    try:
                                        h, m = map(int, arg.split(":"))
                                        due_dt = now().replace(hour=h, minute=m, second=0, microsecond=0)
                                        if due_dt <= now():
                                            due_dt += dt.timedelta(days=1)
                                    except Exception:
                                        due_dt = now() + dt.timedelta(minutes=60)

                                due_str = due_dt.strftime("%Y-%m-%d %H:%M")
                                entry["due"] = due_str
                                entry["status"] = "scheduled"

                                entry_date_str = entry.get("date")
                                target_date_str = str(due_dt.date())
                                if entry_date_str != target_date_str:
                                    old_folder = office3.post_dir(f"own-{key}", dt.date.fromisoformat(entry_date_str))
                                    new_folder = office3.post_dir(f"own-{key}", due_dt.date())
                                    if old_folder.exists() and not new_folder.exists():
                                        new_folder.parent.mkdir(parents=True, exist_ok=True)
                                        shutil.move(str(old_folder), str(new_folder))
                                    entry["date"] = target_date_str

                                save_state(s)

                                folder = office3.post_dir(f"own-{key}", dt.date.fromisoformat(target_date_str))
                                pj = jread(folder / "post.json", {}) or {}
                                caption = pj.get("caption", "")
                                updated_text = f"📝 بوستك جاهز:\n\n{caption[:900]}\n\nينتشر على فيسبوك وإنستغرام وتلكرام وتيك توك\n\n⏰ ينتشر {due_str}"
                                if msg_id:
                                    try:
                                        office3.tg_call("editMessageText", {
                                            "chat_id": msg_chat_id,
                                            "message_id": msg_id,
                                            "text": updated_text,
                                            "disable_web_page_preview": True
                                        })
                                    except Exception:
                                        pass
                    elif data.startswith("edit:"):
                        key = data[5:]
                        entry = s.get("own", {}).get(key)
                        if entry and entry.get("status") not in ("published", "cancelled"):
                            entry["status"] = "draft"
                            save_state(s)
                            send("ارسل الكلام الجديد")
                    elif data.startswith("del:"):
                        key = data[4:]
                        entry = s.get("own", {}).get(key)
                        if entry and entry.get("status") not in ("published", "cancelled"):
                            entry["status"] = "cancelled"
                            entry_date_str = entry.get("date")
                            if entry_date_str:
                                folder = office3.post_dir(f"own-{key}", dt.date.fromisoformat(entry_date_str))
                                pj = jread(folder / "post.json", {}) or {}
                                pj["cancelled"] = True
                                pj["status"] = "ملغي"
                                jwrite(folder / "post.json", pj)
                            save_state(s)
                            new_text = old_text + "\n\n✖ انلغى"
                            if msg_id:
                                try:
                                    office3.tg_call("editMessageText", {
                                        "chat_id": msg_chat_id,
                                        "message_id": msg_id,
                                        "text": new_text
                                    })
                                except Exception:
                                    pass

                    if cq_id:
                        try:
                            office3.tg_call("answerCallbackQuery", {"callback_query_id": cq_id})
                        except Exception:
                            pass

        except Exception as e:
            log("بوت صاحب الصفحة", f"خطأ في معالجة تحديث: {e}")

    s["offset"] = offset
    save_state(s)

    check_scheduled_own()
    paper.hello()
    drafts_out()
    weekly_if_due()

def main():
    try:
        if len(sys.argv) < 2:
            print("الاستخدام: py owner.py [link|poll|weekly|test|status]")
            sys.exit(1)
        cmd = sys.argv[1].lower()
        if cmd == "link":
            print(link())
        elif cmd == "poll":
            poll()
        elif cmd == "weekly":
            weekly_if_due(force=True)
        elif cmd == "test":
            r = send("رسالة تجربة من مكاتب الذهب ✅")
            if r:
                print("تم إرسال التجربة بنجاح.")
            else:
                print("فشل الإرسال (تأكد من ربط البوت عبر 'py owner.py link').")
        elif cmd == "status":
            s = load_state()
            bound = "نعم" if s.get("chat_id") else "لا"
            print(f"مرتبط: {bound}")
            print(f"المسودات المرسلة: {len(s.get('sent', {}))}")
            print(f"المعالجة (منشور/متجاهل): {len(s.get('done', {}))}")
            print(f" الخريطة: {len(s.get('map', {}))}")
            print(f"التقرير الأسبوعي: {s.get('weekly') or 'غير منبعث'}")
            own_s = s.get("own", {})
            statuses = {}
            for o in own_s.values():
                st = o.get("status", "unknown")
                statuses[st] = statuses.get(st, 0) + 1
            print(f"البوستات الخاصة: {len(own_s)} ({', '.join(f'{k}: {v}' for k, v in statuses.items()) or 'لا توجد'})")
        else:
            print(f"أمر غير معروف: {cmd}")
            sys.exit(1)
    except Exception as e:
        log("بوت صاحب الصفحة", f"خطأ: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
