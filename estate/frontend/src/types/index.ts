export type KitchenQuality = "Ex" | "Gd" | "TA" | "Fa";

/** Request body for POST /predict/price (field names match the API). */
export interface PropertyPayload {
  gr_liv_area: number;
  total_bsmt_sf: number;
  lot_area: number;
  full_bath: number;
  half_bath: number;
  bsmt_full_bath: number;
  overall_qual: number;
  overall_cond: number;
  year_built: number;
  year_remod_add: number;
  kitchen_qual: KitchenQuality;
  garage_cars: number;
  fireplaces: number;
  central_air: boolean;
  neighborhood: string;
}

export interface PredictionResponse {
  predicted_price: number;
  model_used: string;
  currency: "USD";
}

export interface MetricSet {
  mae: number;
  rmse: number;
  r2: number;
  mape: number;
}

export interface ModelComparisonEntry extends MetricSet {
  model: string;
  is_selected: boolean;
  cv: MetricSet;
}

export interface FeatureImportanceEntry {
  feature: string;
  label: string;
  importance: number;
}

export interface ModelInfo {
  model_name: string;
  trained_at: string;
  n_train: number;
  n_test: number;
  cv_folds: number;
  reference_year: number;
  target_transform: string;
  selection_criterion: string;
  metrics: MetricSet;
  cv_metrics: MetricSet;
  comparison: ModelComparisonEntry[];
  feature_importances: FeatureImportanceEntry[];
}
