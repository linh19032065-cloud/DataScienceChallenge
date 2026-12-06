# -*- coding: utf-8 -*-
"""Kiểm tra độ nhạy: kết luận có còn đứng vững khi loại khách giống nhà bán sỉ không?
Dữ liệu không gắn nhãn bán sỉ, nên dùng một thước đo thay thế: số lượng hàng trung bình mỗi hóa đơn của khách.
Loại 10% và 20% khách có số lượng mỗi hóa đơn cao nhất, rồi chạy lại (a) phân cụm K-Means k = 5, (b) dự báo rời bỏ
qua 4 ngày mốc như 11_Gia_tri_dang_nguy_co.py. Chạy: python 13_Nhay_cam_khach_ban_si.py   (script nằm trong Ma_nguon/)"""
import json
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import adjusted_rand_score, roc_auc_score, silhouette_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent; D = str(ROOT / 'Du_lieu') + '/'
df0 = pd.read_csv(D + 'Du_lieu_sach.csv', encoding='utf-8-sig', parse_dates=['InvoiceDate'])
df0['date'] = df0.InvoiceDate.dt.normalize()
H = 90; REF = pd.Timestamp('2011-12-10')
FEAT = ['R', 'F', 'M', 'tenure', 'sp', 'gio_tb', 'gap', 'R_gap', 'F90']
CUT = ['2011-01-31', '2011-02-28', '2011-03-31', '2011-04-30', '2011-05-31', '2011-06-30', '2011-07-31', '2011-08-31', '2011-09-09']
TESTS = CUT[4:8]

# ---- thước đo thay thế cho khách bán sỉ: số lượng hàng trung bình mỗi hóa đơn
qty = df0.groupby(['CustomerID', 'InvoiceNo']).Quantity.sum().groupby('CustomerID').mean()
SCEN = {'Toàn bộ khách': None, 'Loại 10% khách số lượng lớn nhất': qty.quantile(.90), 'Loại 20% khách số lượng lớn nhất': qty.quantile(.80)}


def rfm(df):
    g = df.groupby('CustomerID'); inv = df.groupby(['CustomerID', 'InvoiceNo']).TotalPrice.sum().groupby('CustomerID')
    return pd.DataFrame({'R': (REF - g.date.max()).dt.days, 'F': g.InvoiceNo.nunique(), 'M': inv.sum()})


def prep(X):   # log1p, z-score, đưa về [0, 1] như ở phần gom nhóm
    Z = np.log1p(X[['R', 'F', 'M']].clip(lower=0).values)
    Z = (Z - Z.mean(0)) / Z.std(0)
    return (Z - Z.min(0)) / (Z.max(0) - Z.min(0))


def cum(df):
    X = rfm(df); Z = prep(X)
    lab = KMeans(5, n_init=20, random_state=42).fit_predict(Z)
    sil = silhouette_score(Z, lab)
    rs = np.random.default_rng(0); nul = []
    for _ in range(10):   # dữ liệu xáo trộn từng cột: không còn cấu trúc thật
        Zs = np.column_stack([rs.permutation(Z[:, j]) for j in range(3)])
        nul.append(silhouette_score(Zs, KMeans(5, n_init=5, random_state=0).fit_predict(Zs)))
    return X.index, lab, float(sil), float(np.mean(nul)), float(np.max(nul))


def build(df, T):
    T = pd.Timestamp(T); past = df[df.date <= T]; fut = df[(df.date > T) & (df.date <= T + pd.Timedelta(days=H))]
    g = past.groupby('CustomerID'); inv = past.groupby(['CustomerID', 'InvoiceNo']).agg(d=('date', 'first'), v=('TotalPrice', 'sum')).reset_index()
    gi = inv.groupby('CustomerID')
    X = pd.DataFrame({'R': (T - g.date.max()).dt.days, 'F': gi.InvoiceNo.nunique(), 'M': gi.v.sum(),
                      'tenure': (T - g.date.min()).dt.days, 'sp': g.StockCode.nunique(), 'gio_tb': gi.v.mean()})
    def gap(s):
        s = np.sort(s.values); return np.diff(s).astype('timedelta64[D]').astype(float).mean() if len(s) > 1 else np.nan
    X['gap'] = inv.groupby('CustomerID').d.apply(gap); X['gap'] = X.gap.fillna(X.tenure.median())
    X['R_gap'] = X.R / X.gap.clip(lower=1)
    X['F90'] = past[past.date > T - pd.Timedelta(days=H)].groupby('CustomerID').InvoiceNo.nunique().reindex(X.index).fillna(0)
    X['y'] = (~X.index.isin(fut.CustomerID.unique())).astype(int)
    return X


def tf(X):
    Z = X[FEAT].copy()
    for c in FEAT: Z[c] = np.log1p(Z[c].clip(lower=0))
    return Z


def du_bao(df):
    B = {c: build(df, c) for c in CUT}; out = {}
    for Tt in TESTS:
        ok = [c for c in CUT if pd.Timestamp(c) <= pd.Timestamp(Tt) - pd.Timedelta(days=H)]
        tr = pd.concat([B[c] for c in ok]); te = B[Tt]
        lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(tf(tr), tr.y)
        out[Tt] = dict(n_test=int(len(te)), rate=float(te.y.mean()), auc_R=float(roc_auc_score(te.y, te.R)),
                       auc_lr=float(roc_auc_score(te.y, lr.predict_proba(tf(te))[:, 1])))
    return out


kq = {'dinh_nghia': 'Số lượng hàng trung bình mỗi hóa đơn của khách; dữ liệu không có nhãn bán sỉ', 'kich_ban': {}}
goc_idx = goc_lab = None
for ten, nguong in SCEN.items():
    keep = qty.index if nguong is None else qty.index[qty <= nguong]
    df = df0[df0.CustomerID.isin(keep)]
    idx, lab, sil, nul_tb, nul_max = cum(df)
    r = dict(n_khach=int(len(idx)), nguong_so_luong=None if nguong is None else float(nguong), silhouette=sil,
             silhouette_xao_tron_tb=nul_tb, silhouette_xao_tron_max=nul_max)
    if goc_idx is None: goc_idx, goc_lab = idx, pd.Series(lab, index=idx)
    else:
        chung = idx.intersection(goc_idx); r['ARI_voi_phan_cum_toan_bo'] = float(adjusted_rand_score(goc_lab[chung], pd.Series(lab, index=idx)[chung]))
    r['du_bao'] = du_bao(df)
    kq['kich_ban'][ten] = r
    print(ten, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k != 'du_bao'})
    for t, v in r['du_bao'].items(): print('  ', t, {k: round(x, 3) for k, x in v.items()})
json.dump(kq, open(D + 'Nhay_cam_khach_ban_si_ket_qua.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
