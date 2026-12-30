# -*- coding: utf-8 -*-
"""
Giai doan 5 (Nhanh 1) - Kiem thu & Danh gia doc lap tren tap Test khoa cua cau 540 m.

Nguyen tac chong ro ri nghiem ngat:
- CHI mo khoa `test_normal` (126 cua so / 18 tep), `test_anomaly` (700 cua so / 100 tep)
  va `features_transition.csv` (61 cua so, cat day tai t = 45.0 s).
- KHONG fit lai scaler, KHONG huan luyen lai mo hinh, KHONG chinh lai nguong tau.
- Nap truc tiep artifacts da khoa tu GD4 (`artifacts/` va `artifacts_robust/`)
  thong qua `AnomalyInferenceEngine` va `StreamAlarmFilter(2, 3)`.

Dau ra (luu trong `results/`):
- overall_metrics.csv
- scenario_sensitivity.csv
- transition_latency.csv
- fft_rmse_verification.csv
- confusion_matrices.json
- inference_speed.csv
- test_window_scores.csv
- transition_scores.csv
- evaluation_summary.json
"""
from __future__ import annotations

import json
import os
import sys
import time
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

HERE = os.path.dirname(os.path.abspath(__file__))
GD5_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(GD5_DIR)
GD3_DIR = os.path.join(ROOT, "03_XuLyTinHieu_DacTrung")
GD4_DIR = os.path.join(ROOT, "04_MoHinh_PhatHienBatThuong")
OUT_DIR = os.path.join(HERE, "results")

if GD4_DIR not in sys.path:
    sys.path.insert(0, GD4_DIR)

from calibration import StreamAlarmFilter  # noqa: E402
from config import DEFAULT_ALARM_K, DEFAULT_ALARM_M, DEFAULT_SUBSETS, MODEL_NAMES, THRESHOLD_KEYS  # noqa: E402
from inference import AnomalyInferenceEngine  # noqa: E402

SCALER_DIRS = {
    "standard": os.path.join(GD4_DIR, "artifacts"),
    "robust": os.path.join(GD4_DIR, "artifacts_robust"),
}

SCENARIO_ORDER = ["D1_T10", "D1_T20", "D2_T45", "D2_EI25", "D3_CUT"]
CUT_TIME_S = 45.0
HEAVY_LOAD_KN = 1500.0


def verify_zero_leakage(df: pd.DataFrame) -> dict[str, int]:
    splits = sorted(df["split"].unique().tolist())
    file_sets = {s: set(df.loc[df["split"] == s, "filename"]) for s in splits}
    for i in range(len(splits)):
        for j in range(i + 1, len(splits)):
            ov = file_sets[splits[i]] & file_sets[splits[j]]
            if ov:
                raise RuntimeError(f"RO RI DU LIEU giua {splits[i]} va {splits[j]}: {len(ov)} tep!")
    return {s: len(file_sets[s]) for s in splits}


def apply_km_per_file(
    df_meta: pd.DataFrame,
    raw_flags: np.ndarray,
    k: int = DEFAULT_ALARM_K,
    m: int = DEFAULT_ALARM_M,
) -> tuple[np.ndarray, pd.DataFrame]:
    """Ap dung StreamAlarmFilter(k, m) doc lap tren tung tep 90s theo thu tu win_idx."""
    km_flags = np.zeros(len(df_meta), dtype=bool)
    file_records = []
    filt = StreamAlarmFilter(k=k, m=m)

    # Dung vi tri chi so 0..N-1 de ghi dung vao mang km_flags
    df_tmp = df_meta[["filename", "win_idx", "label", "scenario", "total_load_kN"]].copy()
    df_tmp["_pos"] = np.arange(len(df_meta))
    df_tmp["_raw"] = raw_flags.astype(bool)

    for fname, grp in df_tmp.groupby("filename", sort=False):
        grp_s = grp.sort_values("win_idx")
        f_flags = filt.filter_sequence(grp_s["_raw"].to_numpy())
        km_flags[grp_s["_pos"].to_numpy()] = f_flags
        file_records.append(
            {
                "filename": fname,
                "label": int(grp_s["label"].iloc[0]),
                "scenario": str(grp_s["scenario"].iloc[0]),
                "total_load_kN": float(grp_s["total_load_kN"].iloc[0]),
                "any_raw_alarm": bool(np.any(grp_s["_raw"].to_numpy())),
                "any_km_alarm": bool(np.any(f_flags)),
                "n_raw_alarms": int(np.sum(grp_s["_raw"].to_numpy())),
                "n_km_alarms": int(np.sum(f_flags)),
            }
        )
    return km_flags, pd.DataFrame(file_records)


def compute_fft_rmse_verification(df: pd.DataFrame) -> pd.DataFrame:
    """Doi chieu sai so tan so trich xuat FFT voi F_base (RM Bridge & FEM v2) tren test_normal va all_BASE."""
    summary_path = os.path.join(GD3_DIR, "feature_summary.json")
    with open(summary_path, "r", encoding="utf-8") as fh:
        gd3_sum = json.load(fh)
    refs = gd3_sum["freq_rmse_base"]

    rows = []
    for subset_label, sub_df in [
        ("test_normal", df[df["split"] == "test_normal"]),
        ("val_normal", df[df["split"] == "val_normal"]),
        ("all_BASE", df[df["scenario"] == "BASE"]),
    ]:
        for col, ref_info in refs.items():
            vals = sub_df[col].to_numpy(dtype=np.float64)
            ref_rm = float(ref_info["ref_rm_hz"])
            ref_v2 = float(ref_info["ref_v2_hz"])
            err_rm = vals - ref_rm
            err_v2 = vals - ref_v2
            rmse_rm = float(np.sqrt(np.mean(err_rm**2)))
            rmse_v2 = float(np.sqrt(np.mean(err_v2**2)))
            mae_rm = float(np.mean(np.abs(err_rm)))
            rows.append(
                {
                    "eval_subset": subset_label,
                    "n_windows": int(len(sub_df)),
                    "mode_feature": col,
                    "mean_hz": round(float(np.mean(vals)), 4),
                    "std_hz": round(float(np.std(vals, ddof=1)), 4),
                    "ref_rm_hz": ref_rm,
                    "ref_v2_hz": ref_v2,
                    "bias_vs_rm_hz": round(float(np.mean(err_rm)), 4),
                    "mae_vs_rm_hz": round(mae_rm, 4),
                    "rmse_vs_rm_hz": round(rmse_rm, 4),
                    "rmse_vs_rm_pct": round(100.0 * rmse_rm / ref_rm, 2),
                    "rmse_vs_v2_hz": round(rmse_v2, 4),
                    "rmse_vs_v2_pct": round(100.0 * rmse_v2 / ref_v2, 2),
                }
            )

    # Bo sung doi chieu f_cab_4030 voi tan so ly thuyet co hieu ung nhiet do (f1_4030_true_Hz)
    # tren test_normal va tung kich ban giam luc cang day (tru D3_CUT vi day da dut)
    for sc in ["BASE", "D1_T10", "D1_T20", "D2_T45", "D2_EI25"]:
        sub_df = df[(df["split"].isin(["test_normal", "test_anomaly"])) & (df["scenario"] == sc)]
        vals = sub_df["f_cab_4030"].to_numpy(dtype=np.float64)
        truth = sub_df["f1_4030_true_Hz"].to_numpy(dtype=np.float64)
        err = vals - truth
        rmse = float(np.sqrt(np.mean(err**2)))
        ref_mean = float(np.mean(truth))
        rows.append(
            {
                "eval_subset": f"test_{sc}_vs_true_temp",
                "n_windows": int(len(sub_df)),
                "mode_feature": "f_cab_4030",
                "mean_hz": round(float(np.mean(vals)), 4),
                "std_hz": round(float(np.std(vals, ddof=1)), 4),
                "ref_rm_hz": round(ref_mean, 4),
                "ref_v2_hz": round(ref_mean, 4),
                "bias_vs_rm_hz": round(float(np.mean(err)), 4),
                "mae_vs_rm_hz": round(float(np.mean(np.abs(err))), 4),
                "rmse_vs_rm_hz": round(rmse, 4),
                "rmse_vs_rm_pct": round(100.0 * rmse / max(ref_mean, 1e-9), 2),
                "rmse_vs_v2_hz": round(rmse, 4),
                "rmse_vs_v2_pct": round(100.0 * rmse / max(ref_mean, 1e-9), 2),
            }
        )
    return pd.DataFrame(rows)


def benchmark_inference_speed(engine: AnomalyInferenceEngine, df_test: pd.DataFrame, n_iters: int = 120) -> pd.DataFrame:
    """Do do tre suy luan 1 cua so (ms/window) tren CPU cho tung mo hinh (phuc vu GD6 IoT)."""
    sample_dicts = [
        {c: float(df_test.iloc[i][c]) for c in engine.feature_cols}
        for i in range(min(n_iters, len(df_test)))
    ]
    rows = []
    for model_name in MODEL_NAMES:
        # Warmup
        for d in sample_dicts[:5]:
            engine.score_window(d, model_name)
        times_ms = []
        for d in sample_dicts:
            t0 = time.perf_counter()
            engine.score_window(d, model_name)
            times_ms.append((time.perf_counter() - t0) * 1000.0)
        arr = np.asarray(times_ms, dtype=np.float64)
        rows.append(
            {
                "model": model_name,
                "n_features": len(engine.feature_cols),
                "n_runs": len(sample_dicts),
                "mean_ms": round(float(np.mean(arr)), 4),
                "median_ms": round(float(np.median(arr)), 4),
                "p95_ms": round(float(np.quantile(arr, 0.95)), 4),
                "max_ms": round(float(np.max(arr)), 4),
            }
        )
    return pd.DataFrame(rows)


def evaluate_all() -> None:
    t_start = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)

    feat_path = os.path.join(GD3_DIR, "features.csv")
    trans_path = os.path.join(GD3_DIR, "features_transition.csv")
    df = pd.read_csv(feat_path)
    df_trans = pd.read_csv(trans_path).sort_values("win_idx").reset_index(drop=True)

    split_files = verify_zero_leakage(df)
    df_test = df[df["split"].isin(["test_normal", "test_anomaly"])].reset_index(drop=True)
    y_true = df_test["label"].to_numpy(dtype=int)
    is_normal = y_true == 0
    is_anom = y_true == 1

    # Dinh nghia mat na xe tai nang & gio lon tren test_normal
    norm_loads = df_test.loc[is_normal, "total_load_kN"].to_numpy(dtype=np.float64)
    load_q75 = float(np.quantile(norm_loads, 0.75))
    wind_q75 = float(np.quantile(df_test.loc[is_normal, "wind_rms_kN_m"].to_numpy(dtype=np.float64), 0.75))
    mask_heavy_1500 = is_normal & (df_test["total_load_kN"].to_numpy(dtype=np.float64) >= HEAVY_LOAD_KN)
    mask_heavy_q75 = is_normal & (df_test["total_load_kN"].to_numpy(dtype=np.float64) >= load_q75)
    mask_wind_q75 = is_normal & (df_test["wind_rms_kN_m"].to_numpy(dtype=np.float64) >= wind_q75)

    print("=== GIAI DOAN 5 (NHANH 1) - KIEM THU DOC LAP CAU DAY VANG 540 m ===")
    print(f"Split files (zero overlap): {split_files}")
    print(
        f"Locked test windows: total={len(df_test)} | test_normal={int(np.sum(is_normal))} "
        f"| test_anomaly={int(np.sum(is_anom))}"
    )
    print(
        f"Heavy-traffic test_normal: >=1500 kN -> {int(np.sum(mask_heavy_1500))} wins "
        f"({df_test.loc[mask_heavy_1500, 'filename'].nunique()} files) | "
        f">=Q75 ({load_q75:.1f} kN) -> {int(np.sum(mask_heavy_q75))} wins"
    )

    overall_rows: list[dict[str, Any]] = []
    scenario_rows: list[dict[str, Any]] = []
    trans_rows: list[dict[str, Any]] = []
    cm_store: dict[str, Any] = {}

    # Luu diem chi tiet tung cua so cho cau hinh chinh (no_redundant) ca 2 scaler
    window_scores_df = df_test[
        ["filename", "split", "label", "scenario", "win_idx", "t_start_s", "t_end_s", "total_load_kN", "wind_rms_kN_m", "temp_C"]
    ].copy()
    trans_scores_df = df_trans[
        ["filename", "win_idx", "t_start_s", "t_end_s", "is_post_cut", "total_load_kN", "wind_rms_kN_m"]
    ].copy()

    speed_df = None

    for scaler_name, art_root in SCALER_DIRS.items():
        for subset_name in DEFAULT_SUBSETS:
            art_dir = os.path.join(art_root, subset_name)
            engine = AnomalyInferenceEngine(art_dir, device="cpu")

            if scaler_name == "standard" and subset_name == "no_redundant":
                speed_df = benchmark_inference_speed(engine, df_test, n_iters=120)

            test_scores_map = engine.score_all_models_df(df_test)
            trans_scores_map = engine.score_all_models_df(df_trans)

            for model_name in MODEL_NAMES:
                scores = test_scores_map[model_name]
                t_scores = trans_scores_map[model_name]
                th_info = engine.thresholds[model_name]
                val_mean = float(th_info["val_score_mean"])
                val_std = float(th_info["val_score_std"])

                roc_auc = float(roc_auc_score(y_true, scores))
                pr_auc = float(average_precision_score(y_true, scores))

                if subset_name == "no_redundant":
                    window_scores_df[f"{scaler_name}__{model_name}__score"] = scores
                    tau_p99 = engine.get_threshold(model_name, "p99")
                    span = tau_p99 - val_mean
                    norm_s = (scores - val_mean) / span if span > 1e-12 else (scores - val_mean) / max(val_std, 1e-12)
                    window_scores_df[f"{scaler_name}__{model_name}__norm_p99"] = norm_s

                    trans_scores_df[f"{scaler_name}__{model_name}__score"] = t_scores
                    t_norm = (t_scores - val_mean) / span if span > 1e-12 else (t_scores - val_mean) / max(val_std, 1e-12)
                    trans_scores_df[f"{scaler_name}__{model_name}__norm_p99"] = t_norm

                # 1. Danh gia tong the theo 4 muc nguong da khoa tu GD4
                for tk in THRESHOLD_KEYS:
                    tau = engine.get_threshold(model_name, tk)
                    y_pred = (scores > tau).astype(int)
                    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
                    prec = float(precision_score(y_true, y_pred, zero_division=0))
                    rec = float(recall_score(y_true, y_pred, zero_division=0))
                    f1 = float(f1_score(y_true, y_pred, zero_division=0))
                    far = float(fp / max(fp + tn, 1))
                    spec = float(tn / max(fp + tn, 1))
                    bal_acc = 0.5 * (rec + spec)

                    far_heavy_1500 = float(np.mean(y_pred[mask_heavy_1500] == 1)) if np.any(mask_heavy_1500) else 0.0
                    far_heavy_q75 = float(np.mean(y_pred[mask_heavy_q75] == 1)) if np.any(mask_heavy_q75) else 0.0
                    far_wind_q75 = float(np.mean(y_pred[mask_wind_q75] == 1)) if np.any(mask_wind_q75) else 0.0

                    # Ap dung bo loc ben vung StreamAlarmFilter(2, 3) tren tung tep 90s
                    km_flags, df_file = apply_km_per_file(df_test, y_pred == 1, k=DEFAULT_ALARM_K, m=DEFAULT_ALARM_M)
                    far_km_win = float(np.mean(km_flags[is_normal]))
                    rec_km_win = float(np.mean(km_flags[is_anom]))
                    prec_km_win = float(precision_score(y_true, km_flags.astype(int), zero_division=0))
                    f1_km_win = float(f1_score(y_true, km_flags.astype(int), zero_division=0))

                    y_file_true = df_file["label"].to_numpy(dtype=int)
                    y_file_pred = df_file["any_km_alarm"].to_numpy(dtype=int)
                    ftn, ffp, ffn, ftp = confusion_matrix(y_file_true, y_file_pred, labels=[0, 1]).ravel()
                    far_km_file = float(ffp / max(ffp + ftn, 1))
                    rec_km_file = float(ftp / max(ftp + ffn, 1))
                    prec_km_file = float(precision_score(y_file_true, y_file_pred, zero_division=0))
                    f1_km_file = float(f1_score(y_file_true, y_file_pred, zero_division=0))

                    overall_rows.append(
                        {
                            "scaler": scaler_name,
                            "subset": subset_name,
                            "model": model_name,
                            "threshold_key": tk,
                            "threshold": round(tau, 6),
                            "roc_auc": round(roc_auc, 5),
                            "pr_auc": round(pr_auc, 5),
                            "tp": int(tp),
                            "fp": int(fp),
                            "tn": int(tn),
                            "fn": int(fn),
                            "precision": round(prec, 5),
                            "recall": round(rec, 5),
                            "f1": round(f1, 5),
                            "specificity": round(spec, 5),
                            "balanced_acc": round(bal_acc, 5),
                            "far": round(far, 5),
                            "far_heavy_1500kN": round(far_heavy_1500, 5),
                            "far_heavy_q75": round(far_heavy_q75, 5),
                            "far_wind_q75": round(far_wind_q75, 5),
                            "far_km_win": round(far_km_win, 5),
                            "recall_km_win": round(rec_km_win, 5),
                            "precision_km_win": round(prec_km_win, 5),
                            "f1_km_win": round(f1_km_win, 5),
                            "file_tp": int(ftp),
                            "file_fp": int(ffp),
                            "file_tn": int(ftn),
                            "file_fn": int(ffn),
                            "far_km_file": round(far_km_file, 5),
                            "recall_km_file": round(rec_km_file, 5),
                            "precision_km_file": round(prec_km_file, 5),
                            "f1_km_file": round(f1_km_file, 5),
                        }
                    )

                    if subset_name == "no_redundant" and tk in ("p99", "p975"):
                        cm_key = f"{scaler_name}__{subset_name}__{model_name}__{tk}"
                        cm_store[cm_key] = {
                            "window_cm": [[int(tn), int(fp)], [int(fn), int(tp)]],
                            "file_km_cm": [[int(ftn), int(ffp)], [int(ffn), int(ftp)]],
                        }

                    # 2. Do nhay theo tung kich ban hu hong (vs test_normal)
                    for sc in SCENARIO_ORDER:
                        sc_mask = df_test["scenario"].to_numpy() == sc
                        pair_mask = is_normal | sc_mask
                        y_pair = (df_test.loc[pair_mask, "scenario"].to_numpy() == sc).astype(int)
                        s_pair = scores[pair_mask]
                        sc_roc = float(roc_auc_score(y_pair, s_pair))
                        sc_pr = float(average_precision_score(y_pair, s_pair))

                        s_norm_vals = scores[is_normal]
                        s_sc_vals = scores[sc_mask]
                        pooled_sd = float(
                            np.sqrt(0.5 * (np.var(s_norm_vals, ddof=1) + np.var(s_sc_vals, ddof=1)))
                        )
                        cohens_d = float((np.mean(s_sc_vals) - np.mean(s_norm_vals)) / max(pooled_sd, 1e-12))

                        sc_rec_win = float(np.mean(y_pred[sc_mask] == 1))
                        sc_rec_km_win = float(np.mean(km_flags[sc_mask]))
                        sc_files = df_file[df_file["scenario"] == sc]
                        sc_rec_km_file = float(np.mean(sc_files["any_km_alarm"]))
                        sc_rec_raw_file = float(np.mean(sc_files["any_raw_alarm"]))

                        scenario_rows.append(
                            {
                                "scaler": scaler_name,
                                "subset": subset_name,
                                "model": model_name,
                                "threshold_key": tk,
                                "scenario": sc,
                                "n_windows": int(np.sum(sc_mask)),
                                "n_files": int(len(sc_files)),
                                "roc_auc_vs_normal": round(sc_roc, 5),
                                "pr_auc_vs_normal": round(sc_pr, 5),
                                "cohens_d_score": round(cohens_d, 3),
                                "recall_win": round(sc_rec_win, 5),
                                "recall_km_win": round(sc_rec_km_win, 5),
                                "recall_raw_file": round(sc_rec_raw_file, 5),
                                "recall_km_file": round(sc_rec_km_file, 5),
                            }
                        )

                    # 3. Danh gia do tre phat hien tren luong chuyen tiep (BASE -> D3_CUT tai t=45s)
                    raw_t = t_scores > tau
                    km_t = StreamAlarmFilter(k=DEFAULT_ALARM_K, m=DEFAULT_ALARM_M).filter_sequence(raw_t)
                    is_post = df_trans["is_post_cut"].to_numpy(dtype=int) == 1
                    t_ends = df_trans["t_end_s"].to_numpy(dtype=np.float64)

                    pre_raw_fa = int(np.sum(raw_t[~is_post]))
                    pre_km_fa = int(np.sum(km_t[~is_post]))
                    post_raw_idx = np.where(is_post & raw_t)[0]
                    post_km_idx = np.where(is_post & km_t)[0]

                    first_raw_t = float(t_ends[post_raw_idx[0]]) if len(post_raw_idx) > 0 else np.nan
                    first_km_t = float(t_ends[post_km_idx[0]]) if len(post_km_idx) > 0 else np.nan
                    raw_lat = float(first_raw_t - CUT_TIME_S) if not np.isnan(first_raw_t) else np.nan
                    km_lat = float(first_km_t - CUT_TIME_S) if not np.isnan(first_km_t) else np.nan

                    post_raw_rec = float(np.mean(raw_t[is_post]))
                    post_km_rec = float(np.mean(km_t[is_post]))
                    peak_z = float(np.max((t_scores[is_post] - val_mean) / max(val_std, 1e-12)))

                    trans_rows.append(
                        {
                            "scaler": scaler_name,
                            "subset": subset_name,
                            "model": model_name,
                            "threshold_key": tk,
                            "threshold": round(tau, 6),
                            "pre_cut_windows": int(np.sum(~is_post)),
                            "pre_cut_raw_fa": pre_raw_fa,
                            "pre_cut_km_fa": pre_km_fa,
                            "post_cut_windows": int(np.sum(is_post)),
                            "first_raw_t_end_s": first_raw_t,
                            "raw_latency_s": raw_lat,
                            "first_km_t_end_s": first_km_t,
                            "km_latency_s": km_lat,
                            "post_cut_raw_recall": round(post_raw_rec, 5),
                            "post_cut_km_recall": round(post_km_rec, 5),
                            "peak_z_post_cut": round(peak_z, 2),
                        }
                    )

    df_overall = pd.DataFrame(overall_rows)
    df_scenario = pd.DataFrame(scenario_rows)
    df_trans_lat = pd.DataFrame(trans_rows)
    df_fft = compute_fft_rmse_verification(df)

    df_overall.to_csv(os.path.join(OUT_DIR, "overall_metrics.csv"), index=False)
    df_scenario.to_csv(os.path.join(OUT_DIR, "scenario_sensitivity.csv"), index=False)
    df_trans_lat.to_csv(os.path.join(OUT_DIR, "transition_latency.csv"), index=False)
    df_fft.to_csv(os.path.join(OUT_DIR, "fft_rmse_verification.csv"), index=False)
    window_scores_df.to_csv(os.path.join(OUT_DIR, "test_window_scores.csv"), index=False)
    trans_scores_df.to_csv(os.path.join(OUT_DIR, "transition_scores.csv"), index=False)
    if speed_df is not None:
        speed_df.to_csv(os.path.join(OUT_DIR, "inference_speed.csv"), index=False)

    with open(os.path.join(OUT_DIR, "confusion_matrices.json"), "w", encoding="utf-8") as fh:
        json.dump(cm_store, fh, ensure_ascii=False, indent=2)

    # Tao ban tom tat nhanh de kiem tra va dua vao bao cao
    main_p99 = df_overall[
        (df_overall["subset"] == "no_redundant") & (df_overall["threshold_key"] == "p99")
    ].sort_values(["scaler", "roc_auc"], ascending=[True, False])

    best_overall = df_overall[df_overall["threshold_key"] == "p99"].sort_values(
        ["roc_auc", "f1", "far"], ascending=[False, False, True]
    ).iloc[0].to_dict()

    summary_payload = {
        "track": "01_Internal_Bridge_Validation",
        "anti_leakage_verified": True,
        "split_file_counts": split_files,
        "test_window_counts": {
            "total": int(len(df_test)),
            "test_normal": int(np.sum(is_normal)),
            "test_anomaly": int(np.sum(is_anom)),
            "heavy_1500kN_normal_windows": int(np.sum(mask_heavy_1500)),
            "heavy_q75_threshold_kN": round(load_q75, 2),
            "heavy_q75_normal_windows": int(np.sum(mask_heavy_q75)),
            "wind_q75_threshold_kN_m": round(wind_q75, 3),
            "wind_q75_normal_windows": int(np.sum(mask_wind_q75)),
        },
        "best_model_at_p99": best_overall,
        "main_no_redundant_p99": main_p99[
            [
                "scaler",
                "model",
                "roc_auc",
                "pr_auc",
                "precision",
                "recall",
                "f1",
                "far",
                "far_heavy_1500kN",
                "far_km_file",
                "recall_km_file",
            ]
        ].to_dict(orient="records"),
        "elapsed_s": round(time.time() - t_start, 2),
    }
    with open(os.path.join(OUT_DIR, "evaluation_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary_payload, fh, ensure_ascii=False, indent=2)

    print("\n=== KET QUA CHINH: no_redundant (d=58) @ nguong khoa p99 ===")
    cols_show = [
        "scaler",
        "model",
        "roc_auc",
        "pr_auc",
        "precision",
        "recall",
        "f1",
        "far",
        "far_heavy_1500kN",
        "far_km_file",
        "recall_km_file",
    ]
    print(main_p99[cols_show].to_string(index=False))

    print("\n=== DO NHAY THEO KICH BAN (no_redundant, standard, p99) ===")
    sc_std = df_scenario[
        (df_scenario["scaler"] == "standard")
        & (df_scenario["subset"] == "no_redundant")
        & (df_scenario["threshold_key"] == "p99")
    ]
    piv = sc_std.pivot(index="model", columns="scenario", values="recall_win")[SCENARIO_ORDER]
    print("Window Recall:")
    print(piv.round(4).to_string())
    piv_f = sc_std.pivot(index="model", columns="scenario", values="recall_km_file")[SCENARIO_ORDER]
    print("\nFile-level Recall (k=2, m=3):")
    print(piv_f.round(4).to_string())

    print("\n=== DO TRE PHAT HIEN TREN LUONG CHUYEN TIEP (no_redundant, p99) ===")
    t_sub = df_trans_lat[
        (df_trans_lat["subset"] == "no_redundant") & (df_trans_lat["threshold_key"] == "p99")
    ][["scaler", "model", "pre_cut_raw_fa", "pre_cut_km_fa", "raw_latency_s", "km_latency_s", "post_cut_km_recall"]]
    print(t_sub.to_string(index=False))

    print(f"\nHoan tat danh gia trong {summary_payload['elapsed_s']:.2f}s. Ket qua luu tai: {OUT_DIR}")


if __name__ == "__main__":
    evaluate_all()
