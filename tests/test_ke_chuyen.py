"""Chặn câu bịa trải nghiệm/khách hàng của 2BKIN trong bài tự đăng. Chạy: python3 tests/test_ke_chuyen.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import ke_chuyen_bia, loi_bai, SYSTEM_TMPL
b = lambda x: {"meta_title": "a", "meta_description": "b", "content_html": f"<p>{x}</p>", "faq": []}
for x in ("Bên tôi từng gặp nhiều case khách hàng không biết tăng ngân sách vào đâu", "Một lỗi tôi thấy rất phổ biến khi tư vấn: chỉ cộng chi phí",
          "Tôi từng triển khai cho doanh nghiệp Việt các giải pháp AI", "Tôi từng thấy nhiều doanh nghiệp chạy theo trào lưu",
          "Tôi thường gặp các doanh nghiệp tự hào", "Sáu điểm tôi thường nhắc khách hàng:", "khách hàng của chúng tôi tăng doanh thu", "2BKIN đã triển khai cho nhiều shop",
          "Kinh nghiệm thực chiến của tôi cho thấy", "Bên <strong>tôi</strong> đã hỗ trợ một chuỗi nhà hàng"):
    assert ke_chuyen_bia(b(x)), x
for x in ("Tôi cho rằng doanh nghiệp nên thận trọng", "Theo tôi, đây là lời cảnh tỉnh", "Tôi đánh giá OpenAI kiểm soát tốt hơn", "Bên tôi nhận thấy động thái này hợp lý",
          "Thực tế tôi cho rằng khác", "khách hàng của bạn sẽ rời đi", "OpenAI từng gặp sự cố tương tự", "Ví dụ một shop bán quần áo dùng chatbot",
          "Xem <a href='https://2bkin.io.vn/dich-vu/'>dịch vụ 2BKIN</a>", "Trịnh Quang — Leader Digital Marketing, 2BKIN", "Tôi khuyên doanh nghiệp đã triển khai AI nên rà lại"):
    assert not ke_chuyen_bia(b(x)), x
assert ke_chuyen_bia({"content_html": "<p>ok</p>", "faq": [{"q": "a?", "a": "Bên tôi từng tư vấn cho một xưởng may"}]})
assert loi_bai(b("[CẦN SỐ THẬT]")) and not loi_bai({"content_html": "<p>ok</p>", "faq": None})
SYSTEM_TMPL.format(ymyl="")
print("OK test_ke_chuyen")
