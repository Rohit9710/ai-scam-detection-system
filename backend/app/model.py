"""
model.py
--------
Loads the trained TF-IDF vectorizer, scaler, and classifier, and exposes a
single `predict(text, channel)` function used by the API layer.
"""

import json
import os

import joblib

from .utils import extract_handcrafted_features

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARTIFACT_DIR = os.path.join(BASE_DIR, "model_artifacts")

_pipeline = None
_model_name = None
_metrics = {}


def load_model():
    """Load the trained pipeline (TF-IDF + classifier) and its metrics. Called once at startup."""
    global _pipeline, _model_name, _metrics
    path = os.path.join(ARTIFACT_DIR, "pipeline.joblib")
    if not os.path.exists(path):
        raise FileNotFoundError(
            "Model not found. From backend/ run:\n  python data/build_dataset.py\n  python train_model.py"
        )
    _pipeline = joblib.load(path)
    mpath = os.path.join(ARTIFACT_DIR, "metrics.json")
    if os.path.exists(mpath):
        with open(mpath) as f:
            _metrics = json.load(f)
    _model_name = _metrics.get("best_model", "unknown")
    return _model_name


def is_loaded() -> bool:
    return _pipeline is not None


def get_model_name():
    return _model_name


def get_metrics() -> dict:
    return _metrics


def _risk_level(prob: float) -> str:
    if prob >= 0.70:
        return "High"
    if prob >= 0.35:
        return "Medium"
    return "Low"


def _build_explanation(flags: dict, prob: float, channel: str) -> str:
    reasons = []
    if flags["has_url"]:
        reasons.append("contains a suspicious link")
    if flags["sensitive_count"] > 0:
        reasons.append("asks for sensitive information (OTP/PIN/KYC/card details)")
    if flags["urgency_count"] >= 2:
        reasons.append("uses urgency/pressure language")
    if flags["reward_count"] >= 1:
        reasons.append("promises a reward, refund, or cashback")
    if flags["has_money"]:
        reasons.append("references a specific money amount")
    if flags["exclamations"] >= 2:
        reasons.append("uses excessive punctuation")

    if not reasons:
        return "No strong scam indicators were found in this message."

    joined = ", ".join(reasons)
    if prob >= 0.70:
        prefix = f"This {channel} message is very likely a scam because it {joined}."
    elif prob >= 0.35:
        prefix = f"This {channel} message shows some scam indicators: it {joined}."
    else:
        prefix = f"This {channel} message has minor red flags ({joined}) but is likely legitimate."
    return prefix


def predict(text: str, channel: str = "email") -> dict:
    if not is_loaded():
        raise RuntimeError("Model not loaded. Call load_model() first.")

    proba = _pipeline.predict_proba([text])[0]
    scam_prob = float(proba[list(_pipeline.classes_).index(1)])
    # Keep displayed values away from a misleading exact 0% / 100%.
    scam_prob = min(0.99, max(0.01, scam_prob))
    legit_prob = 1.0 - scam_prob

    flags = extract_handcrafted_features(text)
    risk = _risk_level(scam_prob)
    explanation = _build_explanation(flags, scam_prob, channel)

    return {
        "text": text,
        "channel": channel,
        "is_scam": bool(scam_prob >= 0.5),
        "risk_level": risk,
        "scam_probability": round(scam_prob, 4),
        "legit_probability": round(legit_prob, 4),
        "red_flags": {
            "has_url": bool(flags["has_url"]),
            "has_money_mention": bool(flags["has_money"]),
            "urgency_keywords": flags["urgency_count"],
            "sensitive_data_requests": flags["sensitive_count"],
            "reward_bait_keywords": flags["reward_count"],
            "excessive_punctuation": flags["exclamations"] >= 2,
        },
        "explanation": explanation,
    }
