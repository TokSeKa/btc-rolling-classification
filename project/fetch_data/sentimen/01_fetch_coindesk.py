import os
import time
import requests
import pandas as pd
from datetime import datetime, timedelta

# ==========================================
# KONSTANTA GLOBAL
# ==========================================
API_ENDPOINT_URL = 'https://data-api.coindesk.com/news/v1/article/list'
ASSET_CATEGORY = "BTC"
ARTICLE_LIMIT_PER_REQUEST = 100
API_PARAMS = {
    "lang": "EN",
    "limit": ARTICLE_LIMIT_PER_REQUEST,
    "categories": ASSET_CATEGORY,
}

LOOKBACK_YEARS = 9
DAYS_IN_YEAR = 365
CURRENT_DATETIME = datetime.now()
TARGET_DATETIME = CURRENT_DATETIME - timedelta(days=LOOKBACK_YEARS * DAYS_IN_YEAR)

TIMESTAMP_TRACKER_FILE = 'last_ts.txt'
OUTPUT_CSV_FILE = 'coindesk_train.csv'

HTTP_STATUS_OK = 200
API_REQUEST_DELAY_SECONDS = 0.5
ERROR_RETRY_DELAY_SECONDS = 5

# ==========================================
# FUNGSI UTILITAS SISTEM
# ==========================================

def initialize_timestamp() -> int:
    if os.path.exists(TIMESTAMP_TRACKER_FILE):
        try:
            with open(TIMESTAMP_TRACKER_FILE, 'r') as file:
                lines = file.read().strip()
                if lines:
                    return int(lines)
        except Exception as e:
            print(f"Peringatan: Kegagalan pembacaan berkas pelacakan waktu. Menginisialisasi waktu saat ini sebagai titik awal. (Galat: {e})")
            
    return int(CURRENT_DATETIME.timestamp())

def load_processed_urls() -> set:
    # Memuat identitas URL ke memori (set) untuk meminimalisasi kompleksitas waktu (O(1)) saat pengecekan duplikasi pada tahap iterasi.
    if os.path.exists(OUTPUT_CSV_FILE):
        try:
            existing_dataframe = pd.read_csv(OUTPUT_CSV_FILE, usecols=['URL'])
            processed_urls = set(existing_dataframe['URL'].tolist())
            print(f"Berhasil memuat {len(processed_urls)} identitas URL unik dari penyimpanan lokal.")
            return processed_urls
        except pd.errors.EmptyDataError:
            pass
            
    print("Berkas data tidak ditemukan atau kosong. Memulai inisialisasi kumpulan URL baru.")
    return set()

def update_timestamp_tracker(timestamp: int):
    with open(TIMESTAMP_TRACKER_FILE, 'w') as file:
        file.write(f"{timestamp}\n")

# ==========================================
# LOGIKA INTI EKSTRAKSI
# ==========================================

def execute_extraction_pipeline():
    current_target_timestamp = initialize_timestamp()
    processed_urls = load_processed_urls()

    print("Memulai proses ekstraksi data historis artikel.")
    print(f"Batas akhir ekstraksi: {TARGET_DATETIME.strftime('%Y-%m-%d')}")

    while True:
        try:
            request_parameters = {**API_PARAMS, "to_ts": current_target_timestamp}
            response = requests.get(
                API_ENDPOINT_URL,
                params=request_parameters,
                headers={"Content-type": "application/json; charset=UTF-8"}
            )
            
            if response.status_code != HTTP_STATUS_OK:
                print(f"Terjadi kesalahan respons peladen. Kode status: {response.status_code}")
                time.sleep(ERROR_RETRY_DELAY_SECONDS)
                continue

            json_response = response.json()
            retrieved_articles = json_response.get('Data', [])

            if not retrieved_articles:
                print("Data tidak lagi ditemukan pada titik waktu ini. Iterasi dihentikan.")
                break

            unique_article_batch = []
            for article in retrieved_articles:
                url = article.get('URL')
                if url not in processed_urls:
                    processed_urls.add(url)
                    unique_article_batch.append(article)
            
            # Mekanisme pencegahan stagnansi iterasi (infinite loop) akibat respons identik dari peladen.
            if not unique_article_batch and retrieved_articles:
                print("Terdeteksi batch data duplikat. Mengurangi nilai timestamp untuk menghindari kebuntuan iterasi.")
                current_target_timestamp -= 1 
                continue

            if unique_article_batch:
                batch_dataframe = pd.DataFrame(unique_article_batch)
                file_already_exists = os.path.isfile(OUTPUT_CSV_FILE)
                batch_dataframe.to_csv(OUTPUT_CSV_FILE, mode='a', header=not file_already_exists, index=False)

            last_article = retrieved_articles[-1]
            oldest_article_timestamp = last_article['PUBLISHED_ON']
            last_article_title = last_article.get('TITLE', 'Tidak Ada Judul')
            oldest_article_datetime = datetime.fromtimestamp(oldest_article_timestamp)

            print(f"Timestamp: {oldest_article_datetime.strftime('%Y-%m-%d %H:%M:%S')} | Entri Unik: {len(unique_article_batch)} | Identitas Terakhir: {last_article_title[:30]}...")

            update_timestamp_tracker(oldest_article_timestamp)

            if oldest_article_datetime < TARGET_DATETIME:
                print("Batas akhir waktu ekstraksi telah tercapai.")
                break

            if current_target_timestamp == oldest_article_timestamp:
                current_target_timestamp = oldest_article_timestamp - 1
            else:
                current_target_timestamp = oldest_article_timestamp
            
            time.sleep(API_REQUEST_DELAY_SECONDS)

        except Exception as error:
            print(f"Terjadi interupsi sistem: {error}")
            time.sleep(ERROR_RETRY_DELAY_SECONDS)

    print("Proses ekstraksi data selesai sepenuhnya.")

if __name__ == "__main__":
    execute_extraction_pipeline()