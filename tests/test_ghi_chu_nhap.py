"""Chặn ghi chú nháp AI lọt lên web + không dùng tên file làm mô tả ảnh. Chạy: python3 tests/test_ghi_chu_nhap.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import common
from common import ghi_chu_nhap, nhap_trong_bai, mo_ta_that

for x in ("<td>[CẦN SỐ THẬT: đa số chưa có]</td>", "<p>tăng [số liệu] lần</p>", "[bổ sung sau]", "<p>giảm XX% chi phí</p>",
          "<td>[CẦN SỐ <strong>THẬT</strong>]</td>"):
    assert ghi_chu_nhap(x), x
for x in ("", None, "<p>chữ thường (có ngoặc)</p>", "<p>[[ANH_2]]</p>", "<!--ANH_2-->", "ông nói [...] rồi đi", "nghiên cứu [1]",
          '<script type="application/ld+json">{"a":["b c"]}</script>', "Quay số XXL"):
    assert not ghi_chu_nhap(x), x
art = {"meta_title": "a", "meta_description": "b", "content_html": "<p>ok</p>", "faq": [{"q": "c?", "a": "[CẦN SỐ THẬT]"}]}
assert nhap_trong_bai(art); art["faq"] = [{"q": "c?", "a": "d"}]; assert not nhap_trong_bai(art); art["faq"] = None; assert not nhap_trong_bai(art)
assert "[CẦN SỐ THẬT: ...]" not in common.SYSTEM_TMPL
common.SYSTEM_TMPL.format(ymyl="")
for x in ("grammr-crop", "IMG_2031.jpg", "hero image final.png", "", None): assert mo_ta_that(x) == "", x
assert mo_ta_that("A phone showing the app") == "A phone showing the app"
assert mo_ta_that("Chart", 1) == "Chart" and mo_ta_that("Chart") == "" and mo_ta_that("grammr-crop", 1) == ""
# chốt chặn cuối trong wp_publish: trả lỗi trước khi gọi mạng
common._wp_cfg = lambda: (_ for _ in ()).throw(AssertionError("không được gọi WP"))
c, m = common.wp_publish({"meta_title": "t", "meta_description": "m", "content_html": "<td>[CẦN SỐ THẬT: x]</td>"})
assert c == 0 and "ghi chú nháp" in m
print("OK test_ghi_chu_nhap")
