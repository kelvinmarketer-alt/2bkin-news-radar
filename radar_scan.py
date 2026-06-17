#!/usr/bin/env python3
"""
SCAN: quét tất cả feed -> phát hiện tin MỚI (chống trùng qua state/seen.json) ->
GPT-4.1 viết lại -> lưu drafts/<id>.json -> gửi Telegram kèm nút duyệt.

Lần chạy ĐẦU mỗi feed: chỉ ghi nhận baseline (đánh dấu đã thấy), KHÔNG viết -> tránh
sinh hàng trăm bài + đốt tiền OpenAI. Mỗi run xử lý tối đa MAX_NEW_PER_RUN tin mới nhất.
"""
import json
from common import (ROOT, SEEN_FILE, DRAFT_DIR, MAX_NEW_PER_RUN,
                    feed_items, gpt_rewrite, build_content, tg_send_draft,
                    og_image, load_json, save_json)

feeds = json.loads((ROOT / "feeds.json").read_text())
seen = load_json(SEEN_FILE, {})            # {feed_url: [ids...]}
candidates = []                            # tin mới cần xử lý
baseline_feeds = 0

for f in feeds:
    items = feed_items(f["url"])
    if not items:
        print("⚠️  feed rỗng/lỗi:", f["name"]); continue
    known = set(seen.get(f["url"], []))
    if f["url"] not in seen:                # feed mới -> baseline, không viết
        seen[f["url"]] = [it["id"] for it in items]
        baseline_feeds += 1
        print(f"📍 baseline {f['name']}: {len(items)} tin (bỏ qua)")
        continue
    fresh = [it for it in items if it["id"] not in known]
    for it in fresh:
        candidates.append((f, it))
    print(f"🔎 {f['name']}: {len(fresh)} tin mới")

# Mới nhất trước, giới hạn theo run
candidates.sort(key=lambda x: x[1]["ts"], reverse=True)
todo = candidates[:MAX_NEW_PER_RUN]
print(f"\n➡️  Tổng tin mới: {len(candidates)} | xử lý run này: {len(todo)} | baseline feeds: {baseline_feeds}")

processed = 0
for f, it in todo:
    try:
        art = gpt_rewrite(it["title"], it["link"], it["summary"], f["category"], f["flow"])
        image = it.get("image") or og_image(it["link"])   # ảnh gốc; fallback og:image
        draft = {
            "id": it["id"], "category_id": f["category_id"], "category": f["category"],
            "source_name": f["name"], "source_title": it["title"], "source_link": it["link"],
            "image": image,
            "meta_title": art["meta_title"], "meta_description": art["meta_description"],
            "slug": art["slug"], "focus_keyword": art.get("focus_keyword",""),
            "content_html": build_content(art, image, f["name"], it["link"]),
        }
        print("   🖼️", "có ảnh gốc" if image else "KHÔNG có ảnh (sẽ đăng không ảnh)")
        save_json(DRAFT_DIR / f"{it['id']}.json", draft)
        code, resp = tg_send_draft(draft, art)
        ok = '"ok":true' in resp.replace(" ","")
        print(("✅" if ok else "⚠️"), "gửi TG:", art["meta_title"])
        seen.setdefault(f["url"], []).append(it["id"])   # chỉ đánh dấu khi đã xử lý xong
        processed += 1
    except Exception as e:
        print("❌ lỗi xử lý:", it["title"][:60], "|", e)

# giữ state gọn (200 id gần nhất/feed)
for u in seen: seen[u] = seen[u][-200:]
save_json(SEEN_FILE, seen)
print(f"\n💾 Đã lưu state. Bài đã đẩy duyệt: {processed}")
