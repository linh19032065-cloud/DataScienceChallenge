import pandas as pd, numpy as np, json, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, brier_score_loss
from sklearn.cluster import KMeans
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent; D=str(ROOT/'Du_lieu')+'/'; H=str(ROOT/'Hinh')+'/'
_src=open(Path(__file__).resolve().parent/'7_Du_bao_roi_bo.py',encoding='utf-8').read().split('Xa,ya=build')[0]
exec(_src)   # tạo df, build() từ script 7
Xa,ya=build('2011-03-31'); Xb,yb=build('2011-06-30')
feat=['R','F','M','tenure','sp','gio_tb','gap','R_gap','F90']
def tf(X):
    Z=X[feat].copy()
    for c in feat: Z[c]=np.log1p(Z[c].clip(lower=0))
    return Z
lr=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,C=1.0)).fit(tf(Xa),ya)
s=lr.predict_proba(tf(Xb))[:,1]; base=Xb.R.values.astype(float)
out={}
# ---- 1. do loi theo thap phan vi (khong gia dinh)
def dec(score,y,q=10):
    o=np.argsort(-score); y=y.values[o]; n=len(y); rows=[]
    for k in range(1,q+1):
        a=y[int((k-1)*n/q):int(k*n/q)]; rows.append((k,len(a),a.mean()))
    return rows
tb=pd.DataFrame({'Thập phân vị':range(1,11),
  'Logistic':[r[2] for r in dec(s,yb)],'Mốc cơ sở (R)':[r[2] for r in dec(base,yb)]})
tb['Chênh lệch']=tb['Logistic']-tb['Mốc cơ sở (R)']
tb.round(4).to_csv(D+'Ty_le_roi_bo_theo_thap_phan_vi.csv',index=False,encoding='utf-8-sig'); print(tb.round(3).to_string())
# ---- 2. profit curve: loi nhuan ky vong / khach lien he, tham so gia dinh
def curve(score,y,ratio):   # ratio = p*G/c ; loi nhuan chuan hoa theo chi phi c
    o=np.argsort(-score); yy=y.values[o]; cum=np.cumsum(yy); k=np.arange(1,len(yy)+1)
    return k/len(yy), cum*ratio-k          # loi nhuan = (so khach roi bo that)*p*G - k*c , don vi c
fig,ax=plt.subplots(1,2,figsize=(10,4))
best={}
for ratio,ls in [(2,'-'),(3,'--')]:
    for nm,sc,col in [('Logistic',s,'#1f4e9c'),('Mốc cơ sở (R)',base,'#7f7f7f')]:
        q,pf=curve(sc,yb,ratio); ax[0].plot(q*100,pf,ls,color=col,label=f'{nm}, pG/c={ratio}')
        i=pf.argmax(); best[(nm,ratio)]=(q[i],pf[i])
ax[0].axhline(0,color='k',lw=.6); ax[0].set_xlabel('% khách được liên hệ (xếp theo điểm giảm dần)'); ax[0].set_ylabel('Lợi nhuận kỳ vọng (đơn vị = chi phí/khách)'); ax[0].legend(fontsize=7); ax[0].set_title('Đường lợi nhuận (giả định minh họa)',fontsize=9)
print({k:(round(v[0],3),round(v[1],1)) for k,v in best.items()})
# ---- 3. calibration
bins=pd.qcut(s,10,duplicates='drop'); cal=pd.DataFrame({'p':s,'y':yb.values}).groupby(bins,observed=True).agg(du_bao=('p','mean'),thuc_te=('y','mean'),n=('y','size'))
cal.round(4).to_csv(D+'Hieu_chinh_xac_suat.csv',encoding='utf-8-sig'); print(cal.round(3).to_string())
brier=brier_score_loss(yb,s); brier0=brier_score_loss(yb,np.full(len(yb),ya.mean()))
lg=np.log(np.clip(s,1e-6,1-1e-6)/(1-np.clip(s,1e-6,1-1e-6)))
cs=LogisticRegression(C=1e6).fit(lg.reshape(-1,1),yb); slope=float(cs.coef_[0][0]); icpt=float(cs.intercept_[0])
print('Brier',brier,'mốc tỷ lệ huấn luyện',brier0,'slope',slope,'intercept',icpt,'mean pred',s.mean(),'obs',yb.mean())
ax[1].plot([0,1],[0,1],'k:',lw=.8); ax[1].plot(cal.du_bao,cal.thuc_te,'o-',color='#1f4e9c'); ax[1].set_xlabel('Xác suất dự báo (trung bình mỗi nhóm)'); ax[1].set_ylabel('Tỷ lệ rời bỏ quan sát'); ax[1].set_title('Hiệu chỉnh xác suất trên tập kiểm tra',fontsize=9)
plt.tight_layout(); plt.savefig(H+'Loi_nhuan_va_hieu_chinh.png',dpi=160); plt.close()
out['brier']=brier; out['brier_base']=brier0; out['cal_slope']=slope; out['cal_intercept']=icpt; out['mean_pred']=float(s.mean()); out['obs']=float(yb.mean())
out['best']={f'{k[0]}|{k[1]}':[float(v[0]),float(v[1])] for k,v in best.items()}
# ---- 4. ma tran dich chuyen phan khuc T1 -> T2 (luat phan khuc co dinh)
def rfm(T):
    T=pd.Timestamp(T); p=df[df.date<=T]; g=p.groupby('CustomerID')
    return pd.DataFrame({'R':(T-g.date.max()).dt.days,'F':g.InvoiceNo.nunique(),'M':g.TotalPrice.sum()})
r1,r2=rfm('2011-03-31'),rfm('2011-06-30')
L=lambda r: np.log1p(r.clip(lower=0))
Z1=L(r1); mu,sd=Z1.mean(),Z1.std(); z=lambda r:(L(r)-mu)/sd
A=z(r1); mn,mx=A.min(),A.max(); n=lambda r:((z(r)-mn)/(mx-mn)).clip(0,1)
km=KMeans(5,n_init=10,random_state=42).fit(n(r1)); l1=pd.Series(km.predict(n(r1)),r1.index); l2=pd.Series(km.predict(n(r2)),r2.index)
prof=r1.assign(c=l1).groupby('c').agg(n=('R','size'),R=('R','mean'),F=('F','mean'),M=('M','mean')).round(1)
order=prof.sort_values('M',ascending=False).index.tolist(); name={c:f'C{i+1}' for i,c in enumerate(order)}
print(prof.loc[order].rename(index=name).to_string())
com=r1.index.intersection(r2.index); M=pd.crosstab(l1[com].map(name),l2[com].map(name)).reindex(index=[f'C{i}' for i in range(1,6)],columns=[f'C{i}' for i in range(1,6)],fill_value=0)
Mp=(M.div(M.sum(1),axis=0)*100).round(1); print(M.to_string()); print(Mp.to_string())
M.to_csv(D+'Ma_tran_dich_chuyen_so_khach.csv',encoding='utf-8-sig'); Mp.to_csv(D+'Ma_tran_dich_chuyen_phan_tram.csv',encoding='utf-8-sig'); prof.loc[order].rename(index=name).to_csv(D+'Dich_chuyen_ho_so_cum_T1.csv',encoding='utf-8-sig')
# ty le khong mua 90 ngay sau T2 theo cum T2
yc=yb.reindex(l2.index).groupby(l2.map(name)).mean().round(3); print(yc.to_string())
out['stay']={k:float(Mp.loc[k,k]) for k in Mp.index}; out['n_common']=int(len(com)); out['churn_by_cluster_T2']={k:float(v) for k,v in yc.items()}
json.dump(out,open(D+'Phan_tich_bo_sung_ket_qua.json','w'),ensure_ascii=False,indent=1)
