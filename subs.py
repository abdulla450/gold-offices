# -*- coding: utf-8 -*-
import json
import time
from common import OFF3, now, jread, jwrite, log, settings

STATE = OFF3 / "مشتركو الأخبار الخاص.json"

HELLO = "أهلاً بيك 👋\nهذا بوت محلل الذهب. إذا تريد توصلك أخبار الذهب برسالة خاصة، اضغط /start"
ASKED = "وصل طلبك ✅\nراح توصلك الأخبار هنا بعد موافقة الإدارة."
WAITING = "طلبك بعده بالانتظار ⏳"
ALREADY = "إنت مشترك ✅ الأخبار توصلك هنا.\nللإلغاء ارسل /stop"
STOPPED = "تم إلغاء الاشتراك. إذا تريد ترجع ارسل /start"
FULL = "العدد مكتمل حالياً، جرب بعدين."
WELCOME = "تمت الموافقة ✅\nمن هسه أخبار الذهب توصلك هنا برسالة خاصة.\nللإلغاء بأي وقت ارسل /stop\n\n⚠️ محتوى تعليمي، مو توصية شراء أو بيع."
REFUSED = "نعتذر، ما تمت الموافقة على الطلب."

def load():
    d = jread(STATE, {"users": {}})
    return d if isinstance(d, dict) and "users" in d else {"users": {}}

def save(S):
    jwrite(STATE, S)

def tell(uid, text):
    import office3
    try:
        office3.tg_call("sendMessage", {"chat_id": uid, "text": text})
        return True
    except Exception:
        return False

def incoming(msg, owner_send):
    if settings().get("subs", {}).get("on", True) is False:
        return False
    from_u = msg.get("from", {})
    uid = str(from_u.get("id", ""))
    if not uid:
        return False
    name = f"{from_u.get('first_name', '')} {from_u.get('last_name', '')}".strip() or "بدون"
    if len(name) > 40: name = name[:40]
    username = from_u.get("username") or ""
    text = msg.get("text", "").strip()
    S = load()
    users = S["users"]

    if text in ("/stop", "الغاء", "إلغاء"):
        if uid in users and users[uid].get("status") in ("ok", "pending"):
            users[uid]["status"] = "left"
            save(S)
            tell(uid, STOPPED)
        return True

    if text.startswith("/start") or text == "اشتراك":
        status = users.get(uid, {}).get("status")
        if status == "ok": tell(uid, ALREADY)
        elif status == "pending": tell(uid, WAITING)
        elif status != "no":
            pending = sum(1 for u in users.values() if u.get("status") == "pending")
            if pending >= 30 or len(users) >= settings().get("subs", {}).get("max", 200):
                tell(uid, FULL)
            else:
                users[uid] = {"name": name, "username": username, "status": "pending",
                              "asked": now().isoformat(timespec="minutes"), "decided": "", "sent": 0, "fails": 0}
                save(S)
                tell(uid, ASKED)
                markup = {"inline_keyboard": [[{"text": "✅ موافق", "callback_data": f"sub:ok:{uid}"},
                                                {"text": "❌ رفض", "callback_data": f"sub:no:{uid}"}]]}
                mention = f"@{username}" if username else "ماكو"
                owner_send(f"🔔 طلب اشتراك بالأخبار الخاصة\n\nالاسم: {name}\nالمعرف: {mention}\nالرقم: {uid}\n\nتوافق؟", markup)
        return True

    if uid not in users:
        tell(uid, HELLO)
    return True

def decide(data):
    parts = data.split(":")
    if len(parts) != 3: return "ما لكيت هذا الطلب"
    action, uid = parts[1], parts[2]
    S = load()
    user = S["users"].get(uid)
    if not user: return "ما لكيت هذا الطلب"
    name, ts = user.get("name", uid), now().isoformat(timespec="minutes")
    if action == "ok":
        user.update({"status": "ok", "decided": ts})
        save(S)
        tell(uid, WELCOME)
        return f"✅ تمت الموافقة: {name}"
    if action == "no":
        user.update({"status": "no", "decided": ts})
        save(S)
        tell(uid, REFUSED)
        return f"❌ انرفض: {name}"
    if action == "rm":      # يرجع "left" حتى يكدر يطلب من جديد
        user.update({"status": "left", "decided": ts})
        save(S)
        return f"🗑 انشال من القائمة: {name}"
    return "ما لكيت هذا الطلب"

def at(u):
    return "@" + u["username"] if u.get("username") else ""

def match(text):
    return text.strip() in ("مشتركين", "المشتركين", "مشتركين الأخبار")

def card():
    S = load()
    users = S["users"]
    ok = [(uid, u) for uid, u in users.items() if u.get("status") == "ok"]
    pend = [(uid, u) for uid, u in users.items() if u.get("status") == "pending"]
    if not users:
        return "👥 ماكو مشتركين بعد.\nأي شخص يفتح البوت ويضغط Start يوصلك طلبه هنا.", None
    lines = ["👥 مشتركو الأخبار الخاصة", f"موافق عليهم: {len(ok)} · بالانتظار: {len(pend)}"]
    for uid, u in ok:
        lines.append(f"• {u.get('name')} {at(u)} · وصله {u.get('sent', 0)}")
    if pend:
        lines.append("\nبالانتظار:")
        for uid, u in pend:
            lines.append(f"• {u.get('name')} {at(u)}")
    rows = [[{"text": f"🗑 شيل {u.get('name', '')[:20]}", "callback_data": f"sub:rm:{uid}"}] for uid, u in ok]
    for uid, u in pend:
        rows.append([{"text": "✅ موافق", "callback_data": f"sub:ok:{uid}"},
                     {"text": "❌ رفض", "callback_data": f"sub:no:{uid}"}])
    return "\n".join(lines), {"inline_keyboard": rows[:40]} if rows else None

def fanout(msgs, quiet=False):
    if settings().get("subs", {}).get("on", True) is False or not msgs: return 0
    S = load()
    users = S["users"]
    ok_uids = [uid for uid, u in users.items() if u.get("status") == "ok"]
    if not ok_uids: return 0
    actions, mg_map = [], {}
    for m in msgs:
        mg_id = m.get("media_group_id")
        if mg_id and m.get("photo"):
            if mg_id not in mg_map: actions.append(("group", mg_id))      # بمكانها بالترتيب
            mg_map.setdefault(mg_id, []).append(m)
        elif m.get("photo"):
            actions.append(("sendPhoto", {"photo": m["photo"][-1]["file_id"], **({"caption": m["caption"]} if m.get("caption") else {})}))
        elif "video" in m:
            actions.append(("sendVideo", {"video": m["video"]["file_id"], "supports_streaming": "true", **({"caption": m["caption"]} if m.get("caption") else {})}))
        elif "text" in m:
            actions.append(("sendMessage", {"text": m["text"], "link_preview_options": json.dumps({"is_disabled": True})}))
    for k, (method, mg_id) in enumerate(actions):
        if method == "group":
            mlist = [{"type": "photo", "media": m["photo"][-1]["file_id"], **({"caption": m["caption"]} if m.get("caption") else {})} for m in mg_map[mg_id]]
            actions[k] = ("sendMediaGroup", {"media": json.dumps(mlist, ensure_ascii=False)})
    if not actions: return 0
    import office3
    reached, t0 = 0, time.time()
    for uid in ok_uids:
        if time.time() - t0 > 240:
            log("المشتركين", "الوقت خلص قبل ما يوصل الخبر لكل المشتركين")
            break
        user, failed = users[uid], False
        for method, params in actions:
            p = {**params, "chat_id": uid, **({"disable_notification": "true"} if quiet else {})}
            try:
                office3.tg_call(method, p)
            except Exception as e:
                if str(e).startswith("403"):
                    user["status"] = "left"
                else:
                    user["fails"] = user.get("fails", 0) + 1
                    if user["fails"] >= 5: user["status"] = "left"
                failed = True
                break
            time.sleep(0.05)
        if not failed:
            user["sent"] = user.get("sent", 0) + 1
            user["fails"] = 0
            reached += 1
    save(S)
    if reached > 0: log("المشتركين", f"الخبر وصل {reached} مشترك خاص")
    return reached
