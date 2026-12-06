"""Loads the trained artifacts and serves predictions. Nothing is trained here."""
from __future__ import annotations

import io
import json
from pathlib import Path

import joblib
import pandas as pd
from pydantic import ValidationError

from app.schemas.customer import Customer
from src.evaluate import risk_level
from src.explain import ChurnExplainer
from src.preprocessing import FEATURES
from src.recommend import recommend

MODEL_FILE = "churn_model.joblib"
MAX_REPORTED_ERRORS = 50
RISK_ORDER = ["low", "medium", "high"]


class ArtifactsNotLoadedError(RuntimeError):
    """A file from models/ is missing, or the service was used before load()."""


class BatchFileError(ValueError):
    """The uploaded file cannot be used at all, as opposed to single bad rows."""


class ChurnService:
    def __init__(self, models_dir: Path, max_batch_rows: int = 20000) -> None:
        self.models_dir = Path(models_dir)
        self.max_batch_rows = max_batch_rows
        self.model = None

    def load(self) -> None:
        """Read everything at start-up, so a missing file stops the container immediately."""
        try:
            self.model = joblib.load(self.models_dir / MODEL_FILE)
            self.metrics = self._read_json("metrics.json")
            self.feature_importance = self._read_json("feature_importance.json")
            self.summary = self._read_json("dashboard.json")
        except FileNotFoundError as exc:
            raise ArtifactsNotLoadedError(f"Missing artifact: {exc.filename}. Run: python -m src.train") from exc
        self.explainer = ChurnExplainer(self.model)
        self.threshold = self.metrics["threshold"]
        self.high_monthly_charges = self.metrics["high_monthly_charges"]

    def _read_json(self, name: str):
        return json.loads((self.models_dir / name).read_text(encoding="utf-8"))

    def _proba(self, frame: pd.DataFrame):
        if self.model is None:
            raise ArtifactsNotLoadedError("Model is not loaded")
        return self.model.predict_proba(frame[FEATURES])[:, 1]

    def predict(self, customer: Customer) -> dict:
        """Probability, risk level, SHAP factors and rule-based recommendations for one customer."""
        features = customer.features()
        frame = pd.DataFrame([features])
        probability = float(self._proba(frame)[0])
        level = risk_level(probability, self.threshold)
        return {
            "customerID": customer.customerID,
            "churn_probability": round(probability, 4),
            "risk_level": level,
            "threshold": self.threshold,
            "should_contact": level != "low",
            "total_charges_estimated": customer.total_charges_estimated,
            "top_factors": [
                {**factor, "shap": round(factor["shap"], 4)} for factor in self.explainer.top_factors(frame)
            ],
            # A low-risk customer needs no offer: below the threshold it would mostly be wasted.
            "recommendations": [] if level == "low" else recommend(features, self.high_monthly_charges),
        }

    def predict_batch(self, raw: bytes) -> dict:
        """Score a CSV. Good rows are scored and bad rows reported, so one typo does not lose the file."""
        frame = self._read_csv(raw)
        customers, ids, errors = [], [], []
        for position, row in enumerate(frame.to_dict("records")):
            line = position + 2  # the line in the file: 1 is the header
            try:
                customer = Customer.model_validate(row)
            except ValidationError as exc:
                first = exc.errors(include_url=False)[0]
                field = ".".join(str(part) for part in first["loc"]) or "row"
                errors.append({"line": line, "field": field, "msg": first["msg"]})
                continue
            customers.append(customer.features())
            ids.append(customer.customerID or f"line-{line}")

        if not customers:
            shown = errors[:MAX_REPORTED_ERRORS]
            raise BatchFileError(f"No valid rows in the file. First problems: {shown}")

        features = pd.DataFrame(customers)
        probabilities = self._proba(features)
        rows = [
            {
                "customerID": customer_id,
                "churn_probability": round(float(probability), 4),
                "risk_level": risk_level(float(probability), self.threshold),
                "tenure": int(row["tenure"]),
                "Contract": row["Contract"],
                "MonthlyCharges": float(row["MonthlyCharges"]),
            }
            for customer_id, probability, row in zip(ids, probabilities, customers)
        ]
        rows.sort(key=lambda r: r["churn_probability"], reverse=True)
        return {
            "summary": self._batch_summary(rows, features, probabilities, len(errors)),
            "customers": rows,
            "errors": errors[:MAX_REPORTED_ERRORS],
        }

    def _batch_summary(self, rows: list[dict], features: pd.DataFrame, probabilities, n_errors: int) -> dict:
        levels = pd.Series([r["risk_level"] for r in rows]).value_counts()
        return {
            "customers": len(rows),
            "rejected_rows": n_errors,
            "risk_levels": {level: int(levels.get(level, 0)) for level in RISK_ORDER},
            "avg_probability": round(float(probabilities.mean()), 4),
            "potential_monthly_loss": round(float((probabilities * features["MonthlyCharges"]).sum()), 2),
            "threshold": self.threshold,
        }

    def _read_csv(self, raw: bytes) -> pd.DataFrame:
        try:
            # Everything as text: Customer does the parsing, the same for JSON and CSV.
            # utf-8-sig also accepts the byte-order mark Excel writes.
            frame = pd.read_csv(io.BytesIO(raw), dtype=str, keep_default_na=False, encoding="utf-8-sig")
        except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError) as exc:
            raise BatchFileError(f"Cannot read the file as CSV: {exc}") from exc

        frame.columns = frame.columns.str.strip()
        required = [c for c in FEATURES if c != "TotalCharges"]
        missing = [c for c in required if c not in frame.columns]
        if missing:
            raise BatchFileError(f"Missing columns: {missing}")
        if frame.empty:
            raise BatchFileError("The file has a header but no rows")
        if len(frame) > self.max_batch_rows:
            raise BatchFileError(f"Too many rows: {len(frame)}, the limit is {self.max_batch_rows}")

        # Other columns such as Churn are ignored, so a label in the file cannot reach the model.
        keep = [c for c in ["customerID", *FEATURES] if c in frame.columns]
        return frame[keep].apply(lambda column: column.str.strip())
