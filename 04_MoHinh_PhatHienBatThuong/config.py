# -*- coding: utf-8 -*-
"""
Cau hinh chung cho Giai doan 4 - Huan luyen mo hinh phat hien bat thuong (SHM).

Ho tro chay ca tren may cuc bo (Windows) lan Google Colab thong qua cac tham so
dong lenh trong `train_all.py` (--data-dir, --out-dir, --seed, ...).
"""
from __future__ import annotations

import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

DEFAULT_DATA_DIR = os.path.join(ROOT, "03_XuLyTinHieu_DacTrung")
DEFAULT_OUT_DIR = os.path.join(HERE, "artifacts")

DEFAULT_SEED = 20261226

# 3 tap con dac trung cot loi tu `feature_schema.json` phuc vu Ablation (GD4 -> GD5)
DEFAULT_SUBSETS = [
    "no_redundant",                    # 58 dac trung - cau hinh chinh
    "no_cable_no_redundant",           # 42 dac trung - ablation cam bien day
    "traffic_invariant_no_redundant",  # 29 dac trung - ablation khang tai xe
]

# Danh sach ten mo hinh chuan hoa dung chung giua train_all.py, inference.py, GD5 & GD6
MODEL_NAMES = [
    "pca_t2",
    "pca_q",
    "pca_phi",
    "mahalanobis",
    "isoforest",
    "ocsvm",
    "autoencoder",
]

# Cau hinh tien xu ly
DEFAULT_SCALER = "standard"   # "standard" | "robust"
DEFAULT_CLIP_VALUE = 6.0      # Clip nhe [-6, 6] sau scale cho AE va OC-SVM de han che duoi nang

# Cau hinh nguong canh bao tren val_normal
THRESHOLD_KEYS = ["p95", "p975", "p99", "mu_plus_3sigma"]
DEFAULT_THRESHOLD_KEY = "p99"
DEFAULT_ALARM_K = 2
DEFAULT_ALARM_M = 3

# Sieu tham so 3 ho mo hinh
PCA_VARIANCE_RATIO = 0.95
PCA_PHI_SCALE_QUANTILE = 0.95  # Fit he so ty le c_Q, c_T2 tren train_normal (khong dung val)

IF_PARAMS = {
    "n_estimators": 300,
    "max_samples": 256,
    "contamination": "auto",
    "n_jobs": -1,
}

OCSVM_PARAMS = {
    "kernel": "rbf",
    "nu": 0.03,
    "gamma": "scale",
}

AE_PARAMS = {
    "dropout": 0.10,
    "noise_std": 0.05,      # Denoising noise luc train de chong identity mapping
    "lr": 1e-3,
    "weight_decay": 1e-4,
    "batch_size": 32,
    "max_epochs": 300,
    "patience": 25,
}
