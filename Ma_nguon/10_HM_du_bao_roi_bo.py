import pandas as pd, numpy as np, json
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score
import sys
U=sys.argv[1]; OUTD=sys.argv[2]
tx=pd.read_parquet(U+'HM_giaodich_mau10pct.parquet'); tx['date']=tx.t_dat.dt.normalize()
print(tx.shape, tx.customer_id.nunique(), tx.date.min(), tx.date.max())
day=tx.groupby(['customer_id','date']).price.sum().reset_index()   # 1 dong = 1 ngay mua
def build(T,H=90):
    T=pd.Timestamp(T); p=day[day.date<=T]; f=day[(day.date>T)&(day.date<=T+pd.Timedelta(days=H))]
    g=p.groupby('customer_id')
    X=pd.DataFrame({'R':(T-g.date.max()).dt.days,'F':g.size(),'M':g.price.sum(),
        'tenure':(T-g.date.min()).dt.days,'gio_tb':g.price.mean()})
    p2=p.sort_values(['customer_id','date']); d=p2.groupby('customer_id').date.diff().dt.days
    X['gap']=d.groupby(p2.customer_id).mean().reindex(X.index)
    X['gap']=X.gap.fillna(X.tenure.median())
    X['R_gap']=X.R/X.gap.clip(lower=1)
    X['F90']=p[p.date>T-pd.Timedelta(days=90)].groupby('customer_id').size().reindex(X.index).fillna(0)
    n_items=tx[tx.date<=T].groupby('customer_id').size().reindex(X.index); X['so_mon']=n_items
    y=pd.Series((~X.index.isin(f.customer_id.unique())).astype(int),index=X.index)
    return X,y
T1,T2='2020-03-24','2020-06-22'
Xa,ya=build(T1); Xb,yb=build(T2)
print('train',Xa.shape,round(ya.mean(),3),'test',Xb.shape,round(yb.mean(),3))
feat=['R','F','M','tenure','gio_tb','gap','R_gap','F90','so_mon']
def tf(X):
    Z=X[feat].copy()
    for c in feat: Z[c]=np.log1p(Z[c].clip(lower=0))
    return Z
lr=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000)).fit(tf(Xa),ya)
lr3=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000)).fit(tf(Xa)[['R','F','M']],ya)
gb=HistGradientBoostingClassifier(max_depth=3,learning_rate=0.05,max_iter=200,random_state=42).fit(Xa[feat],ya)
sc={'Mốc cơ sở: R lớn = rời bỏ':Xb.R.values.astype(float),'Hồi quy logistic':lr.predict_proba(tf(Xb))[:,1],
    'Logistic chỉ RFM':lr3.predict_proba(tf(Xb)[['R','F','M']])[:,1],'Gradient boosting':gb.predict_proba(Xb[feat])[:,1]}
rs=np.random.default_rng(0); N=len(yb); yv=yb.values
idx=[rs.integers(0,N,N) for _ in range(300)]
def top(s,k=.10):
    n=int(N*k); o=np.argsort(-s)[:n]; return yv[o].mean()
res={}
for k,s in sc.items():
    a=[roc_auc_score(yv[i],s[i]) for i in idx]
    res[k]=dict(AUC=roc_auc_score(yv,s),lo=float(np.percentile(a,2.5)),hi=float(np.percentile(a,97.5)),P10=top(s),Lift10=top(s)/yv.mean())
    print(k,{a:round(b,3) for a,b in res[k].items()})
d=[roc_auc_score(yv[i],sc['Hồi quy logistic'][i])-roc_auc_score(yv[i],sc['Mốc cơ sở: R lớn = rời bỏ'][i]) for i in idx]
print('chênh AUC logistic - mốc', np.percentile(d,[2.5,50,97.5]).round(3))
res['_meta']=dict(n_tx=len(tx),n_cust=int(tx.customer_id.nunique()),n_train=len(Xa),n_test=N,rate_train=float(ya.mean()),rate_test=float(yv.mean()),diff_lo=float(np.percentile(d,2.5)),diff_hi=float(np.percentile(d,97.5)))
pd.DataFrame(res).T.to_csv(OUTD+'HM_du_bao_roi_bo_ket_qua.csv',encoding='utf-8-sig')
json.dump(res,open(OUTD+'HM_du_bao_roi_bo_ket_qua.json','w'),ensure_ascii=False,indent=1)
