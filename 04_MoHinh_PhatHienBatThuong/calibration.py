# -*- coding: utf-8 -*-
"""
Hieu chinh nguong canh bao (threshold calibration) tren `val_normal` va bo loc
ben vung thoi gian k-of-m dung chung cho GD5 (danh gia) va GD6 (Demo IoT).
"""
from __future__ import annotations

from collections import deque

import numpy as np


def compute_thresholds(val_scores: np.ndarray) -> dict[str, float]:
    """
    Tinh dong thoi 4 muc nguong tren tap `val_normal`:
    - p95: phan vi 95%
    - p975: phan vi 97.5% (bo tro on dinh khi n_val = 126 nho)
    - p99: phan vi 99% (mac dinh theo lo trinh)
    - mu_plus_3sigma: mean + 3 * std
    """
    s = np.asarray(val_scores, dtype=np.float64)
    if s.size == 0:
        raise ValueError("val_scores rong, khong the hieu chinh nguong!")

    mu = float(np.mean(s))
    sd = float(np.std(s, ddof=1)) if s.size > 1 else 0.0
    return {
        "p95": float(np.quantile(s, 0.95)),
        "p975": float(np.quantile(s, 0.975)),
        "p99": float(np.quantile(s, 0.99)),
        "mu_plus_3sigma": float(mu + 3.0 * sd),
        "val_score_mean": mu,
        "val_score_std": sd,
        "val_score_min": float(np.min(s)),
        "val_score_max": float(np.max(s)),
        "n_val": int(s.size),
    }


class StreamAlarmFilter:
    """
    Bo loc canh bao ben vung k-of-m theo chuoi thoi gian.
    Vi du k=2, m=3: chi bat canh bao DO khi co >= 2 trong 3 cua so lien tiep
    vuot nguong `tau`, giup triet tieu bao dong gia tuc thoi.
    """

    def __init__(self, k: int = 2, m: int = 3) -> None:
        if k < 1 or m < 1 or k > m:
            raise ValueError(f"Tham so k-of-m khong hop le: k={k}, m={m}")
        self.k = int(k)
        self.m = int(m)
        self._buf: deque[int] = deque(maxlen=self.m)

    def reset(self) -> None:
        self._buf.clear()

    def update(self, is_raw_anomaly: bool) -> bool:
        self._buf.append(1 if is_raw_anomaly else 0)
        return sum(self._buf) >= self.k

    def filter_sequence(self, raw_flags: np.ndarray | list[bool]) -> np.ndarray:
        self.reset()
        return np.array([self.update(bool(flag)) for flag in raw_flags], dtype=bool)
