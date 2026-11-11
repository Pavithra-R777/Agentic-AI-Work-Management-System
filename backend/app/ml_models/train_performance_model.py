
from pathlib import Path
import hashlib
import json

import joblib
import pandas as pd

from sklearn.ensemble import RandomForestClassifier


# --------------------------------------------------
# PATH CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "synthetic_performance_dataset.csv"
MODEL_FILE = BASE_DIR / "random_forest_performance.joblib"
METADATA_FILE = BASE_DIR / "model_metadata.json"


# --------------------------------------------------
# MODEL CONFIGURATION
# --------------------------------------------------

FEATURES = [
    "attendance_consistency",
    "task_completion_timeliness",
    "peer_feedback_score",
    "stakeholder_feedback_sentiment",
    "task_delays",
    "punctuality_rate",
    "workload_balance",
]

TARGET = "performance_tier"
GROUP_COLUMN = "employee_id"

LABEL_ORDER = [
    "Excellent",
    "Satisfactory",
    "Needs Improvement",
]

MODEL_VERSION = "RF-Performance-1.0"


# --------------------------------------------------
# DATA VALIDATION
# --------------------------------------------------

def load_and_validate_dataset():

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_FILE}\n"
            "Copy synthetic_performance_dataset.csv into "
            "app/ml_models/data/."
        )

    data = pd.read_csv(DATA_FILE)

    required_columns = FEATURES + [
        TARGET,
        GROUP_COLUMN,
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in data.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    if data[required_columns].isnull().any().any():
        raise ValueError(
            "Dataset contains missing values in required columns."
        )

    if not set(data[TARGET].unique()).issubset(set(LABEL_ORDER)):
        raise ValueError(
            "Dataset contains unexpected performance labels."
        )

    X = data[FEATURES].astype(float)
    y = data[TARGET].astype(str)

    if len(data) == 0:
        raise ValueError("Dataset is empty.")

    if y.nunique() != 3:
        raise ValueError(
            "All three performance classes must be present."
        )

    return data, X, y


# --------------------------------------------------
# DATASET FINGERPRINT
# --------------------------------------------------

def calculate_dataset_hash():

    sha256 = hashlib.sha256()

    with open(DATA_FILE, "rb") as dataset:
        for block in iter(
            lambda: dataset.read(65536),
            b"",
        ):
            sha256.update(block)

    return sha256.hexdigest()


# --------------------------------------------------
# TRAIN FINAL RANDOM FOREST MODEL
# --------------------------------------------------

def train_model():

    print("\nPERFORMANCE AGENT - MODEL TRAINING")
    print("----------------------------------")

    data, X, y = load_and_validate_dataset()

    print(f"Dataset records: {len(data)}")
    print(
        f"Unique employees: "
        f"{data[GROUP_COLUMN].nunique()}"
    )

    print("\nPerformance class distribution:")
    print(y.value_counts().reindex(LABEL_ORDER))

    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=15,
        min_samples_leaf=1,
        max_features="sqrt",
        random_state=42,
        n_jobs=-1,
    )

    print("\nTraining Random Forest on the complete dataset...")

    model.fit(X, y)

    # Save the trained model.
    joblib.dump(model, MODEL_FILE)

    metadata = {
        "model_name": "RandomForestClassifier",
        "model_version": MODEL_VERSION,
        "dataset_type": "Synthetic",
        "dataset_records": int(len(data)),
        "unique_employees": int(
            data[GROUP_COLUMN].nunique()
        ),
        "features": FEATURES,
        "target": TARGET,
        "classes": [
            str(label)
            for label in model.classes_
        ],
        "label_order": LABEL_ORDER,
        "excluded_columns": [
            "record_id",
            "employee_id",
            "review_date",
            "department",
            "role",
            TARGET,
        ],
        "parameters": {
            "n_estimators": 100,
            "max_depth": 15,
            "min_samples_leaf": 1,
            "max_features": "sqrt",
            "random_state": 42,
        },
        "dataset_sha256": calculate_dataset_hash(),
        "training_method": (
            "Final deployment model fitted on all "
            "5000 synthetic records"
        ),
        "research_evaluation": {
            "validation": (
                "5-fold StratifiedGroupKFold "
                "grouped by employee_id"
            ),
            "overall_oof_accuracy": 0.8982,
            "overall_oof_macro_f1": 0.8889216259151499,
            "note": (
                "These metrics belong to the separate "
                "cross-validation experiment, not this "
                "full-dataset deployment fit."
            ),
        },
        "limitation": (
            "Synthetic data only. Performance labels were "
            "generated using a weighted formula based on "
            "the same indicators supplied to the model. "
            "Results do not establish real-world employee "
            "performance prediction accuracy."
        ),
    }

    METADATA_FILE.write_text(
        json.dumps(metadata, indent=4),
        encoding="utf-8",
    )

    print("\nMODEL TRAINING COMPLETED")
    print("------------------------")
    print(f"Model saved: {MODEL_FILE}")
    print(f"Metadata saved: {METADATA_FILE}")

    print("\nModel classes:")
    print(model.classes_)

    print("\nModel feature count:")
    print(model.n_features_in_)

    print("\nSaved model is ready for application integration.")


if __name__ == "__main__":
    train_model()
