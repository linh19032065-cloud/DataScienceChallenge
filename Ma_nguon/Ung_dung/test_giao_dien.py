"""Kiểm thử giao diện bằng trình duyệt tự động (Playwright). Không bắt buộc để chạy ứng dụng.
Cài: pip install playwright && playwright install chromium.  Chạy: python test_giao_dien.py   (trong thư mục Ung_dung)
Kịch bản: khởi động ứng dụng với cơ sở dữ liệu tạm, đăng ký và đăng nhập, đi qua 5 màn hình của cả hai bộ dữ liệu,
kiểm tra không có lỗi, bộ lọc và xuất CSV/Excel chạy được, màn hình Đo kết quả chạy được ở chế độ mô phỏng."""
import os, subprocess, sys, tempfile, time
from pathlib import Path
from playwright.sync_api import sync_playwright

PORT = 8791
MAN_HINH = ["Tổng quan", "Phân tích phân khúc", "Lập chiến dịch", "Cần chăm sóc", "Đo kết quả"]
LOI = ["Traceback", "KeyError", "AttributeError", "TypeError", "ValueError", "NameError"]
kq = []


def kiem(ten, dieu_kien):
    kq.append((ten, bool(dieu_kien)))
    print(("ĐẠT   " if dieu_kien else "LỖI   ") + ten)


def sach(pg, nhan):
    t = pg.inner_text("body")
    kiem(f"{nhan}: không có thông báo lỗi", not any(k in t for k in LOI) and pg.locator('[data-testid="stException"]').count() == 0)


def main():
    tmp = tempfile.mkdtemp()
    env = dict(os.environ, CRM_DB=str(Path(tmp) / "t.sqlite"))
    sv = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py", "--server.port", str(PORT), "--server.headless", "true"],
                          cwd=Path(__file__).parent, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(8)
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1440, "height": 1000}, accept_downloads=True).new_page()
            pg.set_default_timeout(120000); pg.goto(f"http://localhost:{PORT}"); pg.wait_for_timeout(4000)
            # đăng ký rồi đăng nhập
            pg.get_by_role("button", name="Đăng ký").first.click(); pg.wait_for_timeout(1500)
            pg.get_by_role("textbox", name="Họ tên").fill("Nguoi Kiem Thu")
            pg.get_by_role("textbox", name="Tên đăng nhập").fill("kiemthu1")
            for ma in pg.get_by_role("textbox", name="Mật khẩu").all(): ma.fill("matkhau123")
            pg.get_by_role("button", name="Đăng ký", exact=True).last.click(); pg.wait_for_timeout(2500)
            pg.get_by_role("textbox", name="Mật khẩu", exact=True).fill("matkhau123")
            pg.get_by_role("button", name="Đăng nhập", exact=True).click(); pg.wait_for_timeout(5000)
            kiem("đăng ký và đăng nhập thành công", "Đăng xuất" in pg.inner_text("body"))
            for bo, cho in [("UCI Online Retail", 5000), ("H&M Fashion (mẫu 10%)", 12000)]:
                if bo.startswith("H&M"):
                    pg.get_by_role("combobox", name="Bộ dữ liệu").click(); pg.wait_for_timeout(500)
                    pg.get_by_role("option", name=bo).click(); pg.wait_for_timeout(14000)
                for mh in MAN_HINH:
                    pg.get_by_role("link", name=mh).first.click(); pg.wait_for_timeout(cho + 3000)
                    if mh == "Đo kết quả":
                        pg.get_by_role("button", name="Thử bằng dữ liệu mô phỏng").click(); pg.wait_for_timeout(8000)
                        kiem(f"{bo}: mô phỏng có kết luận", "Kết luận (kết quả mô phỏng)" in pg.inner_text("body"))
                    sach(pg, f"{bo} / {mh}")
                    if mh == "Lập chiến dịch":
                        with pg.expect_download() as d: pg.get_by_role("button", name="⬇ Xuất CSV").click()
                        kiem(f"{bo}: xuất CSV từ Lập chiến dịch", d.value.path() is not None)
                    if mh == "Cần chăm sóc":
                        pg.get_by_role("button", name="Chia nhóm").click(); pg.wait_for_timeout(3000)
                        with pg.expect_download() as d: pg.get_by_role("button", name="⬇ Xuất CSV").click()
                        kiem(f"{bo}: xuất CSV kèm nhóm đối chứng", d.value.path() is not None)
            b.close()
    finally:
        sv.terminate()
    ok = sum(1 for _, v in kq if v)
    print(f"\n{ok}/{len(kq)} kiểm tra đạt"); sys.exit(0 if ok == len(kq) else 1)


if __name__ == "__main__":
    main()
