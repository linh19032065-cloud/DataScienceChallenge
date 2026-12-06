"""Kiểm thử đăng ký và đăng nhập. Chạy: python test_xac_thuc.py (trong thư mục Ung_dung)."""
import os, sqlite3, tempfile
from xac_thuc import dang_ky, dang_nhap, LAN_THU_TOI_DA, THOI_GIAN_KHOA

def moi():
    return os.path.join(tempfile.mkdtemp(), "u.sqlite")

def test_dang_ky_roi_dang_nhap():
    db = moi(); ok, _ = dang_ky("Hương01", "Hương", "matkhau123", "matkhau123", db); assert not ok  # có dấu
    ok, _ = dang_ky("huong01", "Hương", "matkhau123", "matkhau123", db); assert ok
    ten, _ = dang_nhap("HUONG01", "matkhau123", db); assert ten == "Hương"   # không phân biệt hoa thường ở tên

def test_sai_mat_khau_va_tai_khoan_la():
    db = moi(); dang_dang = dang_ky("a.b", "A", "matkhau123", "matkhau123", db)
    assert dang_nhap("a.b", "saimatkhau", db)[0] is None
    assert dang_nhap("khong_co", "matkhau123", db)[1] == dang_nhap("a.b", "x", db)[1]  # thông báo giống nhau

def test_trung_ten_va_kiem_tra_dau_vao():
    db = moi(); assert dang_ky("abc", "A", "matkhau123", "matkhau123", db)[0]
    assert not dang_ky("ABC", "B", "matkhau456", "matkhau456", db)[0]
    assert not dang_ky("xyz", "X", "ngan", "ngan", db)[0]
    assert not dang_ky("xyz", "X", "matkhau123", "khacnhau123", db)[0]
    assert not dang_ky("xyz", "", "matkhau123", "matkhau123", db)[0]

def test_mat_khau_khong_luu_ro():
    db = moi(); dang_ky("abc", "A", "matkhau123", "matkhau123", db)
    cx = sqlite3.connect(db); dong = str(cx.execute("SELECT * FROM nguoi_dung").fetchall()); cx.close()
    assert "matkhau123" not in dong

def test_khoa_tam_sau_nhieu_lan_sai_va_mo_lai():
    db = moi(); dang_ky("abc", "A", "matkhau123", "matkhau123", db); t = 1000.0
    for _ in range(LAN_THU_TOI_DA): dang_nhap("abc", "sai", db, bay_gio=t)
    ten, tb = dang_nhap("abc", "matkhau123", db, bay_gio=t + 10); assert ten is None and "Thử lại" in tb  # đang khóa, kể cả đúng mật khẩu
    assert dang_nhap("abc", "matkhau123", db, bay_gio=t + THOI_GIAN_KHOA + 1)[0] == "A"

def test_dang_nhap_dung_dat_lai_dem_loi():
    db = moi(); dang_ky("abc", "A", "matkhau123", "matkhau123", db)
    for _ in range(LAN_THU_TOI_DA - 1): dang_nhap("abc", "sai", db)
    assert dang_nhap("abc", "matkhau123", db)[0] == "A"
    for _ in range(LAN_THU_TOI_DA - 1): dang_nhap("abc", "sai", db)
    assert dang_nhap("abc", "matkhau123", db)[0] == "A"

if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); print("OK", k)
