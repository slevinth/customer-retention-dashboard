import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="Customer Retention Analytics",
    page_icon="📊",
    layout="wide",
)

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
# Support the three locations used during GitHub uploads.
# Preferred: analysis/output (inside the analysis folder)
# Also support: repository root (where the first upload placed the CSV files)
# and data/output (the original app layout).
CANDIDATE_DIRS = [
    BASE_DIR / "analysis" / "output",
    BASE_DIR,
    BASE_DIR / "data" / "output",
]
OUT_DIR = next(
    (folder for folder in CANDIDATE_DIRS if (folder / "skor_pelanggan.csv").exists()),
    BASE_DIR / "analysis" / "output",
)

def load_csv(filename):
    path = OUT_DIR / filename
    if not path.exists():
        return None
    return pd.read_csv(path)

def load_json(filename):
    path = OUT_DIR / filename
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as f:
        return json.load(f)

scores = load_csv("skor_pelanggan.csv")
metrics = load_csv("metrik_model_uji.csv")
segments = load_csv("segmen_kota.csv")
segment_profile = load_csv("profil_segmen_kota.csv")
scenarios = load_csv("skenario_manfaat_biaya.csv")
monitoring = load_csv("demo_pemantauan_pergeseran.csv")
summary = load_json("ringkasan_hasil.json")

st.title("Customer Retention Analytics Dashboard")
st.caption(f"Lokasi data yang digunakan: {OUT_DIR.relative_to(BASE_DIR) if OUT_DIR.exists() else OUT_DIR}")
st.caption("Analisis prioritas pembelian ulang pelanggan — Brazilian E-Commerce (Olist)")
st.info(
    "Dashboard ini membaca output dari notebook analisis terbaru. "
    "Pastikan seluruh file CSV/JSON pada folder data/output berasal dari run notebook yang sama."
)

if scores is None:
    st.error(
        "File skor_pelanggan.csv belum ditemukan. Pastikan file CSV hasil analisis di-upload ke folder analysis/output atau ke root repository GitHub."
    )
    st.stop()

# Sidebar filters
st.sidebar.header("Filter pelanggan")
states = sorted(scores["state"].dropna().astype(str).unique()) if "state" in scores else []
selected_states = st.sidebar.multiselect("Negara bagian", states, default=states)
min_score = st.sidebar.slider("Skor prediksi minimum", 0.0, 1.0, 0.0, 0.01)

filtered = scores.copy()
if selected_states and "state" in filtered:
    filtered = filtered[filtered["state"].astype(str).isin(selected_states)]
if "skor_pembeli_ulang" in filtered:
    filtered = filtered[filtered["skor_pembeli_ulang"] >= min_score]

# KPI values
n_total = int(summary.get("n_pelanggan_unik", len(scores))) if summary else len(scores)
repeat_rate = float(summary.get("estimasi", {}).get("peluang_nasional", 0)) if summary else 0
if not repeat_rate and "pembeli_ulang" in scores:
    repeat_rate = float(scores["pembeli_ulang"].mean())
top5 = float(summary.get("p_top5", 0)) if summary else 0
baseline = float(summary.get("peluang_dasar_uji", 0)) if summary else 0
best_model = summary.get("best_model_name", "Random forest") if summary else "Model terbaik"

c1, c2, c3, c4 = st.columns(4)
c1.metric("Pelanggan unik", f"{n_total:,}".replace(",", "."))
c2.metric("Tingkat pembelian ulang", f"{repeat_rate:.2%}")
c3.metric("Presisi top 5%", f"{top5:.2%}")
c4.metric("Lift top 5%", f"{(top5 / baseline):.2f}x" if baseline > 0 else "—")

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "Overview", "Prioritas pelanggan", "Evaluasi model", "Segmentasi kota", "Rekomendasi & monitoring"
])

with tab1:
    st.subheader("Gambaran pelanggan")
    left, right = st.columns(2)
    with left:
        if "state" in filtered:
            by_state = filtered.groupby("state", as_index=False).size().rename(columns={"size": "pelanggan"})
            by_state = by_state.sort_values("pelanggan", ascending=False).head(12)
            fig = px.bar(by_state, x="state", y="pelanggan", title="12 negara bagian dengan pelanggan terbanyak")
            st.plotly_chart(fig, use_container_width=True)
    with right:
        if "jumlah_pesanan" in filtered:
            order_dist = filtered["jumlah_pesanan"].value_counts().sort_index().reset_index()
            order_dist.columns = ["jumlah_pesanan", "jumlah_pelanggan"]
            order_dist["jumlah_pesanan"] = order_dist["jumlah_pesanan"].astype(str)
            fig = px.bar(order_dist, x="jumlah_pesanan", y="jumlah_pelanggan",
                         title="Distribusi jumlah pesanan per pelanggan")
            st.plotly_chart(fig, use_container_width=True)

    st.subheader("Catatan interpretasi")
    st.write(
        "Target analisis adalah mengidentifikasi pelanggan yang tercatat melakukan pembelian "
        "minimal dua kali. Skor model digunakan untuk menyusun daftar prioritas, bukan sebagai "
        "kepastian bahwa pelanggan akan membeli kembali."
    )
    st.caption("Data pada grafik mengikuti filter negara bagian di panel kiri.")

with tab2:
    st.subheader("Daftar prioritas pelanggan")
    st.write(f"Menampilkan **{len(filtered):,}** pelanggan sesuai filter.")
    if "prioritas_rank" in filtered:
        filtered = filtered.sort_values("prioritas_rank")
    show_cols = [c for c in [
        "prioritas_rank", "customer_unique_id", "state", "city",
        "jumlah_pesanan", "skor_pembeli_ulang", "pembeli_ulang"
    ] if c in filtered.columns]
    st.dataframe(filtered[show_cols].head(500), use_container_width=True, hide_index=True)
    st.download_button(
        "Unduh daftar hasil filter (CSV)",
        data=filtered[show_cols].to_csv(index=False).encode("utf-8"),
        file_name="daftar_prioritas_pelanggan.csv",
        mime="text/csv",
    )
    st.caption(
        "Catatan: skor dihitung dari model Random Forest yang disimpan notebook. "
        "Daftar ini merupakan prioritas analitis, bukan daftar pelanggan yang pasti akan membeli."
    )

with tab3:
    st.subheader("Perbandingan performa model")
    if metrics is not None:
        st.dataframe(metrics, use_container_width=True, hide_index=True)
        pr_col = "PR-AUC uji"
        if pr_col in metrics.columns and "model" in metrics.columns:
            fig = px.bar(metrics, x="model", y=pr_col, title="PR-AUC pada data uji")
            st.plotly_chart(fig, use_container_width=True)
        if "ROC-AUC uji" in metrics.columns:
            fig = px.bar(metrics, x="model", y="ROC-AUC uji", title="ROC-AUC pada data uji")
            st.plotly_chart(fig, use_container_width=True)
    else:
        st.warning("metrik_model_uji.csv belum tersedia di data/output.")
    st.write(f"Model terbaik menurut ringkasan notebook: **{best_model}**.")
    st.caption(
        "Karena kelas pembelian ulang tidak seimbang, interpretasi perlu menekankan PR-AUC, "
        "precision/recall/F1 dan precision pada kapasitas top-K; accuracy saja tidak cukup."
    )

with tab4:
    st.subheader("Segmentasi kota")
    if segments is not None:
        st.write("Segmentasi kota menggunakan jumlah pelanggan dan peluang pembelian ulang yang telah dikoreksi (shrinkage).")
        if {"pelanggan", "peluang_pembeli_ulang", "klaster"}.issubset(segments.columns):
            fig = px.scatter(
                segments, x="pelanggan", y="peluang_pembeli_ulang",
                color=segments["klaster"].astype(str),
                hover_name="city" if "city" in segments else None,
                hover_data=[c for c in ["state", "nama_klaster"] if c in segments.columns],
                title="Kelompok kota: ukuran pelanggan vs peluang pembelian ulang terkoreksi",
                labels={"klaster": "Klaster", "peluang_pembeli_ulang": "Peluang pembelian ulang"}
            )
            st.plotly_chart(fig, use_container_width=True)
        if segment_profile is not None:
            st.markdown("**Profil setiap klaster**")
            st.dataframe(segment_profile, use_container_width=True, hide_index=True)
    else:
        st.warning("segmen_kota.csv belum tersedia di data/output.")

with tab5:
    st.subheader("Rekomendasi tindakan")
    st.markdown("""
    1. **Uji coba daftar prioritas secara terbatas:** mulai dari kelompok top 5% sesuai kapasitas tim, lalu ukur respons aktual.
    2. **Jangan menghubungi pelanggan secara massal tanpa validasi:** bandingkan hasil kampanye dengan kelompok kontrol bila memungkinkan.
    3. **Perkaya data sebelum penggunaan operasional:** tambahkan riwayat transaksi, jenis produk, nilai pesanan, waktu sejak transaksi, dan ulasan pelanggan jika tersedia.
    """)
    st.subheader("Simulasi biaya dan manfaat")
    if scenarios is not None:
        st.dataframe(scenarios, use_container_width=True, hide_index=True)
        if "selisih_bersih_IDR" in scenarios.columns:
            fig = px.bar(scenarios, x="skenario", y="selisih_bersih_IDR",
                         title="Selisih bersih per skenario (IDR)")
            st.plotly_chart(fig, use_container_width=True)
        st.caption("Angka merupakan simulasi berdasarkan asumsi biaya kontak, nilai pesanan, dan margin; bukan dampak lapangan yang sudah terbukti.")
    st.subheader("Monitoring demonstratif")
    if monitoring is not None:
        st.dataframe(monitoring, use_container_width=True, hide_index=True)
        st.caption("Data pergeseran distribusi pada notebook merupakan demonstrasi/simulasi, bukan monitoring produksi aktual.")

st.divider()
st.caption(
    "Sumber: Brazilian E-Commerce Public Dataset by Olist. "
    "Dashboard prototipe akademik; keputusan bisnis perlu divalidasi dengan data transaksi dan uji lapangan."
)
