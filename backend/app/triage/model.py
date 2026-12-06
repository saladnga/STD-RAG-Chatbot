"""Loads the trained symptom model. Training lives in triage/train.py; see backend/MODEL_CARD.md."""

import json
from pathlib import Path
from typing import List, Optional

import joblib

HERE = Path(__file__).parent


def load_feature_spec() -> Optional[List[str]]:
    """The model's input columns, in training order."""
    try:
        return json.loads((HERE / "feature_spec.json").read_text())["features"]
    except (OSError, KeyError, ValueError):
        return None


def load_model():
    """(model, label_encoder, feature_columns), or (None, None, []) if model.joblib is missing or unreadable."""
    try:
        model, label_encoder, features = joblib.load(HERE / "model.joblib")
    except (OSError, ValueError) as e:
        print(f"Warning: could not load model: {e}")
        return None, None, load_feature_spec() or []
    if features != load_feature_spec():
        raise RuntimeError("model.joblib and feature_spec.json disagree on the feature order; retrain: python -m triage.train")
    return model, label_encoder, features
