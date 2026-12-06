"""So sánh các cách liên kết AGNES (Ward, average, complete, single) với K-Means ở k=5,
và đối chiếu với dữ liệu xáo trộn từng cột (không còn cấu trúc nhóm) để biết Silhouette có ý nghĩa không."""
import pandas as pd, numpy as np, json
from pathlib import Path
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.metrics import silhouette_score, davies_bouldin_score, calinski_harabasz_score, adjusted_rand_score
ROOT = Path(__file__).resolve().parent.parent; D = ROOT / 'Du_lieu'
d = pd.read_csv(D / 'RFM_chuan_hoa.csv'); X = d.select_dtypes('number').iloc[:, -3:].values; X = (X - X.min(0)) / (X.max(0) - X.min(0))  # đưa về [0,1] như WEKA
print('Cột dùng:', list(d.select_dtypes('number').columns[-3:]), X.shape)
K = 5; out = {}
km = KMeans(K, n_init=10, random_state=42).fit(X); lab = {'KMeans': km.labels_}
for lk in ['ward', 'average', 'complete', 'single']:
    lab['AGNES ' + lk] = AgglomerativeClustering(n_clusters=K, linkage=lk).fit_predict(X)
rows = []
for k, l in lab.items():
    sz = np.bincount(l)
    rows.append(dict(ThuatToan=k, Silhouette=silhouette_score(X, l), DB=davies_bouldin_score(X, l),
                     CH=calinski_harabasz_score(X, l), NhomNhoNhat=int(sz.min()), NhomLonNhat=int(sz.max()),
                     ARI_voi_KMeans=adjusted_rand_score(lab['KMeans'], l)))
res = pd.DataFrame(rows); print(res.round(3).to_string()); res.round(4).to_csv(D / 'So_sanh_lien_ket_AGNES.csv', index=False, encoding='utf-8-sig')
# mô hình ngẫu nhiên: xáo trộn độc lập từng cột -> giữ phân phối từng biến, mất cấu trúc nhóm
rng = np.random.default_rng(0); sil = []; silw = []
for _ in range(30):
    Xp = np.column_stack([rng.permutation(X[:, j]) for j in range(X.shape[1])])
    sil.append(silhouette_score(Xp, KMeans(K, n_init=3, random_state=0).fit_predict(Xp)))
    silw.append(silhouette_score(Xp, AgglomerativeClustering(n_clusters=K, linkage='ward').fit_predict(Xp)))
out['null_kmeans'] = [float(np.mean(sil)), float(np.min(sil)), float(np.max(sil))]
out['null_ward'] = [float(np.mean(silw)), float(np.min(silw)), float(np.max(silw))]
print('Silhouette trên dữ liệu xáo trộn: KMeans', out['null_kmeans'], 'Ward', out['null_ward'])
out['bang'] = res.round(4).to_dict('records')
json.dump(out, open(D / 'So_sanh_lien_ket_AGNES.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
