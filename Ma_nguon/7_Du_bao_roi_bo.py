import pandas as pd, numpy as np, json
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent   # thư mục gốc bộ nộp (script nằm trong Ma_nguon/)
D = str(ROOT / 'Du_lieu') + '/'
df=pd.read_csv(D+'Du_lieu_sach.csv',encoding='utf-8-sig',parse_dates=['InvoiceDate'])
df['date']=df.InvoiceDate.dt.normalize()
print(df.shape,df.CustomerID.nunique(),df.date.min(),df.date.max())
def build(T,H=90):
    T=pd.Timestamp(T)
    past=df[df.date<=T]; fut=df[(df.date>T)&(df.date<=T+pd.Timedelta(days=H))]
    g=past.groupby('CustomerID')
    inv=past.groupby(['CustomerID','InvoiceNo']).agg(d=('date','first'),v=('TotalPrice','sum')).reset_index()
    gi=inv.groupby('CustomerID')
    X=pd.DataFrame({
     'R':(T-g.date.max()).dt.days,
     'F':gi.InvoiceNo.nunique(),
     'M':gi.v.sum(),
     'tenure':(T-g.date.min()).dt.days,
     'sp':g.StockCode.nunique(),
     'gio_tb':gi.v.mean()})
    # khoang cach TB giua cac hoa don
    def gap(s):
        s=np.sort(s.values); return np.diff(s).astype('timedelta64[D]').astype(float).mean() if len(s)>1 else np.nan
    X['gap']=inv.groupby('CustomerID').d.apply(gap)
    X['gap']=X.gap.fillna(X.tenure.median()+0)  # chua co khoang cach: dat bang tenure trung vi
    X['R_gap']=X.R/(X.gap.clip(lower=1))
    X['F90']=past[past.date>T-pd.Timedelta(days=90)].groupby('CustomerID').InvoiceNo.nunique().reindex(X.index).fillna(0)
    y=(~X.index.isin(fut.CustomerID.unique())).astype(int)  # 1 = khong mua trong 90 ngay
    return X,pd.Series(y,index=X.index)
Xa,ya=build('2011-03-31'); Xb,yb=build('2011-06-30')
print('train',Xa.shape,ya.mean(),'test',Xb.shape,yb.mean())
def topk(y,s,k=0.10):
    n=int(len(y)*k); idx=np.argsort(-s)[:n]; p=y.values[idx].mean(); r=y.values[idx].sum()/y.sum(); return p,r,p/y.mean()
res={}
def ev(name,s):
    p,r,l=topk(yb,s); res[name]=dict(AUC=roc_auc_score(yb,s),P10=p,R10=r,Lift10=l); print(name,res[name])
ev('Mốc cơ sở: R lớn = rời bỏ',Xb.R.values)
feat=['R','F','M','tenure','sp','gio_tb','gap','R_gap','F90']
def tf(X):
    Z=X[feat].copy()
    for c in ['F','M','tenure','sp','gio_tb','gap','R_gap','F90','R']: Z[c]=np.log1p(Z[c].clip(lower=0))
    return Z
lr=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,C=1.0)); lr.fit(tf(Xa),ya)
ev('Hồi quy logistic',lr.predict_proba(tf(Xb))[:,1])
gb=HistGradientBoostingClassifier(max_depth=3,learning_rate=0.05,max_iter=200,random_state=42); gb.fit(Xa[feat],ya)
ev('Gradient boosting',gb.predict_proba(Xb[feat])[:,1])
# RFM don gian 3 chi so
lr3=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000)); lr3.fit(tf(Xa)[['R','F','M']],ya)
ev('Logistic chỉ RFM',lr3.predict_proba(tf(Xb)[['R','F','M']])[:,1])
# he so logistic
coef=dict(zip(feat,lr[-1].coef_[0].round(3))); print(coef)
# Canh bao qua han (muc 2x khoang cach) tren T2
T2=pd.Timestamp('2011-06-30')
mask=(Xb.R>2*Xb.gap); print('qua han 2x:',mask.sum(),'ti le khong mua',yb[mask].mean(),'khong qua han',yb[~mask].mean())
out=dict(train_n=len(Xa),test_n=len(Xb),train_rate=float(ya.mean()),test_rate=float(yb.mean()),res=res,coef={k:float(v) for k,v in coef.items()},
 overdue_n=int(mask.sum()),overdue_rate=float(yb[mask].mean()),notover_rate=float(yb[~mask].mean()))
pd.DataFrame(res).T.round(4).to_csv(D+'Du_bao_roi_bo_ket_qua.csv',encoding='utf-8-sig')

# --- bo sung: khoang tin cay bootstrap va duong ROC ---
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.metrics import roc_curve
S={'Mốc cơ sở (R lớn)':Xb.R.values,'Hồi quy logistic':lr.predict_proba(tf(Xb))[:,1],'Gradient boosting':gb.predict_proba(Xb[feat])[:,1]}
rng=np.random.default_rng(42); n=len(yb); yv=yb.values
bs={k:[] for k in S}; d=[]
for _ in range(1000):
    i=rng.integers(0,n,n)
    if yv[i].min()==yv[i].max(): continue
    a={k:roc_auc_score(yv[i],v[i]) for k,v in S.items()}
    for k in S: bs[k].append(a[k])
    d.append(a['Hồi quy logistic']-a['Mốc cơ sở (R lớn)'])
ci={k:[float(np.percentile(v,2.5)),float(np.percentile(v,97.5))] for k,v in bs.items()}
dci=[float(np.percentile(d,2.5)),float(np.percentile(d,97.5))]
print('CI',ci,'diff',dci)
out['ci']=ci; out['diff_ci']=dci
json.dump(out,open(D+'Du_bao_roi_bo_ket_qua.json','w'),ensure_ascii=False,indent=1)
fig,ax=plt.subplots(figsize=(6,4.6),dpi=160)
for (k,v),c in zip(S.items(),['#888','#2a6fb0','#d98a1f']):
    f,t,_=roc_curve(yv,v); ax.plot(f,t,label=f'{k} (AUC {roc_auc_score(yv,v):.3f})'.replace('.',','),color=c,lw=2)
ax.plot([0,1],[0,1],ls=':',color='#bbb'); ax.set_xlabel('Tỷ lệ dương tính giả'); ax.set_ylabel('Tỷ lệ dương tính thật')
ax.set_title('Đường ROC trên tập kiểm tra (mốc 30/06/2011)'); ax.legend(loc='lower right',fontsize=8); ax.grid(alpha=.25)
plt.tight_layout(); plt.savefig(str(ROOT/'Hinh'/'ROC_du_bao_roi_bo.png'))


# --- chấm điểm rủi ro cho toàn bộ khách tại ngày cuối dữ liệu (dùng trong ứng dụng) ---
# Mô hình: hồi quy logistic đã huấn luyện ở T1 (cùng mô hình được đánh giá ở T2). Không huấn luyện lại.
T_NOW = '2011-12-09'
Xn, _ = build(T_NOW)
diem = lr.predict_proba(tf(Xn))[:, 1]
kq = pd.DataFrame({'CustomerID': Xn.index.astype(int), 'DiemRuiRo': diem.round(4)})
pct = kq.DiemRuiRo.rank(pct=True, method='first')
kq['NhomRuiRo'] = np.where(pct > 0.80, 'Cao', np.where(pct > 0.50, 'Trung bình', 'Thấp'))
kq.sort_values('DiemRuiRo', ascending=False).to_csv(D + 'Diem_rui_ro_roi_bo.csv', index=False, encoding='utf-8-sig')
print('Diem rui ro:', len(kq), kq.NhomRuiRo.value_counts().to_dict(), 'ngay', T_NOW)
