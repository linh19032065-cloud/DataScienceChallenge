# ===== H&M -> mẫu khách hàng + bảng RFM gọn (chạy trên Google Colab) =====
# Bước 0 (1 lần): lấy file transactions_train.csv. Chọn MỘT trong hai cách:
#   Cách A - Kaggle API (nhanh nhất, không phải upload từ laptop):
#       1) Kaggle > Settings > API > Create New Token  -> tải kaggle.json
#       2) Chạy ô sau trong Colab, chọn kaggle.json khi được hỏi:
#            from google.colab import files; files.upload()
#            !mkdir -p ~/.kaggle && mv kaggle.json ~/.kaggle/ && chmod 600 ~/.kaggle/kaggle.json
#            !kaggle competitions download -c h-and-m-personalized-fashion-recommendations -f transactions_train.csv.zip   (hoặc -f transactions_train.csv)
#            !unzip -o transactions_train.csv.zip     (nếu tải ra .zip)
#      (Cần đã chấp nhận điều khoản cuộc thi trên Kaggle.)
#   Cách B - Google Drive: để transactions_train.csv trong Drive, rồi đặt CSV_PATH bên dưới.
import pandas as pd, numpy as np, time, os

CSV_PATH   = 'transactions_train.csv'   # đổi nếu để ở Drive, vd '/content/drive/MyDrive/transactions_train.csv'
FRAC_PCT   = 10        # lấy ~10% khách (theo customer_id, giữ ĐỦ lịch sử của khách được chọn)
N_AGNES    = 5000      # mẫu con cho AGNES
SEED       = 42
CHUNK      = 2_000_000
OUT        = 'hm_out'; os.makedirs(OUT, exist_ok=True)

t0 = time.time(); parts = []; n_rows = 0
for i, ch in enumerate(pd.read_csv(CSV_PATH, usecols=['t_dat','customer_id','price'],
                                   dtype={'customer_id':'string','price':'float32'},
                                   parse_dates=['t_dat'], chunksize=CHUNK)):
    n_rows += len(ch)
    h = pd.util.hash_pandas_object(ch['customer_id'], index=False) % 100   # băm cố định -> lặp lại được
    parts.append(ch[h < FRAC_PCT])
    print(f'chunk {i+1}: đã đọc {n_rows:,} dòng, giữ {sum(len(p) for p in parts):,}  ({time.time()-t0:.0f}s)')

tx = pd.concat(parts, ignore_index=True)
print('Tổng dòng gốc:', f'{n_rows:,}', '| dòng giữ:', f'{len(tx):,}', '| khách:', f'{tx.customer_id.nunique():,}')

REF = tx.t_dat.max() + pd.Timedelta(days=1)       # ngày tham chiếu = ngày cuối + 1
tx['ngay'] = tx.t_dat.dt.normalize()
g = tx.groupby('customer_id')
rfm = pd.DataFrame({
    'Recency':   (REF - g.t_dat.max()).dt.days,
    'Frequency': g.ngay.nunique(),                # số NGÀY mua khác nhau (H&M không có số hóa đơn)
    'Monetary':  g.price.sum(),                   # giá đã chuẩn hóa, chỉ so sánh tương đối
    'SoMon':     g.size(),
    'NgayDauTien': g.t_dat.min(),
}).reset_index()

rfm.to_csv(f'{OUT}/HM_RFM_mau10pct.csv', index=False)
rfm.sample(min(N_AGNES, len(rfm)), random_state=SEED).to_csv(f'{OUT}/HM_RFM_mau5000_cho_AGNES.csv', index=False)
tx[['customer_id','t_dat','price']].to_parquet(f'{OUT}/HM_giaodich_mau10pct.parquet', index=False)  # để dựng nhãn rời bỏ sau

print(rfm.describe().round(2).to_string())
print('Ngày tham chiếu:', REF.date(), '| xong sau', f'{time.time()-t0:.0f}s')
print('Các file trong', OUT, ':', {f: f'{os.path.getsize(OUT+"/"+f)/1e6:.1f} MB' for f in os.listdir(OUT)})
# Tải về máy:
# from google.colab import files; [files.download(f'{OUT}/{f}') for f in os.listdir(OUT)]
