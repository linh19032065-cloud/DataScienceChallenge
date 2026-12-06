HUIT DATA SCIENCE CHALLENGE 2026 – ĐỘI KHAI PHÁ TINH TÚ
Ứng dụng gom nhóm và dự báo rời bỏ khách hàng hỗ trợ marketing trên dữ liệu bán lẻ
(Phát triển từ đồ án môn Khai thác dữ liệu – Nhóm 13, Đề tài 08)
=====================================================================================

CẤU TRÚC BỘ NỘP
---------------
Bao_cao/     Báo cáo đồ án môn học gốc (.pdf) và báo cáo dự thi (.docx, .pdf)
Ma_nguon/    6 notebook theo các bước của bài toán + ứng dụng
Du_lieu/     Dữ liệu gốc, dữ liệu sau xử lý và kết quả
Hinh/        Hình minh họa dùng trong báo cáo
Nhom13_DeTai08_ThuyetTrinh_CapNhat.pptx   Slide thuyết trình

MÃ NGUỒN (chạy theo thứ tự)
---------------------------
1_Tien_xu_ly_va_RFM.ipynb      Làm sạch dữ liệu, xây dựng RFM, chuẩn hóa log1p + StandardScaler
2_Phan_tich_kham_pha.ipynb     Phân tích khám phá dữ liệu giao dịch và phân bố R, F, M
3_Phan_cum_KMeans.ipynb        Elbow, kết quả K-Means (chạy trên WEKA, k = 5)
4_Phan_cum_AGNES.ipynb         AGNES complete linkage, dendrogram, cắt 5 cụm
5_So_sanh_va_Phan_khuc.ipynb   So sánh hai thuật toán, chốt 5 phân khúc, nhóm ưu tiên, chiến lược
6_Danh_gia_noi_tai_va_on_dinh.ipynb  Silhouette, Davies-Bouldin, Calinski-Harabasz theo k; độ ổn định (ARI)
7_Du_bao_roi_bo.py             Dự báo rời bỏ trên UCI (tách theo thời gian), chấm điểm nguy cơ cho ứng dụng
8_Phan_tich_bo_sung.py         Đường lợi nhuận, hiệu chỉnh xác suất, ma trận dịch chuyển phân khúc (UCI)
0_HM_lay_mau_Colab.py          H&M: lấy mẫu 10% khách theo mã khách, tạo bảng RFM (chạy trên Colab)
9_HM_gom_nhom.py               H&M: K-Means, AGNES, độ ổn định (tham số: thư mục vào, thư mục ra)
10_HM_du_bao_roi_bo.py         H&M: dự báo rời bỏ tách theo thời gian
11_Gia_tri_dang_nguy_co.py     Kiểm tra lùi 4 ngày mốc, giá trị kỳ vọng 90 ngày, giá trị đang nguy cơ (£), lý do; tạo Diem_rui_ro_roi_bo.csv
12_Ward_va_mo_hinh_ngau_nhien.py  AGNES Ward/average/complete/single so với K-Means; Silhouette trên dữ liệu xáo trộn từng cột
13_Nhay_cam_khach_ban_si.py     Kiểm tra độ nhạy: loại 10%/20% khách số lượng lớn (giống nhà bán sỉ), chạy lại phân cụm và dự báo
14_HM_cho_ung_dung.py          Tạo dữ liệu cho chế độ H&M của ứng dụng: phân khúc từng khách, điểm rời bỏ, giá trị đang nguy cơ, độ trễ chu kỳ mua
                               (cần HM_giaodich_mau10pct.parquet; kết quả đã có sẵn trong Du_lieu/HM_app_*.csv)
Ung_dung/                      Ứng dụng hỗ trợ marketing (Streamlit, có bộ chọn dữ liệu UCI / H&M ở thanh bên), 5 màn hình: Tổng quan, Phân tích phân khúc,
                               Lập chiến dịch, Cần chăm sóc (giá trị đang nguy cơ, xuất danh sách kèm nhóm đối chứng),
                               Đo kết quả (mức tăng, lợi nhuận, ROI thật). tinh_toan.py = phần tính toán;
                               test_tinh_toan.py = 6 kiểm thử (chạy: python test_tinh_toan.py trong thư mục Ung_dung)
                               xac_thuc.py = đăng ký / đăng nhập (SQLite cục bộ, mật khẩu băm PBKDF2); test_xac_thuc.py = 6 kiểm thử

DỮ LIỆU
-------
Online Retail.xlsx           Dữ liệu gốc (UCI Machine Learning Repository)
Du_lieu_sach.csv             Giao dịch hợp lệ sau làm sạch (392.692 dòng)
RFM.csv                      R, F, M của 4.338 khách hàng
RFM_chuan_hoa.csv            RFM đã chuẩn hóa, đầu vào cho K-Means và AGNES
KMeans_k5_WEKA.arff          Kết quả gán cụm xuất từ WEKA
Ket_qua_KMeans.csv           Cụm K-Means của từng khách hàng
Ket_qua_AGNES.csv            Cụm AGNES của từng khách hàng
Phan_khuc_khach_hang.csv     Kết quả cuối: phân khúc, nhóm ưu tiên, hành động đề xuất của từng khách
Phan_khuc_chien_luoc.csv     Mô tả và khuyến nghị cho 5 phân khúc
Doanh_thu_theo_thang.csv     Số liệu theo tháng cho ứng dụng
Danh_gia_noi_tai_k5.csv      Chỉ số nội tại của kết quả 5 cụm (K-Means, AGNES)
Danh_gia_noi_tai_theo_k.csv  Chỉ số nội tại theo k = 2…10
Silhouette_theo_phan_khuc.csv  Silhouette của từng phân khúc
On_dinh_phan_cum.csv         ARI của các lần kiểm tra độ ổn định
Diem_rui_ro_roi_bo.csv       Điểm nguy cơ, giá trị kỳ vọng, giá trị đang nguy cơ (£), điểm ưu tiên cứu, lý do của 4.338 khách (tại 09/12/2011)
Gia_tri_dang_nguy_co_ket_qua.json  Số kiểm chứng 4 ngày mốc (AUC, Spearman của giá trị, hiệu chỉnh, độ tập trung); app đọc tệp này
So_sanh_lien_ket_AGNES.csv/.json  K-Means và 4 cách nối AGNES; Silhouette trên dữ liệu xáo trộn
Du_bao_roi_bo_ket_qua.*      Kết quả mô hình dự báo rời bỏ trên UCI
Ty_le_roi_bo_theo_thap_phan_vi.csv, Hieu_chinh_xac_suat.csv, Ma_tran_dich_chuyen_*.csv, Dich_chuyen_ho_so_cum_T1.csv
                             Kết quả phân tích bổ sung (UCI)
HM_RFM_mau10pct.csv, HM_RFM_mau5000_cho_AGNES.csv   Bảng RFM tổng hợp của mẫu 10% khách H&M (không gồm giao dịch gốc)
HM_phan_cum_ket_qua.*, HM_phan_khuc_KMeans_k5.csv, HM_du_bao_roi_bo_ket_qua.*   Kết quả trên H&M
(Dữ liệu H&M gốc tải từ Kaggle theo điều khoản cuộc thi, không kèm trong bộ nộp.)

MÔI TRƯỜNG
----------
Python 3.10+
pip install pandas numpy scipy scikit-learn matplotlib openpyxl jupyter streamlit altair
WEKA 3.8 (chỉ cần nếu muốn chạy lại K-Means; hướng dẫn trong notebook 3)

CÁCH CHẠY
---------
Notebook: mở bằng Jupyter hoặc VS Code bên trong thư mục bộ nộp, chạy lần lượt 1 → 6.
          Nếu dùng Google Colab: tải cả thư mục bộ nộp lên Google Drive, kết nối Drive
          và chuyển vào thư mục Ma_nguon trước khi chạy (notebook đọc dữ liệu theo đường dẫn tương đối).
          Notebook 1 đọc tệp Excel khoảng 1–2 phút.
Ứng dụng: cd Ma_nguon/Ung_dung
          pip install -r requirements.txt
          streamlit run app.py
          Trình duyệt mở tại http://localhost:8501
          Lần đầu: bấm "Chưa có tài khoản? Đăng ký", tạo tài khoản rồi đăng nhập. Tài khoản lưu trong
          Ung_dung/du_lieu_nguoi_dung/ (tự tạo khi chạy; xóa thư mục này để đặt lại). Bản thử nghiệm: chưa có phân quyền.

KẾT QUẢ CHÍNH
-------------
541.909 dòng gốc -> 392.692 dòng sạch -> 4.338 khách hàng
K-Means k = 5 (WEKA, seed 42); AGNES complete linkage, cắt dendrogram thành 5 cụm
5 phân khúc: Giá trị cao 441 | Mua thường xuyên 919 | Mua gần đây 602 |
             Ít mua, giá trị thấp 1.080 | Lâu chưa quay lại 1.296
Nhóm ưu tiên: VIP 78 | Tiềm năng lên Giá trị cao 112 | Ưu tiên tái kích hoạt 545
Đánh giá k = 5: K-Means Silhouette 0,358 / DB 0,965; AGNES 0,165 / 1,459
Ổn định (80% dữ liệu, 30 lần): ARI K-Means 0,962; AGNES 0,318
Dự báo rời bỏ (UCI, kiểm tra lùi 4 ngày mốc 31/05–31/08/2011): AUC logistic 0,744–0,760 so với mốc cơ sở 0,667–0,701
AGNES k = 5: Ward Silhouette 0,320; complete 0,165; K-Means 0,357. Dữ liệu xáo trộn từng cột: K-Means 0,286 (cấu trúc nhóm yếu)
Lưu ý: chưa có chiến dịch thật nên giá trị đang nguy cơ là dự báo từ lịch sử; hiệu quả thật đo bằng nhóm đối chứng ở màn hình Đo kết quả
H&M (mẫu 10% khách, 135.784 khách): K-Means Silhouette 0,381 so với AGNES 0,360 trên 5.000 khách;
             dự báo rời bỏ AUC 0,839 so với mốc cơ sở 0,782

Ung_dung/test_giao_dien.py: kiem thu giao dien bang Playwright (tuy chon; pip install playwright && playwright install chromium).
