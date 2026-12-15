# Rolling Window Bitcoin Direction Prediction with Sentiment and Macroeconomic Data

**Undergraduate Thesis Project**  
**Author:** Tok Se Ka (220711904)  
**Program:** Informatics, Faculty of Industrial Technology, Universitas Atma Jaya Yogyakarta, 2026  
**Thesis Title:** Pengembangan Model Rolling Window untuk Prediksi Arah Pergerakan Bitcoin dengan Integrasi Data Sentimen dan Makroekonomi

---

## Overview

Bitcoin exhibits extreme volatility, creating significant financial risk. Most existing price-direction prediction models are static and quickly become obsolete when market regimes shift. This thesis develops and evaluates an adaptive **Periodic Non-Anchored Rolling-Window Retraining** framework, combined with multi-source data integration: historical price OHLCV, news sentiment, and macroeconomic indicators.

The task is framed as **binary directional classification** (up or down) rather than exact price regression. Insignificant price movements are isolated using `WASIT_LOW` and `WASIT_HIGH` bounds so the model learns meaningful direction rather than noise.

Three model families are benchmarked across multiple rolling periods:

- **LSTM** (Long Short-Term Memory)
- **GRU** (Gated Recurrent Unit)
- **XGBoost** (Extreme Gradient Boosting)

Hyperparameter search is performed with **Optuna** (50 trials per period per feature variant). Evaluation combines classical classification metrics, non-parametric statistical tests over 50 independent estimators, and a historical trading simulation.

---

## Key Highlights

- Built a full pipeline: data fetching, cleaning, forward-fill imputation, feature engineering, leakage-safe scaling, sliding-window tensor construction, Optuna tuning, rolling retraining, statistical testing, and financial simulation.
- Evaluated **16 feature combinations** across BTC baseline, Gold (Emas), DXY, VIX, News Sentiment, and their combinations.
- Used **rolling walk-forward retraining** (6 windows producing 5 evaluation periods; 6 periods in the GRU Optuna notebook implementation) to address concept drift.
- Tuned **hidden_dim, batch_size, learning_rate, and dropout** with Optuna using macro F1 as the objective.
- Handled class imbalance with dynamic positive-class weighting in `BCEWithLogitsLoss`.
- Applied anti-leakage controls: scaler fit only on training folds, historical bridge window into test folds, early stopping, gradient clipping, and fixed random seeds.
- Benchmarked stability with **Wilcoxon Rank-Sum, Friedman, Nemenyi, and Demšar average rank** over 50 independent estimators.
- Simulated historical trading performance, including ROI, Maximum Drawdown, equity curve, and comparison against passive buy-and-hold.

---

## Main Findings

1. **Periodic retraining is conditionally beneficial, not universally superior.** Its advantage depends on data type and market regime.
2. **External features are selective.**
   - **VIX and Gold** proved beneficial.
   - **News sentiment was destructive** in this setup, showing a sentiment paradox rather than incremental signal.
3. **XGBoost was the most optimal and stable architecture**, with the lowest Demšar average rank and low F1-Macro standard deviation, and better resistance to curse of dimensionality.
4. **LSTM demonstrated adaptability** to market regime shifts. **GRU showed structural limitations** in this setup.
5. **Period 3 anomaly:** a mass failure across models occurred during a strongly bearish market phase, highlighting regime dependency.
6. **Financial simulation:** the best XGBoost Baseline configuration achieved **ROI 24.97%** with **Maximum Drawdown -18.75%**, outperforming passive buy-and-hold in the tested period.
7. **No universal winner exists.** The main scientific contribution is empirical proof that model effectiveness is condition-dependent, which also serves as a foundation for a decision-support prototype.

---

## Dataset and Feature Engineering

| Component | Detail |
|---|---|
| Period | Daily data, August 2017 to 2026 |
| Base market | BTC OHLCV log returns |
| Macro indicators | Gold (Emas), DXY, VIX |
| News features | Daily sentiment score, log article count, news spike indicator |
| Target | Binary direction (Up / Down) |
| Target isolation | `WASIT_LOW` and `WASIT_HIGH` neutral-zone bounds |
| Leakage prevention | Forward-fill imputation, MinMaxScaler fit on train only, bridge window |
| Window size | 30 time steps |
| Feature variants | 16 combinations, from pure BTC to BTC + Gold + DXY + VIX + News |

---

## Methodology

### 1. Dataset Development
- Historical BTC data fetched programmatically.
- Macro tickers fetched from Yahoo Finance.
- News articles collected and aggregated into daily sentiment features.
- Forward-fill imputation for missing dates.
- Forward-walking sliding window split into train, validation, selection, and test sets.

### 2. Model Development
- Data exploration: time-series plots, correlation matrix, rolling correlation, Granger causality, Kruskal-Wallis, VIF.
- Feature engineering: log returns, external feature construction, binary target construction.
- Model configuration: LSTM, GRU, XGBoost, Optuna search space.
- Training controls: Adam, weight decay `1e-5`, gradient clipping `1.0`, early stopping patience `20`, max epochs `200`.
- Class imbalance: dynamic `pos_weight` from training class ratio.

### 3. Evaluation
- Metrics: Accuracy, Precision, Recall, F1-Score, F1-Macro, F1-Long, F1-Short.
- Statistical tests over 50 estimators: Wilcoxon Rank-Sum, Friedman, Nemenyi, Demšar average rank.
- Stability analysis: standard deviation of classification metrics across estimators.
- Financial simulation: ROI, Maximum Drawdown, equity curve, buy-and-hold benchmark.

---

## Repository Structure

```text
.
├── data/
│   ├── raw/                  # Raw BTC, macro, and news data
│   └── processed/            # Cleaned daily dataset and split files
├── hasil_split_data/         # TRAIN_{period}.csv and TEST_{period}.csv
├── model/
│   └── Optuna/
│       ├── GRU/
│       ├── LSTM/
│       └── XGBoost/
│           └── Masa_XX/
│               ├── backup_resep_Masa_XX.json
│               ├── Laporan_Optuna_Masa_XX.txt
│               └── Grafik_Optuna/
├── notebooks/
│   ├── 01_data_collection.ipynb
│   ├── 02_data_preparation.ipynb
│   ├── 03_optuna_gru.ipynb
│   ├── 04_optuna_lstm.ipynb
│   ├── 05_optuna_xgboost.ipynb
│   └── 06_evaluation_and_simulation.ipynb
├── src/
│   ├── data/
│   ├── features/
│   ├── models/
│   ├── tuning/
│   ├── evaluation/
│   └── simulation/
├── requirements.txt
└── README.md