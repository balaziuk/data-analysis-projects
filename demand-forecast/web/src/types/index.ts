export interface Store {
  store_nbr: number;
  city: string;
  state: string;
  type: string;
  cluster: number;
}

export interface HistoryPoint {
  date: string;
  sales: number;
  onpromotion: number;
  is_holiday: number;
  is_event: number;
  is_closed: number;
  is_missing: number;
}

export interface HistoryResponse {
  store: number;
  family: string;
  points: HistoryPoint[];
}

export interface ForecastRequest {
  store: number;
  family: string;
  horizon: number;
  model?: string;
}

export interface ForecastPoint {
  date: string;
  h: number;
  yhat: number;
  lower: number;
  upper: number;
  onpromotion: number;
  promo_source: "plan" | "typical";
  is_holiday: number;
  is_closed: number;
}

export interface ForecastResponse {
  store: number;
  family: string;
  model: string;
  horizon: number;
  origin: string;
  interval: number;
  points: ForecastPoint[];
}

export type ModelKind = "baseline" | "statistical" | "ml" | "hybrid" | "other";

export interface ModelMetrics {
  model: string;
  kind: ModelKind;
  served: boolean;
  mae: number;
  rmse: number;
  wape: number;
  wape_fold_std: number;
  coverage_80: number;
  by_family: Record<string, number>;
  by_horizon: Record<string, number>;
  by_fold: number[];
}

export interface MetricsResponse {
  generated_at: string;
  best_model: string;
  protocol: {
    n_folds: number;
    horizon_days: number;
    test_start: string;
    test_end: string;
    n_series: number;
    families: string[];
  };
  folds: { k: number; test_start: string; test_end: string }[];
  models: ModelMetrics[];
}

export interface Summary {
  data_start: string;
  data_end: string;
  n_stores: number;
  n_families: number;
  n_series: number;
  sales_last_28: number;
  sales_prev_28: number;
  change_vs_prev_28: number;
  change_vs_year_ago: number;
  best_model: string;
  best_wape: number;
  baseline_wape: number | null;
  forecast_next_28: number;
  daily: { date: string; sales: number }[];
  forecast_daily: { date: string; yhat: number; lower: number; upper: number }[];
}
