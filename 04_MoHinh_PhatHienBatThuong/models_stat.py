# -*- coding: utf-8 -*-
"""
Ho mo hinh 1: Chuan thong ke (Baseline) - PCA (T2, Q/SPE, Phi) va Mahalanobis (Ledoit-Wolf).

Tat ca cac ham fit CHI duoc goi tren `train_normal` (da chuan hoa).
"""
from __future__ import annotations

import numpy as np
from sklearn.covariance import LedoitWolf
from sklearn.decomposition import PCA

EPS = 1e-12


class PCAT2QDetector:
    """
    Mo hinh PCA phan tich 3 chi so bat thuong:
    - T2 (Hotelling's T-squared): lech trong khong gian chinh k thanh phan.
    - Q (SPE - Squared Prediction Error): sai so tai tao ngoai khong gian chinh.
    - Phi: chi so ket hop Q / c_Q + T2 / c_T2, trong do c_Q va c_T2 duoc tinh
      tu phan vi tren `train_normal` (mac dinh p95) de tranh ro ri `val_normal`.
    """

    def __init__(
        self,
        variance_ratio: float = 0.95,
        phi_scale_quantile: float = 0.95,
    ) -> None:
        self.variance_ratio = float(variance_ratio)
        self.phi_scale_quantile = float(phi_scale_quantile)
        self.pca: PCA | None = None
        self.n_components_: int = 0
        self.c_q_: float = 1.0
        self.c_t2_: float = 1.0
        self.explained_variance_ratio_sum_: float = 0.0

    def _raw_t2_q(self, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        assert self.pca is not None, "PCAT2QDetector chua duoc fit!"
        Z = self.pca.transform(X)
        eigvals = np.maximum(self.pca.explained_variance_, EPS)
        t2 = np.sum((Z * Z) / eigvals[None, :], axis=1)
        X_hat = self.pca.inverse_transform(Z)
        diff = X - X_hat
        q = np.sum(diff * diff, axis=1)
        return t2.astype(np.float64), q.astype(np.float64)

    def fit(self, X_train: np.ndarray) -> "PCAT2QDetector":
        X = np.asarray(X_train, dtype=np.float64)
        self.pca = PCA(n_components=self.variance_ratio, svd_solver="full")
        self.pca.fit(X)
        self.n_components_ = int(self.pca.n_components_)
        self.explained_variance_ratio_sum_ = float(np.sum(self.pca.explained_variance_ratio_))

        t2_tr, q_tr = self._raw_t2_q(X)
        self.c_t2_ = float(max(np.quantile(t2_tr, self.phi_scale_quantile), EPS))
        self.c_q_ = float(max(np.quantile(q_tr, self.phi_scale_quantile), EPS))
        return self

    def score_components(self, X: np.ndarray) -> dict[str, np.ndarray]:
        X_arr = np.asarray(X, dtype=np.float64)
        if X_arr.ndim == 1:
            X_arr = X_arr[None, :]
        t2, q = self._raw_t2_q(X_arr)
        phi = (q / self.c_q_) + (t2 / self.c_t2_)
        return {
            "pca_t2": t2,
            "pca_q": q,
            "pca_phi": phi.astype(np.float64),
        }


class MahalanobisDetector:
    """
    Khoang cach Mahalanobis co dieu chuan hiep phuong sai bang Ledoit-Wolf shrinkage
    de dam bao on dinh so hoc voi so chieu d=29..58.
    """

    def __init__(self) -> None:
        self.estimator: LedoitWolf | None = None
        self.shrinkage_: float = 0.0

    def fit(self, X_train: np.ndarray) -> "MahalanobisDetector":
        X = np.asarray(X_train, dtype=np.float64)
        self.estimator = LedoitWolf(store_precision=True, assume_centered=False)
        self.estimator.fit(X)
        self.shrinkage_ = float(self.estimator.shrinkage_)
        return self

    def score(self, X: np.ndarray) -> np.ndarray:
        assert self.estimator is not None, "MahalanobisDetector chua duoc fit!"
        X_arr = np.asarray(X, dtype=np.float64)
        if X_arr.ndim == 1:
            X_arr = X_arr[None, :]
        d_sq = self.estimator.mahalanobis(X_arr)
        return np.sqrt(np.maximum(d_sq, 0.0)).astype(np.float64)
