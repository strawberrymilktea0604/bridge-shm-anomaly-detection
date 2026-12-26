# -*- coding: utf-8 -*-
"""
Ho mo hinh 2: Machine Learning nhe (IoT Edge) - Isolation Forest va One-Class SVM.

Quy uoc chieu diem so: score CANG CAO = CANG BAT THUONG (dao dau decision_function).
"""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.svm import OneClassSVM


class IsolationForestDetector:
    """Isolation Forest wrapper voi diem so duong tang theo muc do bat thuong."""

    def __init__(
        self,
        n_estimators: int = 300,
        max_samples: int = 256,
        contamination: str | float = "auto",
        random_state: int = 20261226,
        n_jobs: int = -1,
    ) -> None:
        self.model = IsolationForest(
            n_estimators=n_estimators,
            max_samples=max_samples,
            contamination=contamination,
            random_state=random_state,
            n_jobs=n_jobs,
        )

    def fit(self, X_train: np.ndarray) -> "IsolationForestDetector":
        X = np.asarray(X_train, dtype=np.float64)
        self.model.fit(X)
        return self

    def score(self, X: np.ndarray) -> np.ndarray:
        X_arr = np.asarray(X, dtype=np.float64)
        if X_arr.ndim == 1:
            X_arr = X_arr[None, :]
        # decision_function: duong = binh thuong, am = bat thuong -> dao dau
        return (-self.model.decision_function(X_arr)).astype(np.float64)


class OneClassSVMDetector:
    """One-Class SVM (RBF kernel) wrapper co tuy chon clip ngoai lai sau khi scale."""

    def __init__(
        self,
        kernel: str = "rbf",
        nu: float = 0.03,
        gamma: str | float = "scale",
        clip_value: float | None = 6.0,
    ) -> None:
        self.clip_value = clip_value
        self.model = OneClassSVM(kernel=kernel, nu=nu, gamma=gamma)

    def _clip(self, X: np.ndarray) -> np.ndarray:
        if self.clip_value is not None and self.clip_value > 0:
            return np.clip(X, -self.clip_value, self.clip_value)
        return X

    def fit(self, X_train: np.ndarray) -> "OneClassSVMDetector":
        X = self._clip(np.asarray(X_train, dtype=np.float64))
        self.model.fit(X)
        return self

    def score(self, X: np.ndarray) -> np.ndarray:
        X_arr = np.asarray(X, dtype=np.float64)
        if X_arr.ndim == 1:
            X_arr = X_arr[None, :]
        X_arr = self._clip(X_arr)
        return (-self.model.decision_function(X_arr)).astype(np.float64)
