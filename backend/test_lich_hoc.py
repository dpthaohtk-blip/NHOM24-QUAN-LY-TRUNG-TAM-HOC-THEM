"""Unit test bổ sung cho thuật toán xếp lịch (backend/tu_dong_sinh_lich.py).

Chạy từ thư mục gốc dự án:
    python -m unittest backend.test_lich_hoc -v
"""
import unittest
from datetime import date, time

from backend.tu_dong_sinh_lich import (
    LessonSession,
    find_conflicts,
    generate_lesson_sessions,
    reschedule_lesson_session,
)

NGAY = date(2026, 12, 2)  # Thứ 4


def buoi(id="S01", class_id="L01", room="P101", teacher="GV01",
         start=time(18, 0), end=time(19, 30), status="SCHEDULED"):
    return LessonSession(id, class_id, NGAY, start, end, teacher, room, status)


def sinh(start_date=NGAY, end_date=NGAY, weekdays=None,
         start_time=time(18, 0), end_time=time(19, 30), existing=None):
    return generate_lesson_sessions(
        "L01", start_date, end_date, {2} if weekdays is None else weekdays,
        start_time, end_time, "GV01", "P101", existing or [],
    )


class KiemTraDauVao(unittest.TestCase):
    def test_ngay_bat_dau_sau_ngay_ket_thuc(self):
        with self.assertRaises(ValueError):
            sinh(start_date=date(2026, 12, 3))

    def test_gio_bat_dau_bang_gio_ket_thuc(self):
        with self.assertRaises(ValueError):
            sinh(end_time=time(18, 0))

    def test_thu_ngoai_khoang_0_den_6(self):
        with self.assertRaises(ValueError):
            sinh(weekdays={7})


class SinhLich(unittest.TestCase):
    def test_sinh_dung_cac_thu_da_chon(self):
        # Từ 30/11 (Thứ 2) đến 13/12, chọn Thứ 2 và Thứ 4
        sessions, errors = sinh(date(2026, 11, 30), date(2026, 12, 13), {0, 2})
        self.assertEqual([s.lesson_date.day for s in sessions], [30, 2, 7, 9])
        self.assertEqual(errors, [])

    def test_bo_qua_ngay_bi_trung_van_tao_ngay_con_lai(self):
        sessions, errors = sinh(end_date=date(2026, 12, 9), existing=[buoi()])
        self.assertEqual([s.lesson_date for s in sessions], [date(2026, 12, 9)])
        self.assertEqual(len(errors), 1)


class TrungLich(unittest.TestCase):
    def test_giao_nhau_mot_phan(self):
        moi = buoi(id="S02", class_id="L02", start=time(19, 0), end=time(20, 0))
        self.assertEqual(len(find_conflicts(moi, [buoi()])), 2)

    def test_buoi_da_huy_khong_tinh_trung(self):
        self.assertEqual(
            find_conflicts(buoi(id="S02"), [buoi(status="CANCELLED")]), [])


class DoiLich(unittest.TestCase):
    def test_khong_tu_trung_voi_chinh_no(self):
        goc = buoi()
        moi, loi = reschedule_lesson_session(goc, [goc], new_room_id="P102")
        self.assertEqual((moi.room_id, loi), ("P102", []))

    def test_trung_phong_thi_giu_nguyen_buoi_goc(self):
        goc = buoi()
        khac = buoi(id="S02", class_id="L02", room="P102", teacher="GV02")
        moi, loi = reschedule_lesson_session(
            goc, [goc, khac], new_room_id="P102")
        self.assertIsNone(moi)
        self.assertEqual(len(loi), 1)
        self.assertEqual(goc.room_id, "P101")

    def test_huy_buoi_thi_khong_kiem_tra_trung(self):
        goc = buoi()
        khac = buoi(id="S02")
        moi, loi = reschedule_lesson_session(
            goc, [goc, khac], new_status="CANCELLED")
        self.assertEqual((moi.status, loi), ("CANCELLED", []))


if __name__ == "__main__":
    unittest.main()
