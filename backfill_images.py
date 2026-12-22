#!/usr/bin/env python3
"""Bù ảnh AI (đại diện + giữa bài) cho 1 bài đã đăng. Dùng: python backfill_images.py <post_id> [--replace]
--replace: gỡ các khối ảnh cũ trong bài rồi tạo ảnh mới (file cũ vẫn nằm trong thư viện WP, không xoá)."""
import json, re, sys, time
from common import (_wp_cfg, _wp_auth, http, gen_ai_image, wp_upload_bytes,
                    add_inline_images, _figure, strip_html)

pid = int(sys.argv[1])
wp_url, user, pw = _wp_cfg()
auth = {"Authorization": _wp_auth(user, pw)}
code, resp = http(f"{wp_url}/wp-json/wp/v2/posts/{pid}?context=edit", headers=auth)
if code != 200: sys.exit(f"Không đọc được bài {pid}: HTTP {code}")
post = json.loads(resp)
body = post["content"]["raw"]
if "--replace" in sys.argv:
    body = re.sub(r"<figure\b[^>]*>(?:(?!</figure>).)*?<img\b(?:(?!</figure>).)*?</figure>\s*", "", body, flags=re.S | re.I)
    if "<img" in body: sys.exit("Còn ảnh ngoài khối figure — không tự thay, kiểm tay.")
elif post.get("featured_media") or "<img" in body:
    sys.exit("Bài đã có ảnh, bỏ qua.")
draft = {"meta_title": strip_html(post["title"]["raw"]), "slug": post["slug"], "focus_keyword": ""}
if "--replace" in sys.argv:   # tên file phải KHÁC file cũ: xoá ảnh cũ trên host sẽ xoá luôn .webp cùng tên
    draft["slug"] = f"{post['slug'][:40].rstrip('-')}-anh{int(time.time()) % 100000}"
data, ctype = gen_ai_image(draft["meta_title"])
if not data: sys.exit("Không tạo được ảnh AI")
cap = "Ảnh minh hoạ: AI tạo (2BKIN)"
mid, src = wp_upload_bytes(data, ctype, draft["slug"], alt=draft["meta_title"], caption=cap)
if not mid: sys.exit("Upload ảnh lên WP lỗi")
content = add_inline_images(_figure(src, cap, draft["meta_title"]) + body, draft)
code, resp = http(f"{wp_url}/wp-json/wp/v2/posts/{pid}",
                  json.dumps({"content": content, "featured_media": mid}).encode(),
                  dict(auth, **{"Content-Type": "application/json"}))
print("✅ đã bù ảnh" if code == 200 else f"❌ cập nhật lỗi HTTP {code}: {resp[:200]}")
sys.exit(0 if code == 200 else 1)
