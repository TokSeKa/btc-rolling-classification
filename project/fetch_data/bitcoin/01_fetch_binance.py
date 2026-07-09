import os
import pandas as pd
from datetime import timedelta
from dotenv import load_dotenv
from binance.client import Client

# ==========================================
# INISIALISASI VARIABEL GLOBAL & KREDENSIAL
# ==========================================
load_dotenv()

API_KEY = os.getenv("API_KEY")
API_SECRET = os.getenv("API_SECRET")
BINANCE_CLIENT = Client(API_KEY, API_SECRET)

CSV_FILE = 'btc_train.csv'
SYMBOL = 'BTCUSDT'
# Menggunakan konstanta bawaan library untuk memastikan presisi interval waktu.
INTERVAL = Client.KLINE_INTERVAL_1DAY
INTERVAL_DAYS_OFFSET = 1
LOOKBACK_DEFAULT = '9 years ago UTC'

# ==========================================
# FUNGSI UTAMA
# ==========================================

def fetch_historical_klines(symbol: str, interval: str, start_time_str: str) -> pd.DataFrame:
    print(f"Memulai pengambilan data historis {symbol} (Periode awal: {start_time_str})")
    try:
        klines = BINANCE_CLIENT.get_historical_klines(symbol, interval, start_time_str)
        if not klines:
            return None
        historical_data = pd.DataFrame(klines, columns=[
            'timestamp', 'open', 'high', 'low', 'close', 'volume',
            'close_time', 'quote_asset_volume', 'number_of_trades',
            'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'
        ])
        # Mengeliminasi metrik redundan untuk memfokuskan dataset pada perhitungan volatilitas dan tren pergerakan harga dasar.
        historical_data = historical_data[['timestamp', 'open', 'high', 'low', 'close', 'volume']]
        # Normalisasi representasi waktu absolut untuk sinkronisasi fitur time-series.
        historical_data['timestamp'] = pd.to_datetime(historical_data['timestamp'], unit='ms')
        numerical_columns = ['open', 'high', 'low', 'close', 'volume']
        historical_data[numerical_columns] = historical_data[numerical_columns].astype(float)
        return historical_data
    except Exception as e:
        print(f"Terjadi kesalahan teknis saat pengambilan data: {e}")
        return None

def initialize_full_download():
    print(f"Berkas {CSV_FILE} tidak ditemukan atau kosong. Memulai inisialisasi pengunduhan penuh (Rentang: {LOOKBACK_DEFAULT}).")
    historical_data = fetch_historical_klines(SYMBOL, INTERVAL, LOOKBACK_DEFAULT)
    
    if historical_data is not None:
        historical_data.to_csv(CSV_FILE, index=False)
        print("Proses pengunduhan dan penulisan berkas selesai.")

def update_existing_data(existing_dataframe: pd.DataFrame):
    last_recorded_date = existing_dataframe['timestamp'].max()
    print(f"Perekaman waktu terakhir pada penyimpanan lokal: {last_recorded_date}")
    
    # Menambahkan offset waktu untuk mencegah duplikasi entri data pada titik temu temporal.
    new_start_date = last_recorded_date + timedelta(days=INTERVAL_DAYS_OFFSET)
    start_time_str = str(new_start_date)
    
    new_historical_data = fetch_historical_klines(SYMBOL, INTERVAL, start_time_str)
    
    if new_historical_data is not None and not new_historical_data.empty:
        print(f"Terdapat {len(new_historical_data)} entri data baru untuk ditambahkan.")
        new_historical_data.to_csv(CSV_FILE, mode='a', header=False, index=False)
        print("Integrasi data pembaruan selesai.")
    else:
        print("Data mutakhir. Tidak ada pembaruan tambahan yang diperlukan.")

def main():
    if os.path.exists(CSV_FILE):
        print(f"Berkas {CSV_FILE} terdeteksi. Memvalidasi ketersediaan pembaruan data.")
        try:
            existing_dataframe = pd.read_csv(CSV_FILE)
            if existing_dataframe.empty:
                raise pd.errors.EmptyDataError
                
            existing_dataframe['timestamp'] = pd.to_datetime(existing_dataframe['timestamp'])
            update_existing_data(existing_dataframe)
            
        except pd.errors.EmptyDataError:
            initialize_full_download()
    else:
        initialize_full_download()

if __name__ == "__main__":
    main()