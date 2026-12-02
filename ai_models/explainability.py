"""Dependency-optional explanation helpers for deepfake-audio review."""

from __future__ import annotations

import importlib.util
from typing import Any


def baseline_feature_evidence(model: Any, limit: int = 6) -> list[dict[str, Any]]:
    """Return bounded signed feature weights; not a causal SHAP explanation."""

    weights = getattr(model, "weights", None)
    contract = getattr(model, "metadata", {}) if hasattr(model, "metadata") else {}
    if weights is None:
        return []
    names = [
        f"log_spectrum_band_{index:02d}"
        for index in range(32)
    ] + ["rms_mean", "rms_std", "zero_crossing_rate_mean", "zero_crossing_rate_std"]
    evidence = []
    for index in sorted(range(len(weights)), key=lambda item: abs(float(weights[item])), reverse=True):
        if len(evidence) >= max(1, min(limit, 12)):
            break
        value = float(weights[index])
        evidence.append({
            "feature": names[index] if index < len(names) else f"feature_{index}",
            "weight": round(value, 6),
            "direction": "synthetic" if value > 0 else "bonafide",
        })
    return evidence


def shap_available() -> bool:
    return importlib.util.find_spec("shap") is not None


def lime_available() -> bool:
    return importlib.util.find_spec("lime") is not None
