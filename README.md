# Data analysis projects

Three course projects for «Проєкт з розробки системи аналізу даних», LNU, 2026.
Anastasiia Balaziuk, FEI-42.

```
.
├── estate/            # 1. house price prediction (FastAPI + React)
├── demand-forecast/   # 2. retail demand forecasting (Flask + React)
├── churn-analysis/    # 3. telco customer churn (Flask + React)
├── reports/           # reports for all three projects (in Ukrainian)
└── answers.txt        # answers to the course questions (in Ukrainian)
```

Each project has its own README with details.

## Tests

Python 3.12. Models and the data the tests need are in the repo, nothing has to be downloaded.

```bash
cd estate/backend        # or demand-forecast, or churn-analysis
python -m venv .venv
.venv/Scripts/activate   # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
pytest
```

## Apps

```bash
cd estate                # or demand-forecast, or churn-analysis
docker compose up --build
```

| Project | App | API |
|---|---|---|
| estate | http://localhost:8080 | http://localhost:8000/docs |
| demand-forecast | http://localhost:8081 | http://localhost:8001/api/health |
| churn-analysis | http://localhost:8082 | http://localhost:8002/api/health |
