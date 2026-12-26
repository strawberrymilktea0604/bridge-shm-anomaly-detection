# -*- coding: utf-8 -*-
"""
Trich xuat toan bo dac trung cho tap du lieu Giai doan 2 (221 file CSV).

Quy tac chong ro ri du lieu:
- Chia file-level split tren 120 file BASE (seed = 20261226):
  * train_normal : 84 file (70%) -> 588 cua so
  * val_normal   : 18 file (15%) -> 126 cua so
  * test_normal  : 18 file (15%) -> 126 cua so
- Toan bo 100 file Anomaly -> test_anomaly (700 cua so).
- File chuyen tiep `TRANS_BASE_TO_D3_CUT.csv` -> `features_transition.csv`
  voi buoc truot min 1 s va moc thoi gian nhan qua `t_end_s` (30..90 s).
- KHONG chuan hoa StandardScaler/RobustScaler o day (se fit rieng tren Train o GD4).

Chay: python 03_XuLyTinHieu_DacTrung/build_features.py
"""
from __future__ import annotations

import json
import os
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from signal_features import (
    DEFAULT_FS,
    DEFAULT_NFFT,
    FEATURE_NAMES,
    FEATURE_SCHEMA,
    SENSOR_NAMES,
    extract_window_features,
)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GD2_DIR = os.path.join(ROOT, "02_SinhDuLieu_TimeHistory")

SPLIT_SEED = 20261226
WIN_S = 30.0
STEP_S = 10.0
TRANS_STEP_S = 1.0
TRANS_CUT_S = 45.0

# Tan so ly thuyet F_base de kiem dinh RMSE trich xuat FFT
FBASE_RM_GD1 = {
    "f_m1": 0.2680,
    "f_m2": 0.3870,
    "f_m3": 0.6520,
    "f_m5": 0.8790,
    "f_m11": 1.5900,
    "f_cab_4030": 0.8955,
    "f_cab_4020": 0.8955,
}
FBASE_V2_GD2 = {
    "f_m1": 0.2707,
    "f_m2": 0.3889,
    "f_m3": 0.6524,
    "f_m5": 0.8746,
    "f_m11": 1.5908,
    "f_cab_4030": 0.9007,
    "f_cab_4020": 0.9007,
}


def _process_one_file(args: tuple[dict, float, float]) -> list[dict]:
    meta_row, win_s, step_s = args
    path = os.path.join(GD2_DIR, meta_row["filename"])
    df = pd.read_csv(path)
    fs = float(meta_row["fs_hz"])
    data = df[SENSOR_NAMES].to_numpy(dtype=np.float64)
    t_arr = df["t_s"].to_numpy(dtype=np.float64)

    win_n = int(round(win_s * fs))
    step_n = int(round(step_s * fs))
    rows: list[dict] = []

    w_idx = 0
    for start in range(0, len(data) - win_n + 1, step_n):
        end = start + win_n
        feats = extract_window_features(data[start:end], fs=fs, nfft=DEFAULT_NFFT)
        rec = dict(
            filename=meta_row["filename"],
            split=meta_row["split_new"],
            label=int(meta_row["label"]),
            scenario=meta_row["scenario"],
            win_idx=w_idx,
            t_start_s=round(float(t_arr[start]), 3),
            t_end_s=round(float(t_arr[end - 1] + 1.0 / fs), 3),
            total_load_kN=float(meta_row["total_load_kN"]),
            wind_rms_kN_m=float(meta_row["wind_rms_kN_m"]),
            temp_C=float(meta_row["temp_C"]),
            mems_noise_mg=float(meta_row["mems_noise_mg"]),
            f1_4030_true_Hz=float(meta_row["f1_4030_Hz"]),
            **feats,
        )
        rows.append(rec)
        w_idx += 1
    return rows


def assign_file_splits(meta: pd.DataFrame, seed: int = SPLIT_SEED) -> pd.DataFrame:
    df = meta.copy()
    df["split_new"] = ""
    base_idx = df.index[df["scenario"] == "BASE"].to_numpy().copy()
    rng = np.random.default_rng(seed)
    rng.shuffle(base_idx)

    n_base = len(base_idx)
    n_train = int(round(0.70 * n_base))  # 84
    n_val = int(round(0.15 * n_base))    # 18
    # Con lai: 18 test_normal

    df.loc[base_idx[:n_train], "split_new"] = "train_normal"
    df.loc[base_idx[n_train:n_train + n_val], "split_new"] = "val_normal"
    df.loc[base_idx[n_train + n_val:], "split_new"] = "test_normal"
    df.loc[df["split"] == "test_anomaly", "split_new"] = "test_anomaly"
    df.loc[df["split"] == "demo_transition", "split_new"] = "demo_transition"
    return df


def compute_freq_rmse(feat_df: pd.DataFrame) -> dict:
    base_df = feat_df[feat_df["scenario"] == "BASE"]
    out = {}
    for col, f_v2 in FBASE_V2_GD2.items():
        vals = base_df[col].to_numpy(dtype=np.float64)
        f_rm = FBASE_RM_GD1[col]
        rmse_v2 = float(np.sqrt(np.mean((vals - f_v2) ** 2)))
        rmse_rm = float(np.sqrt(np.mean((vals - f_rm) ** 2)))
        bias_v2 = float(np.mean(vals - f_v2))
        out[col] = dict(
            mean_hz=round(float(np.mean(vals)), 4),
            std_hz=round(float(np.std(vals)), 4),
            ref_v2_hz=f_v2,
            ref_rm_hz=f_rm,
            bias_vs_v2_hz=round(bias_v2, 4),
            rmse_vs_v2_hz=round(rmse_v2, 4),
            rmse_vs_v2_pct=round(100.0 * rmse_v2 / f_v2, 2),
            rmse_vs_rm_hz=round(rmse_rm, 4),
            rmse_vs_rm_pct=round(100.0 * rmse_rm / f_rm, 2),
        )
    return out


def compute_cohens_d_table(feat_df: pd.DataFrame) -> dict:
    base_df = feat_df[feat_df["scenario"] == "BASE"]
    scens = ["D1_T10", "D1_T20", "D2_T45", "D2_EI25", "D3_CUT"]
    key_feats = [
        "f_cab_4030", "f_ratio_cab", "f_cent_4030", "eband_ratio_4030",
        "snr_cab_4030_db", "log_rms_cab_4030_4020", "log_p_cab_4030_4020",
        "f_m3", "f_m5", "f_m11", "f_ratio_m5_m1", "f_ratio_m11_m1",
        "log_rms_mid_1q", "log_p_m11_mid_avg", "log_rms_T2_T1",
    ]
    out = {}
    for sc in scens:
        sub = feat_df[feat_df["scenario"] == sc]
        out[sc] = {}
        for k in key_feats:
            d = abs(float(sub[k].mean()) - float(base_df[k].mean())) / max(float(base_df[k].std()), 1e-12)
            out[sc][k] = round(d, 3)
    return out


def main() -> None:
    t0 = time.time()
    meta_path = os.path.join(GD2_DIR, "metadata.csv")
    meta = pd.read_csv(meta_path)
    meta = assign_file_splits(meta, seed=SPLIT_SEED)

    main_meta = meta[meta["split_new"] != "demo_transition"].to_dict(orient="records")
    trans_meta = meta[meta["split_new"] == "demo_transition"].to_dict(orient="records")

    print("=== TRICH XUAT DAC TRUNG GIAI DOAN 3 ===")
    print(f"So dac trung: {len(FEATURE_NAMES)} (A=24, B=22, C=14)")
    print(f"Cua so: W={WIN_S:.0f} s, step={STEP_S:.0f} s (main) | step={TRANS_STEP_S:.0f} s (transition)")
    print(f"File-level split BASE (seed={SPLIT_SEED}): "
          f"{(meta['split_new']=='train_normal').sum()} train / "
          f"{(meta['split_new']=='val_normal').sum()} val / "
          f"{(meta['split_new']=='test_normal').sum()} test_normal | "
          f"{(meta['split_new']=='test_anomaly').sum()} test_anomaly")

    # Chay song song cho 220 file chinh
    n_workers = max(1, min(8, (os.cpu_count() or 2)))
    tasks = [(r, WIN_S, STEP_S) for r in main_meta]
    all_rows: list[dict] = []
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        for res in ex.map(_process_one_file, tasks):
            all_rows.extend(res)

    feat_df = pd.DataFrame(all_rows)
    # Kiem tra chat luong so hoc
    X_mat = feat_df[FEATURE_NAMES].to_numpy(dtype=np.float64)
    n_nan = int(np.isnan(X_mat).sum())
    n_inf = int(np.isinf(X_mat).sum())
    if n_nan > 0 or n_inf > 0:
        raise RuntimeError(f"Phat hien gia tri loi trong features.csv: NaN={n_nan}, Inf={n_inf}")

    feat_path = os.path.join(HERE, "features.csv")
    feat_df.to_csv(feat_path, index=False, encoding="utf-8-sig")

    # File chuyen tiep (step = 1 s, moc nhan qua t_end_s)
    trans_rows = _process_one_file((trans_meta[0], WIN_S, TRANS_STEP_S))
    trans_df = pd.DataFrame(trans_rows)
    trans_df["is_post_cut"] = (trans_df["t_end_s"] > TRANS_CUT_S).astype(int)
    Xt_mat = trans_df[FEATURE_NAMES].to_numpy(dtype=np.float64)
    if np.isnan(Xt_mat).any() or np.isinf(Xt_mat).any():
        raise RuntimeError("Phat hien NaN/Inf trong features_transition.csv")

    trans_path = os.path.join(HERE, "features_transition.csv")
    trans_df.to_csv(trans_path, index=False, encoding="utf-8-sig")

    # Luu feature_schema.json
    meta_cols = [
        "filename", "split", "label", "scenario", "win_idx",
        "t_start_s", "t_end_s", "total_load_kN", "wind_rms_kN_m",
        "temp_C", "mems_noise_mg", "f1_4030_true_Hz",
    ]
    schema_out = dict(
        fs_hz=DEFAULT_FS,
        window_s=WIN_S,
        step_s=STEP_S,
        transition_step_s=TRANS_STEP_S,
        transition_cut_s=TRANS_CUT_S,
        nfft=DEFAULT_NFFT,
        split_seed=SPLIT_SEED,
        preprocess=dict(
            detrend="linear",
            filter_type="butter_sos_zero_phase",
            order=4,
            band_main_hz=[0.10, 25.0],
            band_spatial_hz=[0.15, 5.0],
        ),
        n_features=len(FEATURE_NAMES),
        group_counts=dict(
            time=sum(1 for f in FEATURE_SCHEMA if f["group"] == "time"),
            freq=sum(1 for f in FEATURE_SCHEMA if f["group"] == "freq"),
            spatial=sum(1 for f in FEATURE_SCHEMA if f["group"] == "spatial"),
        ),
        meta_columns=meta_cols,
        features=FEATURE_SCHEMA,
        subsets=dict(
            full=FEATURE_NAMES,
            no_redundant=[f["name"] for f in FEATURE_SCHEMA if not f["collinear_redundant"]],
            no_cable=[f["name"] for f in FEATURE_SCHEMA if not f["uses_cable"]],
            no_cable_no_redundant=[f["name"] for f in FEATURE_SCHEMA if not f["uses_cable"] and not f["collinear_redundant"]],
            traffic_invariant=[f["name"] for f in FEATURE_SCHEMA if not f["traffic_sensitive"]],
            traffic_invariant_no_redundant=[f["name"] for f in FEATURE_SCHEMA if not f["traffic_sensitive"] and not f["collinear_redundant"]],
        ),
    )
    with open(os.path.join(HERE, "feature_schema.json"), "w", encoding="utf-8") as fh:
        json.dump(schema_out, fh, ensure_ascii=False, indent=2)

    # Kiem tra RMSE tan so & Cohen's d
    rmse_table = compute_freq_rmse(feat_df)
    cohens_d = compute_cohens_d_table(feat_df)

    # Kiem tra khong ro ri file giua cac split
    file_sets = {s: set(feat_df[feat_df["split"] == s]["filename"]) for s in feat_df["split"].unique()}
    overlaps = 0
    s_keys = list(file_sets.keys())
    for i in range(len(s_keys)):
        for j in range(i + 1, len(s_keys)):
            overlaps += len(file_sets[s_keys[i]] & file_sets[s_keys[j]])

    summary = dict(
        total_rows=int(len(feat_df)),
        transition_rows=int(len(trans_df)),
        split_window_counts=feat_df["split"].value_counts().to_dict(),
        split_file_counts={k: len(v) for k, v in file_sets.items()},
        file_overlap_between_splits=int(overlaps),
        nan_count=n_nan,
        inf_count=n_inf,
        freq_rmse_base=rmse_table,
        cohens_d_vs_base=cohens_d,
        elapsed_s=round(time.time() - t0, 1),
    )
    with open(os.path.join(HERE, "feature_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)

    print(f"\nDa luu:")
    print(f"  - {feat_path} ({len(feat_df)} dong, {feat_df.shape[1]} cot)")
    print(f"  - {trans_path} ({len(trans_df)} dong, t_end_s={trans_df['t_end_s'].min():.1f}..{trans_df['t_end_s'].max():.1f} s)")
    print(f"  - feature_schema.json & feature_summary.json")
    print(f"Kiem tra ro ri file giua cac split: overlap = {overlaps}")
    print(f"Kiem tra NaN/Inf: NaN={n_nan}, Inf={n_inf}")

    print("\n--- Kiem dinh RMSE tan so FFT (BASE) vs F_base ---")
    print(f"{'Mode':<12} {'FFT TB':>8} {'Std':>7} {'Ref V2':>8} {'RMSE V2':>9} {'%':>6} {'Ref RM':>8} {'RMSE RM':>9}")
    for col, r in rmse_table.items():
        print(f"{col:<12} {r['mean_hz']:8.4f} {r['std_hz']:7.4f} {r['ref_v2_hz']:8.4f} "
              f"{r['rmse_vs_v2_hz']:9.4f} {r['rmse_vs_v2_pct']:5.2f}% {r['ref_rm_hz']:8.4f} {r['rmse_vs_rm_hz']:9.4f}")

    print(f"\nHoan tat sau {time.time() - t0:.1f} s!")


if __name__ == "__main__":
    main()
