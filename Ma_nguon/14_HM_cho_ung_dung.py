# -*- coding: utf-8 -*-
"""Tạo dữ liệu cho chế độ H&M của ứng dụng: phân khúc K-Means k=5 từng khách, điểm rời bỏ, giá trị đang nguy cơ,
độ trễ so với chu kỳ mua, doanh thu theo tháng. Cùng cách làm với UCI (notebook 3/5 và script 11).
Chạy: python 14_HM_cho_ung_dung.py <thư mục chứa HM_giaodich_mau10pct.parquet>   (script nằm trong Ma_nguon/)
Dữ liệu H&M chỉ có mã khách, ngày mua, giá đã chuẩn hóa: không có quốc gia, mã sản phẩm, chi phí hay phản hồi chiến dịch."""
import sys, json
import numpy as np, pandas as pd
from pathlib import Path
from sklearn.cluster import KMeans
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent.parent; D = ROOT/'Du_lieu'
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else D
HE_SO = 1000.0   # giá H&M đã chuẩn hóa (nhỏ hơn 1); nhân 1000 để đọc được, đơn vị hiển thị là "đv"
H = 90

tx = pd.read_parquet(SRC/'HM_giaodich_mau10pct.parquet'); tx['date'] = tx.t_dat.dt.normalize(); tx['price'] = tx.price.astype(float)*HE_SO
END = tx.date.max(); REF = END + pd.Timedelta(days=1)
day = tx.groupby(['customer_id', 'date']).price.sum().reset_index()           # 1 dòng = 1 ngày mua của 1 khách
print(tx.shape, tx.customer_id.nunique(), tx.date.min(), END)

# ---------------- RFM từng khách tại ngày tham chiếu (REF = ngày sau giao dịch cuối)
g = day.groupby('customer_id')
rfm = pd.DataFrame({'Recency': (REF-g.date.max()).dt.days, 'Frequency': g.size(), 'Monetary': g.price.sum(),
                    'NgayMuaDau': g.date.min(), 'NgayMuaCuoi': g.date.max()})
rfm['SoMaSanPham'] = tx.groupby('customer_id').size().reindex(rfm.index)         # số món đã mua
rfm['GiaTriDonTB'] = rfm.Monetary/rfm.Frequency
d2 = day.sort_values(['customer_id', 'date']); gp = d2.groupby('customer_id').date.diff().dt.days
rfm['ChuKyMua'] = gp.groupby(d2.customer_id).mean().reindex(rfm.index)           # số ngày trung bình giữa hai lần mua
rfm['DoTre'] = rfm.Recency/rfm.ChuKyMua.clip(lower=1)                              # >1: đã quá chu kỳ mua thường lệ

# ---------------- K-Means k=5 (log1p, z-score, min-max như thủ tục của đề tài)
X = np.log1p((rfm[['Recency', 'Frequency', 'Monetary']].clip(lower=0)/np.array([1, 1, HE_SO])).values.astype(float)); X = (X-X.mean(0))/X.std(0); X = (X-X.min(0))/(X.max(0)-X.min(0))
km = KMeans(5, n_init=10, random_state=42).fit(X); rfm['Cluster_KMeans'] = km.labels_
c = rfm.groupby('Cluster_KMeans').agg(R=('Recency', 'mean'), F=('Frequency', 'mean'), M=('Monetary', 'mean'))
# đặt mã S1..S5 theo hành vi (giống UCI): S1 mua nhiều nhất; S5 lâu nhất chưa mua; S3 mới mua; S2 mua đều hơn; S4 còn lại
s1 = c.F.idxmax(); r = c.drop(s1); s5 = r.R.idxmax(); r = r.drop(s5); s3 = r.R.idxmin(); r = r.drop(s3); s2 = r.F.idxmax(); s4 = r.F.idxmin()
MA = {s1: 'S1', s2: 'S2', s3: 'S3', s4: 'S4', s5: 'S5'}
TEN = {'S1': 'Giá trị cao', 'S2': 'Mua thường xuyên', 'S3': 'Mua gần đây', 'S4': 'Ít mua, giá trị thấp', 'S5': 'Lâu chưa quay lại'}
rfm['MaPhanKhuc'] = rfm.Cluster_KMeans.map(MA); rfm['PhanKhuc'] = rfm.MaPhanKhuc.map(TEN)
# nhãn ưu tiên theo ngưỡng chi tiêu trong nhóm (quy tắc đơn giản, chưa kiểm chứng bằng chiến dịch)
rfm['UuTien'] = ''
q = lambda m, p: rfm.loc[rfm.MaPhanKhuc == m, 'Monetary'].quantile(p)
rfm.loc[(rfm.MaPhanKhuc == 'S1') & (rfm.Monetary >= q('S1', .90)), 'UuTien'] = 'VIP'
rfm.loc[(rfm.MaPhanKhuc == 'S2') & (rfm.Monetary >= q('S2', .75)), 'UuTien'] = 'Tiềm năng lên Giá trị cao'
rfm.loc[(rfm.MaPhanKhuc == 'S5') & (rfm.Monetary >= q('S5', .75)), 'UuTien'] = 'Ưu tiên tái kích hoạt'
HD = {('S1', 'VIP'): 'Chăm sóc riêng VIP: quà tri ân, mời mua sớm bộ sưu tập mới, không giảm giá sâu',
      ('S1', ''): 'Chương trình khách hàng thân thiết: ưu đãi theo hạng thành viên',
      ('S2', 'Tiềm năng lên Giá trị cao'): 'Ưu đãi theo mốc giá trị đơn để lên hạng Giá trị cao',
      ('S2', ''): 'Gợi ý sản phẩm liên quan đến món khách hay mua',
      ('S3', ''): 'Chăm sóc sau mua + ưu đãi cho lần mua tiếp theo trong 30 ngày',
      ('S4', ''): 'Khuyến mãi chi phí thấp: combo, ngưỡng miễn phí vận chuyển',
      ('S5', 'Ưu tiên tái kích hoạt'): 'Win-back ưu tiên: mã giảm giá có hạn 14 ngày, liên hệ trực tiếp',
      ('S5', ''): 'Win-back qua email tự động, chi phí thấp'}
rfm['HanhDongDeXuat'] = [HD[(m, u)] for m, u in zip(rfm.MaPhanKhuc, rfm.UuTien)]
rfm = rfm.reset_index().rename(columns={'customer_id': 'CustomerID'})

# ---------------- bảng mô tả phân khúc
rows = []
tot = rfm.Monetary.sum()
GD = {'S1': ('Mua rất gần đây, mua nhiều lần và chi tiêu lớn nhất; chỉ khoảng một phần mười số khách nhưng đóng góp gần một nửa tổng doanh thu.',
             'Duy trì và giữ chân: chương trình khách hàng thân thiết, ưu đãi riêng, quyền mua sớm bộ sưu tập mới, chăm sóc riêng cho nhóm VIP.',
             'Tỷ lệ giữ chân 90 ngày, số ngày giữa hai lần mua, doanh thu mỗi khách'),
      'S2': ('Mua lặp lại đều (hơn 10 lần mua mỗi khách) nhưng lần mua gần nhất đã cách khá lâu, nên đang thưa dần.',
             'Nhắc mua đúng chu kỳ, gợi ý sản phẩm theo món hay mua, ưu đãi theo mốc giá trị đơn; ưu tiên nhóm Tiềm năng lên Giá trị cao.',
             'Tỷ lệ mua lại trong 30 đến 60 ngày, số lần mua mỗi tháng'),
      'S3': ('Vừa mua trong vài tuần gần đây, tần suất và chi tiêu ở mức trung bình.',
             'Chăm sóc sau mua: cảm ơn, gợi ý món liên quan, ưu đãi cho lần mua tiếp theo trong thời hạn ngắn để hình thành thói quen.',
             'Tỷ lệ mua lần tiếp theo trong 30 đến 60 ngày'),
      'S4': ('Phần lớn chỉ mua vài lần với giá trị nhỏ và đã vài tháng chưa mua lại.',
             'Tăng tương tác với chi phí thấp: khuyến mãi phù hợp, combo, nội dung giới thiệu sản phẩm.',
             'Tỷ lệ mua lại, số đơn mỗi khách'),
      'S5': ('Đã rất lâu không mua (trung bình hơn một năm), mua ít và giá trị thấp; chiếm nhóm đông nhất.',
             'Tái kích hoạt: chiến dịch win-back có thời hạn; ưu tiên ngân sách cho nhóm Ưu tiên tái kích hoạt, nhóm còn lại dùng kênh chi phí thấp.',
             'Tỷ lệ quay lại sau chiến dịch (so với nhóm đối chứng)')}
for m in ['S1', 'S2', 'S3', 'S4', 'S5']:
    a = rfm[rfm.MaPhanKhuc == m]
    rows.append(dict(MaPhanKhuc=m, PhanKhuc=TEN[m], Cum_KMeans=f'cluster{int(a.Cluster_KMeans.iloc[0])}', SoKhachHang=len(a), **{'TyLe_KH_%': round(len(a)/len(rfm)*100, 2)},
                     Recency_TB=a.Recency.mean(), Recency_TV=a.Recency.median(), Frequency_TB=a.Frequency.mean(), Frequency_TV=a.Frequency.median(),
                     Monetary_TB=a.Monetary.mean(), Monetary_TV=a.Monetary.median(), **{'TyTrong_Monetary_%': round(a.Monetary.sum()/tot*100, 2)},
                     UuTien_AGNES='', DienGiai=GD[m][0], ChienLuoc=GD[m][1], ChiSoTheoDoi=GD[m][2]))
pd.DataFrame(rows).round(3).to_csv(D/'HM_app_phan_khuc_chien_luoc.csv', index=False, encoding='utf-8-sig')
print(pd.DataFrame(rows)[['MaPhanKhuc', 'SoKhachHang', 'TyLe_KH_%', 'Recency_TB', 'Frequency_TB', 'Monetary_TB', 'TyTrong_Monetary_%']].round(2).to_string())
print(rfm.UuTien.value_counts().to_dict())
rfm.round({'Monetary': 3, 'GiaTriDonTB': 3, 'ChuKyMua': 2, 'DoTre': 3}).to_csv(D/'HM_app_khach.csv', index=False, encoding='utf-8-sig')

# ---------------- doanh thu theo tháng
tx['Thang'] = tx.date.dt.to_period('M').dt.to_timestamp()
th = tx.groupby('Thang').agg(DoanhThu=('price', 'sum'), SoKhachMua=('customer_id', 'nunique')).reset_index()
th['SoHoaDon'] = day.assign(Thang=day.date.dt.to_period('M').dt.to_timestamp()).groupby('Thang').size().reindex(th.Thang).values
th[['Thang', 'DoanhThu', 'SoHoaDon', 'SoKhachMua']].round(2).to_csv(D/'HM_app_doanh_thu_thang.csv', index=False, encoding='utf-8-sig')

# ---------------- dự báo rời bỏ + giá trị đang nguy cơ (cùng phương pháp script 11, kiểm tra lùi qua 4 ngày mốc)
FEAT = ['R', 'F', 'M', 'tenure', 'sp', 'gio_tb', 'gap', 'R_gap', 'F90']
def build(T):
    T = pd.Timestamp(T); p = day[day.date <= T]; f = day[(day.date > T) & (day.date <= T+pd.Timedelta(days=H))]
    gg = p.groupby('customer_id')
    X = pd.DataFrame({'R': (T-gg.date.max()).dt.days, 'F': gg.size(), 'M': gg.price.sum(), 'tenure': (T-gg.date.min()).dt.days, 'gio_tb': gg.price.mean()})
    p2 = p.sort_values(['customer_id', 'date']); dd = p2.groupby('customer_id').date.diff().dt.days
    X['gap'] = dd.groupby(p2.customer_id).mean().reindex(X.index); X['gap'] = X.gap.fillna(X.tenure.median())
    X['R_gap'] = X.R/X.gap.clip(lower=1)
    X['F90'] = p[p.date > T-pd.Timedelta(days=H)].groupby('customer_id').size().reindex(X.index).fillna(0)
    X['sp'] = tx[tx.date <= T].groupby('customer_id').size().reindex(X.index)           # số món (thay cho số mã sản phẩm)
    fy = f.groupby('customer_id').price.sum()
    X['Y'] = fy.reindex(X.index).fillna(0); X['y'] = (~X.index.isin(fy.index)).astype(int); X['T'] = T
    return X
def tf(X):
    Z = X[FEAT].copy()
    for cc in FEAT: Z[cc] = np.log1p(Z[cc].clip(lower=0))
    return Z
CUT = ['2019-06-30', '2019-07-31', '2019-08-31', '2019-09-30', '2019-10-31', '2019-11-30', '2019-12-31', '2020-01-31', '2020-02-29', '2020-03-31', '2020-04-30', '2020-05-31', '2020-06-22']
TESTS = ['2020-03-31', '2020-04-30', '2020-05-31', '2020-06-22']
B = {cc: build(cc) for cc in CUT}
def train_set(Tt):
    ok = [cc for cc in CUT if pd.Timestamp(cc) <= pd.Timestamp(Tt)-pd.Timedelta(days=H)]; return pd.concat([B[cc] for cc in ok]), ok
def fit(tr):
    lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(tf(tr), tr.y)
    act = tr[tr.y == 0]; sc = StandardScaler().fit(tf(act)); rg = Ridge(alpha=1.0).fit(sc.transform(tf(act)), np.log1p(act.Y))
    smear = float(np.mean(np.exp(np.log1p(act.Y)-rg.predict(sc.transform(tf(act)))))); cap = float(np.percentile(act.Y, 99))
    return lr, rg, sc, (smear, cap)
def value(rg, sc, sm, X): return np.clip(np.exp(rg.predict(sc.transform(tf(X))))*sm[0]-1, 0, sm[1])
rs = np.random.default_rng(0); out = {'tests': {}}
for Tt in TESTS:
    tr, ok = train_set(Tt); te = B[Tt]; lr, rg, sc, sm = fit(tr); p = lr.predict_proba(tf(te))[:, 1]; V = value(rg, sc, sm, te)
    y = te.y.values; N = len(y); idx = [rs.integers(0, N, N) for _ in range(200)]
    r = {'n_train': int(len(tr)), 'cutoffs_train': ok, 'n_test': int(N), 'rate_test': float(y.mean())}
    for k, s in {'Mốc cơ sở (R)': te.R.values.astype(float), 'Logistic 9 đặc trưng': p}.items():
        a = [roc_auc_score(y[i], s[i]) for i in idx]; r[k] = [float(roc_auc_score(y, s)), float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]
    act = (te.y == 0).values; r['spearman_V'] = float(spearmanr(V[act], te.Y.values[act])[0]); r['sumV_over_sumY'] = float(V[act].sum()/te.Y.values[act].sum())
    out['tests'][Tt] = r; print(Tt, {k: (round(v[0], 3) if isinstance(v, list) else v) for k, v in r.items() if k != 'cutoffs_train'})
tr = pd.concat([B[cc] for cc in CUT]); lr, rg, sc, sm = fit(tr)
Xn = build(END); Zn = tf(Xn); p = lr.predict_proba(Zn)[:, 1]; V = value(rg, sc, sm, Xn)
contrib = lr[0].transform(Zn)*lr[-1].coef_[0]
LY = {'R': 'lâu chưa mua', 'F': 'ít lần mua từ trước đến nay', 'M': 'tổng chi tiêu thấp', 'tenure': 'mới gia nhập', 'sp': 'mua ít món',
      'gio_tb': 'giá trị mỗi lần mua thấp', 'gap': 'khoảng cách giữa các lần mua dài', 'R_gap': 'đã quá chu kỳ mua thường lệ', 'F90': 'ít mua trong 90 ngày gần đây'}
def lydo(row):
    o = np.argsort(-row)[:2]; t = [LY[FEAT[j]] for j in o if row[j] > 0.15]; return '; '.join(t) if t else 'không có yếu tố nổi bật'
kq = pd.DataFrame({'CustomerID': Xn.index, 'DiemRuiRo': p.round(4), 'GiaTriKyVong90': V.round(2), 'GiaTriDangNguyCo': (p*V).round(2),
                   'GiaTriCoTheCuu': (p*(1-p)*V).round(2), 'LyDo': [lydo(rw) for rw in contrib]})
pct = kq.DiemRuiRo.rank(pct=True, method='first'); kq['NhomRuiRo'] = np.where(pct > .80, 'Cao', np.where(pct > .50, 'Trung bình', 'Thấp'))
kq.sort_values('GiaTriDangNguyCo', ascending=False).to_csv(D/'HM_app_rui_ro.csv', index=False, encoding='utf-8-sig')
allB = pd.concat([B[cc] for cc in CUT]); allB['binR'] = pd.cut(allB.R, [-1, 30, 60, 90, 180, 800], labels=['0-30', '31-60', '61-90', '91-180', '>180'])
out['quay_lai_theo_R'] = {str(k): [int(v), float(1-m)] for k, (v, m) in allB.groupby('binR', observed=True).y.agg(['size', 'mean']).iterrows()}
out['final'] = dict(n_train=int(len(tr)), n_score=int(len(kq)), mean_p=float(p.mean()), total_at_risk=float(kq.GiaTriDangNguyCo.sum()), ngay_cuoi=str(END.date()))
json.dump(out, open(D/'HM_app_kiem_chung.json', 'w'), ensure_ascii=False, indent=1); print(out['final'])

# ---------------- chu kỳ mua cho UCI (để lọc "mức độ trễ" ở cả hai bộ)
u = pd.read_csv(D/'Du_lieu_sach.csv', encoding='utf-8-sig', parse_dates=['InvoiceDate']); u['date'] = u.InvoiceDate.dt.normalize()
iv = u.groupby(['CustomerID', 'InvoiceNo']).date.first().reset_index().sort_values(['CustomerID', 'date']); gu = iv.groupby('CustomerID').date.diff().dt.days
ck = gu.groupby(iv.CustomerID).mean().rename('ChuKyMua').reset_index()
rec = pd.read_csv(D/'Phan_khuc_khach_hang.csv')[['CustomerID', 'Recency']]; ck = rec.merge(ck, on='CustomerID', how='left')
ck['DoTre'] = (ck.Recency/ck.ChuKyMua.clip(lower=1)).round(3); ck['ChuKyMua'] = ck.ChuKyMua.round(2)
ck[['CustomerID', 'ChuKyMua', 'DoTre']].to_csv(D/'UCI_chu_ky_mua.csv', index=False, encoding='utf-8-sig')
print('xong')
