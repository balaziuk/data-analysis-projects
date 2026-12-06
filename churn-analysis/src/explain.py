"""Model interpretation: SHAP values and feature importance, per original feature.

One-hot encoding splits a feature into several columns ("Contract" becomes three). SHAP
values are additive, so the contributions of those columns can simply be summed to get
back one number per original feature. That is what a person wants to read, and it fixes
the dilution seen in notebook 03, where one fact was spread over seven columns.

SHAP values here are in log-odds, the raw output of the model:
    base value + sum of SHAP values = log-odds of churn for this customer.
They explain what the model does, not what causes customers to leave.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import shap
from sklearn.inspection import permutation_importance

from .preprocessing import FEATURES, PROJECT_DIR, RANDOM_STATE

FEATURE_IMPORTANCE_JSON = PROJECT_DIR / "models" / "feature_importance.json"


def original_feature(encoded_name: str) -> str:
    """"Contract_Two year" -> "Contract", "tenure" -> "tenure"."""
    for feature in FEATURES:
        if encoded_name == feature or encoded_name.startswith(f"{feature}_"):
            return feature
    raise ValueError(f"Unknown encoded feature: {encoded_name}")


class ChurnExplainer:
    """SHAP explanations for a fitted Pipeline with a tree model as its last step."""

    def __init__(self, model) -> None:
        self.preprocess = model.named_steps["preprocess"]
        self.classifier = model.named_steps["model"]
        self.encoded_names = list(self.preprocess.get_feature_names_out())
        self.explainer = shap.TreeExplainer(self.classifier)
        # expected_value becomes the true base value only after the first shap_values call:
        # before it, for XGBoost, it is just base_score, and the additivity below would not hold.
        self.explainer.shap_values(np.zeros((1, len(self.encoded_names))))
        self.base_value = float(np.ravel(self.explainer.expected_value)[-1])

    def encoded_values(self, X: pd.DataFrame) -> pd.DataFrame:
        """SHAP values per encoded column (40 columns)."""
        values = np.asarray(self.explainer.shap_values(self.preprocess.transform(X)))
        return pd.DataFrame(values, columns=self.encoded_names, index=X.index)

    def feature_values(self, X: pd.DataFrame) -> pd.DataFrame:
        """SHAP values per original feature (19 columns): encoded columns summed by feature."""
        encoded = self.encoded_values(X)
        groups = encoded.T.groupby(original_feature).sum().T
        return groups[FEATURES]

    def top_factors(self, customer: pd.DataFrame, n: int = 5) -> list[dict]:
        """The features that moved one customer's prediction the most, strongest first."""
        contributions = self.feature_values(customer).iloc[0]
        order = contributions.abs().sort_values(ascending=False).index[:n]
        return [
            {
                "feature": feature,
                "value": _plain(customer[feature].iloc[0]),
                "shap": float(contributions[feature]),
                "direction": "increases" if contributions[feature] > 0 else "decreases",
            }
            for feature in order
        ]


def _plain(value):
    """numpy scalar -> plain Python value, so the result can go into JSON."""
    if isinstance(value, np.generic):
        return value.item()
    return value


def global_importance(model, explainer: ChurnExplainer, X: pd.DataFrame, y: pd.Series) -> pd.DataFrame:
    """Three views of importance per original feature, strongest by SHAP first.

    * shap: mean |SHAP|, how much the feature moves predictions on average.
    * gain: how much the feature's splits improved the trees during training.
    * permutation: how much ROC-AUC falls when the column is shuffled, on data the model
      did not train on. Correlated features can cover for each other and look weak here.
    """
    shap_mean = explainer.feature_values(X).abs().mean()

    gain = pd.Series(explainer.classifier.feature_importances_, index=explainer.encoded_names)
    gain = gain.groupby(original_feature).sum()

    permuted = permutation_importance(
        model, X[FEATURES], y, scoring="roc_auc", n_repeats=10, random_state=RANDOM_STATE, n_jobs=-1
    )
    table = pd.DataFrame({
        "shap": shap_mean,
        "gain": gain,
        "permutation": pd.Series(permuted.importances_mean, index=FEATURES),
        "permutation_std": pd.Series(permuted.importances_std, index=FEATURES),
    })
    return table.sort_values("shap", ascending=False).rename_axis("feature")


def save_feature_importance(table: pd.DataFrame, path: Path = FEATURE_IMPORTANCE_JSON) -> None:
    """Save the table the API serves from GET /api/feature-importance."""
    records = table.round(4).reset_index().to_dict("records")
    path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
