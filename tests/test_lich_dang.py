import sys, random, unittest
from datetime import datetime, timedelta
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lich_dang import VN, suat_dang

K = [8, 12, 19]
def t(h, m=0, d=23): return datetime(2026, 12, d, h, m, tzinfo=VN).timestamp()
def s(pub, now, nguon): return suat_dang(pub, now, nguon, 3, K)

class T(unittest.TestCase):
    def test_mac_dung_khung(self):
        self.assertEqual(s([], t(8), "mac"), 1)
        self.assertEqual(s([t(8, 2)], t(12), "mac"), 1)
        self.assertEqual(s([t(8, 2), t(12, 2)], t(19), "mac"), 1)
    def test_bai_hom_qua_khong_tinh(self):
        self.assertEqual(s([t(8, 2, 22), t(12, 2, 22), t(19, 2, 22)], t(8), "mac"), 1)
    def test_github_khong_chiem_suat(self):
        for h, m in [(0, 20), (6, 8), (7, 59), (8, 17), (8, 59)]:
            self.assertEqual(s([], t(h, m), "github"), 0)
        self.assertEqual(s([t(8, 2)], t(11, 17), "github"), 0)
        self.assertEqual(s([t(8, 2)], t(12, 17), "github"), 0)
    def test_github_dang_bu(self):
        self.assertEqual(s([], t(9, 17), "github"), 1)
        self.assertEqual(s([t(8, 2)], t(13, 17), "github"), 1)
        self.assertEqual(s([t(8, 2), t(12, 2)], t(23, 17), "github"), 1)
    def test_tran_ngay(self):
        ba = [t(8, 2), t(12, 2), t(19, 2)]
        for n in ("mac", "github", "tay"): self.assertEqual(s(ba, t(22), n), 0)
        self.assertEqual(s([], t(3), "tay"), 3)
    def test_hom_nay_that(self):   # bài 00:29 ngày 23/12 giữ suất khung 8h
        p = [t(16, 20, 22), t(16, 51, 22), t(0, 29)]
        self.assertEqual(s(p, t(8, 7), "mac"), 0)
        self.assertEqual(s(p, t(12), "mac"), 1)
    def test_gia_lap(self):
        """Mỗi lượt đăng 1 bài. Mac bật: đúng 3 bài đúng khung; Mac tắt: GitHub bù, không quá 3."""
        rnd = random.Random(1)
        for mac in (True, False):
            pub, ev = [], []
            x = t(0, d=1)
            while x < t(0, d=21): x += rnd.randint(80, 430) * 60; ev.append((x, "github"))
            if mac: ev += [(t(h, d=d), "mac") for d in range(1, 21) for h in K]
            for now, n in sorted(ev):
                if s(pub, now, n) > 0: pub.append(now + 90)
            for d in range(1, 21):
                ngay = [datetime.fromtimestamp(p, VN).hour for p in pub if t(0, d=d) <= p < t(0, d=d) + 86400]
                self.assertLessEqual(len(ngay), 3)
                if mac: self.assertEqual(ngay, K)
            print(f"mac={mac}: {len(pub)} bài / 20 ngày")
    def test_mot_bai_moi_ngay(self):   # cấu hình đang chạy từ 25/12/2026: 1 bài, khung 12h
        m = lambda pub, now, n: suat_dang(pub, now, n, 1, [12])
        self.assertEqual(m([], t(8), "mac"), 0)
        self.assertEqual(m([], t(12), "mac"), 1)
        self.assertEqual(m([], t(12, 17), "github"), 0)
        self.assertEqual(m([], t(13, 17), "github"), 1)
        self.assertEqual(m([], t(19), "mac"), 1)
        for gio in (8, 12):
            for n in ("mac", "github", "tay"): self.assertEqual(m([t(gio, 2)], t(19), n), 0)
unittest.main()
