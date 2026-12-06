# Telco customer churn

Estimates the probability that a customer leaves, explains it with SHAP and suggests what to offer them.
Data: Kaggle [Telco Customer Churn](https://www.kaggle.com/datasets/blastchar/telco-customer-churn).
Model: XGBoost, test ROC-AUC 0.849.

## Structure

```
churn-analysis/
├── data/raw/          # the dataset (1 MB)
├── notebooks/         # 01_eda … 07_interpretation
├── src/               # preprocessing, training, evaluation, SHAP, recommendations
├── models/            # trained model + JSON reports
├── tests/
├── api/               # Flask API + its tests
├── web/               # React + Vite + MUI, nginx
└── docker-compose.yml
```

## Run

```bash
docker compose up --build
```

App: http://localhost:8082, API: http://localhost:8002/api/health

Without Docker:

```bash
pip install -r requirements.txt
pytest

cd api
PYTHONPATH=.. flask --app app.main run --port 8002
# PowerShell: $env:PYTHONPATH=".."; flask --app app.main run --port 8002

cd web
npm install
npm run dev     # http://localhost:5173
```

## Retrain

```bash
python -m src.train
```

It uses the hyperparameters saved in `models/tuning.json` by `notebooks/04_tree_models.ipynb`.
