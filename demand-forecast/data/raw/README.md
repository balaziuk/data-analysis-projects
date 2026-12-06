# Raw data

Kaggle competition [Store Sales - Time Series Forecasting](https://www.kaggle.com/competitions/store-sales-time-series-forecasting)
(Corporación Favorita, Ecuador, 2013-01-01 .. 2017-08-15).

Put these files here (CSV files are git-ignored):

- `train.csv`
- `stores.csv`
- `oil.csv`
- `holidays_events.csv`

Optional: `test.csv` — the planned `onpromotion` for 2017-08-16..31, used as the promo plan
for the served forecast (`python -m src.train`). Without it a typical-promo scenario is used.

`transactions.csv` and `sample_submission.csv` are not used.

The raw CSVs are not needed to run the API or the tests: the 64-series subset built from them
(`data/processed/subset.parquet`, 536 KB) and the trained models in `models/` are in the repository.
They are needed only to rebuild the subset (`python -m src.data`) and to rerun the notebooks.
