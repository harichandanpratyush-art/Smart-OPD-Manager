
import streamlit as st
import joblib
import os
import pandas as pd


# ==================================================
# PROJECT PATH
# ==================================================

PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))

MODEL_PATH = os.path.join(
    PROJECT_ROOT,
    "models",
    "waiting_time_model.pkl"
)

DATA_PATH = os.path.join(
    PROJECT_ROOT,
    "data",
    "opd_data.csv"
)

FALLBACK_DATA_PATH = os.path.join(
    PROJECT_ROOT,
    "opd_data.csv"
)


# ==================================================
# 1. LOAD WAITING TIME MODEL
# ==================================================

@st.cache_resource
def load_model():

    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(
            f"Waiting time model not found: {MODEL_PATH}. "
            "Please train the model first."
        )

    try:
        model = joblib.load(MODEL_PATH)
        return model

    except Exception as error:
        raise RuntimeError(
            f"Unable to load waiting time model: {error}"
        ) from error


# ==================================================
# 2. PREDICT WAITING TIME
# ==================================================

def predict_waiting_time(model, new_patient):

    if model is None:
        raise ValueError("Waiting time model is not loaded.")

    if not isinstance(new_patient, pd.DataFrame):
        raise TypeError(
            "Prediction input must be a pandas DataFrame."
        )

    if new_patient.empty:
        raise ValueError("Prediction input cannot be empty.")

    if new_patient.isnull().any().any():
        raise ValueError(
            "Prediction input contains missing values."
        )

    try:
        prediction = model.predict(new_patient)[0]

        if not pd.notna(prediction):
            raise ValueError("Model returned an invalid prediction.")

        waiting_time = max(0, round(float(prediction)))

        return waiting_time

    except Exception as error:
        raise RuntimeError(
            f"Waiting time prediction failed: {error}"
        ) from error


# ==================================================
# 3. LOAD TRAINING DATA
# ==================================================

@st.cache_data
def load_data():

    if os.path.exists(DATA_PATH):
        selected_path = DATA_PATH

    elif os.path.exists(FALLBACK_DATA_PATH):
        selected_path = FALLBACK_DATA_PATH

    else:
        raise FileNotFoundError(
            "OPD training dataset not found. "
            "Expected opd_data.csv in the data folder "
            "or project root."
        )

    try:
        data = pd.read_csv(selected_path)

        if data.empty:
            raise ValueError("OPD training dataset is empty.")

        return data

    except Exception as error:
        raise RuntimeError(
            f"Unable to load OPD training dataset: {error}"
        ) from error
