"""Model definitions, hyperparameter search and the final training run.

Every model is a Pipeline: preprocessor + classifier. ``python -m src.train`` reads the
tuned hyperparameters from models/tuning.json and writes the two files the API loads:
models/churn_model.joblib and models/metrics.json.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from imblearn.pipeline import Pipeline as ImbPipeline
from lightgbm import LGBMClassifier
from scipy.stats import loguniform, randint, uniform
from sklearn.base import clone
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import RandomizedSearchCV
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from .evaluate import (
    CV_SCORING,
    HIGH_RISK,
    bootstrap_ci,
    build_dashboard,
    calibration_table,
    classification_metrics,
    curve_points,
    cv_summary,
    find_threshold,
    make_cv,
    out_of_fold_proba,
    risk_table,
    threshold_table,
)
from .explain import FEATURE_IMPORTANCE_JSON, ChurnExplainer, global_importance, save_feature_importance
from .preprocessing import PROJECT_DIR, RANDOM_STATE, build_preprocessor, clean, load_raw, split_data

MODELS_DIR = PROJECT_DIR / "models"
TUNING_JSON = MODELS_DIR / "tuning.json"
MODEL_PATH = MODELS_DIR / "churn_model.joblib"
METRICS_JSON = MODELS_DIR / "metrics.json"
DASHBOARD_JSON = MODELS_DIR / "dashboard.json"
N_SEARCH_ITER = 40
SEARCH_METRIC = "roc_auc"  # ranks customers by risk and does not depend on a threshold
FRESH_CV_SEED = 2024  # folds the hyperparameter search did not select on

# Business assumption, not a result of the data: at least every second retention offer
# should go to a customer who would really leave. Change it here and rerun to move the threshold.
MIN_PRECISION = 0.5


def build_baselines() -> dict[str, Pipeline]:
    """Reference points that any useful model has to beat.

    * dummy_most_frequent always predicts "stays": the accuracy trap.
    * dummy_stratified guesses at random with the class shares: the level of pure chance.
    * logistic_regression is the simple, interpretable real model.
    """
    return {
        "dummy_most_frequent": Pipeline([
            ("preprocess", build_preprocessor()),
            ("model", DummyClassifier(strategy="most_frequent")),
        ]),
        "dummy_stratified": Pipeline([
            ("preprocess", build_preprocessor()),
            ("model", DummyClassifier(strategy="stratified", random_state=RANDOM_STATE)),
        ]),
        "logistic_regression": Pipeline([
            ("preprocess", build_preprocessor(scale_numeric=True)),
            ("model", LogisticRegression(max_iter=2000, random_state=RANDOM_STATE)),
        ]),
    }


def build_tree_models() -> dict[str, Pipeline]:
    """Tree ensembles with default hyperparameters and no class balancing (that is compared later).

    Trees split on thresholds, so numeric features are not scaled. Each model uses one
    thread because the search already runs its candidates in parallel.
    """
    classifiers = {
        "random_forest": RandomForestClassifier(random_state=RANDOM_STATE, n_jobs=1),
        "xgboost": XGBClassifier(random_state=RANDOM_STATE, n_jobs=1, eval_metric="logloss"),
        "lightgbm": LGBMClassifier(random_state=RANDOM_STATE, n_jobs=1, verbose=-1),
    }
    return {
        name: Pipeline([("preprocess", build_preprocessor(scale_numeric=False)), ("model", clf)])
        for name, clf in classifiers.items()
    }


# Search spaces. The "model__" prefix addresses the "model" step of the Pipeline.
# uniform(a, b) samples from [a, a + b]; loguniform suits parameters spanning orders of magnitude.
PARAM_DISTRIBUTIONS = {
    "random_forest": {
        "model__n_estimators": randint(200, 800),
        "model__max_depth": randint(3, 20),
        "model__min_samples_leaf": randint(1, 40),
        "model__max_features": uniform(0.1, 0.7),
    },
    "xgboost": {
        "model__n_estimators": randint(100, 800),
        "model__learning_rate": loguniform(0.005, 0.2),
        "model__max_depth": randint(2, 7),
        "model__min_child_weight": randint(1, 30),
        "model__subsample": uniform(0.6, 0.4),
        "model__colsample_bytree": uniform(0.4, 0.6),
        "model__reg_lambda": loguniform(0.1, 30),
    },
    "lightgbm": {
        "model__n_estimators": randint(100, 800),
        "model__learning_rate": loguniform(0.005, 0.2),
        "model__num_leaves": randint(3, 40),
        "model__min_child_samples": randint(5, 100),
        "model__subsample": uniform(0.6, 0.4),
        "model__subsample_freq": [1],  # LightGBM ignores subsample unless this is above 0
        "model__colsample_bytree": uniform(0.4, 0.6),
        "model__reg_lambda": loguniform(0.1, 30),
    },
}


def tune(
    name: str, X: pd.DataFrame, y: pd.Series, n_iter: int = N_SEARCH_ITER, n_jobs: int = -1
) -> RandomizedSearchCV:
    """Random search over one model. All candidates are scored on the same stratified folds."""
    search = RandomizedSearchCV(
        build_tree_models()[name],
        PARAM_DISTRIBUTIONS[name],
        n_iter=n_iter,
        scoring=CV_SCORING,
        refit=SEARCH_METRIC,
        cv=make_cv(),
        random_state=RANDOM_STATE,
        n_jobs=n_jobs,
        return_train_score=True,  # the train/validation gap reveals overfitting
    )
    return search.fit(X, y)


def save_tuning(best_params: dict[str, dict], path: Path = TUNING_JSON) -> None:
    """Save best hyperparameters so later stages reuse them without repeating the search."""
    plain = {
        name: {key: value.item() if hasattr(value, "item") else value for key, value in params.items()}
        for name, params in best_params.items()
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plain, indent=2), encoding="utf-8")


def load_tuning(path: Path = TUNING_JSON) -> dict[str, dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def build_tuned_models(best_params: dict[str, dict] | None = None) -> dict[str, Pipeline]:
    """Tree models with the hyperparameters found by the search."""
    best_params = load_tuning() if best_params is None else best_params
    models = build_tree_models()
    return {name: models[name].set_params(**best_params[name]) for name in best_params}


def build_smote_pipeline(classifier) -> ImbPipeline:
    """Preprocessor -> SMOTE -> classifier, using the imblearn Pipeline.

    The imblearn Pipeline runs SMOTE only during fit, so inside CV synthetic customers are
    created from the training folds and the validation fold keeps real customers only.
    Numeric features are scaled even for trees, because SMOTE looks for nearest neighbours
    and unscaled TotalCharges (up to ~8700) would dominate the distance.
    """
    return ImbPipeline([
        ("preprocess", build_preprocessor(scale_numeric=True)),
        ("smote", SMOTE(random_state=RANDOM_STATE)),
        ("model", clone(classifier)),
    ])


def build_imbalance_variants(y: pd.Series, best_params: dict[str, dict] | None = None) -> dict[str, object]:
    """Every model in three versions: no balancing, class weights, SMOTE.

    Hyperparameters stay as found without balancing, so only one thing changes at a time.
    XGBoost has no class_weight option: scale_pos_weight = negatives / positives is its
    equivalent. The ratio comes from the train part, and stratified folds keep it the same.
    """
    base = {"logistic_regression": build_baselines()["logistic_regression"], **build_tuned_models(best_params)}
    negatives_per_positive = float((y == 0).sum() / (y == 1).sum())

    variants = {}
    for name, pipeline in base.items():
        if name == "xgboost":
            weights = {"model__scale_pos_weight": negatives_per_positive}
        else:
            weights = {"model__class_weight": "balanced"}
        variants[f"{name} / none"] = clone(pipeline)
        variants[f"{name} / weights"] = clone(pipeline).set_params(**weights)
        variants[f"{name} / smote"] = build_smote_pipeline(pipeline.named_steps["model"])
    return variants


@dataclass
class EvaluationResult:
    report: dict  # the content of metrics.json
    fitted: dict[str, object]  # models trained on the train part
    test_proba: dict[str, np.ndarray]
    oof_proba: dict[str, np.ndarray]  # out-of-fold train predictions, used to choose thresholds


def evaluate_candidates(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    best_params: dict[str, dict] | None = None,
    min_precision: float = MIN_PRECISION,
) -> EvaluationResult:
    """Compare all models and build the report for metrics.json.

    The order matters for honesty. The model and every threshold are chosen from train
    (CV and out-of-fold predictions) with y_test unused; the test part is only measured.
    No class balancing: notebook 05 showed it only distorts the probabilities.
    """
    baselines = build_baselines()
    candidates = {**baselines, **build_tuned_models(best_params)}

    rows, curves, fitted, test_proba, oof_proba = [], {}, {}, {}, {}
    for name, model in candidates.items():
        cv = cv_summary({name: model}, X_train, y_train, random_state=FRESH_CV_SEED).loc[name]
        is_dummy = name.startswith("dummy")
        threshold = None
        if not is_dummy:
            oof_proba[name] = out_of_fold_proba(model, X_train, y_train, random_state=FRESH_CV_SEED)
            threshold = find_threshold(y_train, oof_proba[name], min_precision)

        fitted[name] = clone(model).fit(X_train, y_train)
        test_proba[name] = fitted[name].predict_proba(X_test)[:, 1]
        curves[name] = curve_points(y_test, test_proba[name])
        rows.append({
            "model": name,
            "threshold": threshold,
            "cv": {m: float(cv[m]) for m in ["roc_auc", "pr_auc"]}
            | {f"{m}_std": float(cv[f"{m}_std"]) for m in ["roc_auc", "pr_auc"]},
            "test_at_0_5": classification_metrics(y_test, test_proba[name]),
            "test_at_threshold": None if is_dummy else classification_metrics(y_test, test_proba[name], threshold),
        })

    # The winner is decided on CV only, by the same metric the search used.
    real = [row for row in rows if row["threshold"] is not None]
    best = max(real, key=lambda row: row["cv"][SEARCH_METRIC])
    name, threshold = best["model"], best["threshold"]

    report = {
        "best_model": name,
        "selection_metric": f"cv_{SEARCH_METRIC}",
        "threshold": threshold,
        "min_precision": min_precision,
        "high_risk": HIGH_RISK,
        "high_monthly_charges": float(X_train["MonthlyCharges"].quantile(0.75)),  # for the pricing rule
        "data": {
            "train_customers": len(y_train),
            "test_customers": len(y_test),
            "train_churn_rate": float(y_train.mean()),
            "test_churn_rate": float(y_test.mean()),
        },
        "models": rows,
        "curves": curves,
        "best_model_details": {
            "test_ci_95": bootstrap_ci(y_test, test_proba[name], threshold),
            "threshold_table_oof": threshold_table(y_train, oof_proba[name]),
            "risk_levels_test": risk_table(y_test, test_proba[name], threshold),
            "calibration_test": calibration_table(y_test, test_proba[name]),
        },
    }
    return EvaluationResult(report, fitted, test_proba, oof_proba)


def _rounded(value):
    """Round floats and turn numpy numbers into plain ones, so the JSON stays readable."""
    if isinstance(value, dict):
        return {key: _rounded(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_rounded(item) for item in value]
    if isinstance(value, (float, np.floating)):
        return round(float(value), 4)
    if isinstance(value, np.integer):
        return int(value)
    return value


def save_artifacts(result: EvaluationResult, model_path: Path = MODEL_PATH, metrics_path: Path = METRICS_JSON) -> None:
    """Save the winner as one Pipeline, preprocessor included, plus the metrics.

    The saved model is the one fitted on the train part only, so metrics.json describes
    exactly the file the API serves. Numbers in the JSON are rounded to 4 digits, which is
    far below the noise of the estimates.
    """
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(result.fitted[result.report["best_model"]], model_path)
    metrics_path.write_text(json.dumps(_rounded(result.report), indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    X_train, X_test, y_train, y_test = split_data(clean(load_raw()))
    result = evaluate_candidates(X_train, y_train, X_test, y_test)
    save_artifacts(result)
    report = result.report

    best = result.fitted[report["best_model"]]
    save_feature_importance(global_importance(best, ChurnExplainer(best), X_test, y_test))

    # Every customer is scored by a model that did not train on them: out-of-fold for the
    # train part, the saved model for the test part.
    dashboard = build_dashboard(
        pd.concat([X_train, X_test]),
        pd.concat([y_train, y_test]),
        np.concatenate([result.oof_proba[report["best_model"]], result.test_proba[report["best_model"]]]),
        report["threshold"],
    )
    DASHBOARD_JSON.write_text(json.dumps(_rounded(dashboard), indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Best model: {report['best_model']}, threshold {report['threshold']:.4f}")
    print(f"Saved {MODEL_PATH}, {METRICS_JSON}, {FEATURE_IMPORTANCE_JSON} and {DASHBOARD_JSON}")


if __name__ == "__main__":
    main()
