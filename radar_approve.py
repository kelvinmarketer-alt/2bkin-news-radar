#!/usr/bin/env python3
"""
APPROVE: poll Telegram getUpdates (offset lưu state/offset.json) -> xử lý MỌI nút bấm
đang chờ. pub -> đăng WP đúng category. skip -> bỏ. edit -> để sửa tay. Xong thì xoá draft.
Chạy bằng cron tần suất cao (vd 5')— vì GitHub Actions không host webhook được.
"""
import json
from pathlib import Path
from common import (DRAFT_DIR, OFFSET_FILE, TG_TOKEN, TG_CHAT,
                    http, tg, wp_publish, load_json, save_json, env)

PUBLISH_STATUS = env("PUBLISH_STATUS", "publish")
offset = load_json(OFFSET_FILE, {"offset": 0}).get("offset", 0)

code, r = http(f"https://api.telegram.org/bot{TG_TOKEN}/getUpdates"
               f"?timeout=30&offset={offset+1}&allowed_updates=[\"callback_query\"]")
updates = json.loads(r).get("result", []) if code == 200 else []
print(f"📥 updates: {len(updates)} (offset {offset})")

handled = 0
for u in updates:
    offset = max(offset, u["update_id"])
    cb = u.get("callback_query")
    if not cb: continue
    action, _, did = cb["data"].partition(":")
    msg_id = cb["message"]["message_id"]
    tg("answerCallbackQuery", {"callback_query_id": cb["id"], "text":"Đã nhận!"})
    dpath = DRAFT_DIR / f"{did}.json"
    if not dpath.exists():
        tg("editMessageText", {"chat_id":TG_CHAT,"message_id":msg_id,
            "text": cb["message"].get("text","")[:300] + "\n\n⚠️ Draft đã hết hạn/không tìm thấy."})
        continue
    draft = json.loads(dpath.read_text())

    if action == "pub":
        c, resp = wp_publish(draft, PUBLISH_STATUS)
        if c in (200,201):
            post = json.loads(resp)
            tg("editMessageText", {"chat_id":TG_CHAT,"message_id":msg_id,
                "text": f"✅ ĐÃ ĐĂNG — {draft['meta_title']}\n🔗 {post.get('link')}",
                "disable_web_page_preview": False})
            print("✅ đăng:", draft["meta_title"], "->", post.get("link"))
            dpath.unlink()
        else:
            tg("editMessageText", {"chat_id":TG_CHAT,"message_id":msg_id,
                "text": f"⚠️ Lỗi đăng WP (HTTP {c}) — {draft['meta_title']}"})
            print("❌ WP lỗi:", c, resp[:200])
    elif action == "skip":
        tg("editMessageText", {"chat_id":TG_CHAT,"message_id":msg_id,
            "text": f"❌ Đã bỏ — {draft['meta_title']}"})
        dpath.unlink(); print("🗑️ bỏ:", draft["meta_title"])
    elif action == "edit":
        tg("editMessageText", {"chat_id":TG_CHAT,"message_id":msg_id,
            "text": f"✏️ Sửa tay — {draft['meta_title']}\nslug: {draft['slug']}\n(draft giữ tại drafts/{did}.json)"})
        print("✏️ sửa tay:", draft["meta_title"])
    handled += 1

save_json(OFFSET_FILE, {"offset": offset})
print(f"💾 offset -> {offset} | đã xử lý: {handled}")
