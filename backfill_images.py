#!/usr/bin/env python3
"""Bù ảnh AI (đại diện + giữa bài) cho 1 bài đã đăng mà chưa có ảnh. Dùng: python backfill_images.py <post_id>"""
import json, sys
from common import (_wp_cfg, _wp_auth, http, gen_ai_image, wp_upload_bytes,
                    add_inline_images, _figure, strip_html)

pid = int(sys.argv[1])
wp_url, user, pw = _wp_cfg()
auth = {"Authorization": _wp_auth(user, pw)}
code, resp = http(f"{wp_url}/wp-json/wp/v2/posts/{pid}?context=edit", headers=auth)
if code != 200: sys.exit(f"Không đọc được bài {pid}: HTTP {code}")
post = json.loads(resp)
if post.get("featured_media") or "<img" in post["content"]["raw"]:
    sys.exit("Bài đã có ảnh, bỏ qua.")
draft = {"meta_title": strip_html(post["title"]["raw"]), "slug": post["slug"], "focus_keyword": ""}
data, ctype = gen_ai_image(draft["meta_title"])
if not data: sys.exit("Không tạo được ảnh AI")
cap = "Ảnh minh hoạ: AI tạo (2BKIN)"
mid, src = wp_upload_bytes(data, ctype, draft["slug"], alt=draft["meta_title"], caption=cap)
if not mid: sys.exit("Upload ảnh lên WP lỗi")
content = add_inline_images(_figure(src, cap, draft["meta_title"]) + post["content"]["raw"], draft)
code, resp = http(f"{wp_url}/wp-json/wp/v2/posts/{pid}",
                  json.dumps({"content": content, "featured_media": mid}).encode(),
                  dict(auth, **{"Content-Type": "application/json"}))
print("✅ đã bù ảnh" if code == 200 else f"❌ cập nhật lỗi HTTP {code}: {resp[:200]}")
sys.exit(0 if code == 200 else 1)
