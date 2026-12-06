# Retail demand forecasting

Daily sales forecast for 28 days ahead, 8 stores × 8 product families of Corporación Favorita.
Data: Kaggle [Store Sales](https://www.kaggle.com/competitions/store-sales-time-series-forecasting).
Best model: mean of Prophet and LightGBM, backtest WAPE 11.8% (best simple baseline: 15.1%).

## Structure

```
demand-forecast/
├── data/raw/          # Kaggle CSVs (not in the repo, see data/raw/README.md)
├── data/processed/    # subset.parquet, used by the tests
├── notebooks/         # 01_eda … 06_evaluation
├── src/               # data, features, models, backtest, training
├── models/            # trained models, metrics, backtest forecasts
├── tests/             # data leakage checks
├── api/               # Flask API + its tests
├── web/               # React + Vite + MUI, nginx
└── docker-compose.yml
```

## Run

```bash
docker compose up --build
```

App: http://localhost:8081, API: http://localhost:8001/api/health

Without Docker:

```bash
pip install -r requirements.txt
pytest

cd api
PYTHONPATH=.. flask --app app.main run --port 8001
# PowerShell: $env:PYTHONPATH=".."; flask --app app.main run --port 8001

cd web
npm install
npm run dev     # http://localhost:5173
```

## Retrain

Put the Kaggle CSVs into `data/raw/`, then:

```bash
python -m src.data     # builds data/processed/subset.parquet
python -m src.train    # metrics + final models in models/
```

The notebooks are meant to be run in order, 01 to 06.
