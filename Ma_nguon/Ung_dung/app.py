"""CRM phân khúc khách hàng – công cụ lập chiến dịch cho bộ phận Marketing.

Nghiệp vụ: quyết định gửi chiến dịch cho ai, với hành động gì, xuất danh sách (có nhóm đối chứng) để triển khai, rồi đo hiệu quả thật.
Dữ liệu: chỉ đọc các file kết quả trong Du_lieu/ (không chạy lại mô hình).
Chạy:  cd Ma_nguon/Ung_dung  ->  streamlit run app.py
"""
import json
from datetime import date
from io import BytesIO
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

from tinh_toan import can_moi_nhom, chia_doi_chung, do_uplift, mo_phong_giao_dich
from xac_thuc import dang_ky, dang_nhap

st.set_page_config(page_title="CRM phân khúc khách hàng", page_icon="📊", layout="wide")

# --------------------------------------------------------------------------- giao diện
st.markdown("""
<style>
.block-container {padding-top: 2rem; padding-bottom: 2rem; max-width: 1400px;}
div[class*="st-key-card"] {
    background: #ffffff; box-shadow: 0 1px 2px rgba(15,23,42,.04), 0 2px 8px rgba(15,23,42,.06);
}
div[data-testid="stMetricValue"] {font-size: 1.65rem; font-weight: 600;}
div[data-testid="stMetricLabel"] p {color: #64748b; font-size: .85rem;}
div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] * {
    white-space: normal !important; overflow: visible !important; text-overflow: clip !important;}
div[data-testid="stMetricValue"] > div {white-space: normal !important; overflow-wrap: anywhere;}
.seg-dot {display:inline-block; width:.7rem; height:.7rem; border-radius:50%; margin-right:.4rem;}
.muted {color:#64748b; font-size:.85rem;}
.tag {display:inline-block; padding:.1rem .5rem; border-radius:999px; background:#eef2f7;
      color:#334155; font-size:.78rem; margin-right:.3rem;}
h1, h2, h3 {letter-spacing: -.01em;}
.tag {white-space: nowrap; margin-bottom:.25rem;}
.seg-grid {display:grid; grid-template-columns: repeat(auto-fit, minmax(185px, 1fr)); gap: .8rem; margin-bottom: 1rem;}
.seg-card {background:#fff; border:1px solid #e2e8f0; border-radius:10px; padding:1rem 1.1rem;
           box-shadow: 0 1px 2px rgba(15,23,42,.04), 0 2px 8px rgba(15,23,42,.06);}
.seg-title {font-weight:600; margin-bottom:.5rem;}
.kpi-grid {display:grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 1rem; margin: .25rem 0 1rem;}
.kpi-card {background:#fff; border:1px solid #e2e8f0; border-radius:10px; padding:.9rem 1.1rem;
           box-shadow: 0 1px 2px rgba(15,23,42,.04), 0 2px 8px rgba(15,23,42,.06);}
.kpi-flat {box-shadow:none; background:#f8fafc;}
.kpi-label {color:#64748b; font-size:.85rem; margin-bottom:.2rem;}
.kpi-value {font-size:1.6rem; font-weight:600; color:#1e293b; line-height:1.25; overflow-wrap:anywhere;}
.seg-rfm {margin:.5rem 0; font-size:.95rem;}
.seg-desc {font-size:.9rem; margin-bottom:.5rem;}
.filter-sum {background:#eef4fc; border:1px solid #cfe0f7; color:#1e3a5f; border-radius:8px;
             padding:.45rem .8rem; font-size:.88rem; margin:.25rem 0 .75rem;}
.sim-badge {display:inline-block; background:#fff4d6; color:#7a5200; border:1px solid #f0d58a; border-radius:6px;
            padding:.15rem .6rem; font-size:.85rem; font-weight:600; margin:.25rem 0 .5rem;}
.kind-badge {display:inline-block; background:#eef2f7; color:#334155; border-radius:6px; padding:.1rem .5rem;
             font-size:.78rem; margin-right:.4rem;}
.term-grid {display:grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap:.75rem; margin-bottom:.75rem;}
.term {background:#f8fafc; border:1px solid #e2e8f0; border-radius:8px; padding:.55rem .8rem; font-size:.85rem; color:#334155;}
.term b {color:#1e293b;}
.kpi-main {border-left:4px solid #2a78d6;}
</style>""", unsafe_allow_html=True)

# --------------------------------------------------------------------------- đăng ký / đăng nhập
def man_hinh_xac_thuc():
    _, giua, _ = st.columns([1, 1.2, 1])
    with giua:
        st.markdown("<div style='height:3rem'></div>", unsafe_allow_html=True)
        st.title("📊 CRM phân khúc khách hàng")
        st.caption("Công cụ lập chiến dịch cho bộ phận Marketing. Hãy đăng nhập để sử dụng; chưa có tài khoản thì đăng ký.")
        che_do = st.session_state.setdefault("che_do", "dang_nhap")
        with st.container(border=True, key="card_xac_thuc"):
            if che_do == "dang_nhap":
                st.subheader("Đăng nhập")
                if st.session_state.get("vua_dang_ky"):
                    st.success(st.session_state.pop("vua_dang_ky"))
                with st.form("f_dang_nhap", border=False):
                    ten = st.text_input("Tên đăng nhập", value=st.session_state.get("ten_moi", ""))
                    mk = st.text_input("Mật khẩu", type="password")
                    gui = st.form_submit_button("Đăng nhập", type="primary", width="stretch")
                if gui:
                    ho_ten, tb = dang_nhap(ten, mk)
                    if ho_ten:
                        st.session_state["nguoi_dung"] = ho_ten
                        st.session_state.pop("ten_moi", None)
                        st.rerun()
                    st.error(tb)
                if st.button("Chưa có tài khoản? Đăng ký", type="tertiary"):
                    st.session_state["che_do"] = "dang_ky"
                    st.rerun()
            else:
                st.subheader("Đăng ký tài khoản")
                with st.form("f_dang_ky", border=False):
                    ho_ten = st.text_input("Họ tên")
                    ten = st.text_input("Tên đăng nhập", help="3 đến 40 ký tự: chữ thường không dấu, số, và . _ @ -")
                    mk = st.text_input("Mật khẩu", type="password", help="Ít nhất 8 ký tự")
                    mk2 = st.text_input("Nhập lại mật khẩu", type="password")
                    gui = st.form_submit_button("Đăng ký", type="primary", width="stretch")
                if gui:
                    ok, tb = dang_ky(ten, ho_ten, mk, mk2)
                    if ok:
                        st.session_state.update(che_do="dang_nhap", vua_dang_ky=tb, ten_moi=ten.strip().lower())
                        st.rerun()
                    st.error(tb)
                if st.button("Đã có tài khoản? Đăng nhập", type="tertiary"):
                    st.session_state["che_do"] = "dang_nhap"
                    st.rerun()


if not st.session_state.get("nguoi_dung"):
    man_hinh_xac_thuc()
    st.stop()

# 5 màu nhận diện phân khúc (palette phân loại đã kiểm tra mù màu); chỉ dùng cho phân khúc
MAU = {"S1": "#2a78d6", "S2": "#7c5cd6", "S3": "#0e9bb0", "S4": "#8a6a45", "S5": "#64748b"}  # khác hẳn đỏ/vàng/xanh của mức nguy cơ
CHAM = {"S1": "🔵", "S2": "🟣", "S3": "🟦", "S4": "🟤", "S5": "⚫"}


_DEM = [0]


def the():
    """Khóa duy nhất cho mỗi thẻ (container có viền) để CSS tô nền trắng + bóng đổ."""
    _DEM[0] += 1
    return f"card_{_DEM[0]}"


# --------------------------------------------------------------------------- dữ liệu
def tim_goc() -> Path:
    here = Path(__file__).resolve()
    for p in [here.parent, *here.parents]:
        if (p / "Du_lieu" / "Phan_khuc_khach_hang.csv").exists():
            return p
    st.error("Không tìm thấy Du_lieu/Phan_khuc_khach_hang.csv. Hãy chạy notebook 5_So_sanh_va_Phan_khuc.ipynb "
             "và giữ nguyên cấu trúc thư mục bộ nộp.")
    st.stop()


DU_LIEU = tim_goc() / "Du_lieu"


st.sidebar.markdown(f"Xin chào, **{st.session_state['nguoi_dung']}**")
if st.sidebar.button("Đăng xuất", width="stretch"):
    for k in ("nguoi_dung", "mo_phong"):
        st.session_state.pop(k, None)
    st.rerun()
st.sidebar.markdown("### 📊 CRM Phân khúc")
st.sidebar.markdown("<span class='muted'>Công cụ lập chiến dịch cho bộ phận Marketing</span>",
                    unsafe_allow_html=True)
BO = st.sidebar.selectbox("Bộ dữ liệu", ["UCI Online Retail", "H&M Fashion (mẫu 10%)"], key="bo_du_lieu",
                          help="UCI: bán sỉ/lẻ tại Anh, 4.338 khách. H&M: bán lẻ thời trang, mẫu 10% (135.784 khách, mã đã ẩn danh).")
DS = "HM" if BO.startswith("H&M") else "UCI"
st.sidebar.caption("Phiên bản v6")

CFG = {
    "UCI": dict(n=4338, n_txt="4.338", khoang="01/12/2010 đến 09/12/2011", moc="09/12/2011", moc_rec="10/12/2011", dv="£",
                has_qg=True, don="hóa đơn", mon="mã sản phẩm", thang_txt="12/2010 đến 12/2011", ngay_bd=date(2011, 12, 10),
                moc_kt="4 mốc thời gian năm 2011"),
    "HM": dict(n=135784, n_txt="135.784", khoang="20/09/2018 đến 22/09/2020", moc="22/09/2020", moc_rec="23/09/2020", dv="đv",
               has_qg=False, don="lượt mua", mon="món", thang_txt="09/2018 đến 09/2020", ngay_bd=date(2020, 9, 23),
               moc_kt="4 mốc thời gian từ tháng 3 đến tháng 6/2020"),
}[DS]
DV = CFG["dv"]
HAS_QG = CFG["has_qg"]
CID_T = "Q" if DS == "UCI" else "N"
GIOI_HAN_BANG = 5000   # số dòng tối đa hiển thị trong bảng; file xuất luôn đủ toàn bộ danh sách


def U(x):
    """Đổi ký hiệu tiền theo bộ dữ liệu: £ (UCI) hoặc đv (H&M, giá đã chuẩn hóa)."""
    return x.replace("£", DV)

@st.cache_data
def doc_du_lieu(ds):
    if ds == "HM":
        kh = pd.read_csv(DU_LIEU / "HM_app_khach.csv", parse_dates=["NgayMuaDau", "NgayMuaCuoi"])
        kh["UuTien"] = kh["UuTien"].fillna("")
        kh["NhanPhanKhuc"] = [f"{CHAM[m]} {m} · {t}" for m, t in zip(kh.MaPhanKhuc, kh.PhanKhuc)]
        kh["Monetary"] = kh["Monetary"].round(2)
        kh["HangChiTieu"] = (kh["Monetary"].rank(pct=True) * 100).round(0)
        return kh, pd.read_csv(DU_LIEU / "HM_app_phan_khuc_chien_luoc.csv"), pd.read_csv(DU_LIEU / "HM_app_doanh_thu_thang.csv")
    kh = pd.read_csv(DU_LIEU / "Phan_khuc_khach_hang.csv", parse_dates=["NgayMuaDau", "NgayMuaCuoi"])
    kh = kh.merge(pd.read_csv(DU_LIEU / "UCI_chu_ky_mua.csv"), on="CustomerID", how="left")
    kh["UuTien"] = kh["UuTien"].fillna("")
    kh["NhanPhanKhuc"] = [f"{CHAM[m]} {m} · {t}" for m, t in zip(kh.MaPhanKhuc, kh.PhanKhuc)]
    kh["Monetary"] = kh["Monetary"].round(2)
    kh["HangChiTieu"] = (kh["Monetary"].rank(pct=True) * 100).round(0)
    pk = pd.read_csv(DU_LIEU / "Phan_khuc_chien_luoc.csv")
    # Diễn đạt cho người dùng nghiệp vụ (không dùng thuật ngữ kỹ thuật)
    for cot in ["DienGiai", "ChienLuoc"]:
        pk[cot] = (pk[cot].str.replace("tổng Monetary", "tổng doanh thu", regex=False)
                   .str.replace("mốc tham chiếu", "ngày 10/12/2011", regex=False)
                   .str.replace(" (AGNES)", "", regex=False)
                   .str.replace("trung vị", "điển hình", regex=False)
                   .str.replace("(Recency ≤ 21 ngày)", "(không quá 21 ngày)", regex=False))
    thang = pd.read_csv(DU_LIEU / "Doanh_thu_theo_thang.csv")
    return kh, pk, thang


kh, pk, thang = doc_du_lieu(DS)
assert len(kh) == CFG["n"]
TEN_PK = dict(zip(pk.MaPhanKhuc, pk.PhanKhuc))
THU_TU = list(pk.MaPhanKhuc)
SCALE = alt.Scale(domain=[f"{m} · {TEN_PK[m]}" for m in THU_TU], range=[MAU[m] for m in THU_TU])


def tien(x, so_le=0):
    dau = "−" if x < 0 and round(abs(x), so_le) > 0 else ""
    v = f"{abs(x):,.{so_le}f}".replace(",", "#").replace(".", ",").replace("#", ".")
    return dau + ("£" + v if DV == "£" else v + " " + DV)


def so(x, so_le=0):
    return f"{x:,.{so_le}f}".replace(",", "#").replace(".", ",").replace("#", ".")


def the_kpi(ds, the_trang=True, noi_bat=False):
    """Lưới thẻ KPI tự xuống dòng theo độ rộng màn hình (không cắt chữ). ds: [(nhãn, giá trị, chú thích)]."""
    cls = "kpi-card" if the_trang else "kpi-card kpi-flat"
    html = "".join(f"<div class='{cls}{' kpi-main' if noi_bat and i == 0 else ''}'><div class='kpi-label'>{n}</div><div class='kpi-value'>{v}</div>"
                   + (f"<div class='muted'>{c}</div>" if c else "") + "</div>" for i, (n, v, c) in enumerate(ds))
    st.markdown(f"<div class='kpi-grid'>{html}</div>", unsafe_allow_html=True)


# --------------------------------------------------------------------------- màn hình 1
def man_hinh_tong_quan():
    st.title("Tổng quan kinh doanh")
    st.caption(f"Số liệu bán hàng từ {CFG['khoang']} của {CFG['n_txt']} khách hàng." + (
        "" if DS == "UCI" else " Đây là mẫu 10% khách H&M, mã khách đã ẩn danh; giá đã được chuẩn hóa nên đơn vị là “đv”, không phải tiền thật."))

    tong = kh["Monetary"].sum()
    s1 = kh.loc[kh.MaPhanKhuc == "S1", "Monetary"].sum()
    the_kpi([
        ("Tổng doanh thu", tien(tong), f"Tổng chi tiêu của {CFG['n_txt']} khách"),
        ("Khách hàng", so(len(kh)), f"{so(kh.Frequency.sum())} {CFG['don']}"),
        ("Giá trị đơn trung bình", tien(tong / kh.Frequency.sum(), 2), f"Doanh thu chia cho số {CFG['don']}"),
        ("Doanh thu nhóm Giá trị cao", f"{so(s1 / tong * 100, 1)}%",
         f"chỉ {so((kh.MaPhanKhuc == 'S1').mean() * 100, 1)}% số khách"),
    ])

    st.subheader("Nên làm gì trước")
    vip = kh[kh.UuTien == "VIP"]
    tk = kh[kh.UuTien == "Ưu tiên tái kích hoạt"]
    tn = kh[kh.UuTien == "Tiềm năng lên Giá trị cao"]
    c = st.columns(3)
    for col, ma, tieu_de, df, mo_ta in [
        (c[0], "S1", "Giữ chân khách VIP", vip,
         f"{so(len(vip))} khách tạo {so(vip.Monetary.sum() / tong * 100, 1)}% doanh thu. "
         "Mất một khách nhóm này ảnh hưởng doanh thu nhiều nhất."),
        (c[1], "S5", "Kéo lại khách từng chi tiêu khá", tk,
         f"{so(len(tk))} khách đã lâu không mua (trung bình {so(tk.Recency.mean())} ngày), "
         f"trước đây đã chi tổng cộng {tien(tk.Monetary.sum())}."),
        (c[2], "S2", "Phát triển khách tiềm năng", tn,
         f"{so(len(tn))} khách mua thường xuyên, chi tiêu trung bình {tien(tn.Monetary.mean())}, "
         "gần lên được nhóm Giá trị cao."),
    ]:
        with col.container(border=True, key=the()):
            st.markdown(f"<span class='seg-dot' style='background:{MAU[ma]}'></span>"
                        f"<b>{tieu_de}</b>", unsafe_allow_html=True)
            st.write(mo_ta)
            st.markdown(f"<span class='muted'>Xem danh sách: vào Lập chiến dịch, chọn nhóm ưu tiên “{df.UuTien.iloc[0]}”</span>",
                        unsafe_allow_html=True)

    trai = phai = st  # xếp dọc: biểu đồ luôn đủ rộng, không bị che chữ trên màn hình nhỏ
    with trai.container(border=True, key=the()):
        st.subheader("Doanh thu theo tháng")
        st.caption(U(f"Tổng doanh thu mỗi tháng (£), {CFG['thang_txt']}."))
        t = thang.copy()
        t["Thang"] = pd.to_datetime(t["Thang"])
        if DS == "UCI":
            t["GhiChu"] = ["Chỉ có số liệu đến 09/12" if x.month == 12 and x.year == 2011 else "" for x in t["Thang"]]
        else:
            t["GhiChu"] = ["Tháng chưa đủ ngày (dữ liệu từ 20/09/2018)" if x == t.Thang.min() else
                           "Tháng chưa đủ ngày (dữ liệu đến 22/09/2020)" if x == t.Thang.max() else "" for x in t["Thang"]]
        base = alt.Chart(t).encode(x=alt.X("Thang:T", title=None, axis=alt.Axis(format="%m/%Y", labelAngle=0)))
        line = base.mark_line(color="#2a78d6", strokeWidth=2).encode(
            y=alt.Y("DoanhThu:Q", title=U("Doanh thu (£)"), axis=alt.Axis(format="~s")))
        pts = base.mark_point(filled=True, size=60, color="#2a78d6").encode(
            y="DoanhThu:Q",
            tooltip=[alt.Tooltip("Thang:T", title="Tháng", format="%m/%Y"),
                     alt.Tooltip("DoanhThu:Q", title="Doanh thu", format=",.0f"),
                     alt.Tooltip("SoHoaDon:Q", title="Số hóa đơn"),
                     alt.Tooltip("SoKhachMua:Q", title="Số khách mua"),
                     alt.Tooltip("GhiChu:N", title="Ghi chú")])
        st.altair_chart((line + pts).properties(height=280, background="white"), width="stretch")
        if DS == "UCI":
            st.markdown("<span class='muted'>Doanh thu tăng mạnh từ tháng 9 và cao nhất vào tháng 11, đúng mùa mua sắm "
                        "cuối năm, nên chuẩn bị chiến dịch từ trước tháng 9. Tháng 12/2011 thấp chỉ vì mới có số liệu "
                        "đến ngày 09/12, không phải doanh thu giảm.</span>",
                        unsafe_allow_html=True)
        else:
            tt = thang.iloc[1:-1]   # bỏ hai tháng đầu và cuối vì chưa đủ ngày
            dinh, day = tt.loc[tt.DoanhThu.idxmax()], tt.loc[tt.DoanhThu.idxmin()]
            st.markdown(f"<span class='muted'>Trong các tháng đủ ngày, doanh thu cao nhất vào tháng {pd.Timestamp(dinh.Thang):%m/%Y} "
                        f"({so(dinh.DoanhThu)} đv) và thấp nhất vào tháng {pd.Timestamp(day.Thang):%m/%Y} ({so(day.DoanhThu)} đv). "
                        "Hai tháng đầu và cuối thấp vì chưa đủ ngày, không phải doanh thu giảm.</span>", unsafe_allow_html=True)

    with phai.container(border=True, key=the()):
        st.subheader("Khách hàng và doanh thu theo phân khúc")
        st.caption(f"Tỷ lệ % trên {CFG['n_txt']} khách và trên tổng doanh thu {CFG['khoang']}. Cột xanh dài hơn cột xám nghĩa là nhóm đóng góp nhiều hơn tỷ lệ số khách.")
        d = pd.concat([
            pd.DataFrame({"PK": [f"{m} · {t}" for m, t in zip(pk.MaPhanKhuc, pk.PhanKhuc)],
                          "ChiSo": "% khách hàng", "GiaTri": pk["TyLe_KH_%"]}),
            pd.DataFrame({"PK": [f"{m} · {t}" for m, t in zip(pk.MaPhanKhuc, pk.PhanKhuc)],
                          "ChiSo": "% doanh thu", "GiaTri": pk["TyTrong_Monetary_%"]})])
        ch = alt.Chart(d).mark_bar(cornerRadiusEnd=4, height=14).encode(
            x=alt.X("GiaTri:Q", title="%", scale=alt.Scale(domain=[0, 60])),
            y=alt.Y("PK:N", title=None, sort=None, axis=alt.Axis(labelLimit=220)),
            yOffset=alt.YOffset("ChiSo:N", sort=["% khách hàng", "% doanh thu"]),
            color=alt.Color("ChiSo:N", scale=alt.Scale(domain=["% khách hàng", "% doanh thu"],
                                                       range=["#94a3b8", "#2a78d6"]),
                            legend=alt.Legend(title=None, orient="bottom", direction="vertical", labelLimit=0)),
            tooltip=[alt.Tooltip("PK:N", title="Phân khúc"), alt.Tooltip("ChiSo:N", title="Chỉ số"),
                     alt.Tooltip("GiaTri:Q", title="Giá trị (%)", format=".2f")])
        st.altair_chart(ch.properties(height=330, background="white"), width="stretch")



# --------------------------------------------------------------------------- màn hình 2
def man_hinh_phan_khuc():
    st.title("Phân tích phân khúc")
    st.caption("Khách hàng được chia thành 5 nhóm theo hành vi mua: lần mua gần nhất cách đây bao lâu (R), "
               "mua bao nhiêu đơn (F) và đã chi tiêu bao nhiêu (M).")

    the_html = []
    for _, r in pk.iterrows():
        the_html.append(
            f"<div class='seg-card' style='border-top:4px solid {MAU[r.MaPhanKhuc]}'>"
            f"<div class='seg-title'><span class='seg-dot' style='background:{MAU[r.MaPhanKhuc]}'></span>"
            f"{r.MaPhanKhuc} · {r.PhanKhuc}</div>"
            f"<div><span class='tag'>{so(r.SoKhachHang)} KH · {so(r['TyLe_KH_%'], 1)}%</span>"
            f"<span class='tag'>{so(r['TyTrong_Monetary_%'], 1)}% doanh thu</span></div>"
            f"<div class='seg-rfm'><b>R</b> {so(r.Recency_TV)} ngày · <b>F</b> {so(r.Frequency_TV)} đơn · "
            f"<b>M</b> {tien(r.Monetary_TV)} <span class='muted'>(khách điển hình)</span></div>"
            f"<div class='seg-desc'>{r.DienGiai}</div>"
            f"<div class='muted'><b>Hành động:</b> {r.ChienLuoc}</div></div>")
    st.markdown("<div class='seg-grid'>" + "".join(the_html) + "</div>", unsafe_allow_html=True)

    d = (kh if len(kh) <= GIOI_HAN_BANG else kh.sample(GIOI_HAN_BANG, random_state=0)).copy()
    d["PK"] = d.MaPhanKhuc + " · " + d.PhanKhuc
    trai = phai = st  # xếp dọc: biểu đồ luôn đủ rộng, không bị che chữ trên màn hình nhỏ
    with trai.container(border=True, key=the()):
        st.subheader("Bản đồ khách hàng: lần mua gần nhất và tổng chi tiêu")
        st.caption((f"{CFG['n_txt']} khách" if len(kh) <= GIOI_HAN_BANG else f"Mẫu ngẫu nhiên {so(GIOI_HAN_BANG)} trong {CFG['n_txt']} khách")
                   + f", tính đến ngày {CFG['moc']}. Trục tung theo thang logarit nên mỗi vạch cao hơn là gấp nhiều lần.")
        sc = alt.Chart(d).mark_circle(size=16, opacity=.6).encode(
            x=alt.X("Recency:Q", title="Số ngày từ lần mua gần nhất"),
            y=alt.Y("Monetary:Q", title=U("Tổng chi tiêu (£)"), scale=alt.Scale(type="log"),
                    axis=alt.Axis(format="~s")),
            color=alt.Color("PK:N", scale=SCALE, legend=alt.Legend(title=None, orient="bottom", columns=2, labelLimit=0, columnPadding=24)),
            tooltip=[alt.Tooltip(f"CustomerID:{CID_T}", title="Mã khách"), alt.Tooltip("PK:N", title="Phân khúc"),
                     alt.Tooltip("Recency:Q", title="Số ngày chưa mua"), alt.Tooltip("Frequency:Q", title="Số đơn"),
                     alt.Tooltip("Monetary:Q", title=U("Tổng chi tiêu (£)"), format=",.2f")])
        st.altair_chart(sc.properties(height=380, background="white"), width="stretch")
        st.markdown("<span class='muted'>Mỗi chấm là một khách. Càng sang phải là càng lâu chưa mua, càng lên cao là "
                    "chi tiêu càng nhiều. Nhóm Lâu chưa quay lại nằm hẳn bên phải; nhóm Giá trị cao "
                    "ở góc trên bên trái.</span>", unsafe_allow_html=True)
    with phai.container(border=True, key=the()):
        st.subheader("So sánh các nhóm (khách điển hình)")
        st.caption("R = số ngày từ lần mua gần nhất, F = số đơn, M = tổng chi tiêu. Chọn chỉ số để so sánh.")
        TEN_CS = {"Số ngày chưa mua": "Recency", "Số đơn": "Frequency", U("Tổng chi tiêu (£)"): "Monetary"}
        ten_cs = st.segmented_control("Chỉ số", list(TEN_CS), default=U("Tổng chi tiêu (£)"),
                                      label_visibility="collapsed") or U("Tổng chi tiêu (£)")
        chi = TEN_CS[ten_cs]
        p = pk.assign(PK=pk.MaPhanKhuc + " · " + pk.PhanKhuc)
        bar = alt.Chart(p).mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X(f"{chi}_TV:Q", title=ten_cs),
            y=alt.Y("PK:N", title=None, sort=None, axis=alt.Axis(labelLimit=220)),
            color=alt.Color("PK:N", scale=SCALE, legend=None),
            tooltip=[alt.Tooltip("PK:N", title="Phân khúc"), alt.Tooltip(f"{chi}_TV:Q", title="Khách điển hình"),
                     alt.Tooltip(f"{chi}_TB:Q", title="Trung bình nhóm", format=",.1f")])
        txt = bar.mark_text(align="left", dx=4, color="#334155").encode(text=alt.Text(f"{chi}_TV:Q", format=".0f"))
        st.altair_chart((bar + txt).properties(height=300, background="white"), width="stretch")
        st.markdown({"Recency": "<span class='muted'>Càng thấp càng tốt: khách vừa mua gần đây, dễ mua tiếp.</span>",
                     "Frequency": "<span class='muted'>Càng cao, khách càng gắn bó với cửa hàng.</span>",
                     "Monetary": "<span class='muted'>Càng cao, khách mang lại càng nhiều doanh thu.</span>"}[chi]
                    + "<br><span class='muted'>Khách điển hình: giá trị ở giữa nhóm, không bị kéo lệch bởi "
                    "vài khách mua rất lớn.</span>",
                    unsafe_allow_html=True)

    with st.expander("Các nhóm được chia như thế nào?"):
        if DS == "UCI":
            nhan_ut = ("    - **VIP:** 78 khách chi tiêu lớn nhất, nằm trong nhóm Giá trị cao.\n"
                       "    - **Tiềm năng lên Giá trị cao:** khách mua thường xuyên, chi tiêu gần mức nhóm Giá trị cao.\n"
                       "    - **Ưu tiên tái kích hoạt:** khách lâu chưa quay lại nhưng trước đây chi tiêu khá.\n")
        else:
            nhan_ut = ("    - **VIP:** 10% khách chi tiêu nhiều nhất trong nhóm Giá trị cao.\n"
                       "    - **Tiềm năng lên Giá trị cao:** 25% khách chi tiêu nhiều nhất trong nhóm Mua thường xuyên.\n"
                       "    - **Ưu tiên tái kích hoạt:** 25% khách chi tiêu nhiều nhất trong nhóm Lâu chưa quay lại.\n")
        st.markdown(
            "- Hệ thống tự gom những khách có hành vi mua giống nhau (R, F, M) vào cùng một nhóm, "
            "dựa trên toàn bộ lịch sử giao dịch (thuật toán phân cụm K-Means).\n"
            "- **Nhãn ưu tiên** đánh dấu những khách nổi bật trong nhóm, cần chăm sóc trước:\n" + nhan_ut +
            "- Phân nhóm chỉ dựa trên hành vi mua; dữ liệu không có tuổi, giới tính hay thu nhập của khách.")
        hm = doc_hm()
        if hm and DS == "UCI":
            st.markdown(f"- Chạy lại trên bộ dữ liệu H&M (mẫu {so(hm[0]['_meta']['n_cust'])} khách, 2018 đến 2020), K-Means vẫn hơn AGNES "
                        f"và các nhóm ổn định (ARI trung bình {so(hm[1]['ari_km'][0], 3)}). Chọn bộ dữ liệu H&M ở thanh bên để xem các nhóm này.")
        elif hm:
            st.markdown(f"- Bộ H&M có {so(hm[0]['_meta']['n_cust'])} khách. K-Means hơn AGNES (Silhouette {so(hm[1]['KMeans']['Sil'], 2)} so với "
                        f"{so(hm[1]['AGNES']['Sil'], 2)} trên mẫu 5.000 khách) và các nhóm ổn định khi chạy lại (ARI trung bình {so(hm[1]['ari_km'][0], 3)}).\n"
                        "- Dữ liệu H&M chỉ có mã khách đã ẩn danh, ngày mua và giá đã chuẩn hóa: không có quốc gia hay tên sản phẩm, "
                        "nên tên nhóm đặt theo hành vi mua.")


# --------------------------------------------------------------------------- tiện ích dùng chung
MUC_TRE = {"Tất cả": None, "Chưa tới chu kỳ mua (dưới 1 lần)": (0, 1), "Vừa quá chu kỳ (1 đến 2 lần)": (1, 2),
           "Trễ nhiều (trên 2 lần chu kỳ)": (2, 1e9)}
TRE_MAC_DINH = "Tất cả"
MUC_TRE_GT = ("Chu kỳ mua = số ngày trung bình giữa hai lần mua của chính khách đó; mức trễ = số ngày chưa mua chia cho chu kỳ. "
              "Khách mới mua 1 lần chưa có chu kỳ nên bị loại khi chọn một mức cụ thể. Đây chỉ là bộ lọc để xem, chưa được kiểm chứng bằng chiến dịch.")
CID_COL = (st.column_config.NumberColumn("CustomerID", format="%d", width="small") if DS == "UCI"
           else st.column_config.TextColumn("Mã khách", width="small"))


def loc_tre(df, lua_chon):
    kc_ = MUC_TRE[lua_chon]
    return df if kc_ is None else df[df.DoTre.ge(kc_[0]) & df.DoTre.lt(kc_[1])]


def ma_kh(x):
    return str(int(x)) if DS == "UCI" else str(x)[:12] + "…"


def _xlsx_bytes(df):
    bo = BytesIO()
    with pd.ExcelWriter(bo, engine="openpyxl") as w:
        df.to_excel(w, index=False, sheet_name="Danh sach")
    return bo.getvalue()


# --------------------------------------------------------------------------- màn hình 3
MUC_TIEU = {
    "Tự chọn": [],
    "Giữ chân khách giá trị cao": ["S1"],
    "Phát triển khách mua thường xuyên": ["S2"],
    "Kích hoạt mua lần tiếp theo": ["S3", "S4"],
    "Tái kích hoạt khách lâu chưa quay lại": ["S5"],
}


def man_hinh_chien_dich():
    st.title("Lập chiến dịch")
    st.caption("Chọn mục tiêu → lọc khách mục tiêu → kiểm tra danh sách → xuất file để triển khai "
               "(email, tin nhắn, gọi điện)")

    with st.container(border=True, key=the()):
        # 2 cột mỗi hàng để nhãn và lựa chọn không bị cắt chữ trên màn hình nhỏ
        c = st.columns(2)
        muc_tieu = c[0].selectbox("Mục tiêu chiến dịch", list(MUC_TIEU), index=4)
        chon_pk = c[1].multiselect("Phân khúc", THU_TU, default=MUC_TIEU[muc_tieu] or THU_TU,
                                   format_func=lambda m: f"{CHAM[m]} {m} · {TEN_PK[m]}", key=f"pk_{muc_tieu}")
        c = st.columns(2)
        ds_ut = ["VIP", "Tiềm năng lên Giá trị cao", "Ưu tiên tái kích hoạt"]
        chon_ut = c[0].multiselect("Nhóm ưu tiên", ds_ut, key=f"ut_{muc_tieu}", placeholder="Tất cả nhóm")
        if HAS_QG:
            qg = c[1].multiselect("Quốc gia", kh.QuocGia.value_counts().index.tolist(), placeholder="Tất cả quốc gia")
        else:
            qg = []
            muc_tre = c[1].selectbox("Mức trễ so với chu kỳ mua", list(MUC_TRE), help=MUC_TRE_GT, key="tre_cd")
        c = st.columns(2)
        r_min, r_max = c[0].slider("Số ngày chưa mua", 1, int(kh.Recency.max()), (1, int(kh.Recency.max())))
        cc = c[1].columns(2)
        m_min = cc[0].number_input(U("Chi tiêu tối thiểu (£)"), min_value=0, value=0, step=100)
        f_min = cc[1].number_input("Số đơn tối thiểu", min_value=1, value=1, step=1)
        if HAS_QG:
            c = st.columns(2)
            muc_tre = c[0].selectbox("Mức trễ so với chu kỳ mua", list(MUC_TRE), help=MUC_TRE_GT, key="tre_cd")
            tim = c[1].text_input("Tìm mã khách", placeholder="Ví dụ: 12347")
        else:
            tim = st.text_input("Tìm mã khách", placeholder="Ví dụ: 00006413d857")

    d = kh[kh.MaPhanKhuc.isin(chon_pk) & kh.Recency.between(r_min, r_max)
           & (kh.Monetary >= m_min) & (kh.Frequency >= f_min)]
    if chon_ut:
        d = d[d.UuTien.isin(chon_ut)]
    if qg:
        d = d[d.QuocGia.isin(qg)]
    d = loc_tre(d, muc_tre)
    if tim.strip():
        if DS == "UCI" and not tim.strip().isdigit():
            st.warning("CustomerID là số nguyên, ví dụ 12347.")
        else:
            d = d[d.CustomerID == int(tim.strip())] if DS == "UCI" else d[d.CustomerID.str.startswith(tim.strip().lower())]
            if d.empty:
                trong_tap = (kh.CustomerID.eq(int(tim.strip())).any() if DS == "UCI" else kh.CustomerID.str.startswith(tim.strip().lower()).any())
                st.info("Khách này không thỏa bộ lọc hiện tại." if trong_tap else
                        f"Không có mã khách {tim.strip()} trong {CFG['n_txt']} khách hàng" +
                        (" (có thể đã bị loại khi làm sạch dữ liệu)." if DS == "UCI" else "."))
    d = d.sort_values("Monetary", ascending=False)

    loc = [f"Mục tiêu: {muc_tieu}", f"Phân khúc: {', '.join(chon_pk) if chon_pk else 'chưa chọn'}"]
    if chon_ut:
        loc.append("Nhóm ưu tiên: " + ", ".join(chon_ut))
    if qg:
        loc.append("Quốc gia: " + ", ".join(qg))
    if (r_min, r_max) != (1, int(kh.Recency.max())):
        loc.append(f"Chưa mua {r_min} đến {r_max} ngày")
    if muc_tre != TRE_MAC_DINH:
        loc.append(f"Trễ chu kỳ: {muc_tre}")
    if m_min:
        loc.append(f"Chi tiêu từ {tien(m_min)}")
    if f_min > 1:
        loc.append(f"Từ {f_min} đơn")
    st.markdown(f"<div class='filter-sum'><b>{so(len(d))}</b> / {so(len(kh))} khách khớp bộ lọc · " + " · ".join(loc) + "</div>",
                unsafe_allow_html=True)
    if d.empty:
        st.warning("Không có khách nào khớp bộ lọc. Hãy chọn thêm phân khúc, bỏ lọc nhóm ưu tiên hoặc quốc gia, "
                   "hạ mức chi tiêu hoặc số đơn tối thiểu, hoặc mở rộng khoảng số ngày chưa mua.")
        return

    the_kpi([
        ("Khách trong danh sách", so(len(d)), ""),
        ("Tổng chi tiêu trước đây", tien(d.Monetary.sum()) if len(d) else "—", ""),
        ("Số ngày chưa mua (điển hình)", f"{so(d.Recency.median())} ngày" if len(d) else "—", ""),
    ])

    xuat = d[[c for c in ["CustomerID", "MaPhanKhuc", "PhanKhuc", "UuTien", "QuocGia", "Recency", "ChuKyMua", "DoTre", "Frequency", "Monetary",
              "GiaTriDonTB", "NgayMuaCuoi", "HanhDongDeXuat"] if c in d.columns]].rename(columns={
        "ChuKyMua": "Chu kỳ mua (ngày)", "DoTre": "Mức trễ (lần chu kỳ)", "CustomerID": "Mã khách",
        "MaPhanKhuc": "Mã phân khúc", "PhanKhuc": "Phân khúc", "UuTien": "Nhóm ưu tiên", "QuocGia": "Quốc gia",
        "Recency": "Số ngày chưa mua", "Frequency": "Số đơn", "Monetary": U("Tổng chi tiêu (£)"),
        "GiaTriDonTB": U("Giá trị đơn TB (£)"), "NgayMuaCuoi": "Mua gần nhất", "HanhDongDeXuat": "Hành động đề xuất"})
    xuat.insert(0, "Mục tiêu chiến dịch", muc_tieu)
    ten = f"Chien_dich_{date.today():%Y%m%d}_{len(d)}KH"
    c = st.columns([1, 1, 3])
    c[2].markdown(f"<span class='muted'>Xuất đúng {so(len(d))} khách đang lọc, kèm mục tiêu chiến dịch.</span>", unsafe_allow_html=True)
    c[0].download_button("⬇ Xuất CSV", lambda: xuat.to_csv(index=False).encode("utf-8-sig"), f"{ten}.csv",
                         "text/csv", disabled=d.empty, width="stretch", key="csv_cd")
    c[1].download_button("⬇ Xuất Excel", lambda: _xlsx_bytes(xuat), f"{ten}.xlsx",
                         "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                         disabled=d.empty, width="stretch", key="xl_cd")

    cot = [c for c in ["CustomerID", "NhanPhanKhuc", "UuTien", "QuocGia", "Recency", "ChuKyMua", "DoTre", "Frequency", "Monetary",
           "GiaTriDonTB", "HangChiTieu", "NgayMuaCuoi", "HanhDongDeXuat"] if c in d.columns]
    with st.container(border=True, key=the()):
        dv_bang = d.head(GIOI_HAN_BANG)
        if len(d) > len(dv_bang):
            st.caption(f"Bảng hiển thị {so(len(dv_bang))} khách đầu tiên theo thứ tự chi tiêu; file xuất có đủ {so(len(d))} khách.")
        sel = st.dataframe(
            dv_bang[cot], hide_index=True, width="stretch", height=430,
            on_select="rerun", selection_mode="single-row", key=f"bang_kh_{DS}",
            column_config={
                "CustomerID": CID_COL,
                "ChuKyMua": st.column_config.NumberColumn("Chu kỳ mua", format="%.0f ngày", width="small", help="Số ngày trung bình giữa hai lần mua của khách; trống nếu mới mua 1 lần"),
                "DoTre": st.column_config.NumberColumn("Mức trễ", format="%.1f lần", width="small", help="Số ngày chưa mua chia cho chu kỳ mua. Trên 1 nghĩa là khách đã quá chu kỳ mua thường lệ"),
                "NhanPhanKhuc": st.column_config.TextColumn("Phân khúc", width="medium"),
                "UuTien": st.column_config.TextColumn("Nhóm ưu tiên"),
                "QuocGia": st.column_config.TextColumn("Quốc gia"),
                "Recency": st.column_config.NumberColumn("Chưa mua", format="%d ngày", width="small", help=f"Số ngày từ lần mua gần nhất đến {CFG['moc_rec']}"),
                "Frequency": st.column_config.NumberColumn("Số đơn", format="%d", width="small"),
                "Monetary": st.column_config.NumberColumn(U("Tổng chi tiêu (£)"), format="accounting"),
                "GiaTriDonTB": st.column_config.NumberColumn(U("Giá trị đơn TB (£)"), format="accounting"),
                "HangChiTieu": st.column_config.ProgressColumn(
                    "Hạng chi tiêu", help="Phần trăm khách có tổng chi tiêu thấp hơn hoặc bằng khách này",
                    min_value=0, max_value=100, format="%d%%"),
                "NgayMuaCuoi": st.column_config.DatetimeColumn("Mua gần nhất", format="DD/MM/YYYY"),
                "HanhDongDeXuat": st.column_config.TextColumn("Hành động đề xuất", width="large"),
            })
        st.markdown("<span class='muted'>Bấm vào ô đầu dòng để xem hồ sơ khách.</span>", unsafe_allow_html=True)

    hang = sel.selection.rows if sel and sel.selection else []
    if hang and hang[0] < len(dv_bang):
        r = dv_bang.iloc[hang[0]]
        p = pk[pk.MaPhanKhuc == r.MaPhanKhuc].iloc[0]
        with st.container(border=True, key=the()):
            st.markdown(f"<span class='seg-dot' style='background:{MAU[r.MaPhanKhuc]}'></span>"
                        f"<b>Khách {ma_kh(r.CustomerID)} · {r.MaPhanKhuc} {r.PhanKhuc}</b>"
                        + (f" <span class='tag'>{r.UuTien}</span>" if r.UuTien else ""), unsafe_allow_html=True)
            st.markdown(f"<span class='muted'>{(r.QuocGia + ' · ') if HAS_QG else ''}khách từ {r.NgayMuaDau:%d/%m/%Y} · "
                        f"{int(r.SoMaSanPham)} {CFG['mon']} đã mua</span>", unsafe_allow_html=True)
            the_kpi([
                ("Số ngày chưa mua", f"{int(r.Recency)} ngày", f"Khách điển hình của nhóm: {so(p.Recency_TV)} ngày"),
                ("Số đơn", so(r.Frequency), f"Khách điển hình của nhóm: {so(p.Frequency_TV)}"),
                ("Tổng chi tiêu", tien(r.Monetary, 2), f"Khách điển hình của nhóm: {tien(p.Monetary_TV)}"),
                ("Giá trị đơn TB", tien(r.GiaTriDonTB, 2), ""),
            ] + ([("Mức trễ so với chu kỳ mua", f"{so(r.DoTre, 1)} lần", f"Chu kỳ mua của khách: {so(r.ChuKyMua)} ngày")]
                 if pd.notna(r.DoTre) else []), the_trang=False)
            st.markdown(f"**Hành động đề xuất:** {r.HanhDongDeXuat}")
            st.markdown(f"<span class='muted'>Đo hiệu quả bằng: {p.ChiSoTheoDoi}</span>",
                        unsafe_allow_html=True)



# --------------------------------------------------------------------------- màn hình 4
MAU_RUI_RO = {"Cao": "#d64545", "Trung bình": "#eda100", "Thấp": "#1baf7a"}
NHAN_RUI_RO = {"Cao": "🔴 Cao", "Trung bình": "🟡 Trung bình", "Thấp": "🟢 Thấp"}


def goi_y(r):
    """Gợi ý hành động theo mức nguy cơ, phân khúc và lý do. Là gợi ý nghiệp vụ, chưa kiểm chứng bằng chiến dịch thật."""
    if r.NhomRuiRo == "Thấp":
        return "Chưa cần can thiệp. Giữ liên lạc định kỳ (bản tin, ưu đãi theo mùa)."
    if r.MaPhanKhuc == "S1":
        base = "Người phụ trách liên hệ trực tiếp (gọi hoặc email cá nhân) để hỏi nhu cầu; ưu đãi riêng, không giảm giá đại trà."
    elif r.NhomRuiRo == "Cao":
        base = "Gửi ưu đãi tái kích hoạt có thời hạn; nếu 2 lần không phản hồi thì dừng liên hệ."
    else:
        base = "Gửi nhắc mua lại kèm gợi ý sản phẩm khách đã quen mua."
    ly = r.LyDo if isinstance(r.LyDo, str) else ""
    if "quá chu kỳ" in ly:
        base += " Nhắc đúng chu kỳ mua thường lệ của khách."
    elif "ít loại sản phẩm" in ly:
        base += " Gợi ý thêm danh mục liên quan."
    return base
SX_RR = {"Giá trị đang nguy cơ": "GiaTriDangNguyCo", "Điểm ưu tiên cứu": "GiaTriCoTheCuu",
         "Điểm nguy cơ": "DiemRuiRo", "Tổng chi tiêu": "Monetary"}


@st.cache_data
def doc_rui_ro(ds):
    f = DU_LIEU / ("HM_app_rui_ro.csv" if ds == "HM" else "Diem_rui_ro_roi_bo.csv")
    return pd.read_csv(f) if f.exists() else None


@st.cache_data
def lap_k4(ds):
    """Ghép phân khúc với điểm rủi ro, nhãn mức nguy cơ và gợi ý hành động (tính một lần cho mỗi bộ dữ liệu)."""
    k = kh.merge(doc_rui_ro(ds), on="CustomerID", how="left")
    k["MucNguyCo"] = k.NhomRuiRo.map(NHAN_RUI_RO)
    k["HanhDongGoiY"] = k.apply(goi_y, axis=1)
    return k


@st.cache_data
def doc_hm():
    """Kết quả kiểm chứng trên bộ H&M (nếu có tệp); chỉ để đối chiếu, ứng dụng không dùng dữ liệu H&M."""
    try:
        a = json.loads((DU_LIEU / "HM_du_bao_roi_bo_ket_qua.json").read_text(encoding="utf-8"))
        b = json.loads((DU_LIEU / "HM_phan_cum_ket_qua.json").read_text(encoding="utf-8"))
        return a, b
    except (OSError, ValueError):
        return None


@st.cache_data
def doc_kiem_chung(ds):
    f = DU_LIEU / ("HM_app_kiem_chung.json" if ds == "HM" else "Gia_tri_dang_nguy_co_ket_qua.json")
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else None


def man_hinh_can_cham_soc():
    st.title("Cần chăm sóc")
    st.caption(f"Tìm những khách bạn nên chăm sóc trước vì có thể mất nhiều doanh thu nhất (tính đến {CFG['moc']}). "
               "Lọc danh sách, kiểm tra chiến dịch có đáng chi phí không, rồi tải danh sách về để triển khai.")
    rr, kc = doc_rui_ro(DS), doc_kiem_chung(DS)
    if rr is None or kc is None:
        st.error("Không tìm thấy tệp điểm rủi ro trong Du_lieu/. Hãy chạy Ma_nguon/11_Gia_tri_dang_nguy_co.py "
                 "(UCI) hoặc Ma_nguon/14_HM_cho_ung_dung.py (H&M).")
        st.stop()
    k4 = lap_k4(DS)

    t = kc["tests"]
    auc = [v["Logistic 9 đặc trưng"][0] for v in t.values()]
    auc0 = [v["Mốc cơ sở (R)"][0] for v in t.values()]
    spe = [v["spearman_V"] for v in t.values()]
    ty_le = [v["rate_test"] * 100 for v in t.values()]
    qb = kc["quay_lai_theo_R"]
    with st.expander("Các con số này đáng tin đến đâu?"):
        st.markdown(
            f"- Điểm nguy cơ giúp **xếp thứ tự** khách, không phải xác suất chính xác. Khi kiểm tra lại trên {CFG['moc_kt']}, "
            f"cách xếp này tìm đúng khách ngừng mua tốt hơn việc chỉ nhìn số ngày chưa mua (AUC {so(min(auc), 2)} đến {so(max(auc), 2)}, "
            f"so với {so(min(auc0), 2)} đến {so(max(auc0), 2)}).\n"
            f"- Tỷ lệ khách thực sự không mua lại thay đổi từ {so(min(ty_le))}% đến {so(max(ty_le))}% giữa các kỳ, nên đừng đọc điểm như một tỷ lệ cố định.\n"
            f"- Khách ngừng mua lâu vẫn có thể quay lại: {so(qb['>180'][1] * 100)}% khách ngừng hơn 180 ngày vẫn mua lại trong 90 ngày sau.\n"
            + ("- Dữ liệu chỉ có 12 tháng và nhiều khách là nhà bán sỉ. " if DS == "UCI" else
               "- Đây là mẫu 10% khách H&M, giá đã chuẩn hóa nên giá trị đang nguy cơ tính bằng đv, không phải tiền thật. "
               "Dữ liệu không có thông tin triển khai chiến dịch hay chi phí ưu đãi. ")
            + "**Hiệu quả thật của chiến dịch chỉ biết được khi so với nhóm Đối chứng** "
            "(xem mục Xuất danh sách và màn hình Đo kết quả).")
        try:
            if DS != "UCI":
                raise OSError
            ns = json.loads((DU_LIEU / "Nhay_cam_khach_ban_si_ket_qua.json").read_text(encoding="utf-8"))["kich_ban"]["Loại 20% khách số lượng lớn nhất"]
            au = [v["auc_lr"] for v in ns["du_bao"].values()]
            st.markdown(f"- Nhiều khách là nhà bán sỉ. Khi loại 20% khách có số lượng hàng mỗi hóa đơn lớn nhất, độ chính xác gần như không đổi "
                        f"(AUC {so(min(au), 2)} đến {so(max(au), 2)}).")
        except (OSError, ValueError, KeyError):
            pass
        hm = doc_hm()
        if hm and DS == "UCI":
            st.markdown(f"- Chạy lại cùng cách làm trên bộ dữ liệu H&M (mẫu 10% khách, 2018 đến 2020) cho kết quả cùng chiều: "
                        f"AUC {so(hm[0]['Hồi quy logistic']['AUC'], 2)} so với {so(hm[0]['Mốc cơ sở: R lớn = rời bỏ']['AUC'], 2)} "
                        "khi chỉ nhìn số ngày chưa mua. Chọn bộ dữ liệu H&M ở thanh bên để xem trực tiếp.")

    with st.container(border=True, key=the()):
        c = st.columns(2)
        nhom = c[0].multiselect("Nhóm nguy cơ", ["Cao", "Trung bình", "Thấp"], default=[],
                                placeholder="Tất cả nhóm")
        chon_pk = c[1].multiselect("Phân khúc", THU_TU, default=THU_TU,
                                   format_func=lambda m: f"{CHAM[m]} {m} · {TEN_PK[m]}", key="pk_rr")
        c = st.columns(4)
        m_min = c[0].number_input(U("Chi tiêu tối thiểu (£)"), min_value=0, value=0, step=100, key="m_rr")
        r_max = c[1].number_input("Chưa mua tối đa (ngày)", min_value=0, value=None, step=30,
                                  placeholder="Không giới hạn", key="r_rr")
        muc_tre = c[2].selectbox("Mức trễ so với chu kỳ mua", list(MUC_TRE), help=MUC_TRE_GT, key="tre_rr")
        sx = c[3].selectbox("Sắp xếp theo", list(SX_RR), index=0)

    d = k4[k4.MaPhanKhuc.isin(chon_pk) & (k4.Monetary >= m_min)]
    if nhom:
        d = d[d.NhomRuiRo.isin(nhom)]
    if r_max:
        d = d[d.Recency <= r_max]
    d = loc_tre(d, muc_tre).sort_values(SX_RR[sx], ascending=False)

    tong = k4.GiaTriDangNguyCo.sum()
    loc = []
    if nhom:
        loc.append("Nhóm nguy cơ: " + ", ".join(nhom))
    loc.append(f"Phân khúc: {', '.join(chon_pk) if chon_pk else 'chưa chọn'}")
    if m_min:
        loc.append(f"Chi tiêu từ {tien(m_min)}")
    if r_max:
        loc.append(f"Chưa mua tối đa {so(r_max)} ngày")
    if muc_tre != TRE_MAC_DINH:
        loc.append(f"Trễ chu kỳ: {muc_tre}")
    loc.append(f"Xếp theo: {sx}")
    st.markdown(f"<div class='filter-sum'><b>{so(len(d))}</b> / {so(len(k4))} khách khớp bộ lọc · " + " · ".join(loc) + "</div>",
                unsafe_allow_html=True)
    if d.empty:
        st.warning("Không có khách nào khớp bộ lọc. Hãy bỏ lọc nhóm nguy cơ, chọn thêm phân khúc, "
                   "hạ mức chi tiêu tối thiểu hoặc để trống ô “Chưa mua tối đa”.")
        return
    the_kpi([
        ("Giá trị đang nguy cơ", tien(d.GiaTriDangNguyCo.sum()),
         f"{so(d.GiaTriDangNguyCo.sum() / tong * 100, 1)}% tổng toàn bộ khách · = xác suất không mua × chi tiêu kỳ vọng 90 ngày"),
        ("Khách trong danh sách", so(len(d)), f"trên {so(len(k4))} khách"),
    ], noi_bat=True)

    gm = k4.groupby("NhomRuiRo").agg(GiaTri=("GiaTriDangNguyCo", "sum"), SoKhach=("CustomerID", "size")).reset_index().set_index("NhomRuiRo")
    st.markdown("<div class='muted' style='margin:-.2rem 0 .8rem'>Toàn bộ khách theo mức nguy cơ: " + " · ".join(
        f"<span class='seg-dot' style='background:{MAU_RUI_RO[k]}; margin-right:.25rem'></span><b>{k}</b> {so(gm.SoKhach[k])} khách, {tien(gm.GiaTri[k])}"
        for k in ["Cao", "Trung bình", "Thấp"] if k in gm.index)
        + ". Chia theo thứ hạng: 20% khách điểm cao nhất là Cao, 30% kế tiếp là Trung bình, còn lại là Thấp.</div>",
        unsafe_allow_html=True)

    with st.container(border=True, key=the()):
        st.subheader("Giá trị đang nguy cơ nằm ở phân khúc nào")
        g = (k4.assign(PK=k4.MaPhanKhuc + " · " + k4.PhanKhuc)
             .groupby(["PK", "NhomRuiRo"]).GiaTriDangNguyCo.sum().reset_index(name="GiaTri"))
        ch = alt.Chart(g).mark_bar(cornerRadiusEnd=3).encode(
            x=alt.X("GiaTri:Q", title=U("Giá trị đang nguy cơ (£)")),
            y=alt.Y("PK:N", title=None, sort=None, axis=alt.Axis(labelLimit=220, labelOverlap=False)),
            color=alt.Color("NhomRuiRo:N", title="Mức nguy cơ", sort=["Cao", "Trung bình", "Thấp"],
                            scale=alt.Scale(domain=list(MAU_RUI_RO), range=list(MAU_RUI_RO.values())),
                            legend=alt.Legend(orient="top", direction="horizontal", titleOrient="left", labelLimit=0)),
            order=alt.Order("NhomRuiRo:N", sort="ascending"),
            tooltip=[alt.Tooltip("PK:N", title="Phân khúc"), alt.Tooltip("NhomRuiRo:N", title="Mức nguy cơ"),
                     alt.Tooltip("GiaTri:Q", title=U("Giá trị đang nguy cơ (£)"), format=",.0f")])
        st.altair_chart(ch.properties(height=260, background="white"), width="stretch")

    d = d.assign(DiemRuiRo100=(d.DiemRuiRo * 100).round(0))
    cot = [c for c in ["CustomerID", "NhanPhanKhuc", "MucNguyCo", "GiaTriDangNguyCo", "GiaTriCoTheCuu", "DiemRuiRo100", "LyDo", "HanhDongGoiY",
           "QuocGia", "Recency", "ChuKyMua", "DoTre", "Frequency", "Monetary", "NgayMuaCuoi"] if c in d.columns]
    with st.container(border=True, key=the()):
        st.subheader("Danh sách khách cần chăm sóc")
        st.markdown(U(
            "<div class='term-grid'>"
            "<div class='term'><b>Điểm nguy cơ</b> (0 đến 100): khả năng khách không mua trong 90 ngày tới. Dùng để xếp hạng.</div>"
            "<div class='term'><b>Giá trị đang nguy cơ</b> (£): số tiền có thể mất nếu bạn không làm gì. Danh sách được xếp theo cột này.</div>"
            "<div class='term'><b>Điểm ưu tiên cứu</b>: ưu tiên khách còn có thể giữ lại, bớt khách gần như chắc chắn quay lại hoặc đã mất.</div>"
            "</div>"), unsafe_allow_html=True)
        if len(d) > GIOI_HAN_BANG:
            st.caption(f"Bảng hiển thị {so(GIOI_HAN_BANG)} khách đầu tiên theo thứ tự đang chọn; file xuất ở cuối trang có đủ {so(len(d))} khách.")
        st.dataframe(
            d[cot].head(GIOI_HAN_BANG), hide_index=True, width="stretch", height=400,
            column_config={
                "CustomerID": CID_COL,
                "ChuKyMua": st.column_config.NumberColumn("Chu kỳ mua", format="%.0f ngày", width="small", help="Số ngày trung bình giữa hai lần mua; trống nếu mới mua 1 lần"),
                "DoTre": st.column_config.NumberColumn("Mức trễ", format="%.1f lần", width="small", help="Số ngày chưa mua chia cho chu kỳ mua; trên 1 là đã quá chu kỳ thường lệ"),
                "NhanPhanKhuc": st.column_config.TextColumn("Phân khúc", width="medium"),
                "GiaTriDangNguyCo": st.column_config.NumberColumn(
                    U("Giá trị đang nguy cơ (£)"), format="accounting",
                    help="Điểm nguy cơ × giá trị chi tiêu kỳ vọng trong 90 ngày"),
                "GiaTriCoTheCuu": st.column_config.NumberColumn(
                    "Điểm ưu tiên cứu", format="%.0f", help="Chỉ dùng để xếp thứ tự, không phải số tiền"),
                "DiemRuiRo100": st.column_config.ProgressColumn(
                    "Điểm nguy cơ", help="Điểm càng cao, khách càng có nguy cơ không mua trong 90 ngày tới",
                    min_value=0, max_value=100, format="%d"),
                "MucNguyCo": st.column_config.TextColumn("Mức nguy cơ", width="medium"),
                "HanhDongGoiY": st.column_config.TextColumn(
                    "Hành động gợi ý", width="large",
                    help="Gợi ý theo mức nguy cơ, phân khúc và lý do; là gợi ý nghiệp vụ, chưa kiểm chứng bằng chiến dịch thật"),
                "LyDo": st.column_config.TextColumn("Vì sao nguy cơ", width="large",
                                                    help="Hai yếu tố góp nhiều nhất vào điểm của khách này"),
                "QuocGia": st.column_config.TextColumn("Quốc gia"),
                "Recency": st.column_config.NumberColumn("Chưa mua", format="%d ngày", width="small"),
                "Frequency": st.column_config.NumberColumn("Số đơn", format="%d", width="small"),
                "Monetary": st.column_config.NumberColumn(U("Tổng chi tiêu (£)"), format="accounting"),
                "NgayMuaCuoi": st.column_config.DatetimeColumn("Mua gần nhất", format="DD/MM/YYYY"),
            })

    @st.fragment  # chỉ chạy lại phần này khi nhập, để ô nhập không bị đặt lại khi cả trang chạy lại
    def _uoc_luong(d):
        # ---- ước lượng chi phí và lợi ích: mọi con số do người dùng nhập, không phải dự báo của mô hình
        with st.container(border=True, key=the()):
            st.subheader("Chiến dịch này có đáng chi phí không?")
            st.markdown("<span class='kind-badge'>Ước lượng theo số bạn nhập</span>", unsafe_allow_html=True)
            st.markdown("<span class='muted'>Nhập số của bạn để biết chiến dịch có lời không. Đây là phép tính theo số bạn nhập, "
                        "không phải dự báo. Giả định mỗi khách phản hồi sẽ mua thêm đúng 1 đơn. "
                        "Sau chiến dịch, hãy dùng số đo thật ở màn hình Đo kết quả.</span>",
                        unsafe_allow_html=True)
            with st.form("f_uoc_luong", border=False):  # form: chỉ tính khi bấm nút, nên gõ số không bị ngắt giữa chừng
                c = st.columns(3)
                p = c[0].number_input("Tỷ lệ khách phản hồi (%)", min_value=0.0, max_value=100.0, value=None,
                                      step=0.5, placeholder="Ví dụ: 5")
                cp = c[1].number_input(U("Chi phí mỗi khách (£)"), min_value=0.0, value=None, step=0.1,
                                       placeholder="Ví dụ: 0.5")
                g = c[2].number_input(U("Lợi nhuận mỗi đơn khi khách quay lại (£)"), min_value=0.0, value=None, step=1.0,
                                      placeholder="Ví dụ: 30")
                st.form_submit_button("Tính")
            n = len(d)
            if n:
                st.markdown(f"<span class='muted'>Danh sách hiện có {so(n)} khách. Giá trị đơn trung bình trước đây "
                            f"của nhóm này là {tien(d.Monetary.sum() / d.Frequency.sum(), 2)} "
                            "(doanh thu, chưa trừ giá vốn).</span>", unsafe_allow_html=True)
            if not n:
                st.info("Danh sách đang trống, hãy nới bộ lọc.")
            elif cp is not None and g is not None and g > 0:
                hoa_von = cp / g * 100
                ds_kpi = [("Tỷ lệ phản hồi để hòa vốn", f"{so(hoa_von, 1)}%",
                           "chỉ cần chi phí và lợi nhuận mỗi đơn")]
                if p is not None:
                    chi_phi, loi_nhuan = n * cp, n * (p / 100) * g
                    lai = loi_nhuan - chi_phi
                    ds_kpi = [("Chi phí chiến dịch", tien(chi_phi), f"{so(n)} khách × {tien(cp, 2)}"),
                              ("Lợi nhuận kỳ vọng", tien(loi_nhuan), f"{so(n * p / 100, 1)} khách mua thêm 1 đơn"),
                              ("Lãi / lỗ", ("+" if lai >= 0 else "−") + tien(abs(lai)),
                               f"ROI {so(lai / chi_phi * 100, 1)}%" if chi_phi else ""),
                              ] + ds_kpi
                the_kpi(ds_kpi, the_trang=False)
            else:
                st.info("Nhập chi phí mỗi khách và lợi nhuận mỗi đơn để xem tỷ lệ phản hồi cần có để hòa vốn; "
                        "nhập thêm tỷ lệ phản hồi để xem lãi hoặc lỗ.")

    _uoc_luong(d)

    @st.fragment  # chỉ chạy lại phần này khi nhập, để ô nhập không bị đặt lại khi cả trang chạy lại
    def _xuat_danh_sach(d):
        # ---- xuất danh sách kèm nhóm đối chứng
        with st.container(border=True, key=the()):
            st.subheader("Xuất danh sách và giữ nhóm đối chứng")
            st.markdown("<span class='kind-badge'>Bước cuối trước khi triển khai</span>", unsafe_allow_html=True)
            st.markdown("<span class='muted'>Để biết chiến dịch có thật sự hiệu quả hay khách vốn đã định mua, hãy giữ lại một nhóm nhỏ "
                        "khách chọn ngẫu nhiên và <b>không</b> gửi ưu đãi cho họ (nhóm Đối chứng). Chỉ gửi ưu đãi cho nhóm “Liên hệ” "
                        "trong file tải về. Sau chiến dịch, vào Đo kết quả để so sánh hai nhóm.</span>",
                        unsafe_allow_html=True)
            with st.form("f_doi_chung", border=False):
                c = st.columns(3)
                ty_dc = c[0].slider("Tỷ lệ nhóm đối chứng (%)", 0, 30, 15, key="ty_dc")
                hat = int(c[1].number_input("Mã chia ngẫu nhiên (giữ nguyên để chia lại đúng như cũ)", value=2026, step=1, key="hat_dc"))
                st.form_submit_button("Chia nhóm")
            c = st.columns(3)
            nhan = chia_doi_chung(d, ty_dc / 100, hat, tang="MaPhanKhuc") if len(d) else pd.Series(dtype=object)
            n_dc = int((nhan == "Đối chứng").sum())
            c[2].markdown(f"<span class='muted'>Danh sách {so(len(d))} khách: <b>{so(len(d) - n_dc)}</b> Liên hệ, "
                          f"<b>{so(n_dc)}</b> Đối chứng.</span>", unsafe_allow_html=True)
            with st.expander("Nhóm đối chứng cần lớn cỡ nào?"):
                with st.form("f_co_nhom", border=False):
                    c = st.columns(2)
                    pn = c[0].number_input("Tỷ lệ khách tự mua lại dự kiến khi không có chiến dịch (%)", 1.0, 90.0, 10.0, 1.0, key="pn_dc")
                    mt = c[1].number_input("Mức tăng nhỏ nhất bạn muốn phát hiện (điểm %)", 0.5, 30.0, 3.0, 0.5, key="mt_dc")
                    st.form_submit_button("Tính cỡ nhóm")
                try:
                    can = can_moi_nhom(pn / 100, mt / 100)
                    ok = len(d) - n_dc >= can and n_dc >= can
                    st.markdown(f"Cần khoảng **{so(can)} khách mỗi nhóm** (độ tin cậy 95%, khả năng phát hiện 80%). "
                                + ("Danh sách hiện tại đủ lớn." if ok else
                                   "Danh sách hiện tại **chưa đủ lớn** cho mức tăng này; kết quả đo có thể không kết luận được."))
                except ValueError:
                    st.warning("Giá trị nhập chưa hợp lệ.")

        xuat = d[[c for c in ["CustomerID", "MaPhanKhuc", "PhanKhuc", "GiaTriDangNguyCo", "GiaTriCoTheCuu", "DiemRuiRo", "NhomRuiRo", "LyDo",
                  "HanhDongGoiY", "QuocGia", "Recency", "ChuKyMua", "DoTre", "Frequency", "Monetary", "NgayMuaCuoi", "HanhDongDeXuat"] if c in d.columns]].rename(columns={
            "ChuKyMua": "Chu kỳ mua (ngày)", "DoTre": "Mức trễ (lần chu kỳ)", "CustomerID": "Mã khách",
            "MaPhanKhuc": "Mã phân khúc", "PhanKhuc": "Phân khúc", "GiaTriDangNguyCo": U("Giá trị đang nguy cơ (£)"),
            "GiaTriCoTheCuu": "Điểm ưu tiên cứu", "DiemRuiRo": "Điểm nguy cơ (0 đến 1)",
            "NhomRuiRo": "Nhóm nguy cơ", "LyDo": "Vì sao nguy cơ", "QuocGia": "Quốc gia", "Recency": "Số ngày chưa mua",
            "Frequency": "Số đơn", "Monetary": U("Tổng chi tiêu (£)"), "NgayMuaCuoi": "Mua gần nhất",
            "HanhDongGoiY": "Hành động gợi ý", "HanhDongDeXuat": "Hành động đề xuất theo phân khúc"})
        xuat["Nhóm thí nghiệm"] = nhan.to_numpy() if len(d) else []
        xuat["Ngày chốt danh sách"] = date.today().strftime("%d/%m/%Y")
        ten = f"Can_cham_soc_{date.today():%Y%m%d}_{len(d)}KH"
        c = st.columns([1, 1, 4])
        c[0].download_button("⬇ Xuất CSV", lambda: xuat.to_csv(index=False).encode("utf-8-sig"), f"{ten}.csv",
                             "text/csv", disabled=d.empty, width="stretch", key="csv_rr")
        c[1].download_button("⬇ Xuất Excel", lambda: _xlsx_bytes(xuat), f"{ten}.xlsx",
                             "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             disabled=d.empty, width="stretch", key="xl_rr")
    _xuat_danh_sach(d)



# --------------------------------------------------------------------------- màn hình 5
def doc_tep(f):
    return pd.read_csv(f) if f.name.lower().endswith(".csv") else pd.read_excel(f)


def doan_cot(cot, tu_khoa):
    low = {c.lower(): i for i, c in enumerate(cot)}
    for k in tu_khoa:
        for c, i in low.items():
            if k in c:
                return i
    return 0


def man_hinh_do_ket_qua():
    st.title("Đo kết quả chiến dịch")
    st.caption("So nhóm Liên hệ với nhóm Đối chứng sau chiến dịch để biết chiến dịch làm tăng bao nhiêu khách mua, "
               "doanh thu và lợi nhuận, thay cho các giả định ở màn hình Cần chăm sóc.")
    with st.expander("Cách dùng", expanded=False):
        st.markdown(
            "1. Ở màn hình **Cần chăm sóc**, xuất danh sách (CSV hoặc Excel). File có cột **Nhóm thí nghiệm**; chỉ gửi ưu đãi cho nhóm Liên hệ.\n"
            "2. Sau chiến dịch, lấy giao dịch của toàn bộ khách trong kỳ đo (gồm cả nhóm Đối chứng) với ba cột: mã khách, ngày mua, số tiền.\n"
            "3. Tải hai file lên đây, nhập chi phí và tỷ suất lợi nhuận, ứng dụng tính mức tăng thật, lợi nhuận tăng thêm và ROI kèm khoảng tin cậy.\n\n"
            "Nếu chưa có chiến dịch thật, bấm **Thử bằng dữ liệu mô phỏng** để xem cách đọc kết quả. Dữ liệu mô phỏng không phải kết quả thật.")

    mp = st.session_state.get("mo_phong", False)
    c = st.columns([1.5, 1, 2.5])
    if c[0].button("Thử bằng dữ liệu mô phỏng", width="stretch"):
        st.session_state["mo_phong"] = True
        st.rerun()
    if mp and c[1].button("Tắt mô phỏng", width="stretch"):
        st.session_state["mo_phong"] = False
        st.rerun()

    ds = gd = None
    ngay_bd, so_ngay = CFG["ngay_bd"], 30
    if DS == "HM":
        st.info("Dữ liệu H&M (Kaggle) chỉ có lịch sử mua. Không có thông tin triển khai chiến dịch, phản hồi của khách hay chi phí ưu đãi, "
                "nên bản demo H&M chỉ dùng được chế độ mô phỏng; muốn đo lợi nhuận hoặc ROI thật cần các dữ liệu đó từ chiến dịch thực tế.")
    if mp:
        k4 = lap_k4(DS).sort_values("GiaTriDangNguyCo", ascending=False).head(3000)
        k4 = k4.reset_index(drop=True)
        k4["Nhóm thí nghiệm"] = chia_doi_chung(k4, 0.2, 2026, tang="MaPhanKhuc")
        gd = mo_phong_giao_dich(k4, k4["Nhóm thí nghiệm"], 0.10, 0.06, k4.Monetary / k4.Frequency, ngay_bd, so_ngay)
        ds = k4.rename(columns={"MaPhanKhuc": "Mã phân khúc", "Recency": "Số ngày chưa mua", "Monetary": U("Tổng chi tiêu (£)")})
        gd = gd.rename(columns={"NgayMua": "Ngày mua", "SoTien": U("Số tiền (£)")})
        st.warning("**Đây là dữ liệu giả, không phải kết quả thật.** Dùng để xem trước cách đọc màn hình này: 3.000 khách có giá trị đang nguy cơ cao nhất, "
                   "20% làm nhóm Đối chứng, nhóm Liên hệ được gán sẵn mức tăng 6 điểm phần trăm.")
        with st.container(border=True, key=the()):
            st.markdown("<span class='muted'>Hai file mẫu để xem định dạng cần tải lên:</span>", unsafe_allow_html=True)
            cc = st.columns([1.3, 1.3, 2])

            def _xlsx(df):
                bo = BytesIO()
                with pd.ExcelWriter(bo, engine="openpyxl") as w:
                    df.to_excel(w, index=False, sheet_name="Mau")
                return bo.getvalue()
            mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            cc[0].download_button("⬇ Danh sách mẫu", _xlsx(ds[["CustomerID", "Mã phân khúc", "Nhóm thí nghiệm"]]),
                                  "mau_danh_sach.xlsx", mime, width="stretch")
            cc[1].download_button("⬇ Giao dịch mẫu", _xlsx(gd), "mau_giao_dich.xlsx", mime, width="stretch")
    else:
        with st.container(border=True, key=the()):
            c = st.columns(2)
            f1 = c[0].file_uploader("1. Danh sách đã xuất từ màn hình Cần chăm sóc", type=["csv", "xlsx"])
            f2 = c[1].file_uploader("2. Giao dịch trong kỳ đo (gồm cả nhóm Đối chứng)", type=["csv", "xlsx"])
        if f1 is not None and f2 is not None:
            ds, gd = doc_tep(f1), doc_tep(f2)
    if ds is None or gd is None:
        st.info("Tải lên hai file ở trên, hoặc bấm Thử bằng dữ liệu mô phỏng.")
        return

    with st.container(border=True, key=the()):
        st.subheader("Thiết lập")
        with st.form("f_thiet_lap", border=False):  # gõ xong bấm nút mới tính, nên ô nhập không bị ngắt giữa chừng
            c = st.columns(3)
            cs, cg = list(ds.columns), list(gd.columns)
            c_id = c[0].selectbox("Cột mã khách (danh sách)", cs, index=doan_cot(cs, ["customerid", "mã khách"]))
            c_nh = c[1].selectbox("Cột nhóm thí nghiệm", cs, index=doan_cot(cs, ["nhóm thí nghiệm", "nhom"]))
            c_id2 = c[2].selectbox("Cột mã khách (giao dịch)", cg, index=doan_cot(cg, ["customerid", "mã khách"]))
            c = st.columns(3)
            c_ng = c[0].selectbox("Cột ngày mua", cg, index=doan_cot(cg, ["ngày", "ngay", "date"]))
            c_tien = c[1].selectbox("Cột số tiền", cg, index=doan_cot(cg, ["tiền", "tien", "amount", "totalprice"]))
            ngay_bd = c[2].date_input("Ngày bắt đầu đo", value=ngay_bd, format="DD/MM/YYYY")
            c = st.columns(3)
            so_ngay = int(c[0].number_input("Số ngày đo", 7, 365, so_ngay, 1))
            chi_phi = c[1].number_input(U("Chi phí mỗi khách được liên hệ (£)"), min_value=0.0, value=None, step=0.1, placeholder="Ví dụ: 0.5")
            bien = c[2].number_input("Lợi nhuận trên doanh thu (%)", min_value=0.0, max_value=100.0, value=None, step=1.0,
                                     placeholder="Ví dụ: 30")
            st.form_submit_button("Tính kết quả")

    nhan = ds[c_nh].astype(str).str.strip()
    if not {"Liên hệ", "Đối chứng"} <= set(nhan.unique()):
        st.error("Cột nhóm thí nghiệm phải có cả hai giá trị “Liên hệ” và “Đối chứng”.")
        return
    gd2 = gd[[c_id2, c_ng, c_tien]].copy()
    gd2.columns = ["id", "ngay", "tien"]
    gd2["ngay"] = pd.to_datetime(gd2["ngay"], errors="coerce", dayfirst=True)
    gd2["tien"] = pd.to_numeric(gd2["tien"], errors="coerce")
    gd2 = gd2.dropna()
    kt = pd.Timestamp(ngay_bd) + pd.Timedelta(days=so_ngay)
    gd2 = gd2[(gd2.ngay >= pd.Timestamp(ngay_bd)) & (gd2.ngay < kt)]
    tong = gd2.groupby("id").tien.agg(["sum", "size"])
    kq = ds.copy()
    kq["nhom"] = nhan
    kq["mua"] = kq[c_id].map(tong["size"]).fillna(0).gt(0).astype(int)
    kq["dt"] = kq[c_id].map(tong["sum"]).fillna(0.0)
    ngoai = len(set(gd2.id) - set(kq[c_id]))
    try:
        r = do_uplift(kq, "nhom", "mua", "dt", chi_phi, None if bien is None else bien / 100)
    except ValueError as e:
        st.error(str(e))
        return

    nt, nc = r["n_lien_he"], r["n_doi_chung"]
    lo, hi = r["uplift_ci"]
    if mp:
        st.markdown("<span class='sim-badge'>Kết quả mô phỏng, không phải kết quả thật</span>", unsafe_allow_html=True)
    st.markdown(f"<span class='kind-badge'>Số đã đo sau chiến dịch</span><span class='muted'>Giao dịch từ "
                f"{pd.Timestamp(ngay_bd):%d/%m/%Y} đến {(kt - pd.Timedelta(days=1)):%d/%m/%Y} ({so_ngay} ngày); "
                "không phải dự báo.</span>", unsafe_allow_html=True)
    the_kpi([
        ("Tỷ lệ mua nhóm Liên hệ", f"{so(r['ty_le_lien_he'] * 100, 1)}%", f"{so(nt)} khách"),
        ("Tỷ lệ mua nhóm Đối chứng", f"{so(r['ty_le_doi_chung'] * 100, 1)}%", f"{so(nc)} khách"),
        ("Mức tăng do chiến dịch", f"{so(r['uplift'] * 100, 1)} điểm %", f"khoảng tin cậy 95%: {so(lo * 100, 1)} đến {so(hi * 100, 1)}"),
        ("Doanh thu tăng thêm", tien(r["dt_tang_them"]), U(f"{so(r['dt_lien_he'], 2)} so với {so(r['dt_doi_chung'], 2)} £ mỗi khách")),
    ])
    if "ln_tang_them" in r:
        ci_l, ci_h = r["ln_ci"]
        ds_k = [("Lợi nhuận tăng thêm", ("+" if r["ln_tang_them"] >= 0 else "−") + tien(abs(r["ln_tang_them"])),
                 f"khoảng tin cậy 95%: {tien(ci_l)} đến {tien(ci_h)}")]
        if r.get("roi") is not None:
            ds_k.append(("ROI thật", f"{so(r['roi'] * 100, 1)}%",
                         f"khoảng tin cậy 95%: {so(r['roi_ci'][0] * 100, 0)}% đến {so(r['roi_ci'][1] * 100, 0)}%"))
        the_kpi(ds_k, the_trang=False)
    else:
        st.info("Nhập chi phí mỗi khách và lợi nhuận trên doanh thu để tính lợi nhuận tăng thêm và ROI.")

    with st.container(border=True, key=the()):
        st.subheader("Kết luận" + (" (kết quả mô phỏng)" if mp else ""))
        pv = r["p_value"]
        if lo > 0:
            st.success(f"Chiến dịch làm tăng tỷ lệ khách mua khoảng {so(r['uplift'] * 100, 1)} điểm phần trăm "
                       f"(khoảng tin cậy 95%: {so(lo * 100, 1)} đến {so(hi * 100, 1)}; p {"< 0,001" if pv < 0.001 else "= " + so(pv, 3)}).")
        elif hi < 0:
            st.error("Nhóm được liên hệ mua ít hơn nhóm đối chứng một cách có ý nghĩa thống kê. Cần xem lại nội dung hoặc tần suất liên hệ.")
        else:
            muc = 0.02
            try:
                can = can_moi_nhom(max(min(r["ty_le_doi_chung"], 0.95), 0.01), muc)
                goi_y = f" Để phát hiện mức tăng {so(muc * 100)} điểm %, mỗi nhóm cần khoảng {so(can)} khách."
            except ValueError:
                goi_y = ""
            st.warning("**Chưa đủ bằng chứng** để kết luận chiến dịch có tác dụng: khoảng tin cậy của mức tăng chứa cả 0. "
                       "Có thể chiến dịch không hiệu quả, hoặc nhóm quá nhỏ để thấy được." + goi_y)
        if nc < 100:
            st.warning("Nhóm Đối chứng dưới 100 khách, kết quả kém tin cậy.")
        if ngoai:
            st.caption(f"{so(ngoai)} khách trong file giao dịch không nằm trong danh sách và đã bị bỏ qua.")

    with st.expander("Kiểm tra hai nhóm có giống nhau trước chiến dịch không"):
        st.markdown("<span class='muted'>Chia ngẫu nhiên thì hai nhóm phải gần giống nhau. Nếu khác nhiều, kết quả có thể bị lệch.</span>",
                    unsafe_allow_html=True)
        cb = [c for c in ["Số ngày chưa mua", U("Tổng chi tiêu (£)"), "Số đơn", "Điểm nguy cơ (0 đến 1)", U("Giá trị đang nguy cơ (£)")] if c in kq.columns]
        if cb:
            bang = kq.groupby("nhom")[cb].mean().T.round(2)
            st.dataframe(bang, width="stretch")
        else:
            st.caption("File danh sách không có cột để so sánh.")
        if "Mã phân khúc" in kq.columns:
            seg = []
            for m, g in kq.groupby("Mã phân khúc"):
                a, b = g[g.nhom == "Liên hệ"], g[g.nhom == "Đối chứng"]
                if len(a) >= 30 and len(b) >= 30:
                    seg.append({"Phân khúc": m, "Liên hệ": len(a), "Đối chứng": len(b),
                                "Tỷ lệ mua Liên hệ (%)": round(a.mua.mean() * 100, 1),
                                "Tỷ lệ mua Đối chứng (%)": round(b.mua.mean() * 100, 1),
                                "Mức tăng (điểm %)": round((a.mua.mean() - b.mua.mean()) * 100, 1)})
            if seg:
                st.markdown("**Theo phân khúc** (chỉ hiện phân khúc có ít nhất 30 khách mỗi nhóm; nhóm nhỏ dao động mạnh, chỉ mang tính tham khảo)")
                st.dataframe(pd.DataFrame(seg), hide_index=True, width="stretch")


# --------------------------------------------------------------------------- điều hướng
trang = st.navigation([
    st.Page(man_hinh_tong_quan, title="Tổng quan", icon=":material/dashboard:", url_path="tong-quan", default=True),
    st.Page(man_hinh_phan_khuc, title="Phân tích phân khúc", icon=":material/donut_small:", url_path="phan-khuc"),
    st.Page(man_hinh_chien_dich, title="Lập chiến dịch", icon=":material/campaign:", url_path="chien-dich"),
    st.Page(man_hinh_can_cham_soc, title="Cần chăm sóc", icon=":material/notifications_active:", url_path="can-cham-soc"),
    st.Page(man_hinh_do_ket_qua, title="Đo kết quả", icon=":material/query_stats:", url_path="do-ket-qua"),
])
_DEM[0] = 0  # khóa thẻ phải giống nhau giữa các lần chạy lại, nếu không ô nhập bị dựng lại và mất giá trị
trang.run()
