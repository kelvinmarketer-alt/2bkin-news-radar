"""
Lấy ẢNH CỦA BÀI GỐC (sếp chốt 23/12/2026: dùng nguyên ảnh bài gốc, không dùng ảnh AI, ghi nguồn dưới ảnh).

lay_bai(url)  → chữ bài gốc có mốc ảnh + danh sách ảnh đúng thứ tự, đã tải thử và loại logo/avatar/ảnh quá nhỏ/
                ảnh trùng/ảnh của bài liên quan. Ảnh đầu là ảnh đại diện.
dat_moc(...)  → đặt ảnh vào bài viết lại, gần đoạn tương ứng.
tai_anh(url)  → (bytes, content_type) đã nén WebP, rộng tối đa 1600px.
"""
import io, re
from urllib.parse import urljoin, urlparse, parse_qs, unquote
from common import http, http_bytes, is_good_image, mo_ta_that

TOI_DA_ANH = 20                 # chốt an toàn cho bài quá nhiều ảnh
RONG_TOI_THIEU, CAO_TOI_THIEU = 300, 150
RONG_TOI_DA = 1600
BO_KHOI = re.compile(r"(^|[-_ ])(related|suggested|recirc\w*|recommend\w*|more-from|read-next|author|byline|avatar|bio|newsletter|"
                     r"subscribe|promo\w*|advert\w*|sidebar|share|social|comments?|cta|breadcrumbs?|nav|menu|footer)([-_ ]|$)", re.I)
_kho = {}                       # url -> (bytes, ctype, dấu vân tay)


def _soup(raw):
    from bs4 import BeautifulSoup
    return BeautifulSoup(raw, "html.parser")


def _to_nhat(srcset):
    """Chọn ảnh rộng nhất trong srcset (link có thể chứa dấu phẩy nên tách theo ', ')."""
    best, rong = "", -1.0
    for m in re.finditer(r"(\S+?)(?:\s+([\d.]+)[wx])?\s*(?:,\s+|$)", (srcset or "").strip()):
        w = float(m.group(2) or 0)
        if w > rong: best, rong = m.group(1), w
    return best


def _link_anh(img, goc):
    ung = [_to_nhat(img.get("srcset") or img.get("data-srcset") or img.get("data-lazy-srcset")),
           img.get("data-src"), img.get("data-lazy-src"), img.get("data-original"), img.get("src")]
    if img.parent and img.parent.name == "picture":
        ung += [_to_nhat(s.get("srcset") or s.get("data-srcset")) for s in img.parent.find_all("source")]
    for u in ung:
        if u and not u.startswith("data:"):
            u = urljoin(goc, u.strip())
            q = parse_qs(urlparse(u).query)
            if "/_next/image" in u and q.get("url"): u = urljoin(goc, unquote(q["url"][0]))
            return u
    return ""


def _so(v):
    m = re.match(r"\s*(\d+)", str(v or "")); return int(m.group(1)) if m else 0


def _khoa(u):
    """Cùng 1 ảnh nhưng khác cỡ → cùng khoá."""
    p = unquote(urlparse(u).path)
    return re.sub(r"(-\d+x\d+|-scaled|-thumb|@\dx)?(\.\w{3,4})?$", "", p.rsplit("/", 1)[-1]).lower() or p


def _van_tay(im):
    g = list(im.convert("L").resize((9, 8)).tobytes())
    return sum((g[r * 9 + c] > g[r * 9 + c + 1]) << (r * 8 + c) for r in range(8) for c in range(8))


def tai_anh(url):
    if url in _kho: return _kho[url][:2]
    from PIL import Image
    code, data, ctype = http_bytes(url, timeout=25)
    if code != 200 or not data: return None, ""
    try:
        im = Image.open(io.BytesIO(data)); im.load()
    except Exception:
        return None, ""
    if im.width < RONG_TOI_THIEU or im.height < CAO_TOI_THIEU: return None, ""
    vt = _van_tay(im)
    if getattr(im, "is_animated", False) and im.format == "GIF" and len(data) <= 2_000_000:
        out, ctype = data, "image/gif"                       # giữ ảnh động nhẹ
    else:
        im = im.convert("RGBA" if im.mode in ("RGBA", "LA", "P") else "RGB")
        if im.width > RONG_TOI_DA: im = im.resize((RONG_TOI_DA, round(im.height * RONG_TOI_DA / im.width)))
        b = io.BytesIO(); im.save(b, "WEBP", quality=80, method=4); out, ctype = b.getvalue(), "image/webp"
    _kho[url] = (out, ctype, vt)
    return out, ctype


def _than_bai(soup):
    ung = soup.find_all("article") + soup.find_all("main") + soup.find_all(attrs={"itemprop": "articleBody"})
    chu = lambda n: sum(len(p.get_text(" ", strip=True)) for p in n.find_all("p"))
    ung = [(chu(n), n) for n in ung]
    if ung and max(c for c, _ in ung) > 500:
        nhieu = max(c for c, _ in ung)
        return min((n for c, n in ung if c >= nhieu * .9), key=lambda n: len(str(n)))
    return soup.body or soup


def _nguon_anh(chu, la_credit=False):
    """Lấy tên tác giả/hãng ảnh trong chú thích gốc: 'Image Credits: X', 'Photo by X', 'X via Getty Images'."""
    chu = re.sub(r"[<>\"\[\]]|\(\s*Large preview\s*\)", "", re.sub(r"\s+", " ", chu or ""), flags=re.I).strip()
    m = re.search(r"(?:(?:image|photo|picture|illustration)s?\s*(?:credits?)?\s*(?::|by )|credits?\s*:|©|source\s*:)\s*(.{2,80}?)(?:\s*[.|]\s|$)", chu, re.I) \
        or re.search(r"([\w .'-]{2,50}(?:/| via )\s?(?:Getty|AP|AFP|Reuters|Shutterstock|Bloomberg|Unsplash)[\w ]{0,20})", chu)
    kq = m.group(1) if m else (chu if la_credit and len(chu) <= 80 else "")
    kq = re.sub(r"\s*\(\s*$|^\s*\)\s*", "", kq).strip(" .,)")
    return "" if kq.count("(") != kq.count(")") else kq


def _credit(img):
    fig = img.find_parent("figure")
    if not fig:                                  # site không dùng <figure>: tìm dòng 'Image: ...' ngay cạnh ảnh
        for cha in list(img.parents)[:6]:
            chu = cha.get_text(" ", strip=True)
            if len(chu) > 120: return ""
            if chu: return _nguon_anh(chu)
        return ""
    for n in fig.find_all(class_=re.compile("credit", re.I)):
        c = _nguon_anh(n.get_text(" ", strip=True), True)
        if c: return c
    cap = fig.find("figcaption")
    return _nguon_anh(cap.get_text(" ", strip=True)) if cap else ""


def _the_bai_khac(img, goc):
    """Ảnh nằm trong (hoặc chung một thẻ nhỏ với) link sang trang khác cùng site = 'bài liên quan'/lời mời dùng thử."""
    g = urlparse(goc); ten = lambda h: h.lower().removeprefix("www.")
    def sang_trang_khac(a):
        u = urlparse(urljoin(goc, a["href"]))
        return (ten(u.netloc) == ten(g.netloc) and u.path.rstrip("/") != g.path.rstrip("/")
                and not re.search(r"\.(png|jpe?g|webp|gif|avif)$", u.path, re.I))
    a = img.find_parent("a", href=True)
    if a: return sang_trang_khac(a)
    if img.find_parent("figure"): return False
    for cha in img.parents:
        if len(cha.find_all("img")) > 1 or len(cha.get_text(" ", strip=True)) > 300: break
        if any(sang_trang_khac(x) for x in cha.find_all("a", href=True)): return True
    return False


def tim_anh(raw, url):
    """Đọc HTML bài gốc → (danh sách ảnh chưa tải, danh sách dòng chữ xen mốc ảnh)."""
    soup = _soup(raw); ds, dong = [], []
    for n in soup.find_all(["script", "style", "svg"]): n.decompose()
    for t in ("og:image", "twitter:image"):
        m = soup.find("meta", attrs={"property": t}) or soup.find("meta", attrs={"name": t})
        if m and m.get("content"):
            u = urljoin(url, m["content"].strip())
            if not u.startswith("http") or u.lower().split("?")[0].endswith(".svg"): continue
            goc = next((i for i in soup.find_all("img") if _khoa(_link_anh(i, url)) == _khoa(u)), None)
            ds.append({"url": u, "alt": (goc.get("alt") or "").strip()[:200] if goc else "",
                       "credit": _credit(goc) if goc else "", "vi_tri": 0.0})
            break
    than = _than_bai(soup)
    for n in than.find_all(["p", "li", "h2", "h3", "img"]):
        bo = n.name != "img" and n.find_parent(["figure"]) is not None
        for cha in n.parents:
            if bo or cha is than: break
            ten = " ".join(cha.get("class") or []) + " " + (cha.get("id") or "")
            bo = (cha.name in ("nav", "aside", "footer", "form") or bool(BO_KHOI.search(ten))
                  or cha.name == "article" and len(cha.get_text(" ", strip=True)) < 500)   # thẻ bài liên quan
        if bo: continue
        if n.name != "img":
            chu = re.sub(r"\s+", " ", n.get_text(" ", strip=True))
            if len(chu) > 30 and not (n.name != "li" and n.find_parent("li")): dong.append(chu)
            continue
        w, h = _so(n.get("width")), _so(n.get("height"))
        if (0 < w < RONG_TOI_THIEU and not n.get("srcset")) or 0 < h < 100: continue
        u, alt = _link_anh(n, url), (n.get("alt") or "").strip()[:200]
        if not is_good_image(u) or re.search(r"/authors?/", u) or re.match(r"(portrait|headshot|photo) of ", alt, re.I) \
           or _the_bai_khac(n, url): continue
        a = {"url": u, "alt": alt, "credit": _credit(n), "vi_tri": 0.0}
        ds.append(a); dong.append(a)
    tong = max(sum(len(x) for x in dong if isinstance(x, str)), 1); da_qua = 0
    for x in dong:
        if isinstance(x, str): da_qua += len(x)
        else: x["vi_tri"] = round(da_qua / tong, 3)
    return ds, dong


def lay_bai(url, anh_rss="", gioi_han=30000):
    """→ (chữ bài gốc có mốc [[ANH_n]] đúng chỗ, danh sách ảnh). ANH_1 là ảnh đại diện, không có mốc.
    Không vào được bài: chữ rỗng, dùng ảnh kèm trong RSS nếu có."""
    code, raw = http(url, timeout=30)
    ds, dong = tim_anh(raw, url) if code == 200 else ([], [])
    if not ds and is_good_image(anh_rss): ds = [{"url": anh_rss, "alt": "", "credit": "", "vi_tri": 0.0}]
    kq, khoa = [], {}
    for a in ds:
        cu = khoa.get(_khoa(a["url"]))
        if cu is None:
            if len(kq) >= TOI_DA_ANH:
                print(f"   ⚠️ bài gốc có hơn {TOI_DA_ANH} ảnh, chỉ lấy {TOI_DA_ANH} ảnh đầu"); break
            if not tai_anh(a["url"])[0]: continue
            vt = _kho[a["url"]][2]
            cu = next((b for b in kq if bin(vt ^ _kho[b["url"]][2]).count("1") <= 2), None)
        if cu:                                   # trùng ảnh đã có: chỉ bổ sung chú thích còn thiếu
            for k in ("alt", "credit"): cu[k] = cu[k] or a[k]
            continue
        khoa[_khoa(a["url"])] = a; kq.append(a); a["so"] = len(kq)
    chu, dai = [], 0
    for x in dong:
        if isinstance(x, str):
            if dai + len(x) > gioi_han: break
            chu.append(x); dai += len(x)
        elif x.get("so", 1) > 1: chu.append(f"[[ANH_{x['so']}]] ({mo_ta_that(x['alt'], 1) or 'không có mô tả'})")
    return "\n".join(chu), kq


def dat_moc(noi_dung, anh):
    """Đổi mốc [[ANH_n]] AI đã đặt thành <!--ANH_n--> nằm GIỮA các khối; mốc nào AI bỏ sót thì đặt theo vị trí ở bài gốc."""
    from bs4 import Comment
    soup = _soup(noi_dung); moc = re.compile(r"\[\[\s*ANH_(\d+)\s*\]\]")
    khoi = [n for n in soup.contents if str(n).strip()]
    cho = {}                                     # số ảnh -> thứ tự khối đứng trước nó
    for i, n in enumerate(khoi):
        for so in moc.findall(str(n)): cho.setdefault(int(so), i)
    ket = []
    for n in khoi:                               # xoá chữ mốc; khối chỉ chứa mốc thì bỏ cả khối
        s = str(n); sach = moc.sub("", s)
        ket.append("" if s != sach and not _soup(sach).get_text(strip=True) else sach)
    them, het = {}, len(khoi) - 1
    for a in anh:
        if a["so"] == 1: continue
        i = cho.get(a["so"], max(1, round(a["vi_tri"] * het)))
        i = min(i, het)
        truoc = next((j for j in range(i, -1, -1) if ket[j]), 0)
        if khoi[truoc].name in ("h2", "h3"):                          # không chen giữa tiêu đề và câu trả lời
            i = next((j for j in range(truoc + 1, het + 1) if ket[j] and khoi[j].name not in ("h2", "h3")), het)
        them.setdefault(i, []).append(a["so"])
    ra = ["<!--ANH_1-->"] if anh else []
    for i, s in enumerate(ket):
        if s: ra.append(s)
        ra += [f"<!--ANH_{so}-->" for so in sorted(them.get(i, []))]
    return "\n".join(ra)
