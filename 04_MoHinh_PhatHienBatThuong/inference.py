# -*- coding: utf-8 -*-
"""
Module suy luan dung chung cho Giai doan 5 (Danh gia) va Giai doan 6 (Demo IoT Online).

Cung cap:
- `AnomalyInferenceEngine(artifact_dir)`: nap scaler, 3 ho mo hinh va thresholds.json.
- `score_window(feat_dict, model_name)`: tra ve
  {model, score, threshold, threshold_key, margin, z_score, norm_score, ratio, is_anomaly}.
- `score_dataframe(df, model_name)`: suy luan hang loat cho GD5.
- `StreamAlarmFilter`: bo loc ben vung k-of-m.
"""
from __future__ import annotations

import json
import os
from typing import Any

import joblib
import numpy as np
import pandas as pd

from calibration import StreamAlarmFilter
from config import DEFAULT_OUT_DIR, DEFAULT_THRESHOLD_KEY, MODEL_NAMES
from models_ae import AutoencoderDetector

__all__ = ["AnomalyInferenceEngine", "StreamAlarmFilter", "score_window"]


class AnomalyInferenceEngine:
    def __init__(
        self,
        artifact_dir: str,
        default_threshold_key: str = DEFAULT_THRESHOLD_KEY,
        device: str = "cpu",
    ) -> None:
        self.artifact_dir = artifact_dir
        self.device = device

        th_path = os.path.join(artifact_dir, "thresholds.json")
        if not os.path.exists(th_path):
            raise FileNotFoundError(f"Khong tim thay thresholds.json trong {artifact_dir}")
        with open(th_path, "r", encoding="utf-8") as fh:
            self.meta = json.load(fh)

        self.feature_cols: list[str] = list(self.meta["feature_cols"])
        self.thresholds: dict[str, dict[str, float]] = dict(self.meta["thresholds"])
        self.default_threshold_key: str = default_threshold_key or self.meta.get("default_threshold_key", "p99")

        self.scaler = joblib.load(os.path.join(artifact_dir, "scaler.joblib"))
        self.pca_det = joblib.load(os.path.join(artifact_dir, "pca_t2q.joblib"))
        self.maha_det = joblib.load(os.path.join(artifact_dir, "mahalanobis.joblib"))
        self.if_det = joblib.load(os.path.join(artifact_dir, "isoforest.joblib"))
        self.ocsvm_det = joblib.load(os.path.join(artifact_dir, "ocsvm.joblib"))
        self.ae_det = AutoencoderDetector.load(
            os.path.join(artifact_dir, "autoencoder.pt"),
            os.path.join(artifact_dir, "ae_meta.json"),
            device=self.device,
        )

    def list_models(self) -> list[str]:
        return list(MODEL_NAMES)

    def get_threshold(self, model_name: str, threshold_key: str | None = None) -> float:
        key = threshold_key or self.default_threshold_key
        if model_name not in self.thresholds:
            raise KeyError(f"Khong tim thay model '{model_name}'. Hop le: {self.list_models()}")
        if key not in self.thresholds[model_name]:
            raise KeyError(f"Khong tim thay nguong '{key}' cho '{model_name}'.")
        return float(self.thresholds[model_name][key])

    def _transform(self, X_raw: np.ndarray) -> np.ndarray:
        # Chuyen DataFrame de khop feature names khi scaler fit tu numpy hay pandas
        return self.scaler.transform(X_raw)

    def _raw_scores_matrix(self, X_scaled: np.ndarray, model_name: str) -> np.ndarray:
        if model_name in ("pca_t2", "pca_q", "pca_phi"):
            return self.pca_det.score_components(X_scaled)[model_name]
        if model_name == "mahalanobis":
            return self.maha_det.score(X_scaled)
        if model_name == "isoforest":
            return self.if_det.score(X_scaled)
        if model_name == "ocsvm":
            return self.ocsvm_det.score(X_scaled)
        if model_name == "autoencoder":
            return self.ae_det.score(X_scaled)
        raise ValueError(f"model_name khong hop le: '{model_name}'. Hop le: {self.list_models()}")

    def score_window(
        self,
        feat_dict: dict[str, Any],
        model_name: str,
        threshold_key: str | None = None,
    ) -> dict[str, Any]:
        missing = [c for c in self.feature_cols if c not in feat_dict]
        if missing:
            raise KeyError(f"Thieu {len(missing)} dac trung dau vao, vi du: {missing[:5]}")

        x_raw = np.array([[float(feat_dict[c]) for c in self.feature_cols]], dtype=np.float64)
        x_scaled = self._transform(x_raw)
        score = float(self._raw_scores_matrix(x_scaled, model_name)[0])

        tk = threshold_key or self.default_threshold_key
        th_info = self.thresholds[model_name]
        threshold = self.get_threshold(model_name, tk)
        margin = float(score - threshold)

        val_mean = float(th_info.get("val_score_mean", 0.0))
        val_std = float(th_info.get("val_score_std", 0.0))
        z_score = float((score - val_mean) / val_std) if val_std > 1e-12 else 0.0

        span = threshold - val_mean
        norm_score = float((score - val_mean) / span) if span > 1e-12 else z_score

        # `ratio = score / threshold` chi co y nghia khi threshold > 0 (tranh meo dau/phong dai
        # voi isoforest/ocsvm khi nguong am hoac sat 0).
        ratio = float(score / threshold) if threshold > 1e-12 else None
        return {
            "model": model_name,
            "score": score,
            "threshold": threshold,
            "threshold_key": tk,
            "margin": margin,
            "z_score": z_score,
            "norm_score": norm_score,
            "ratio": ratio,
            "is_anomaly": bool(score > threshold),
        }

    def score_dataframe(
        self,
        df: pd.DataFrame,
        model_name: str,
        threshold_key: str | None = None,
    ) -> np.ndarray:
        X_raw = df[self.feature_cols].to_numpy(dtype=np.float64)
        X_scaled = self._transform(X_raw)
        return self._raw_scores_matrix(X_scaled, model_name)

    def score_all_models_df(self, df: pd.DataFrame) -> dict[str, np.ndarray]:
        X_raw = df[self.feature_cols].to_numpy(dtype=np.float64)
        X_scaled = self._transform(X_raw)
        pca_out = self.pca_det.score_components(X_scaled)
        return {
            "pca_t2": pca_out["pca_t2"],
            "pca_q": pca_out["pca_q"],
            "pca_phi": pca_out["pca_phi"],
            "mahalanobis": self.maha_det.score(X_scaled),
            "isoforest": self.if_det.score(X_scaled),
            "ocsvm": self.ocsvm_det.score(X_scaled),
            "autoencoder": self.ae_det.score(X_scaled),
        }


# Cache mac dinh cho ham tien ich `score_window`
_DEFAULT_ENGINE_CACHE: dict[str, AnomalyInferenceEngine] = {}


def score_window(
    feat_dict: dict[str, Any],
    model_name: str,
    artifact_dir: str | None = None,
    threshold_key: str | None = None,
) -> dict[str, Any]:
    """Ham tien ich goi nhanh 1 dong cho GD6 Streaming IoT."""
    art_dir = artifact_dir or os.path.join(DEFAULT_OUT_DIR, "no_redundant")
    if art_dir not in _DEFAULT_ENGINE_CACHE:
        _DEFAULT_ENGINE_CACHE[art_dir] = AnomalyInferenceEngine(art_dir)
    return _DEFAULT_ENGINE_CACHE[art_dir].score_window(
        feat_dict=feat_dict,
        model_name=model_name,
        threshold_key=threshold_key,
    )
