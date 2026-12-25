#!/usr/bin/env python3
"""
SCAN: quét tất cả feed -> phát hiện tin MỚI (chống trùng qua state/seen.json) ->
GPT-4.1 viết lại -> lưu drafts/<id>.json -> gửi Telegram kèm nút duyệt.

Lần chạy ĐẦU mỗi feed: chỉ ghi nhận baseline (đánh dấu đã thấy), KHÔNG viết -> tránh
sinh hàng trăm bài + đốt tiền OpenAI. Mỗi run xử lý tối đa MAX_NEW_PER_RUN tin mới nhất.
"""
import json, os, time
from common import (ROOT, STATE_DIR, SEEN_FILE, DRAFT_DIR, MAX_NEW_PER_RUN, IMAGE_MODE, TG_CHAT,
                    feed_items, gpt_rewrite, build_content, tg_send_draft, tg, wp_publish,
                    og_image, is_good_image, load_json, save_json, article_text, strip_html, loi_bai)
from lich_dang import dem_hom_nay, suat_dang
from anh_goc import lay_bai, dat_moc

feeds = json.loads((ROOT / "feeds.json").read_text())
seen = load_json(SEEN_FILE, {})            # {feed_url: [ids...]}
candidates = []                            # tin mới cần xử lý
baseline_feeds = 0
# Chỉ lấy tin còn mới (mặc định ≤3 ngày): tránh dồn tin cũ khi bật lại sau thời gian dài; tin không rõ ngày cũng bỏ.
MAX_AGE_DAYS = float(os.environ.get("MAX_AGE_DAYS") or 3)
MIN_TS = time.time() - MAX_AGE_DAYS * 86400
# TỰ ĐĂNG (sếp chốt 22/12/2026: không cần duyệt). AUTO_PUBLISH=0 để quay lại duyệt tay qua Telegram.
# Trần AUTO_MAX_PER_DAY bài/ngày (giờ VN), mỗi khung giờ 1 bài — xem lich_dang.py. Để không đăng dồn (tốt cho SEO, tránh bị coi là spam).
AUTO_PUBLISH = os.environ.get("AUTO_PUBLISH", "1") != "0"
AUTO_MAX_PER_DAY = int(os.environ.get("AUTO_MAX_PER_DAY") or 1)
PUBLISH_STATUS = os.environ.get("PUBLISH_STATUS") or "publish"
PUB_FILE = STATE_DIR / "published.json"
published = [t for t in load_json(PUB_FILE, []) if t > time.time() - 2 * 86400]
NGUON = os.environ.get("RADAR_NGUON") or "tay"        # mac | github | tay
KHUNG = [int(h) for h in (os.environ.get("RADAR_KHUNG") or "12").split(",")]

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
    fresh = [it for it in items if it["id"] not in known and it["ts"] >= MIN_TS]
    for it in fresh:
        candidates.append((f, it))
    print(f"🔎 {f['name']}: {len(fresh)} tin mới")

# Mới nhất trước, giới hạn theo run
candidates.sort(key=lambda x: x[1]["ts"], reverse=True)
budget = MAX_NEW_PER_RUN
if AUTO_PUBLISH:
    now = time.time()
    suat = suat_dang(published, now, NGUON, AUTO_MAX_PER_DAY, KHUNG)
    budget = min(MAX_NEW_PER_RUN, suat)
    print(f"📅 Tự đăng: hôm nay đã đăng {dem_hom_nay(published, now)}/{AUTO_MAX_PER_DAY} bài | gọi từ: {NGUON} | còn suất lúc này: {suat}")
todo = candidates[:budget + 10] if budget > 0 else []   # dư vài tin để thay tin không có ảnh
con = max(budget, 0)
print(f"\n➡️  Tổng tin mới: {len(candidates)} | xử lý run này: {con} | baseline feeds: {baseline_feeds}")

processed = 0
for f, it in todo:
    if con <= 0: break
    try:
        anh = []
        if IMAGE_MODE == "original":
            full, anh = lay_bai(it["link"], it.get("image"))
            if not anh:                    # sếp không dùng ảnh AI → bỏ tin không có ảnh, lấy tin kế
                print("⏭️ bỏ (bài gốc không có ảnh dùng được):", it["title"][:70])
                seen.setdefault(f["url"], []).append(it["id"]); continue
            print(f"   🖼️ bài gốc có {len(anh)} ảnh")
        else:
            full = article_text(it["link"])
        con -= 1
        body = full if len(full) > len(it["summary"]) + 300 else it["summary"]
        print(f"   📄 đưa AI: {'toàn bài' if body is full else 'chỉ tóm tắt RSS'} ({len(body)} ký tự)")
        art = gpt_rewrite(it["title"], it["link"], body, f["category"], f["flow"])
        sot = loi_bai(art)
        if sot:                            # bài đăng thẳng nên không được sót ghi chú nháp hay chuyện khách hàng bịa → viết lại 1 lần, vẫn còn thì bỏ tin
            print("   ✍️ có câu không được đăng, viết lại:", sot)
            art = gpt_rewrite(it["title"], it["link"], body, f["category"], f["flow"], nhac=sot)
            sot = loi_bai(art)
        if sot:
            print("⏭️ bỏ (viết lại vẫn còn câu không được đăng):", it["title"][:70], "|", sot)
            seen.setdefault(f["url"], []).append(it["id"]); con += 1; continue
        if anh:
            mo_ta = art.get("anh") if isinstance(art.get("anh"), dict) else {}
            for a in anh: a["mo_ta"] = strip_html(str(mo_ta.get(str(a["so"])) or ""))[:140]
            art["content_html"] = dat_moc(art["content_html"], anh)
        raw_img = "" if IMAGE_MODE in ("ai", "original") else (it.get("image") or og_image(it["link"]))
        use_orig = IMAGE_MODE == "hybrid" and is_good_image(raw_img)
        image = raw_img if use_orig else ""
        want_ai = (not image) and IMAGE_MODE in ("hybrid", "ai")
        draft = {
            "id": it["id"], "category_id": f["category_id"], "category": f["category"],
            "source_name": f["name"], "source_title": it["title"], "source_link": it["link"],
            "image": image, "want_ai": want_ai, "images": anh,
            "meta_title": art["meta_title"], "meta_description": art["meta_description"],
            "slug": art["slug"], "focus_keyword": art.get("focus_keyword",""),
            "content_html": build_content(art, image, f["name"], it["link"]),
        }
        print("   🖼️", f"{len(anh)} ảnh bài gốc" if anh else "ảnh gốc" if image else ("AI sẽ tạo khi duyệt ✅" if want_ai else "không ảnh"))
        save_json(DRAFT_DIR / f"{it['id']}.json", draft)
        if AUTO_PUBLISH:
            c, wresp = wp_publish(draft, PUBLISH_STATUS)
            if c in (200, 201):
                link = json.loads(wresp).get("link", "")
                print("✅ TỰ ĐĂNG:", art["meta_title"], "->", link)
                tg("sendMessage", {"chat_id": TG_CHAT, "disable_web_page_preview": False,
                                   "text": f"✅ Radar đã tự đăng — {draft['meta_title']}\n📂 {draft['category']}\n🔗 {link}"})
                (DRAFT_DIR / f"{it['id']}.json").unlink(missing_ok=True)
                seen.setdefault(f["url"], []).append(it["id"])
                published.append(time.time())
                processed += 1
                continue
            print("⚠️ đăng WP lỗi", c, wresp[:200].replace("\n", " "), "→ chuyển sang duyệt tay qua Telegram")
        code, resp = tg_send_draft(draft, art)
        ok = '"ok":true' in resp.replace(" ","")
        print(("✅" if ok else "⚠️"), "gửi TG:", art["meta_title"])
        if not ok:
            # Không đánh dấu đã thấy khi Telegram lỗi → lần sau gửi lại, không mất tin.
            print("   ↳ Telegram trả:", code, resp[:300].replace("\n", " "))
            continue
        seen.setdefault(f["url"], []).append(it["id"])   # chỉ đánh dấu khi đã gửi duyệt xong
        processed += 1
    except Exception as e:
        print("❌ lỗi xử lý:", it["title"][:60], "|", e)

# giữ state gọn (200 id gần nhất/feed)
for u in seen: seen[u] = seen[u][-200:]
save_json(SEEN_FILE, seen)
save_json(PUB_FILE, published)
print(f"\n💾 Đã lưu state. Bài đã đẩy duyệt: {processed}")
