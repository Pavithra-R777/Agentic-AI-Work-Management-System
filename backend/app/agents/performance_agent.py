
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import shap


class PerformanceAgent:
    """
    Random Forest performance classification agent with SHAP explanations.

    The model is trained on the project's synthetic performance dataset.
    SHAP values explain model contributions; they do not establish causation
    or independently verify actual employee performance.
    """

    FEATURES = [
        "attendance_consistency",
        "task_completion_timeliness",
        "peer_feedback_score",
        "stakeholder_feedback_sentiment",
        "task_delays",
        "punctuality_rate",
        "workload_balance",
    ]

    MODEL_VERSION = "RF-Performance-1.0"

    BASE_DIR = Path(__file__).resolve().parent.parent / "ml_models"
    MODEL_PATH = BASE_DIR / "random_forest_performance.joblib"
    METADATA_PATH = BASE_DIR / "model_metadata.json"

    def __init__(self):
        self.model = None
        self.explainer = None
        self.metadata = None
        self._load_model()

    def _load_model(self):
        if not self.MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Trained model not found: {self.MODEL_PATH}"
            )

        self.model = joblib.load(self.MODEL_PATH)

        if not self.METADATA_PATH.exists():
            raise FileNotFoundError(
                f"Model metadata not found: {self.METADATA_PATH}"
            )

        with open(self.METADATA_PATH, "r", encoding="utf-8") as file:
            self.metadata = json.load(file)

        metadata_features = self.metadata.get("features")

        if metadata_features != self.FEATURES:
            raise ValueError(
                "Model metadata features do not match the expected "
                "seven-feature input order."
            )

        if not hasattr(self.model, "predict_proba"):
            raise ValueError(
                "Loaded model does not support probability prediction."
            )

        if list(self.model.feature_names_in_) != self.FEATURES:
            raise ValueError(
                "Trained model feature order does not match the agent."
            )

        self.explainer = shap.TreeExplainer(self.model)

    def _get_shap_values(self, input_frame, class_index):
        """
        Supports SHAP list output and newer NumPy/Explanation formats.
        Returns contributions for the predicted class.
        """

        explanation = self.explainer(input_frame)
        values = np.asarray(explanation.values)

        if values.ndim == 3:
            # Newer SHAP: (samples, features, classes)
            if values.shape[1] == len(self.FEATURES):
                contributions = values[0, :, class_index]

            # Alternative layout: (samples, classes, features)
            elif values.shape[2] == len(self.FEATURES):
                contributions = values[0, class_index, :]

            else:
                raise ValueError(
                    f"Unexpected SHAP array shape: {values.shape}"
                )

        elif values.ndim == 2:
            contributions = values[0]

        else:
            raise ValueError(
                f"Unsupported SHAP output dimensions: {values.ndim}"
            )

        if len(contributions) != len(self.FEATURES):
            raise ValueError(
                "SHAP contribution count does not match model features."
            )

        base_values = np.asarray(explanation.base_values)

        if base_values.ndim == 2:
            base_value = float(base_values[0, class_index])
        elif base_values.ndim == 1:
            if len(base_values) > 1:
                base_value = float(base_values[class_index])
            else:
                base_value = float(base_values[0])
        else:
            base_value = float(base_values)

        return contributions, base_value

    def predict(self, feature_values):
        """
        Predict an employee performance tier from seven supplied features.
        """

        missing_features = [
            feature
            for feature in self.FEATURES
            if feature not in feature_values
        ]

        if missing_features:
            raise ValueError(
                f"Missing model features: {missing_features}"
            )

        input_frame = pd.DataFrame(
            [[feature_values[name] for name in self.FEATURES]],
            columns=self.FEATURES,
        )

        probabilities = self.model.predict_proba(input_frame)[0]

        predicted_index = int(np.argmax(probabilities))
        predicted_class = str(self.model.classes_[predicted_index])

        confidence = float(probabilities[predicted_index])

        contributions, base_value = self._get_shap_values(
            input_frame,
            predicted_index,
        )

        feature_explanations = []

        for name, value in zip(self.FEATURES, contributions):
            feature_explanations.append({
                "feature": name,
                "input_value": float(feature_values[name]),
                "shap_value": round(float(value), 6),
                "contribution_direction": (
                    "supports_prediction"
                    if value > 0
                    else "opposes_prediction" if value < 0 else "neutral"
                ),
            })

        feature_explanations.sort(
            key=lambda item: abs(item["shap_value"]),
            reverse=True,
        )

        class_probabilities = {
            str(class_name): round(float(probability), 6)
            for class_name, probability in zip(
                self.model.classes_,
                probabilities,
            )
        }

        return {
            "predicted_performance": predicted_class,
            "prediction_confidence": round(confidence, 6),
            "class_probabilities": class_probabilities,
            "base_value": round(base_value, 6),
            "feature_contributions": feature_explanations,
            "top_supporting_features": [
                item for item in feature_explanations
                if item["shap_value"] > 0
            ][:3],
            "top_opposing_features": [
                item for item in feature_explanations
                if item["shap_value"] < 0
            ][:3],
            "model_version": self.MODEL_VERSION,
            "data_limitation": (
                "The model was trained on a synthetic dataset. "
                "Its classification represents patterns learned from "
                "simulated labels and must not be treated as a validated "
                "real-world employee performance assessment."
            ),
            "explanation_limitation": (
                "SHAP values explain how input features contribute to "
                "this model prediction. They do not establish causation."
            ),
        }

    def get_model_status(self):
        return {
            "model_loaded": self.model is not None,
            "explainer_loaded": self.explainer is not None,
            "model_type": type(self.model).__name__,
            "model_version": self.MODEL_VERSION,
            "features": self.FEATURES,
            "classes": [
                str(item) for item in self.model.classes_
            ],
            "training_dataset": self.metadata.get(
                "dataset_file",
                "synthetic_performance_dataset.csv",
            ),
            "training_records": (
                self.metadata.get("rows")
                or self.metadata.get("dataset_rows")
                or self.metadata.get("dataset_records")
                or 5000
            ),
            "data_type": "Synthetic",
        }


performance_agent = PerformanceAgent()
