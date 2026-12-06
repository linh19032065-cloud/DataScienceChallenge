"""Đăng ký và đăng nhập cho ứng dụng. Lưu người dùng trong SQLite cục bộ; mật khẩu không lưu thẳng,
chỉ lưu giá trị băm PBKDF2-SHA256 kèm muối ngẫu nhiên riêng cho từng người."""
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import time
from pathlib import Path

LAN_THU_TOI_DA = 5      # sai quá số lần này thì khóa tạm
THOI_GIAN_KHOA = 300    # giây
SO_VONG = 200_000
TEN_RE = re.compile(r"^[a-z0-9._@-]{3,40}$")


def _duong_dan(db=None):
    if db:
        return Path(db)
    return Path(os.environ.get("CRM_DB", Path(__file__).parent / "du_lieu_nguoi_dung" / "nguoi_dung.sqlite"))


def _ket_noi(db=None):
    p = _duong_dan(db)
    p.parent.mkdir(parents=True, exist_ok=True)
    cx = sqlite3.connect(p)
    cx.execute("""CREATE TABLE IF NOT EXISTS nguoi_dung (
        ten TEXT PRIMARY KEY, ho_ten TEXT NOT NULL, muoi TEXT NOT NULL, bam TEXT NOT NULL,
        ngay_tao REAL NOT NULL, loi INTEGER NOT NULL DEFAULT 0, khoa_den REAL NOT NULL DEFAULT 0)""")
    return cx


def _bam(mat_khau, muoi):
    return hashlib.pbkdf2_hmac("sha256", mat_khau.encode("utf-8"), bytes.fromhex(muoi), SO_VONG).hex()


def chuan_hoa_ten(ten):
    return (ten or "").strip().lower()


def dang_ky(ten, ho_ten, mat_khau, nhap_lai, db=None):
    """Trả về (thanh_cong, thong_bao)."""
    ten, ho_ten = chuan_hoa_ten(ten), (ho_ten or "").strip()
    if not ho_ten:
        return False, "Hãy nhập họ tên."
    if not TEN_RE.match(ten):
        return False, "Tên đăng nhập gồm 3 đến 40 ký tự: chữ thường không dấu, số, và . _ @ -"
    if len(mat_khau or "") < 8:
        return False, "Mật khẩu cần ít nhất 8 ký tự."
    if mat_khau != nhap_lai:
        return False, "Hai lần nhập mật khẩu chưa giống nhau."
    muoi = secrets.token_hex(16)
    try:
        with _ket_noi(db) as cx:
            cx.execute("INSERT INTO nguoi_dung (ten, ho_ten, muoi, bam, ngay_tao) VALUES (?,?,?,?,?)",
                       (ten, ho_ten, muoi, _bam(mat_khau, muoi), time.time()))
    except sqlite3.IntegrityError:
        return False, "Tên đăng nhập này đã có người dùng. Hãy đăng nhập hoặc chọn tên khác."
    return True, "Đăng ký thành công. Hãy đăng nhập."


def dang_nhap(ten, mat_khau, db=None, bay_gio=None):
    """Trả về (ho_ten hoặc None, thong_bao). Thông báo lỗi chung chung để không lộ tên nào đã tồn tại."""
    ten, bay_gio = chuan_hoa_ten(ten), (bay_gio if bay_gio is not None else time.time())
    chung = "Tên đăng nhập hoặc mật khẩu chưa đúng."
    with _ket_noi(db) as cx:
        r = cx.execute("SELECT ho_ten, muoi, bam, loi, khoa_den FROM nguoi_dung WHERE ten=?", (ten,)).fetchone()
        if r is None:
            _bam(mat_khau or "", "00" * 16)  # tốn thời gian như trường hợp có tài khoản
            return None, chung
        ho_ten, muoi, bam, loi, khoa_den = r
        if khoa_den > bay_gio:
            return None, f"Nhập sai nhiều lần. Thử lại sau {int(khoa_den - bay_gio) // 60 + 1} phút."
        if hmac.compare_digest(_bam(mat_khau or "", muoi), bam):
            cx.execute("UPDATE nguoi_dung SET loi=0, khoa_den=0 WHERE ten=?", (ten,))
            return ho_ten, "Đăng nhập thành công."
        loi += 1
        khoa = bay_gio + THOI_GIAN_KHOA if loi >= LAN_THU_TOI_DA else 0
        cx.execute("UPDATE nguoi_dung SET loi=?, khoa_den=? WHERE ten=?", (0 if khoa else loi, khoa, ten))
        return None, chung
