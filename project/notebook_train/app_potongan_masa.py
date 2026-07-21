# # -*- coding: utf-8 -*-
# """
# app_potongan_masa.py
# =====================================================================
# Dashboard interaktif: chart harga BTC + visualisasi PERPOTONGAN sliding window
# (Cycle 0-5) beserta pembagian internal 80/10/10 dan jendela uji 100 hari.

# Tujuan: saat sidang, kamu bisa menunjuk chart dan berkata
#   "Lihat Pak, di Masa 3 bagian INI sudah dibuang dan bagian INI baru masuk."

# Skema (sesuai 02_data_pipeline.ipynb & 04_factory_*.ipynb):
#   - Jendela latih  = 7*365 = 2555 hari
#   - Jendela uji    = 100 hari (di luar jendela latih)
#   - Digeser        = 100 hari tiap cycle
#   - Di dalam jendela latih: Train 80% / Val 10% / Select 10%
#   - Masa 1-5 pada skripsi = Cycle 1-5. Cycle 0 = model statis (dilatih 1x).

# Cara pakai:
#   1) Pastikan btc_raw.csv (kolom: timestamp, open, high, low, close, volume)
#      berada di folder yang sama.
#   2) Jalankan:  streamlit run app_potongan_masa.py
# """
# import os
# import numpy as np
# import pandas as pd
# import streamlit as st
# import plotly.graph_objects as go

# st.set_page_config(page_title="Potongan Masa BTC", layout="wide")

# # ------------------------------------------------------------------ konstanta
# BH_ROI = {0: None, 1: -17.33, 2: 29.24, 3: 4.04, 4: -17.02, 5: -18.05}  # ROI Buy&Hold per masa (notebook 06)
# C_TRAIN = "#2C5FA8"; C_VAL = "#E1A100"; C_SEL = "#7E57C2"
# C_UP = "#1B7A2E"; C_DOWN = "#C0392B"; C_CHOP = "#B8860B"; C_NEU = "#9AA0A6"
# C_DROP = "#E74C3C"; C_ADD = "#1B7A2E"

# def regime_color(v):
#     if v is None: return C_NEU
#     if v < 0: return C_DOWN
#     if v < 8: return C_CHOP
#     return C_UP

# # ------------------------------------------------------------------ data
# @st.cache_data(show_spinner=False)
# def load_data(path):
#     df = pd.read_csv(path)
#     tcol = "timestamp" if "timestamp" in df.columns else \
#         next((c for c in df.columns if any(k in c.lower() for k in ("time", "date", "tanggal"))), df.columns[0])
#     ccol = "close" if "close" in df.columns else \
#         next((c for c in df.columns if c.lower() in ("close", "harga", "price", "adj close")), None)
#     df[tcol] = pd.to_datetime(df[tcol])
#     df = df.sort_values(tcol).reset_index(drop=True)
#     return df, tcol, ccol

# st.sidebar.header("⚙️ Pengaturan")
# default_path = "../data/btc_raw.csv"  
# data_path = st.sidebar.text_input("Path data BTC", default_path)
# up = st.sidebar.file_uploader("…atau unggah CSV", type=["csv"])
# try:
#     df, TCOL, CCOL = load_data(up if up is not None else data_path)
# except Exception as e:
#     st.error(f"Gagal memuat data ({e}). Taruh btc_raw.csv di folder ini atau unggah lewat sidebar.")
#     st.stop()

# t = df[TCOL]; n = len(df)
# has_ohlc = all(c in df.columns for c in ["open", "high", "low", "close"])

# # ------------------------------------------------------------------ parameter skema (bisa diubah)
# with st.sidebar.expander("Parameter skema (lanjutan)", expanded=False):
#     TRAIN = st.number_input("Jendela latih (hari)", value=2555, step=5)
#     TEST = st.number_input("Jendela uji (hari)", value=100, step=10)
#     STEP = st.number_input("Geser per cycle (hari)", value=100, step=10)
#     RT = st.number_input("Rasio Train", value=0.80, step=0.05, format="%.2f")
#     RV = st.number_input("Rasio Val", value=0.10, step=0.05, format="%.2f")

# def geom(cyc):
#     w0 = cyc * STEP; w1 = w0 + TRAIN
#     tr = w0 + int(TRAIN * RT); va = w0 + int(TRAIN * (RT + RV))
#     te0 = w1; te1 = min(w1 + TEST, n)
#     return dict(w0=w0, tr=tr, va=va, w1=w1, te0=te0, te1=te1, drop=(0, w0), add=(TRAIN, w1))

# def D(i):  # index -> tanggal (dibatasi rentang data)
#     return t.iloc[int(np.clip(i, 0, n - 1))]

# n_cycles = max(0, (n - TRAIN) // STEP)  # cycle valid (test penuh) ~ 0..5

# # ------------------------------------------------------------------ kontrol tampilan
# st.sidebar.subheader("Tampilan")
# mode = st.sidebar.radio("Mode", ["Fokus satu masa", "Overview semua masa"])
# show_split = st.sidebar.checkbox("Tampilkan split 80/10/10", True)
# show_test = st.sidebar.checkbox("Tampilkan jendela uji (100 hari)", True)
# show_dropadd = st.sidebar.checkbox("Tampilkan zona dibuang & masuk (vs statis)", True)
# log_scale = st.sidebar.checkbox("Skala log harga", True)
# use_candle = st.sidebar.checkbox("Candlestick (bukan garis)", False)

# # BARU: Checkbox untuk memotong dataframe asli agar Y-axis Plotly bisa auto-scale
# auto_slice = st.sidebar.checkbox("✂️ Potong Data ke Jendela Ini Saja (Auto-scale Y)", True) if mode == "Fokus satu masa" else False

# # Fungsi plot diubah agar bisa menerima potongan dataframe (bukan selalu data utuh)
# def price_trace(data_subset):
#     t_sub = data_subset[TCOL]
#     if use_candle and has_ohlc:
#         return go.Candlestick(x=t_sub, open=data_subset["open"], high=data_subset["high"], low=data_subset["low"], close=data_subset["close"],
#                               name="BTC", increasing_line_color="#26A69A", decreasing_line_color="#EF5350")
#     return go.Scatter(x=t_sub, y=data_subset[CCOL], mode="lines", name="Harga BTC",
#                       line=dict(color="#1F2A44", width=1.1))

# def vrect(fig, i0, i1, color, opacity, text=None, line_w=0):
#     if i1 <= i0: return
#     fig.add_vrect(x0=D(i0), x1=D(i1 - 1), fillcolor=color, opacity=opacity,
#                   layer="below", line_width=line_w, line_color=color,
#                   annotation_text=text, annotation_position="top left",
#                   annotation_font_size=10, annotation_font_color=color)

# st.title("📈 Perpotongan Sliding Window pada Harga BTC")
# st.caption("Masa 1–5 (skripsi) = Cycle 1–5. Cycle 0 = model **statis** (dilatih sekali pada jendela pertama). "
#            "Jendela latih 7 tahun digeser 100 hari tiap cycle; di dalamnya dibagi Train 80% / Val 10% / Select 10%, "
#            "lalu diuji pada 100 hari berikutnya.")

# # ============================================================ FOKUS SATU MASA
# if mode == "Fokus satu masa":
#     cyc = st.sidebar.slider("Pilih Cycle / Masa", 0, int(max(n_cycles, 5)), 3)
#     g = geom(cyc)
#     reg = BH_ROI.get(cyc)
    
#     # LOGIKA BARU: Potong data jika auto_slice aktif
#     if auto_slice:
#         # Kasih padding sedikit biar zona merah "dibuang" dan hijau "masuk" tetap kelihatan sepotong
#         pad_awal = 150
#         pad_akhir = 150
        
#         # Start dari sedikit sebelum w0, stop di sedikit setelah te1
#         start_idx = max(0, g["w0"] - pad_awal)
#         end_idx = min(n, g["add"][1] + pad_akhir)
        
#         df_plot = df.iloc[start_idx:end_idx]
#     else:
#         df_plot = df

#     fig = go.Figure(); fig.add_trace(price_trace(df_plot))
    
#     if show_split:
#         vrect(fig, g["w0"], g["tr"], C_TRAIN, 0.14, "Train 80%")
#         vrect(fig, g["tr"], g["va"], C_VAL, 0.20, "Val 10%")
#         vrect(fig, g["va"], g["w1"], C_SEL, 0.20, "Select 10%")
#     else:
#         vrect(fig, g["w0"], g["w1"], C_TRAIN, 0.10, "Jendela latih 7 thn")
#     if show_test:
#         vrect(fig, g["te0"], g["te1"], regime_color(reg), 0.38,
#               f"UJI Masa {cyc}" + (f" ({reg:+.0f}%)" if reg is not None else ""))
#     if show_dropadd:
#         vrect(fig, g["drop"][0], g["drop"][1], C_DROP, 0.13, "DIBUANG vs statis")
#         vrect(fig, g["add"][0], g["add"][1], C_ADD, 0.10, "MASUK vs statis")
    
#     # Matikan rangeslider otomatis kalau auto_slice aktif, karena rangeslider bikin Y-axis kaku
#     show_rangeslider = use_candle if not auto_slice else False
    
#     fig.update_layout(template="plotly_white", height=620, hovermode="x unified",
#                       xaxis_rangeslider_visible=show_rangeslider, margin=dict(l=10, r=10, t=30, b=10),
#                       yaxis_title="Harga BTC (USD)", legend=dict(orientation="h", y=1.02, x=0))
#     if log_scale: fig.update_yaxes(type="log")
#     st.plotly_chart(fig, use_container_width=True)

#     # panel info tanggal
#     def rng(a, b): return f"{D(a).date()} → {D(b - 1).date()}  ({int(b - a)} hari)"
#     c1, c2 = st.columns(2)
#     with c1:
#         st.markdown(f"### Cycle {cyc}" + (f" = Masa {cyc}" if cyc >= 1 else " (basis statis)"))
#         st.markdown(f"- **Jendela latih:** {rng(g['w0'], g['w1'])}")
#         st.markdown(f"  - Train 80%: {rng(g['w0'], g['tr'])}")
#         st.markdown(f"  - Val 10%: {rng(g['tr'], g['va'])}")
#         st.markdown(f"  - Select 10%: {rng(g['va'], g['w1'])}")
#         st.markdown(f"- **Jendela uji (100 hari):** {rng(g['te0'], g['te1'])}")
#         if reg is not None:
#             st.markdown(f"- **Rezim pasar saat uji (Buy & Hold):** {reg:+.2f}%")
#     with c2:
#         st.markdown("### Perubahan vs model statis")
#         if g["drop"][1] > g["drop"][0]:
#             st.markdown(f"- 🔴 **Dibuang:** {rng(g['drop'][0], g['drop'][1])}")
#         else:
#             st.markdown("- 🔴 **Dibuang:** — (ini basis statis)")
#         if g["add"][1] > g["add"][0]:
#             st.markdown(f"- 🟢 **Masuk:** {rng(g['add'][0], g['add'][1])}")
#         else:
#             st.markdown("- 🟢 **Masuk:** —")
#         st.info("Poin sidang: model berkala membuang data terlama (depan) dan menyerap data terbaru (belakang); "
#                 "model statis mempertahankan seluruh jendela awal.")

# # ============================================================ OVERVIEW
# else:
#     fig = go.Figure(); fig.add_trace(price_trace(df))
#     ymax = float(np.nanmax(df[CCOL]))
#     for cyc in range(0, int(max(n_cycles, 5)) + 1):
#         g = geom(cyc)
#         if g["te0"] >= n: break
#         reg = BH_ROI.get(cyc)
#         vrect(fig, g["te0"], g["te1"], regime_color(reg), 0.45,
#               f"M{cyc}" + (f" {reg:+.0f}%" if reg is not None else ""))
#     if show_dropadd:
#         vrect(fig, 0, int(max(n_cycles, 5)) * STEP, C_DROP, 0.07, "Zona dibuang bertahap")
#     fig.update_layout(template="plotly_white", height=620, hovermode="x unified",
#                       xaxis_rangeslider_visible=use_candle, margin=dict(l=10, r=10, t=30, b=10),
#                       yaxis_title="Harga BTC (USD)", legend=dict(orientation="h", y=1.02, x=0))
#     if log_scale: fig.update_yaxes(type="log")
#     st.plotly_chart(fig, use_container_width=True)
#     st.markdown("Kotak berwarna = jendela **uji** tiap cycle (hijau=naik, kuning=choppy, merah=turun). "
#                 "Zona merah tipis di kiri = data yang dibuang model berkala saat jendela bergulir.")

# st.divider()
# st.caption("Catatan: perpotongan dihitung ulang dari btc_raw.csv memakai skema yang sama persis "
#            "(TRAIN=2555, TEST=100, geser=100, 80/10/10). Batas kalender bisa bergeser beberapa hari "
#            "bila dataset olahan (data_olah.csv) membuang baris warm-up di awal.")

# -*- coding: utf-8 -*-
"""
app_potongan_masa.py
=====================================================================
Dashboard interaktif: chart harga BTC + visualisasi PERPOTONGAN sliding window
(Cycle 0-5) beserta pembagian internal 80/10/10 dan jendela uji 100 hari.
"""
import os
import numpy as np
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

st.set_page_config(page_title="Potongan Masa BTC", layout="wide")

# ------------------------------------------------------------------ konstanta warna
C_TRAIN = "#2C5FA8"; C_VAL = "#E1A100"; C_SEL = "#7E57C2"
C_UP = "#1B7A2E"; C_DOWN = "#C0392B"; C_CHOP = "#B8860B"; C_NEU = "#9AA0A6"
C_DROP = "#E74C3C"; C_ADD = "#1B7A2E"

def regime_color(regime_str):
    if regime_str == "Bullish": return C_UP
    if regime_str == "Bearish": return C_DOWN
    if regime_str == "Sideways": return C_CHOP
    return C_NEU

# ------------------------------------------------------------------ data
@st.cache_data(show_spinner=False)
def load_data(path):
    df = pd.read_csv(path)
    tcol = "timestamp" if "timestamp" in df.columns else \
        next((c for c in df.columns if any(k in c.lower() for k in ("time", "date", "tanggal"))), df.columns[0])
    ccol = "close" if "close" in df.columns else \
        next((c for c in df.columns if c.lower() in ("close", "harga", "price", "adj close")), None)
    df[tcol] = pd.to_datetime(df[tcol])
    df = df.sort_values(tcol).reset_index(drop=True)
    return df, tcol, ccol

st.sidebar.header("⚙️ Pengaturan Data & Skema")
default_path = "../data/btc_raw.csv"  
data_path = st.sidebar.text_input("Path data BTC", default_path)
up = st.sidebar.file_uploader("…atau unggah CSV", type=["csv"])
try:
    df, TCOL, CCOL = load_data(up if up is not None else data_path)
except Exception as e:
    st.error(f"Gagal memuat data ({e}). Taruh btc_raw.csv di folder ini atau unggah lewat sidebar.")
    st.stop()

t = df[TCOL]; n = len(df)
has_ohlc = all(c in df.columns for c in ["open", "high", "low", "close"])

with st.sidebar.expander("Parameter skema (lanjutan)", expanded=False):
    TRAIN = st.number_input("Jendela latih (hari)", value=2555, step=5)
    TEST = st.number_input("Jendela uji (hari)", value=100, step=10)
    STEP = st.number_input("Geser per cycle (hari)", value=100, step=10)
    RT = st.number_input("Rasio Train", value=0.80, step=0.05, format="%.2f")
    RV = st.number_input("Rasio Val", value=0.10, step=0.05, format="%.2f")

# ------------------------------------------------------------------ PENENTUAN REGIME OTOMATIS
st.sidebar.subheader("📊 Definisi Kondisi Pasar")
sideways_threshold = st.sidebar.number_input(
    "Batas Toleransi Sideways (±%)", 
    value=5.0, step=1.0, 
    help="Jika ROI kumulatif selama jendela uji berada di antara minus batas ini hingga plus batas ini, pasar dianggap Sideways."
)

def hitung_roi_dan_regime(data_df, idx_start, idx_end, threshold):
    """Menghitung ROI Buy & Hold secara dinamis dan menentukan regim pasar"""
    if idx_start >= len(data_df) or idx_end > len(data_df) or idx_start >= idx_end:
        return None, "Unknown"
    
    # Ambil harga pada hari pertama (start) dan hari terakhir (end - 1)
    harga_awal = data_df.loc[idx_start, CCOL]
    harga_akhir = data_df.loc[idx_end - 1, CCOL]
    
    # Rumus persentase return absolut
    roi = ((harga_akhir - harga_awal) / harga_awal) * 100.0
    
    # Menentukan regime dari angka ROI
    if roi > threshold:
        regime = "Bullish"
    elif roi < -threshold:
        regime = "Bearish"
    else:
        regime = "Sideways"
        
    return roi, regime

# ------------------------------------------------------------------ geom fungsi
def geom(cyc):
    w0 = cyc * STEP; w1 = w0 + TRAIN
    tr = w0 + int(TRAIN * RT); va = w0 + int(TRAIN * (RT + RV))
    te0 = w1; te1 = min(w1 + TEST, n)
    return dict(w0=w0, tr=tr, va=va, w1=w1, te0=te0, te1=te1, drop=(0, w0), add=(TRAIN, w1))

def D(i):  # index -> tanggal (dibatasi rentang data)
    return t.iloc[int(np.clip(i, 0, n - 1))]

n_cycles = max(0, (n - TRAIN) // STEP)  

# ------------------------------------------------------------------ kontrol tampilan
st.sidebar.subheader("Tampilan")
mode = st.sidebar.radio("Mode", ["Fokus satu masa", "Overview semua masa"])
show_split = st.sidebar.checkbox("Tampilkan split 80/10/10", True)
show_test = st.sidebar.checkbox("Tampilkan jendela uji (100 hari)", True)
show_dropadd = st.sidebar.checkbox("Tampilkan zona dibuang & masuk (vs statis)", True)
log_scale = st.sidebar.checkbox("Skala log harga", True)
use_candle = st.sidebar.checkbox("Candlestick (bukan garis)", False)

auto_slice = st.sidebar.checkbox("✂️ Potong Data ke Jendela Ini Saja (Auto-scale Y)", True) if mode == "Fokus satu masa" else False

def price_trace(data_subset):
    t_sub = data_subset[TCOL]
    if use_candle and has_ohlc:
        return go.Candlestick(x=t_sub, open=data_subset["open"], high=data_subset["high"], low=data_subset["low"], close=data_subset["close"],
                              name="BTC", increasing_line_color="#26A69A", decreasing_line_color="#EF5350")
    return go.Scatter(x=t_sub, y=data_subset[CCOL], mode="lines", name="Harga BTC",
                      line=dict(color="#1F2A44", width=1.1))

def vrect(fig, i0, i1, color, opacity, text=None, line_w=0):
    if i1 <= i0: return
    fig.add_vrect(x0=D(i0), x1=D(i1 - 1), fillcolor=color, opacity=opacity,
                  layer="below", line_width=line_w, line_color=color,
                  annotation_text=text, annotation_position="top left",
                  annotation_font_size=10, annotation_font_color=color)

st.title("📈 Perpotongan Sliding Window pada Harga BTC")
st.caption("Masa 1–5 (skripsi) = Cycle 1–5. Cycle 0 = model **statis** (dilatih sekali pada jendela pertama).")

# ============================================================ FOKUS SATU MASA
if mode == "Fokus satu masa":
    cyc = st.sidebar.slider("Pilih Cycle / Masa", 0, int(max(n_cycles, 5)), 3)
    g = geom(cyc)
    
    # Hitung ROI & Regime DARI DATA MENTAH
    roi_val, regime_val = hitung_roi_dan_regime(df, g["te0"], g["te1"], sideways_threshold)
    
    if auto_slice:
        pad_awal = 150
        pad_akhir = 150
        start_idx = max(0, g["w0"] - pad_awal)
        end_idx = min(n, g["add"][1] + pad_akhir)
        df_plot = df.iloc[start_idx:end_idx]
    else:
        df_plot = df

    fig = go.Figure(); fig.add_trace(price_trace(df_plot))
    
    if show_split:
        vrect(fig, g["w0"], g["tr"], C_TRAIN, 0.14, "Train 80%")
        vrect(fig, g["tr"], g["va"], C_VAL, 0.20, "Val 10%")
        vrect(fig, g["va"], g["w1"], C_SEL, 0.20, "Select 10%")
    else:
        vrect(fig, g["w0"], g["w1"], C_TRAIN, 0.10, "Jendela latih 7 thn")
    if show_test:
        label_uji = f"UJI Masa {cyc} ({regime_val}: {roi_val:+.2f}%)" if roi_val is not None else f"UJI Masa {cyc}"
        vrect(fig, g["te0"], g["te1"], regime_color(regime_val), 0.38, label_uji)
    if show_dropadd:
        vrect(fig, g["drop"][0], g["drop"][1], C_DROP, 0.13, "DIBUANG vs statis")
        vrect(fig, g["add"][0], g["add"][1], C_ADD, 0.10, "MASUK vs statis")
    
    show_rangeslider = use_candle if not auto_slice else False
    
    fig.update_layout(template="plotly_white", height=620, hovermode="x unified",
                      xaxis_rangeslider_visible=show_rangeslider, margin=dict(l=10, r=10, t=30, b=10),
                      yaxis_title="Harga BTC (USD)", legend=dict(orientation="h", y=1.02, x=0))
    if log_scale: fig.update_yaxes(type="log")
    st.plotly_chart(fig, use_container_width=True)

    def rng(a, b): return f"{D(a).date()} → {D(b - 1).date()}  ({int(b - a)} hari)"
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(f"### Cycle {cyc}" + (f" = Masa {cyc}" if cyc >= 1 else " (basis statis)"))
        st.markdown(f"- **Jendela latih:** {rng(g['w0'], g['w1'])}")
        st.markdown(f"  - Train 80%: {rng(g['w0'], g['tr'])}")
        st.markdown(f"  - Val 10%: {rng(g['tr'], g['va'])}")
        st.markdown(f"  - Select 10%: {rng(g['va'], g['w1'])}")
        st.markdown(f"- **Jendela uji (100 hari):** {rng(g['te0'], g['te1'])}")
        
        # Tambahan info kuantitatif pembuktian regime
        if roi_val is not None:
            st.markdown(f"- **Kondisi Pasar Terkuantifikasi:** **{regime_val}** (ROI: **{roi_val:+.2f}%**)")
            st.caption(f"*Bukti Matematis: Menggunakan batas kumulatif harga ±{sideways_threshold}%.*")
            
    with c2:
        st.markdown("### Perubahan vs model statis")
        if g["drop"][1] > g["drop"][0]:
            st.markdown(f"- 🔴 **Dibuang:** {rng(g['drop'][0], g['drop'][1])}")
        else:
            st.markdown("- 🔴 **Dibuang:** — (ini basis statis)")
        if g["add"][1] > g["add"][0]:
            st.markdown(f"- 🟢 **Masuk:** {rng(g['add'][0], g['add'][1])}")
        else:
            st.markdown("- 🟢 **Masuk:** —")
        st.info("Poin sidang: model berkala membuang data terlama (depan) dan menyerap data terbaru (belakang); "
                "model statis mempertahankan seluruh jendela awal.")

# ============================================================ OVERVIEW
else:
    fig = go.Figure(); fig.add_trace(price_trace(df))
    ymax = float(np.nanmax(df[CCOL]))
    for cyc in range(0, int(max(n_cycles, 5)) + 1):
        g = geom(cyc)
        if g["te0"] >= n: break
        
        # Hitung on-the-fly untuk overview
        roi_val, regime_val = hitung_roi_dan_regime(df, g["te0"], g["te1"], sideways_threshold)
        
        label_overview = f"M{cyc} ({roi_val:+.0f}%)" if roi_val is not None else f"M{cyc}"
        vrect(fig, g["te0"], g["te1"], regime_color(regime_val), 0.45, label_overview)
        
    if show_dropadd:
        vrect(fig, 0, int(max(n_cycles, 5)) * STEP, C_DROP, 0.07, "Zona dibuang bertahap")
        
    fig.update_layout(template="plotly_white", height=620, hovermode="x unified",
                      xaxis_rangeslider_visible=use_candle, margin=dict(l=10, r=10, t=30, b=10),
                      yaxis_title="Harga BTC (USD)", legend=dict(orientation="h", y=1.02, x=0))
    if log_scale: fig.update_yaxes(type="log")
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("Kotak berwarna = jendela **uji** tiap cycle (hijau=naik, kuning=sideways, merah=turun). "
                "Warna otomatis menyesuaikan batas *threshold* yang kamu tentukan di menu samping.")

st.divider()
st.caption("Catatan: perpotongan dihitung otomatis dari btc_raw.csv memakai skema geser kalender. "
           "Kondisi tren (Bullish/Bearish/Sideways) ditentukan secara kuantitatif murni berdasarkan persentase return di dalam jendela ujinya.")