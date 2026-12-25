# 2BKIN News Radar 🛰️

Tự động theo dõi tin tức từ nguồn uy tín → **GPT-4.1 viết lại** theo góc nhìn 2BKIN (chuẩn SEO, có trích nguồn) → gửi Telegram **duyệt 1-chạm** → đăng WordPress đúng danh mục.

Luồng A ("News Radar") trong hệ nội dung 2bkin.io.vn. Luồng B (viết theo từ khoá) nằm ở repo `2bkin-content`.

## Kiến trúc
```
[21 RSS feed] --scan(cron giờ)--> tin mới (chống trùng state/seen.json)
   --> GPT-4.1 (prompt nhúng luật skill seo-article + brand 2BKIN)
   --> drafts/<id>.json + Telegram (nút ✅ Đăng / ✏️ Sửa / ❌ Bỏ)
[Telegram tap] --approve(cron 5')--> getUpdates --> đăng WP REST đúng category
```
GitHub Actions không host webhook được, nên nút duyệt bắt bằng **cron poll `getUpdates`** (offset lưu `state/offset.json`).

## File
| File | Vai trò |
|---|---|
| `feeds.json` | Danh sách nguồn + category_id + flow (chỉ Marketing + Công nghệ; flow `finance` còn trong code nhưng không có nguồn nào dùng) |
| `common.py` | Helper: đọc feed, GPT rewrite, Telegram, WP, state |
| `radar_scan.py` | Quét feed → viết lại → đẩy Telegram |
| `radar_approve.py` | Poll nút bấm → đăng WP |
| `.github/workflows/` | 2 cron: `scan` (hàng giờ) + `approve` (~5') |

## Cài đặt
1. Push repo lên GitHub.
2. **Settings → Secrets and variables → Actions → Secrets**, thêm:
   `OPENAI_API_KEY`, `OPENAI_MODEL` (=`gpt-4.1`), `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`,
   `WP_URL` (=`https://2bkin.io.vn`), `WP_USER`, `WP_APP_PASSWORD`.
   (Tuỳ chọn **Variables**: `MAX_NEW_PER_RUN`, `PUBLISH_STATUS`.)
3. Actions → chạy thử **News Radar — Scan** (workflow_dispatch). Lần đầu chỉ baseline (đánh dấu đã thấy, không viết) để khỏi sinh hàng loạt bài.
4. Từ lần sau: tin mới sẽ tự đẩy vào Telegram để duyệt.

## Ảnh trong bài (`IMAGE_MODE`)
- `hybrid`: nguồn có ảnh đẹp → lấy ảnh gốc + figcaption ghi nguồn; nguồn thiếu/ảnh xấu (avatar, logo, icon...) → **gpt-image-1 tự tạo ảnh minh hoạ**.
- `original` (**mặc định từ 23/12/2026**): lấy mọi ảnh của bài gốc, không AI.
- `ai`: luôn dùng ảnh AI (an toàn bản quyền nhất).
- Ảnh đều được upload lên WP media + đặt **featured image**. Ảnh AI: prompt cấm chữ/logo, tông xanh corporate.

## An toàn & lưu ý
- **Lần đầu = baseline**: không viết bài cũ, chỉ ghi nhận. Tránh đốt tiền + spam.
- **MAX_NEW_PER_RUN** (mặc định 5): trần số bài/run, kiểm soát chi phí OpenAI.
- **Phạm vi nội dung (chốt 22/12/2026): chỉ Marketing + Công nghệ.** Đã bỏ hẳn Tài chính/Trading. Từ 22/12/2026 radar **tự đăng, không cần duyệt** (`AUTO_PUBLISH=1`, mặc định); trần `AUTO_MAX_PER_DAY` (mặc định 1, sếp giảm từ 3 ngày 25/12/2026) bài/ngày theo giờ VN, khung `RADAR_KHUNG` (mặc định 12h; 8h dành cho bài SEO hẹn lịch): máy Mac gọi lúc 8h, 12h, 19h (`tools/mac-goi-quet.sh`; 8h không đăng, 19h chỉ đăng nếu 12h bị lỡ), lịch GitHub chỉ đăng bù khi khung đã qua hơn 60 phút mà còn thiếu bài (`lich_dang.py`), Telegram chỉ báo link bài đã đăng. Đặt `AUTO_PUBLISH=0` để quay lại duyệt tay 1-chạm. Đăng WP lỗi thì tự chuyển sang duyệt tay.
- Chi phí thực: ~vài cent/bài (OpenAI). RSS/cron/WP/Telegram đều free.
- Chỉ đặt `PUBLISH_STATUS=draft` nếu muốn bài vào nháp WP thay vì đăng thẳng.

## Chạy local
```bash
cp .env.example .env   # điền secrets
pip install -r requirements.txt
set -a; source .env; set +a
python radar_scan.py      # quét + đẩy Telegram
python radar_approve.py   # bắt nút + đăng
```
- **Ảnh (chốt 23/12/2026): dùng nguyên ảnh của bài gốc, không dùng ảnh AI.** `anh_goc.py` lấy mọi ảnh trong bài (tối đa 20), bỏ logo/avatar/ảnh bài liên quan, nén WebP rồi tải lên WP, đặt gần đoạn tương ứng, dưới mỗi ảnh ghi "Nguồn ảnh: tác giả / link bài gốc". Bài gốc không có ảnh → bỏ, lấy tin kế. Đổi lại ảnh AI: biến repo `IMAGE_MODE=ai`.
- **Không bịa trải nghiệm (25/12/2026):** bài có câu kiểu "bên tôi từng gặp khách…" (`ke_chuyen_bia` trong `common.py`) thì viết lại 1 lần, vẫn còn thì bỏ tin, lấy tin khác.
