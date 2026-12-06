import pandas as pd, numpy as np, time
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.metrics import silhouette_score, davies_bouldin_score, calinski_harabasz_score, adjusted_rand_score
import sys,json
U=sys.argv[1]  # thu muc chua HM_RFM_mau10pct.csv va HM_RFM_mau5000_cho_AGNES.csv
OUTD=sys.argv[2]
A=pd.read_csv(U+'HM_RFM_mau10pct.csv'); B=pd.read_csv(U+'HM_RFM_mau5000_cho_AGNES.csv')
R={}
print(A.shape,B.shape, A.isna().sum().sum(), (A.Monetary<=0).sum())
def prep(d):
    X=np.log1p(d[['Recency','Frequency','Monetary']].clip(lower=0).values.astype(float))
    X=(X-X.mean(0))/X.std(0); return (X-X.min(0))/(X.max(0)-X.min(0))
XA=prep(A); XB=prep(B)
rs=np.random.default_rng(0)
def sil(X,l,n=10000): i=rs.choice(len(X),min(n,len(X)),replace=False); return silhouette_score(X[i],l[i])
print('--- chọn k (K-Means, 135.784 khách)')
for k in range(2,8):
    km=KMeans(k,n_init=10,random_state=42).fit(XA)
    print(k, 'SSE %.0f'%km.inertia_, 'Sil %.3f'%sil(XA,km.labels_))
km=KMeans(5,n_init=10,random_state=42).fit(XA); l=km.labels_
print('--- k=5 toàn mẫu: Sil %.3f DB %.3f CH %.0f'%(sil(XA,l),davies_bouldin_score(XA,l),calinski_harabasz_score(XA,l)))
A['seg']=l
R['kmeans_full']=dict(Sil=float(sil(XA,l)),DB=float(davies_bouldin_score(XA,l)),CH=float(calinski_harabasz_score(XA,l)))
s=A.groupby('seg').agg(n=('seg','size'),R=('Recency','mean'),F=('Frequency','mean'),M=('Monetary','mean'),Msum=('Monetary','sum'))
s['%khach']=s.n/s.n.sum()*100; s['%M']=s.Msum/s.Msum.sum()*100; print(s.round(2).to_string()); s.round(3).to_csv(OUTD+'HM_phan_khuc_KMeans_k5.csv',encoding='utf-8-sig')
# ổn định
ref=l; ar=[]
for i in range(5):
    j=rs.choice(len(XA),int(.8*len(XA)),replace=False)
    k2=KMeans(5,n_init=10,random_state=i).fit(XA[j]); ar.append(adjusted_rand_score(ref[j],k2.labels_))
print('ARI K-Means 80%% mean %.3f min %.3f'%(np.mean(ar),min(ar))); R['ari_km']=[float(np.mean(ar)),float(min(ar))]
print('--- mẫu 5000: K-Means vs AGNES (complete)')
kb=KMeans(5,n_init=10,random_state=42).fit(XB).labels_
t=time.time(); ag=AgglomerativeClustering(5,linkage='complete').fit_predict(XB); print('agnes %.0fs'%(time.time()-t))
for nm,lab in [('KMeans',kb),('AGNES',ag)]:
    R[nm]=dict(Sil=float(silhouette_score(XB,lab)),DB=float(davies_bouldin_score(XB,lab)),CH=float(calinski_harabasz_score(XB,lab)),sizes=np.bincount(lab).tolist())
    print(nm,'Sil %.3f DB %.3f CH %.0f'%(silhouette_score(XB,lab),davies_bouldin_score(XB,lab),calinski_harabasz_score(XB,lab)),'cỡ cụm',np.bincount(lab).tolist())
print('ARI KMeans vs AGNES %.3f'%adjusted_rand_score(kb,ag))
ar=[]
for i in range(5):
    j=rs.choice(len(XB),int(.8*len(XB)),replace=False)
    ar.append(adjusted_rand_score(ag[j],AgglomerativeClustering(5,linkage='complete').fit_predict(XB[j])))
print('ARI AGNES 80%% mean %.3f'%np.mean(ar)); R['ari_agnes']=float(np.mean(ar)); R['ari_km_vs_agnes']=float(adjusted_rand_score(kb,ag))
rows=[]
for k,v in R.items():
    rows.append({'muc':k, **(v if isinstance(v,dict) else {'gia_tri':str(v)})})
pd.DataFrame(rows).to_csv(OUTD+'HM_phan_cum_ket_qua.csv',index=False,encoding='utf-8-sig'); json.dump(R,open(OUTD+'HM_phan_cum_ket_qua.json','w'),ensure_ascii=False,indent=1)
