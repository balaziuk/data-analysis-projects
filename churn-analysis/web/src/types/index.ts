export type RiskLevel = "low" | "medium" | "high";

/** POST /api/predict body. Names match the CSV columns. */
export interface CustomerRequest {
  gender: string;
  SeniorCitizen: number;
  Partner: string;
  Dependents: string;
  tenure: number;
  PhoneService: string;
  MultipleLines: string;
  InternetService: string;
  OnlineSecurity: string;
  OnlineBackup: string;
  DeviceProtection: string;
  TechSupport: string;
  StreamingTV: string;
  StreamingMovies: string;
  Contract: string;
  PaperlessBilling: string;
  PaymentMethod: string;
  MonthlyCharges: number;
  TotalCharges?: number;
}

export interface Factor {
  feature: string;
  value: string | number;
  shap: number;
  direction: "increases" | "decreases";
}

export interface Recommendation {
  code: string;
  text: string;
}

export interface PredictResponse {
  customerID: string | null;
  churn_probability: number;
  risk_level: RiskLevel;
  threshold: number;
  should_contact: boolean;
  total_charges_estimated: boolean;
  top_factors: Factor[];
  recommendations: Recommendation[];
}

export interface BatchCustomer {
  customerID: string;
  churn_probability: number;
  risk_level: RiskLevel;
  tenure: number;
  Contract: string;
  MonthlyCharges: number;
}

export interface BatchRowError {
  line: number;
  field: string;
  msg: string;
}

export interface BatchResponse {
  summary: {
    customers: number;
    rejected_rows: number;
    risk_levels: Record<RiskLevel, number>;
    avg_probability: number;
    potential_monthly_loss: number;
    threshold: number;
  };
  customers: BatchCustomer[];
  errors: BatchRowError[];
}

export interface Summary {
  customers: number;
  churn_rate: number;
  avg_tenure: number;
  risk_levels: Record<RiskLevel, number>;
  potential_monthly_loss: number;
  high_risk_monthly_revenue: number;
  threshold: number;
  probability_histogram: { from: number; to: number; customers: number }[];
}

export interface TestMetrics {
  threshold: number;
  roc_auc: number;
  pr_auc: number;
  precision: number;
  recall: number;
  f1: number;
  accuracy: number;
  tn: number;
  fp: number;
  fn: number;
  tp: number;
}

export interface ModelRow {
  model: string;
  threshold: number | null;
  cv: { roc_auc: number; pr_auc: number; roc_auc_std: number; pr_auc_std: number };
  test_at_0_5: TestMetrics;
  test_at_threshold: TestMetrics | null;
}

export interface Curves {
  roc: { fpr: number[]; tpr: number[] };
  pr: { recall: number[]; precision: number[] };
}

export type CiMetric = "roc_auc" | "pr_auc" | "precision" | "recall" | "f1";

export interface MetricsResponse {
  best_model: string;
  threshold: number;
  min_precision: number;
  high_risk: number;
  data: { train_customers: number; test_customers: number; train_churn_rate: number; test_churn_rate: number };
  models: ModelRow[];
  curves: Record<string, Curves>;
  best_model_details: {
    test_ci_95: Record<CiMetric, [number, number]>;
    risk_levels_test: {
      level: RiskLevel;
      customers: number;
      share: number;
      mean_probability: number | null;
      actual_churn: number | null;
    }[];
  };
}

export interface FeatureImportance {
  feature: string;
  shap: number;
  gain: number;
  permutation: number;
  permutation_std: number;
}
