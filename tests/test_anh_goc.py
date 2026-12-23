import io, os, sys, unittest
from pathlib import Path
from unittest import mock
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.update(WP_URL="https://wp.test", WP_USER="u", WP_APP_PASSWORD="p", IMAGE_MODE="original")
import common, anh_goc
from PIL import Image

def png(hat, w=800, h=500):
    import random
    r = random.Random(hat); im = Image.new("RGB", (9, 8)); im.putdata([(r.randrange(256),) * 3 for _ in range(72)])
    b = io.BytesIO(); im.resize((w, h)).save(b, "PNG"); return b.getvalue()

P = "<p>" + "Nội dung bài gốc đủ dài để tính là một đoạn văn. " * 6 + "</p>"
TRANG = f"""<html><head><meta property="og:image" content="/img/hero.jpg?w=1200"></head><body><main>
<figure><img src="/img/hero.jpg" alt="Hero"><figcaption>Image Credits: An Nguyen / Getty Images</figcaption></figure>{P}
<img src="data:x" data-src="/img/bieu-do-300x200.png" srcset="/img/bieu-do.png 1600w, /img/bieu-do-300x200.png 300w" alt="Chart">{P}
<a href="/bai-khac"><img src="/img/lien-quan.png"></a><img src="/img/avatar-x.png"><img src="/img/nho.png">{P}
<img src="/img/bieu-do.png"><img src="/img/cuoi.png" alt="Last">{P}
<div class="related-posts"><img src="/img/rp.png"></div></main></body></html>"""
KHO = {"hero": png(1), "bieu-do": png(2), "cuoi": png(3), "nho": png(4, 120, 90), "lien-quan": png(5), "rp": png(6), "avatar-x": png(7)}
def tai(url, timeout=0):
    k = anh_goc._khoa(url); return (200, KHO[k], "image/png") if k in KHO else (404, b"", "")

class T(unittest.TestCase):
    def setUp(self):
        anh_goc._kho.clear()
        for t in (mock.patch.object(anh_goc, "http", lambda u, **k: (200, TRANG)), mock.patch.object(anh_goc, "http_bytes", tai)):
            t.start(); self.addCleanup(t.stop)
    def test_lay_du_dung_thu_tu(self):
        chu, anh = anh_goc.lay_bai("https://g.test/bai")
        self.assertEqual([anh_goc._khoa(a["url"]) for a in anh], ["hero", "bieu-do", "cuoi"])
        self.assertEqual(anh[0]["credit"], "An Nguyen / Getty Images")
        self.assertIn("[[ANH_2]] (Chart)", chu); self.assertIn("[[ANH_3]] (Last)", chu); self.assertNotIn("[[ANH_1]]", chu)
    def test_dat_moc(self):
        _, anh = anh_goc.lay_bai("https://g.test/bai")
        bai = "<p>Mở</p>\n<h2>A?</h2>\n[[ANH_2]]\n<p>Trả lời A</p><table><tr><td>[[ANH_9]]x</td></tr></table>\n<h2>B?</h2><p>Trả lời B</p>"
        kq = anh_goc.dat_moc(bai, anh)
        self.assertTrue(kq.startswith("<!--ANH_1-->")); self.assertNotIn("[[", kq)
        for n in (1, 2, 3): self.assertEqual(kq.count(f"<!--ANH_{n}-->"), 1)
        self.assertNotIn("</h2>\n<!--ANH", kq)
        self.assertLess(kq.index("Trả lời A"), kq.index("<!--ANH_2-->"))
    def test_dang(self):
        _, anh = anh_goc.lay_bai("https://g.test/bai")
        anh[1]["mo_ta"] = 'Biểu đồ "A" <b>'
        d = dict(meta_title="T", slug="t", meta_description="", category_id=1, source_name="G&G", source_link="https://g.test/bai",
                 want_ai=False, images=anh, content_html=anh_goc.dat_moc("<p>a</p><h2>b</h2><p>c</p>", anh))
        gui = {}
        def up(data, ctype, slug, alt="", caption=""):
            return (None, "") if slug.endswith("-3") else (100 + int(slug[-1]), f"https://wp.test/{slug}.webp")   # ảnh 3 lỗi
        with mock.patch.object(common, "wp_upload_bytes", up), \
             mock.patch.object(common, "gen_ai_image", side_effect=AssertionError("không được gọi AI")), \
             mock.patch.object(common, "wp_post", lambda u, data, h, **k: gui.update(common.json.loads(data)) or (201, "{}")):
            self.assertEqual(common.wp_publish(d)[0], 201)
            self.assertEqual(gui["featured_media"], 101)
            c = gui["content"]
            self.assertEqual(c.count("<img"), 2); self.assertNotIn("ANH_", c); self.assertNotIn("g.test/img", c)
            self.assertIn('Nguồn ảnh: An Nguyen / Getty Images / <a href="https://g.test/bai"', c); self.assertIn(">G&amp;G</a>", c)
            self.assertNotIn("<b>", c)
            cu = dict(d, images=[], want_ai=True, content_html="<p>a</p><p>b</p>")     # bản nháp cũ được bấm duyệt
            self.assertEqual(common.wp_publish(cu)[0], 201); self.assertEqual(gui["content"].count("<img"), 2)
unittest.main()
