import pandas as pd
import datetime
import yfinance as yf
import os

# ==========================================
# KONFIGURASI DAN PENGAMBILAN DATA
# ==========================================

# 1. Tentukan rentang waktu
start_date = datetime.datetime(2017, 8, 16)
end_date = datetime.datetime.now()

# 2. Daftar Ticker
tickers = ['GC=F', 'DX-Y.NYB', '^VIX']
# Download data Harian (Interval '1d')
yahoo_data = yf.download(tickers, start=start_date, end=end_date, interval='1d')

print("Data mentah berhasil diunduh.")

# ==========================================
# EKSTRAKSI FITUR (PILIHAN OHLCV)
# ==========================================

# 3. Ekstraksi Data Emas (OHLCV Lengkap)
df_emas = yahoo_data.xs('GC=F', axis=1, level=1)[['Close']].copy()
df_emas = df_emas.rename(columns={'Close': 'emas_close'})

# 4. Ekstraksi Data Indeks Dolar / DXY (TANPA VOLUME)
df_dxy = yahoo_data.xs('DX-Y.NYB', axis=1, level=1)[['Close']].copy()
df_dxy = df_dxy.rename(columns={'Close': 'dxy_close'})

# 5. Ekstraksi Data VIX (TANPA VOLUME)
df_vix = yahoo_data.xs('^VIX', axis=1, level=1)[['Close']].copy()
df_vix = df_vix.rename(columns={'Close': 'vix_close'})

# ==========================================
# PENGGABUNGAN & HANDLING WEEKEND
# ==========================================

print("\nMenggabungkan dan memproses data...")

# 6. Gabungkan Emas + DXY + VIX
final_macro_df = pd.concat([df_emas, df_dxy, df_vix], axis=1)

# 7. Upsampling: Pastikan Frequency Harian (Daily) & Isi Data Weekend
final_macro_df = final_macro_df.resample('D').ffill()

# 8. Bersihkan Data
# Hapus baris NaN di awal
final_macro_df = final_macro_df.dropna()

# ==========================================
# CEK HASIL & PENYIMPANAN
# ==========================================

print("\n--- DATA MAKRO FINAL (HARIAN) ---")
print(final_macro_df.tail())

print("\nInfo DataFrame Final:")
final_macro_df.info()

# 9. Simpan ke CSV
# Menggunakan penanganan jika dijalankan di environment interaktif seperti Jupyter Notebook
try:
    current_folder = os.path.dirname(os.path.abspath(__file__))
except NameError:
    current_folder = os.getcwd()

output_path = os.path.join(current_folder, 'makro_train.csv')

final_macro_df.to_csv(output_path)
print(f"\nData berhasil disimpan ke: {output_path}")