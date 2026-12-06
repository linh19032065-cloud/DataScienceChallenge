"""Chạy: cd Ma_nguon/Ung_dung && python -m pytest -q   (hoặc: python test_tinh_toan.py)"""
import numpy as np
import pandas as pd
from tinh_toan import can_moi_nhom, chia_doi_chung, do_uplift, mo_phong_giao_dich


def test_chia_doi_chung_ty_le_va_lap_lai():
    ds = pd.DataFrame({"CustomerID": range(1000), "pk": ["A"] * 600 + ["B"] * 400})
    a = chia_doi_chung(ds, 0.15, hat=7, tang="pk"); b = chia_doi_chung(ds, 0.15, hat=7, tang="pk")
    assert a.equals(b)                                   # lặp lại được
    assert (a == "Đối chứng").sum() == 90 + 60           # đúng tỷ lệ trong từng tầng
    assert (a[ds.pk == "A"] == "Đối chứng").sum() == 90
    assert not chia_doi_chung(ds, 0.15, hat=8, tang="pk").equals(a)


def test_chia_doi_chung_khong_doi_chung():
    ds = pd.DataFrame({"CustomerID": range(50)})
    assert (chia_doi_chung(ds, 0.0) == "Liên hệ").all()


def test_can_moi_nhom_gia_tri_chuan():
    assert abs(can_moi_nhom(0.10, 0.02) - 3841) <= 5     # 10% so với 12%, alpha 5%, lực 80%
    assert can_moi_nhom(0.10, 0.05) < can_moi_nhom(0.10, 0.02)


def test_uplift_va_roi_tinh_tay():
    # 100 khách liên hệ: 20 mua, mỗi người 50. 100 đối chứng: 10 mua, mỗi người 50.
    t = pd.DataFrame({"g": "Liên hệ", "mua": [1] * 20 + [0] * 80, "dt": [50.0] * 20 + [0.0] * 80})
    c = pd.DataFrame({"g": "Đối chứng", "mua": [1] * 10 + [0] * 90, "dt": [50.0] * 10 + [0.0] * 90})
    r = do_uplift(pd.concat([t, c]), "g", "mua", "dt", chi_phi=1.0, bien_ln=0.4, n_boot=500)
    assert abs(r["uplift"] - 0.10) < 1e-12
    assert abs(r["dt_tang_them"] - 500.0) < 1e-9          # (10 - 5) x 100
    assert abs(r["ln_tang_them"] - (500 * 0.4 - 100 * 1.0)) < 1e-9   # 200 - 100 = 100
    assert abs(r["roi"] - 1.0) < 1e-9
    assert r["uplift_ci"][0] < 0.10 < r["uplift_ci"][1]
    assert r["ln_ci"][0] < r["ln_tang_them"] < r["ln_ci"][1]


def test_uplift_thieu_nhom_bao_loi():
    df = pd.DataFrame({"g": ["Liên hệ"] * 5, "mua": [0] * 5, "dt": [0.0] * 5})
    try:
        do_uplift(df, "g", "mua", "dt")
    except ValueError:
        return
    raise AssertionError("phải báo lỗi khi thiếu nhóm đối chứng")


def test_mo_phong_khoi_phuc_muc_tang_da_biet():
    n = 20000
    ds = pd.DataFrame({"CustomerID": range(n)}); nhan = chia_doi_chung(ds, 0.2, hat=3)
    gd = mo_phong_giao_dich(ds, nhan, 0.10, 0.04, pd.Series(np.full(n, 40.0)), "2011-12-10", 30, hat=5)
    mua = ds.assign(g=nhan, mua=ds.CustomerID.isin(gd.CustomerID).astype(int),
                    dt=ds.CustomerID.map(gd.groupby("CustomerID").SoTien.sum()).fillna(0))
    r = do_uplift(mua, "g", "mua", "dt")
    assert r["uplift_ci"][0] < 0.04 < r["uplift_ci"][1]   # khoảng tin cậy 95% chứa mức tăng thật
    assert r["p_value"] < 0.001


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v(); print("OK", k)
