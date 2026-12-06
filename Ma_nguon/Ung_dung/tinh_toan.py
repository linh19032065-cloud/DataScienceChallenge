"""Các phép tính thuần (không phụ thuộc Streamlit) cho đo hiệu quả chiến dịch: chia nhóm đối chứng,
cỡ mẫu cần thiết, uplift, lợi nhuận tăng thêm và ROI có khoảng tin cậy. Có kiểm thử trong test_tinh_toan.py."""
from math import ceil, sqrt
from statistics import NormalDist

import numpy as np
import pandas as pd


def chia_doi_chung(ds: pd.DataFrame, ty_le: float, hat: int = 2026, tang: str | None = None) -> pd.Series:
    """Gán 'Đối chứng' hoặc 'Liên hệ' ngẫu nhiên, phân tầng theo cột `tang` (vd. phân khúc), lặp lại được theo `hat`."""
    rng = np.random.default_rng(hat)
    nhan = pd.Series("Liên hệ", index=ds.index, dtype=object)
    nhom = [g.index.to_numpy() for _, g in ds.groupby(tang, sort=True)] if tang else [ds.index.to_numpy()]
    for idx in nhom:
        k = int(round(len(idx) * ty_le))
        if k > 0:
            nhan.loc[rng.choice(idx, size=k, replace=False)] = "Đối chứng"
    return nhan


def can_moi_nhom(p_nen: float, muc_tang: float, alpha: float = 0.05, luc: float = 0.8) -> int:
    """Số khách tối thiểu MỖI nhóm để phát hiện mức tăng `muc_tang` (điểm phần trăm dạng 0-1) so với tỷ lệ nền `p_nen`."""
    p1, p2 = p_nen, p_nen + muc_tang
    if not (0 < p1 < 1 and 0 < p2 < 1 and muc_tang != 0):
        raise ValueError("Tỷ lệ phải nằm trong (0, 1) và mức tăng khác 0.")
    za, zb = NormalDist().inv_cdf(1 - alpha / 2), NormalDist().inv_cdf(luc)
    pb = (p1 + p2) / 2
    return ceil((za * sqrt(2 * pb * (1 - pb)) + zb * sqrt(p1 * (1 - p1) + p2 * (1 - p2))) ** 2 / muc_tang ** 2)


def do_uplift(df: pd.DataFrame, cot_nhom: str, cot_mua: str, cot_dt: str, chi_phi: float | None = None,
              bien_ln: float | None = None, n_boot: int = 2000, hat: int = 0) -> dict:
    """df: mỗi dòng một khách. cot_nhom nhận 'Liên hệ'/'Đối chứng'; cot_mua = 0/1 có mua trong kỳ đo; cot_dt = doanh thu trong kỳ đo.
    chi_phi: chi phí mỗi khách được liên hệ; bien_ln: lợi nhuận trên doanh thu (0-1)."""
    t = df[df[cot_nhom] == "Liên hệ"]
    c = df[df[cot_nhom] == "Đối chứng"]
    if len(t) == 0 or len(c) == 0:
        raise ValueError("Cần có cả nhóm Liên hệ và nhóm Đối chứng.")
    nt, nc = len(t), len(c)
    rt, rc = t[cot_mua].mean(), c[cot_mua].mean()
    up = rt - rc
    se = sqrt(rt * (1 - rt) / nt + rc * (1 - rc) / nc)
    z = NormalDist().inv_cdf(0.975)
    pg = (t[cot_mua].sum() + c[cot_mua].sum()) / (nt + nc)
    se0 = sqrt(pg * (1 - pg) * (1 / nt + 1 / nc)) if 0 < pg < 1 else float("nan")
    pval = 2 * (1 - NormalDist().cdf(abs(up / se0))) if se0 and se0 == se0 and se0 > 0 else float("nan")
    kq = dict(n_lien_he=nt, n_doi_chung=nc, ty_le_lien_he=rt, ty_le_doi_chung=rc, uplift=up,
              uplift_ci=(up - z * se, up + z * se), p_value=pval,
              dt_lien_he=float(t[cot_dt].mean()), dt_doi_chung=float(c[cot_dt].mean()))
    d_dt = kq["dt_lien_he"] - kq["dt_doi_chung"]
    kq["dt_tang_them"] = d_dt * nt
    if chi_phi is not None and bien_ln is not None:
        ln = kq["dt_tang_them"] * bien_ln - nt * chi_phi
        kq["ln_tang_them"] = ln
        kq["roi"] = ln / (nt * chi_phi) if chi_phi > 0 else None
        rng = np.random.default_rng(hat)
        vt, vc = t[cot_dt].to_numpy(float), c[cot_dt].to_numpy(float)
        it = rng.integers(0, nt, (n_boot, nt)); ic = rng.integers(0, nc, (n_boot, nc))
        lns = (vt[it].mean(1) - vc[ic].mean(1)) * nt * bien_ln - nt * chi_phi
        kq["ln_ci"] = tuple(np.percentile(lns, [2.5, 97.5]))
        kq["roi_ci"] = tuple(np.percentile(lns / (nt * chi_phi), [2.5, 97.5])) if chi_phi > 0 else None
    return kq


def mo_phong_giao_dich(ds: pd.DataFrame, nhan: pd.Series, ty_le_nen: float, muc_tang: float, don_tb: pd.Series,
                       ngay_bd, so_ngay: int, hat: int = 1) -> pd.DataFrame:
    """Giao dịch MÔ PHỎNG sau chiến dịch để thử màn hình đo kết quả: khách nhóm Liên hệ có xác suất mua cao hơn `muc_tang`."""
    rng = np.random.default_rng(hat)
    p = np.where(nhan.to_numpy() == "Liên hệ", ty_le_nen + muc_tang, ty_le_nen)
    mua = rng.random(len(ds)) < p
    idx = np.flatnonzero(mua)
    ngay = pd.Timestamp(ngay_bd) + pd.to_timedelta(rng.integers(0, so_ngay, len(idx)), unit="D")
    tien = np.round(don_tb.to_numpy()[idx] * rng.lognormal(0, 0.3, len(idx)), 2)
    return pd.DataFrame({"CustomerID": ds["CustomerID"].to_numpy()[idx], "NgayMua": ngay, "SoTien": tien})
