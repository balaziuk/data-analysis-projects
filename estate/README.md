# EstateAI

Predicts a house price from 15 parameters. Trained on Kaggle
[House Prices](https://www.kaggle.com/competitions/house-prices-advanced-regression-techniques) (Ames, Iowa).
Model: LightGBM, test MAE $16,979, MAPE 10%.

## Structure

```
estate/
├── backend/
│   ├── app/        # FastAPI: routes, schemas, model loading
│   ├── ml/         # features, preprocessing, training, evaluation
│   ├── models/     # trained pipeline + training_report.json
│   └── tests/
├── frontend/       # React + Vite + MUI, nginx
└── docker-compose.yml
```

## Run

```bash
docker compose up --build
```

App: http://localhost:8080, API docs: http://localhost:8000/docs

Without Docker:

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --port 8000
pytest

cd frontend
npm install
npm run dev     # http://localhost:5173
```

## Retrain

Download `train.csv` from Kaggle into `backend/data/`, then:

```bash
cd backend
python -m ml.train
```
