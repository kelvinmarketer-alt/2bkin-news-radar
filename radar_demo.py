#!/usr/bin/env python3
"""
News Radar — DEMO 1 vòng: RSS -> GPT-4.1 viết lại theo brand 2BKIN -> gửi Telegram (nút duyệt).
Lưu draft đầy đủ vào demo_draft.json để bước duyệt đăng lên WP.
Secrets đọc từ ENV: OPENAI_API_KEY, OPENAI_MODEL, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
"""
import os, json, re, ssl, urllib.request, urllib.parse, html, xml.etree.ElementTree as ET
from pathlib import Path

try:
    import certifi
    CTX = ssl.create_default_context(cafile=certifi.where())
except Exception:
    CTX = ssl._create_unverified_context()

OPENAI_KEY = os.environ["OPENAI_API_KEY"]
MODEL      = os.environ.get("OPENAI_MODEL", "gpt-4.1")
TG_TOKEN   = os.environ["TELEGRAM_BOT_TOKEN"]
TG_CHAT    = os.environ["TELEGRAM_CHAT_ID"]
FEED_URL   = os.environ.get("FEED_URL", "https://techcrunch.com/category/artificial-intelligence/feed/")
CAT_ID     = int(os.environ.get("CAT_ID", "31"))   # 31 = AI
CAT_NAME   = os.environ.get("CAT_NAME", "AI – Trí tuệ Nhân tạo")
DRAFT_ID   = os.environ.get("DRAFT_ID", "demo1")
UA = "Mozilla/5.0 (compatible; 2BKIN-NewsRadar/1.0)"

def http(url, data=None, headers=None, method=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    req.add_header("User-Agent", UA)
    with urllib.request.urlopen(req, timeout=60, context=CTX) as r:
        return r.read().decode("utf-8", "replace")

def strip_html(s):
    s = re.sub(r"<[^>]+>", " ", s or "")
    return re.sub(r"\s+", " ", html.unescape(s)).strip()

# 1) Lấy tin mới nhất từ feed
raw = http(FEED_URL)
root = ET.fromstring(raw)
ns = {"content": "http://purl.org/rss/1.0/modules/content/"}
item = root.find(".//item")
src_title = strip_html(item.findtext("title"))
src_link  = (item.findtext("link") or "").strip()
src_desc  = strip_html(item.findtext("description"))
content_enc = item.findtext("content:encoded", default="", namespaces=ns)
src_body  = strip_html(content_enc)[:2500] or src_desc
print("📰 Nguồn:", src_title)
print("🔗", src_link)

# 2) GPT-4.1 viết lại theo chuẩn skill seo-article + brand 2BKIN
SYSTEM = """Bạn là cây bút SEO kỳ cựu của 2BKIN (agency marketing & chuyển đổi số, 2bkin.io.vn), viết tiếng Việt.
Nhiệm vụ: từ một tin nước ngoài, viết MỘT BÀI PHÂN TÍCH GỐC cho độc giả doanh nghiệp Việt — KHÔNG dịch, KHÔNG chép lại; lấy tin làm cái cớ để bàn "doanh nghiệp Việt nên hiểu/làm gì". Trích dẫn nguồn gốc.

CHUẨN BẮT BUỘC:
- Mở đầu khối TL;DR 45–60 từ, câu đầu trả lời thẳng/định nghĩa, in đậm (<strong>).
- Mỗi H2 nên là 1 câu hỏi, có đoạn trả lời tự đóng ngay dưới. Có ít nhất 1 bảng so sánh và 1 mục FAQ (4–5 câu).
- Giọng chuyên gia ngôi "tôi/bên tôi", dám nêu quan điểm, dám chê. KHÔNG kết bằng "Tóm lại/Hy vọng/Trên đây".
- KHÔNG bịa số liệu/nghiên cứu. Nếu cần số chưa chắc, ghi [CẦN SỐ THẬT: ...].
- CẮT SẠCH từ sáo: "Bên cạnh đó","Tuy nhiên"(lạm dụng),"Hơn nữa","đóng vai trò quan trọng","góp phần","trong thời đại số","giải pháp toàn diện","tối ưu hóa"(rỗng),"đột phá","bứt phá","đồng hành cùng doanh nghiệp","uy tín hàng đầu","chuyên nghiệp"(sáo).
- Chèn 1–2 link nội bộ tự nhiên tới dịch vụ 2BKIN khi hợp ngữ cảnh (vd <a href="https://2bkin.io.vn/dich-vu/#automation">tự động hoá</a>, <a href="https://2bkin.io.vn/dich-vu/">dịch vụ 2BKIN</a>).
- Cuối bài: 1 dòng "Nguồn: <a href=LINK>tên nguồn</a>" + author block: "Trịnh Quang — Leader Digital Marketing, 2BKIN".
- Độ dài thân bài 700–1100 từ.

TRẢ VỀ DUY NHẤT JSON với keys:
meta_title (<=60 ký tự), meta_description (<=155), slug (không dấu, gạch ngang), focus_keyword,
tldr (45-60 từ, plain text), content_html (HTML thân bài, KHÔNG có thẻ <h1>, bắt đầu bằng <p><strong>TL;DR...),
faq (mảng {"q","a"}), telegram_preview (<=600 ký tự, tóm tắt góc bài để duyệt)."""

user_msg = f"""TIN NGUỒN (chuyên mục {CAT_NAME}):
Tiêu đề: {src_title}
Link nguồn: {src_link}
Nội dung tóm tắt: {src_body}

Viết bài phân tích gốc cho doanh nghiệp Việt theo đúng chuẩn trên. Trả về JSON."""

payload = json.dumps({
    "model": MODEL,
    "messages": [{"role":"system","content":SYSTEM},{"role":"user","content":user_msg}],
    "temperature": 0.8,
    "response_format": {"type":"json_object"},
    "max_tokens": 4000,
}).encode()
resp = http("https://api.openai.com/v1/chat/completions", data=payload,
            headers={"Authorization": f"Bearer {OPENAI_KEY}", "Content-Type":"application/json"})
art = json.loads(json.loads(resp)["choices"][0]["message"]["content"])
print("✍️  GPT xong:", art["meta_title"])

# 3) Build JSON-LD FAQ + nối nguồn vào content
faq = art.get("faq", [])
faq_ld = {"@context":"https://schema.org","@type":"FAQPage","mainEntity":[
    {"@type":"Question","name":f["q"],"acceptedAnswer":{"@type":"Answer","text":f["a"]}} for f in faq]}
content_html = art["content_html"] + f'\n<script type="application/ld+json">{json.dumps(faq_ld, ensure_ascii=False)}</script>'

draft = {
    "id": DRAFT_ID, "category_id": CAT_ID, "category": CAT_NAME,
    "source_title": src_title, "source_link": src_link,
    "meta_title": art["meta_title"], "meta_description": art["meta_description"],
    "slug": art["slug"], "focus_keyword": art.get("focus_keyword",""),
    "content_html": content_html, "tldr": art["tldr"],
}
Path(__file__).with_name("demo_draft.json").write_text(json.dumps(draft, ensure_ascii=False, indent=2))
print("💾 Lưu demo_draft.json")

# 4) Gửi Telegram preview + nút duyệt
preview = (f"🆕 *Bản nháp tự động* — _{CAT_NAME}_\n\n"
           f"*{art['meta_title']}*\n\n"
           f"{art.get('telegram_preview','')[:600]}\n\n"
           f"🔑 `{art.get('focus_keyword','')}`\n"
           f"🔗 Nguồn: {src_link}\n\n"
           f"_Bấm nút để duyệt:_")
kb = {"inline_keyboard": [[
    {"text":"✅ Đăng","callback_data":f"pub:{DRAFT_ID}"},
    {"text":"✏️ Sửa","callback_data":f"edit:{DRAFT_ID}"},
    {"text":"❌ Bỏ","callback_data":f"skip:{DRAFT_ID}"},
]]}
tg = json.dumps({"chat_id":TG_CHAT,"text":preview,"parse_mode":"Markdown",
                 "reply_markup":kb,"disable_web_page_preview":False}).encode()
r = http(f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage", data=tg,
         headers={"Content-Type":"application/json"})
ok = json.loads(r).get("ok")
print("📨 Gửi Telegram:", "✅ OK" if ok else r)
