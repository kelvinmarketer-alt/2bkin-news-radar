"""
Quyết định lượt quét này được đăng mấy bài (sếp chốt 23/12/2026; từ 25/12/2026 còn 1 bài/ngày lúc 12h).

- Tối đa AUTO_MAX_PER_DAY bài mỗi NGÀY theo giờ Việt Nam (0h–24h), không phải 24h trượt.
- Mỗi khung giờ trong RADAR_KHUNG (mặc định 12) ứng với 1 bài.
    mac    : máy Mac gọi đúng khung → đăng nếu tới khung mà còn thiếu bài.
    github : lịch dự phòng → chỉ đăng bù khi khung đã qua hơn BU_SAU_PHUT mà vẫn thiếu bài.
    tay    : người bấm chạy → chỉ bị chặn bởi trần ngày.
"""
from datetime import datetime, timedelta, timezone

VN = timezone(timedelta(hours=7))
BU_SAU_PHUT = 60
LECH_GIO_PHUT = 2      # đồng hồ máy Mac và GitHub có thể lệch chút ít


def dem_hom_nay(published, now):
    """Số bài đã đăng từ 0h hôm nay (giờ VN)."""
    dau_ngay = datetime.fromtimestamp(now, VN).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    return sum(1 for t in published if t >= dau_ngay)


def suat_dang(published, now, nguon, tran_ngay, khung):
    """Số bài được đăng ngay lúc này."""
    da_dang = dem_hom_nay(published, now)
    con_lai = tran_ngay - da_dang
    if nguon in ("mac", "github"):
        d = datetime.fromtimestamp(now, VN)
        phut = d.hour * 60 + d.minute
        cho = BU_SAU_PHUT if nguon == "github" else -LECH_GIO_PHUT
        den_han = sum(1 for h in khung if phut >= h * 60 + cho)
        con_lai = min(con_lai, den_han - da_dang)
    return max(con_lai, 0)
