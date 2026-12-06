# -*- coding: utf-8 -*-
"""Giá trị đang nguy cơ = xác suất rời bỏ (đã hiệu chỉnh) x giá trị chi tiêu kỳ vọng trong 90 ngày.
Kiểm tra lùi theo nhiều ngày mốc (chỉ dùng nhãn đã biết tại thời điểm huấn luyện), hiệu chỉnh xác suất,
giải thích từng khách. Chạy: python 11_Gia_tri_dang_nguy_co.py   (script nằm trong Ma_nguon/)"""
import pandas as pd, numpy as np, json
from pathlib import Path
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, brier_score_loss
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent.parent; D = str(ROOT/'Du_lieu')+'/'
df = pd.read_csv(D+'Du_lieu_sach.csv', encoding='utf-8-sig', parse_dates=['InvoiceDate'])
df['date'] = df.InvoiceDate.dt.normalize()
END = df.date.max(); H = 90
FEAT = ['R','F','M','tenure','sp','gio_tb','gap','R_gap','F90']

def build(T):
    T = pd.Timestamp(T); past = df[df.date <= T]
    fut = df[(df.date > T) & (df.date <= T+pd.Timedelta(days=H))]
    g = past.groupby('CustomerID')
    inv = past.groupby(['CustomerID','InvoiceNo']).agg(d=('date','first'), v=('TotalPrice','sum')).reset_index()
    gi = inv.groupby('CustomerID')
    X = pd.DataFrame({'R':(T-g.date.max()).dt.days, 'F':gi.InvoiceNo.nunique(), 'M':gi.v.sum(),
                      'tenure':(T-g.date.min()).dt.days, 'sp':g.StockCode.nunique(), 'gio_tb':gi.v.mean()})
    def gap(s):
        s = np.sort(s.values); return np.diff(s).astype('timedelta64[D]').astype(float).mean() if len(s) > 1 else np.nan
    X['gap'] = inv.groupby('CustomerID').d.apply(gap)
    X['gap'] = X.gap.fillna(X.tenure.median())
    X['R_gap'] = X.R/X.gap.clip(lower=1)
    X['F90'] = past[past.date > T-pd.Timedelta(days=H)].groupby('CustomerID').InvoiceNo.nunique().reindex(X.index).fillna(0)
    X['S90'] = past[past.date > T-pd.Timedelta(days=H)].groupby('CustomerID').TotalPrice.sum().reindex(X.index).fillna(0)
    X['Y'] = fut.groupby('CustomerID').TotalPrice.sum().reindex(X.index).fillna(0)   # chi tiêu 90 ngày sau
    X['y'] = (~X.index.isin(fut.CustomerID.unique())).astype(int)                    # 1 = không mua trong 90 ngày
    X['T'] = T
    return X

def tf(X):
    Z = X[FEAT].copy()
    for c in FEAT: Z[c] = np.log1p(Z[c].clip(lower=0))
    return Z

CUT = ['2011-01-31','2011-02-28','2011-03-31','2011-04-30','2011-05-31','2011-06-30','2011-07-31','2011-08-31','2011-09-09']
B = {c: build(c) for c in CUT}
TESTS = ['2011-05-31','2011-06-30','2011-07-31','2011-08-31']
def train_set(Ttest):   # chỉ ngày mốc có nhãn đã quan sát đầy đủ tại Ttest
    ok = [c for c in CUT if pd.Timestamp(c) <= pd.Timestamp(Ttest)-pd.Timedelta(days=H)]
    return pd.concat([B[c] for c in ok]), ok
def fit_models(tr):
    lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(tf(tr), tr.y)
    lr3 = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000)).fit(tf(tr)[['R','F','M']], tr.y)
    gb = HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, random_state=42).fit(tr[FEAT], tr.y)
    act = tr[tr.y == 0]
    rg = Ridge(alpha=1.0).fit(StandardScaler().fit(tf(act)).transform(tf(act)), np.log1p(act.Y))
    sc = StandardScaler().fit(tf(act)); res = np.log1p(act.Y)-rg.predict(sc.transform(tf(act))); smear = float(np.mean(np.exp(res)))
    cap = float(np.percentile(act.Y, 99))   # chặn giá trị cực đoan (một vài khách mua sỉ rất lớn)
    return lr, lr3, gb, rg, sc, (smear, cap)
def value(rg, sc, sm, X): return np.clip(np.exp(rg.predict(sc.transform(tf(X))))*sm[0]-1, 0, sm[1])

rs = np.random.default_rng(0); out = {'tests': {}}; PRED = {}
for Tt in TESTS:
    tr, ok = train_set(Tt); te = B[Tt]; lr, lr3, gb, rg, sc, smear = fit_models(tr)
    p = lr.predict_proba(tf(te))[:, 1]; V = value(rg, sc, smear, te)
    PRED[Tt] = (te, p, V)
    y = te.y.values; N = len(y); idx = [rs.integers(0, N, N) for _ in range(300)]
    sc_ = {'Mốc cơ sở (R)': te.R.values.astype(float), 'Logistic 9 đặc trưng': p,
           'Logistic chỉ RFM': lr3.predict_proba(tf(te)[['R','F','M']])[:, 1], 'Gradient boosting': gb.predict_proba(te[FEAT])[:, 1]}
    r = {'n_train': int(len(tr)), 'cutoffs_train': ok, 'n_test': int(N), 'rate_test': float(y.mean())}
    for k, s in sc_.items():
        a = [roc_auc_score(y[i], s[i]) for i in idx]
        r[k] = [float(roc_auc_score(y, s)), float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]
    act = (te.y == 0).values
    r['spearman_V'] = float(spearmanr(V[act], te.Y.values[act])[0]); r['sumV_over_sumY'] = float(V[act].sum()/te.Y.values[act].sum())
    out['tests'][Tt] = r; print(Tt, {k: (round(v[0], 3) if isinstance(v, list) else v) for k, v in r.items() if k not in ('cutoffs_train',)})

# ---- hiệu chỉnh xác suất: hai cách chỉ dùng thông tin đã biết tại ngày mốc
def logit(p): p = np.clip(p, 1e-6, 1-1e-6); return np.log(p/(1-p))
def sig(z): return 1/(1+np.exp(-z))
def platt(p, y): return LogisticRegression(C=1e6).fit(logit(p).reshape(-1, 1), y)
def apply_platt(m, p): return m.predict_proba(logit(p).reshape(-1, 1))[:, 1]
def shift_to(p, target):   # dịch hằng số trên thang logit để trung bình khớp tỷ lệ mục tiêu
    lo, hi = -5.0, 5.0
    for _ in range(60):
        mid = (lo+hi)/2
        if sig(logit(p)+mid).mean() < target: lo = mid
        else: hi = mid
    return sig(logit(p)+(lo+hi)/2)
out['calib'] = {}
for i, Tt in enumerate(TESTS):
    te, p, V = PRED[Tt]
    last = max(c for c in CUT if pd.Timestamp(c) <= pd.Timestamp(Tt)-pd.Timedelta(days=H))   # kỳ gần nhất đã biết nhãn
    prev_rate = float(B[last].y.mean()); ps = shift_to(p, prev_rate)
    r = dict(brier_raw=float(brier_score_loss(te.y, p)), brier_shift=float(brier_score_loss(te.y, ps)),
             mean_raw=float(p.mean()), mean_shift=float(ps.mean()), prev_rate=prev_rate, obs=float(te.y.mean()))
    if i > 0:
        pp = np.concatenate([PRED[t][1] for t in TESTS[:i]]); yy = np.concatenate([PRED[t][0].y.values for t in TESTS[:i]])
        r['brier_platt'] = float(brier_score_loss(te.y, apply_platt(platt(pp, yy), p)))
    out['calib'][Tt] = r; print('hiệu chỉnh', Tt, {k: round(v, 3) for k, v in r.items()})

# ---- kiểm tra lùi: tỷ lệ doanh thu "đang chảy" bị mất mà danh sách liên hệ nắm được
# doanh thu bị mất (xấp xỉ) = tốc độ chi tiêu cả lịch sử quy ra 90 ngày, của khách thực sự không mua lại. LƯU Ý: chỉ là xấp xỉ
QS = [0.10, 0.20, 0.30, 0.50]; cap = {k: {q: [] for q in QS} for k in ['P x V', 'Chỉ P', 'Chỉ V', 'Mốc cơ sở (R)']}
for Tt in TESTS:
    te, p, V = PRED[Tt]; L = te.y.values*90*te.M.values/np.maximum(te.tenure.values, 90); tot = L.sum(); n = len(te)
    sc_ = {'P x V': p*V, 'Chỉ P': p, 'Chỉ V': V, 'Mốc cơ sở (R)': te.R.values.astype(float)}
    for k, s in sc_.items():
        o = np.argsort(-s)
        for q in QS: cap[k][q].append(L[o[:int(n*q)]].sum()/tot)
out['capture'] = {k: {str(q): float(np.mean(v)) for q, v in d.items()} for k, d in cap.items()}
out['capture_by_test'] = {k: {str(q): [float(x) for x in v] for q, v in d.items()} for k, d in cap.items()}
print('Tỷ lệ doanh thu bị mất nắm được (TB 4 ngày mốc):'); print(pd.DataFrame(out['capture']).round(3).to_string())

# ---- mô hình cuối: huấn luyện trên mọi ngày mốc có nhãn đầy đủ, chấm điểm tại ngày cuối dữ liệu
tr = pd.concat([B[c] for c in CUT]); lr, lr3, gb, rg, sc, smear = fit_models(tr)
Xn = build(END); Zn = tf(Xn); p_raw = lr.predict_proba(Zn)[:, 1]; p = p_raw   # dịch theo tỷ lệ kỳ gần nhất không cải thiện Brier ổn định, nên dùng xác suất thô
V = value(rg, sc, smear, Xn)
# lý do: đóng góp = hệ số x giá trị chuẩn hóa
zs = lr[0].transform(Zn); contrib = zs*lr[-1].coef_[0]
LY = {'R':'lâu chưa mua','F':'ít đơn từ trước đến nay','M':'tổng chi tiêu thấp','tenure':'mới gia nhập','sp':'mua ít loại sản phẩm',
      'gio_tb':'giá trị mỗi đơn thấp','gap':'khoảng cách giữa các lần mua dài','R_gap':'đã quá chu kỳ mua thường lệ','F90':'ít mua trong 90 ngày gần đây'}
def lydo(row):
    o = np.argsort(-row)[:2]; t = [LY[FEAT[j]] for j in o if row[j] > 0.15]
    return '; '.join(t) if t else 'không có yếu tố nổi bật'
kq = pd.DataFrame({'CustomerID': Xn.index.astype(int), 'DiemRuiRo': p.round(4),
                   'GiaTriKyVong90': V.round(2), 'GiaTriDangNguyCo': (p*V).round(2), 'GiaTriCoTheCuu': (p*(1-p)*V).round(2),
                   'LyDo': [lydo(r) for r in contrib]})
pct = kq.DiemRuiRo.rank(pct=True, method='first')
kq['NhomRuiRo'] = np.where(pct > 0.80, 'Cao', np.where(pct > 0.50, 'Trung bình', 'Thấp'))
kq.sort_values('GiaTriDangNguyCo', ascending=False).to_csv(D+'Diem_rui_ro_roi_bo.csv', index=False, encoding='utf-8-sig')
out['final'] = dict(n_train=int(len(tr)), n_score=int(len(kq)), mean_p=float(p.mean()),
                    total_at_risk=float(kq.GiaTriDangNguyCo.sum()), top20_share=float(kq.GiaTriDangNguyCo.nlargest(int(len(kq)*0.2)).sum()/kq.GiaTriDangNguyCo.sum()),
                    tenure_max_train=float(tr.tenure.max()), tenure_max_now=float(Xn.tenure.max()))
allB = pd.concat([B[c] for c in CUT]); allB['binR'] = pd.cut(allB.R, [-1, 30, 60, 90, 180, 400], labels=['0-30','31-60','61-90','91-180','>180'])
out['quay_lai_theo_R'] = {str(k): [int(v), float(1-m)] for k, (v, m) in allB.groupby('binR', observed=True).y.agg(['size', 'mean']).iterrows()}
print('Tỷ lệ mua lại trong 90 ngày theo số ngày đã ngưng mua:', {k: round(v[1], 3) for k, v in out['quay_lai_theo_R'].items()})
json.dump(out, open(D+'Gia_tri_dang_nguy_co_ket_qua.json', 'w'), ensure_ascii=False, indent=1)
print(out['final'])
