# -*- coding: utf-8 -*-
"""
Script huan luyen tron bo Giai doan 4:
3 ho mo hinh (PCA T2/Q/Phi + Mahalanobis, IsolationForest + OneClassSVM, Autoencoder)
x 3 tap dac trung Ablation (`no_redundant`, `no_cable_no_redundant`, `traffic_invariant_no_redundant`).

Quy tac chong ro ri du lieu:
- `test_normal` va `test_anomaly` BI KHOA HOAN TOAN (khong fit, khong chon nguong, khong early stop).
- `scaler` va moi mo hinh CHI `fit` tren `train_normal` (84 tep / 588 cua so).
- `thresholds.json` va early stopping cua Autoencoder chi dung `val_normal` (18 tep / 126 cua so).

Chay mac dinh:
  python 04_MoHinh_PhatHienBatThuong/train_all.py

Chay tren Colab:
  python 04_MoHinh_PhatHienBatThuong/train_all.py --data-dir 03_XuLyTinHieu_DacTrung --out-dir 04_MoHinh_PhatHienBatThuong/artifacts --seed 20261226
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import time

import joblib
import numpy as np
import pandas as pd
import scipy
import sklearn
import torch
from sklearn.preprocessing import RobustScaler, StandardScaler

from calibration import compute_thresholds
from config import (
    AE_PARAMS,
    DEFAULT_CLIP_VALUE,
    DEFAULT_DATA_DIR,
    DEFAULT_OUT_DIR,
    DEFAULT_SCALER,
    DEFAULT_SEED,
    DEFAULT_SUBSETS,
    DEFAULT_THRESHOLD_KEY,
    IF_PARAMS,
    OCSVM_PARAMS,
    PCA_PHI_SCALE_QUANTILE,
    PCA_VARIANCE_RATIO,
)
from models_ae import AutoencoderDetector, resolve_device
from models_ml import IsolationForestDetector, OneClassSVMDetector
from models_stat import MahalanobisDetector, PCAT2QDetector


def build_scaler(scaler_type: str):
    if scaler_type == "standard":
        return StandardScaler()
    if scaler_type == "robust":
        return RobustScaler()
    raise ValueError(f"scaler_type khong hop le: {scaler_type}")


def verify_zero_file_overlap(df: pd.DataFrame) -> None:
    splits = df["split"].unique()
    sets = {s: set(df.loc[df["split"] == s, "filename"]) for s in splits}
    for i in range(len(splits)):
        for j in range(i + 1, len(splits)):
            ov = sets[splits[i]] & sets[splits[j]]
            if ov:
                raise RuntimeError(f"Phat hien ro ri file giua {splits[i]} va {splits[j]}: {len(ov)} file!")


def save_env_versions(out_dir: str, device: torch.device) -> dict:
    info = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "pandas": pd.__version__,
        "sklearn": sklearn.__version__,
        "joblib": joblib.__version__,
        "torch": torch.__version__,
        "cuda_available": bool(torch.cuda.is_available()),
        "device_used": str(device),
    }
    with open(os.path.join(out_dir, "env_versions.json"), "w", encoding="utf-8") as fh:
        json.dump(info, fh, ensure_ascii=False, indent=2)
    return info


def train_one_subset(
    subset_name: str,
    feature_cols: list[str],
    df_train: pd.DataFrame,
    df_val: pd.DataFrame,
    out_dir: str,
    args: argparse.Namespace,
) -> dict:
    t0 = time.time()
    sub_dir = os.path.join(out_dir, subset_name)
    os.makedirs(sub_dir, exist_ok=True)

    X_train_raw = df_train[feature_cols].to_numpy(dtype=np.float64)
    X_val_raw = df_val[feature_cols].to_numpy(dtype=np.float64)

    # 1. Fit scaler CHI tren train_normal
    scaler = build_scaler(args.scaler).fit(X_train_raw)
    X_train = scaler.transform(X_train_raw)
    X_val = scaler.transform(X_val_raw)
    joblib.dump(scaler, os.path.join(sub_dir, "scaler.joblib"))

    # 2. Ho Thong ke (Baseline): PCA T2/Q/Phi & Mahalanobis (Ledoit-Wolf)
    pca_det = PCAT2QDetector(
        variance_ratio=PCA_VARIANCE_RATIO,
        phi_scale_quantile=PCA_PHI_SCALE_QUANTILE,
    ).fit(X_train)
    joblib.dump(pca_det, os.path.join(sub_dir, "pca_t2q.joblib"))

    maha_det = MahalanobisDetector().fit(X_train)
    joblib.dump(maha_det, os.path.join(sub_dir, "mahalanobis.joblib"))

    # 3. Ho ML nhe (IoT Edge): Isolation Forest & One-Class SVM
    if_det = IsolationForestDetector(
        n_estimators=IF_PARAMS["n_estimators"],
        max_samples=IF_PARAMS["max_samples"],
        contamination=IF_PARAMS["contamination"],
        random_state=args.seed,
        n_jobs=IF_PARAMS["n_jobs"],
    ).fit(X_train)
    joblib.dump(if_det, os.path.join(sub_dir, "isoforest.joblib"))

    clip_val = None if args.clip <= 0 else float(args.clip)
    ocsvm_det = OneClassSVMDetector(
        kernel=OCSVM_PARAMS["kernel"],
        nu=OCSVM_PARAMS["nu"],
        gamma=OCSVM_PARAMS["gamma"],
        clip_value=clip_val,
    ).fit(X_train)
    joblib.dump(ocsvm_det, os.path.join(sub_dir, "ocsvm.joblib"))

    # 4. Ho Deep Learning: Denoising MLP Autoencoder (early stopping tren val_normal)
    ae_det = AutoencoderDetector(
        input_dim=len(feature_cols),
        dropout=AE_PARAMS["dropout"],
        noise_std=AE_PARAMS["noise_std"],
        clip_value=clip_val,
        lr=AE_PARAMS["lr"],
        weight_decay=AE_PARAMS["weight_decay"],
        batch_size=AE_PARAMS["batch_size"],
        max_epochs=args.epochs,
        patience=args.patience,
        seed=args.seed,
        device=args.device,
    ).fit(X_train, X_val)
    ae_det.save(
        os.path.join(sub_dir, "autoencoder.pt"),
        os.path.join(sub_dir, "ae_meta.json"),
    )

    # 5. Hieu chinh nguong tren val_normal
    pca_val = pca_det.score_components(X_val)
    val_scores_map = {
        "pca_t2": pca_val["pca_t2"],
        "pca_q": pca_val["pca_q"],
        "pca_phi": pca_val["pca_phi"],
        "mahalanobis": maha_det.score(X_val),
        "isoforest": if_det.score(X_val),
        "ocsvm": ocsvm_det.score(X_val),
        "autoencoder": ae_det.score(X_val),
    }
    thresholds = {name: compute_thresholds(scores) for name, scores in val_scores_map.items()}

    th_payload = {
        "subset": subset_name,
        "n_features": len(feature_cols),
        "feature_cols": feature_cols,
        "scaler_type": args.scaler,
        "clip_for_ae_ocsvm": clip_val,
        "seed": args.seed,
        "n_train": int(len(df_train)),
        "n_val": int(len(df_val)),
        "default_threshold_key": DEFAULT_THRESHOLD_KEY,
        "pca_info": {
            "variance_ratio_target": PCA_VARIANCE_RATIO,
            "n_components": pca_det.n_components_,
            "explained_variance_ratio_sum": round(pca_det.explained_variance_ratio_sum_, 4),
            "c_t2_train_p95": round(pca_det.c_t2_, 6),
            "c_q_train_p95": round(pca_det.c_q_, 6),
        },
        "mahalanobis_info": {
            "shrinkage": round(maha_det.shrinkage_, 6),
        },
        "ae_info": {
            "hidden_dims": ae_det.hidden_dims,
            "best_epoch": ae_det.best_epoch_,
            "epochs_run": ae_det.epochs_run_,
            "best_val_mse": round(ae_det.best_val_mse_, 6),
            "final_train_mse": round(ae_det.final_train_mse_, 6),
        },
        "thresholds": thresholds,
    }
    with open(os.path.join(sub_dir, "thresholds.json"), "w", encoding="utf-8") as fh:
        json.dump(th_payload, fh, ensure_ascii=False, indent=2)

    elapsed = round(time.time() - t0, 2)
    print(
        f"[{subset_name}] d={len(feature_cols)} | PCA k={pca_det.n_components_} "
        f"({pca_det.explained_variance_ratio_sum_*100:.1f}%) | LW shrink={maha_det.shrinkage_:.4f} | "
        f"AE {ae_det.hidden_dims} best_ep={ae_det.best_epoch_}/{ae_det.epochs_run_} "
        f"val_mse={ae_det.best_val_mse_:.4f} | {elapsed:.2f}s"
    )

    return {
        "n_features": len(feature_cols),
        "elapsed_s": elapsed,
        "pca_n_components": pca_det.n_components_,
        "lw_shrinkage": round(maha_det.shrinkage_, 6),
        "ae_hidden_dims": ae_det.hidden_dims,
        "ae_best_epoch": ae_det.best_epoch_,
        "ae_best_val_mse": round(ae_det.best_val_mse_, 6),
        "thresholds_p99": {k: round(v["p99"], 5) for k, v in thresholds.items()},
        "thresholds_p95": {k: round(v["p95"], 5) for k, v in thresholds.items()},
    }


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Huan luyen mo hinh phat hien bat thuong Giai doan 4")
    p.add_argument("--data-dir", type=str, default=DEFAULT_DATA_DIR, help="Thu muc dau ra GD3 chua features.csv")
    p.add_argument("--out-dir", type=str, default=DEFAULT_OUT_DIR, help="Thu muc luu artifacts/")
    p.add_argument("--subsets", nargs="+", default=DEFAULT_SUBSETS, help="Danh sach subset tu feature_schema.json")
    p.add_argument("--scaler", type=str, default=DEFAULT_SCALER, choices=["standard", "robust"])
    p.add_argument("--clip", type=float, default=DEFAULT_CLIP_VALUE, help="Clip [-c, c] cho AE & OC-SVM (<=0 la tat)")
    p.add_argument("--epochs", type=int, default=AE_PARAMS["max_epochs"])
    p.add_argument("--patience", type=int, default=AE_PARAMS["patience"])
    p.add_argument("--seed", type=int, default=DEFAULT_SEED)
    p.add_argument("--device", type=str, default="auto", choices=["auto", "cpu", "cuda"])
    return p.parse_args()


def main() -> None:
    t_all = time.time()
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)

    feat_path = os.path.join(args.data_dir, "features.csv")
    schema_path = os.path.join(args.data_dir, "feature_schema.json")
    if not os.path.exists(feat_path) or not os.path.exists(schema_path):
        raise FileNotFoundError(f"Thieu features.csv hoac feature_schema.json trong {args.data_dir}")

    df = pd.read_csv(feat_path)
    with open(schema_path, "r", encoding="utf-8") as fh:
        schema = json.load(fh)

    verify_zero_file_overlap(df)
    df_train = df[df["split"] == "train_normal"].reset_index(drop=True)
    df_val = df[df["split"] == "val_normal"].reset_index(drop=True)
    n_test_locked = int((df["split"].isin(["test_normal", "test_anomaly"])).sum())

    device = resolve_device(args.device)
    env_info = save_env_versions(args.out_dir, device)

    print("=== HUAN LUYEN GIAI DOAN 4 (KHONG CHAM TAP TEST) ===")
    print(f"Data dir   : {args.data_dir}")
    print(f"Out dir    : {args.out_dir}")
    print(f"Splits     : train={len(df_train)} | val={len(df_val)} | test_locked={n_test_locked}")
    print(f"Scaler/Clip: {args.scaler} / clip={args.clip} | Seed={args.seed} | Device={device}")
    print(f"Versions   : sklearn={env_info['sklearn']} | torch={env_info['torch']} | numpy={env_info['numpy']}")

    subset_summaries: dict[str, dict] = {}
    for sub in args.subsets:
        if sub not in schema["subsets"]:
            raise KeyError(f"Subset '{sub}' khong co trong feature_schema.json")
        subset_summaries[sub] = train_one_subset(
            subset_name=sub,
            feature_cols=list(schema["subsets"][sub]),
            df_train=df_train,
            df_val=df_val,
            out_dir=args.out_dir,
            args=args,
        )

    summary = {
        "seed": args.seed,
        "scaler": args.scaler,
        "clip_for_ae_ocsvm": args.clip,
        "device": str(device),
        "n_train_windows": int(len(df_train)),
        "n_val_windows": int(len(df_val)),
        "n_test_locked_windows": n_test_locked,
        "subsets": subset_summaries,
        "total_elapsed_s": round(time.time() - t_all, 2),
    }
    summary_path = os.path.join(args.out_dir, "train_summary.json")
    with open(summary_path, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)

    print(f"\nHoan tat sau {summary['total_elapsed_s']:.2f}s. Da luu {summary_path}")


if __name__ == "__main__":
    main()
