
import os
import pandas as pd
import numpy as np
import joblib

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error
)


# ==========================================
# 1. PROJECT PATHS
# ==========================================

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

DATA_PATH = os.path.join(PROJECT_ROOT, "opd_data.csv")

MODEL_DIR = os.path.join(PROJECT_ROOT, "models")

MODEL_PATH = os.path.join(
    MODEL_DIR,
    "waiting_time_model.pkl"
)

RESULTS_PATH = os.path.join(
    PROJECT_ROOT,
    "prediction_results.csv"
)


# ==========================================
# 2. LOAD DATASET
# ==========================================

if not os.path.exists(DATA_PATH):
    raise FileNotFoundError(
        f"Dataset not found: {DATA_PATH}"
    )

df = pd.read_csv(DATA_PATH)

print("Dataset loaded successfully")
print("Original records:", len(df))


# ==========================================
# 3. DEFINE FEATURES
# ==========================================

numeric_features = [
    "patients_ahead",
    "avg_consultation_time",
    "walkin_patients",
    "hour"
]

categorical_features = [
    "doctor_id",
    "department",
    "appointment_type",
    "day_of_week"
]

features = numeric_features + categorical_features

target = "waiting_time"

required_columns = features + [
    target,
    "appointment_date"
]


# ==========================================
# 4. VALIDATE DATASET
# ==========================================

missing_columns = [
    column
    for column in required_columns
    if column not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

df["appointment_date"] = pd.to_datetime(
    df["appointment_date"],
    errors="coerce"
)

df[target] = pd.to_numeric(
    df[target],
    errors="coerce"
)

for column in numeric_features:
    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )

df["doctor_id"] = pd.to_numeric(
    df["doctor_id"],
    errors="coerce"
)

df = df.drop_duplicates()

df = df.dropna(
    subset=required_columns
)

if df.empty:
    raise ValueError(
        "No valid records available for model training."
    )

print("Records after cleaning:", len(df))


# ==========================================
# 5. SELECT FEATURES AND TARGET
# ==========================================

X = df[features].copy()

y = df[target].copy()


# ==========================================
# 6. CHRONOLOGICAL TRAIN-TEST SPLIT
# ==========================================

dates = sorted(
    df["appointment_date"].unique()
)

if len(dates) < 2:
    raise ValueError(
        "At least two different appointment dates are required."
    )

cutoff_date = dates[
    int(len(dates) * 0.8)
]

train_mask = df["appointment_date"] < cutoff_date

test_mask = df["appointment_date"] >= cutoff_date

X_train = X.loc[train_mask]
X_test = X.loc[test_mask]

y_train = y.loc[train_mask]
y_test = y.loc[test_mask]

if X_train.empty or X_test.empty:
    raise ValueError(
        "Training or testing dataset is empty."
    )

print("\nDATA SPLIT")
print("Training records:", len(X_train))
print("Testing records:", len(X_test))
print("Cutoff date:", cutoff_date)


# ==========================================
# 7. PREPROCESSING
# ==========================================

preprocessor = ColumnTransformer(

    transformers=[

        (
            "categorical",
            OneHotEncoder(
                handle_unknown="ignore"
            ),
            categorical_features
        ),

        (
            "numerical",
            "passthrough",
            numeric_features
        )

    ]

)


# ==========================================
# 8. RANDOM FOREST MODEL
# ==========================================

model = Pipeline(

    steps=[

        ("preprocessor", preprocessor),

        (
            "regressor",
            RandomForestRegressor(

                n_estimators=200,

                max_depth=12,

                min_samples_leaf=3,

                random_state=42,

                n_jobs=-1

            )
        )

    ]

)


# ==========================================
# 9. TRAIN MODEL
# ==========================================

print("\nTraining AI model...")

model.fit(
    X_train,
    y_train
)

print("Model training completed!")


# ==========================================
# 10. PREDICTIONS
# ==========================================

predictions = model.predict(X_test)


# ==========================================
# 11. MODEL EVALUATION
# ==========================================

mae = mean_absolute_error(
    y_test,
    predictions
)

rmse = np.sqrt(
    mean_squared_error(
        y_test,
        predictions
    )
)


# Baseline: predict average training waiting time

baseline_predictions = np.full(
    len(y_test),
    y_train.mean()
)

baseline_mae = mean_absolute_error(
    y_test,
    baseline_predictions
)


print("\nMODEL VALIDATION RESULTS")
print("------------------------")

print(
    "Random Forest MAE:",
    round(mae, 2),
    "minutes"
)

print(
    "Random Forest RMSE:",
    round(rmse, 2),
    "minutes"
)

print(
    "Baseline MAE:",
    round(baseline_mae, 2),
    "minutes"
)


# ==========================================
# 12. SAVE TRAINED MODEL
# ==========================================

os.makedirs(
    MODEL_DIR,
    exist_ok=True
)

joblib.dump(
    model,
    MODEL_PATH
)

print("\nAI MODEL SAVED SUCCESSFULLY!")
print("Model location:", MODEL_PATH)


# ==========================================
# 13. SAVE PREDICTION RESULTS
# ==========================================

results = pd.DataFrame({

    "Actual_Waiting_Time": y_test.values,

    "Predicted_Waiting_Time": predictions

})

results.to_csv(
    RESULTS_PATH,
    index=False
)

print("\nPrediction results saved successfully!")
print("Results location:", RESULTS_PATH)


# ==========================================
# 14. FINAL SUMMARY
# ==========================================

print("\nSAMPLE PREDICTIONS")

print(
    results.head(10).to_string(index=False)
)

print("\nTRAINING PROCESS COMPLETED!")
