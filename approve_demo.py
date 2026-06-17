#!/usr/bin/env python3
"""
Bắt nút duyệt từ Telegram (getUpdates long-poll) -> đăng demo_draft.json lên WP.
ENV: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID, WP_URL, WP_USER, WP_APP_PASSWORD, PUBLISH_STATUS(publish|draft)
"""
import os, json, ssl, base64, urllib.request
from pathlib import Path

try:
    import certifi; CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    CTX = ssl._create_unverified_context()

TG=os.environ["TELEGRAM_BOT_TOKEN"]; CHAT=str(os.environ["TELEGRAM_CHAT_ID"])
WP_URL=os.environ["WP_URL"].rstrip("/"); WP_USER=os.environ["WP_USER"]; WP_PASS=os.environ["WP_APP_PASSWORD"].replace(" ","")
STATUS=os.environ.get("PUBLISH_STATUS","publish")
UA="Mozilla/5.0 (2BKIN-NewsRadar/1.0)"

def http(url, data=None, headers=None):
    req=urllib.request.Request(url, data=data, headers=headers or {})
    req.add_header("User-Agent",UA)
    try:
        with urllib.request.urlopen(req, timeout=70, context=CTX) as r: return r.status, r.read().decode("utf-8","replace")
    except urllib.error.HTTPError as e: return e.code, e.read().decode("utf-8","replace")

def tg(method, payload):
    return http(f"https://api.telegram.org/bot{TG}/{method}", json.dumps(payload).encode(), {"Content-Type":"application/json"})

def publish_to_wp(draft):
    body=json.dumps({
        "title": draft["meta_title"],
        "content": draft["content_html"],
        "excerpt": draft["meta_description"],
        "slug": draft["slug"],
        "status": STATUS,
        "categories": [draft["category_id"]],
    }).encode()
    auth=base64.b64encode(f"{WP_USER}:{WP_PASS}".encode()).decode()
    code, resp = http(f"{WP_URL}/wp-json/wp/v2/posts", body,
                      {"Authorization":f"Basic {auth}","Content-Type":"application/json"})
    return code, resp

print("⏳ Đang chờ bạn bấm nút trong Telegram (long-poll tối đa ~60s)...")
code, r = http(f"https://api.telegram.org/bot{TG}/getUpdates?timeout=60&allowed_updates=[\"callback_query\"]")
upds = json.loads(r).get("result", [])
cbs = [u["callback_query"] for u in upds if "callback_query" in u]
if not cbs:
    print("🤷 Chưa thấy nút nào được bấm. Mở Telegram bấm nút rồi chạy lại script này.")
    raise SystemExit(0)

cb = cbs[-1]  # lấy lần bấm mới nhất
action, _, did = cb["data"].partition(":")
msg_id = cb["message"]["message_id"]
tg("answerCallbackQuery", {"callback_query_id": cb["id"], "text": "Đã nhận!"})
print("👉 Nút bấm:", cb["data"])

draft = json.loads(Path(__file__).with_name("demo_draft.json").read_text())

if action == "pub":
    code, resp = publish_to_wp(draft)
    if code in (200,201):
        post = json.loads(resp)
        url = post.get("link"); pid = post.get("id"); st = post.get("status")
        tg("editMessageText", {"chat_id":CHAT,"message_id":msg_id,
            "text": f"✅ ĐÃ ĐĂNG ({st}) — {draft['meta_title']}\n\n🔗 {url}","parse_mode":"HTML","disable_web_page_preview":False})
        print(f"✅ Đăng WP thành công | id={pid} | status={st}\n🔗 {url}")
    else:
        tg("editMessageText", {"chat_id":CHAT,"message_id":msg_id,"text":f"⚠️ Lỗi đăng WP: HTTP {code}"})
        print("❌ Lỗi WP:", code, resp[:400])
elif action == "skip":
    tg("editMessageText", {"chat_id":CHAT,"message_id":msg_id,"text":f"❌ Đã bỏ: {draft['meta_title']}"})
    print("🗑️ Đã bỏ bài.")
elif action == "edit":
    tg("editMessageText", {"chat_id":CHAT,"message_id":msg_id,"text":f"✏️ Chuyển sửa tay: {draft['meta_title']}\nSlug: {draft['slug']}"})
    print("✏️ Đánh dấu sửa tay.")
