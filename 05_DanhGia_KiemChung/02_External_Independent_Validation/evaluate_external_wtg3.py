# -*- coding: utf-8 -*-
"""
Giai doan 5 (Nhanh 2) - Kiem chung doc lap tren du lieu do MEMS thuc dia WTG3
(Thap tua-bin gio 107 m, cam bien ADXL355, `dataset độc lập/`).

Ap dung nguyen ven kien truc 3 ho mo hinh + quy trinh chong ro ri cua Giai doan 4:
- PCA (T2, Q/SPE, Phi) & Mahalanobis (Ledoit-Wolf)
- Isolation Forest & One-Class SVM (RBF)
- Denoising MLP Autoencoder (PyTorch)
- compute_thresholds ('p95', 'p975', 'p99', 'mu_plus_3sigma') & StreamAlarmFilter(2, 3)

3 thi nghiem doc lap:
- E1: Pipeline cua so 30s tren du lieu MEMS tho (~889 Hz -> ~88.9 Hz).
- E2: Sim-to-Real Transfer tren 9 dac trung vat ly (FEM -> Real vs Real -> Real).
- E3: Kiem thu ban tong hop suy giam do cung (-5%, -10%, -20% EI) tren nen nhieu that.
"""
from __future__ import annotations

import json
import os
import sys
import time
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.preprocessing import StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__))
GD5_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(GD5_DIR)
GD4_DIR = os.path.join(ROOT, "04_MoHinh_PhatHienBatThuong")
DATA_DIR = os.path.join(ROOT, "dataset độc lập")
OUT_DIR = os.path.join(HERE, "results")

if GD4_DIR not in sys.path:
    sys.path.insert(0, GD4_DIR)

from calibration import StreamAlarmFilter, compute_thresholds  # noqa: E402
from config import (  # noqa: E402
    AE_PARAMS,
    DEFAULT_ALARM_K,
    DEFAULT_ALARM_M,
    DEFAULT_CLIP_VALUE,
    DEFAULT_SEED,
    IF_PARAMS,
    MODEL_NAMES,
    OCSVM_PARAMS,
    PCA_PHI_SCALE_QUANTILE,
    PCA_VARIANCE_RATIO,
)
from models_ae import AutoencoderDetector  # noqa: E402
from models_ml import IsolationForestDetector, OneClassSVMDetector  # noqa: E402
from models_stat import MahalanobisDetector, PCAT2QDetector  # noqa: E402

E1_FULL_18 = [
    "x_rms", "x_peak", "x_crest", "x_kurt",
    "y_rms", "y_peak", "y_crest", "y_kurt",
    "z_rms",
    "f1_hz", "f2_hz", "e_lh_x", "e_lh_y", "e_lh_z", "f_ratio_21",
    "log_rms_yx", "log_rms_zxy", "tilt_deg",
]
E1_DYNAMIC_17 = [c for c in E1_FULL_18 if c != "tilt_deg"]

E2_FULL_9 = ["f1_hz", "df1_mhz", "rms1_mg", "ell1", "f2_hz", "df2_mhz", "rms2_mg", "ell2", "tilt_deg"]
E2_FREQ_SHAPE_6 = ["f1_hz", "df1_mhz", "ell1", "f2_hz", "df2_mhz", "ell2"]


def fit_and_score_suite(
    X_train_raw: np.ndarray,
    X_val_raw: np.ndarray,
    eval_dict: dict[str, np.ndarray],
    seed: int = DEFAULT_SEED,
) -> tuple[dict[str, dict[str, float]], dict[str, dict[str, np.ndarray]]]:
    """Fit 3 ho mo hinh CHI tren X_train_raw, hieu chinh nguong CHI tren X_val_raw."""
    scaler = StandardScaler().fit(X_train_raw)
    X_tr = scaler.transform(X_train_raw)
    X_va = scaler.transform(X_val_raw)

    pca_det = PCAT2QDetector(
        variance_ratio=PCA_VARIANCE_RATIO,
        phi_scale_quantile=PCA_PHI_SCALE_QUANTILE,
    ).fit(X_tr)
    maha_det = MahalanobisDetector().fit(X_tr)
    if_det = IsolationForestDetector(
        n_estimators=IF_PARAMS["n_estimators"],
        max_samples=min(IF_PARAMS["max_samples"], len(X_tr)),
        contamination=IF_PARAMS["contamination"],
        random_state=seed,
        n_jobs=IF_PARAMS["n_jobs"],
    ).fit(X_tr)
    ocsvm_det = OneClassSVMDetector(
        kernel=OCSVM_PARAMS["kernel"],
        nu=OCSVM_PARAMS["nu"],
        gamma=OCSVM_PARAMS["gamma"],
        clip_value=DEFAULT_CLIP_VALUE,
    ).fit(X_tr)
    # Giam batch_size khi tap train nho (vd E2b Real->Real chi co 39 mau)
    bs = min(AE_PARAMS["batch_size"], max(8, len(X_tr) // 4))
    ae_det = AutoencoderDetector(
        input_dim=X_tr.shape[1],
        dropout=AE_PARAMS["dropout"],
        noise_std=AE_PARAMS["noise_std"],
        clip_value=DEFAULT_CLIP_VALUE,
        lr=AE_PARAMS["lr"],
        weight_decay=AE_PARAMS["weight_decay"],
        batch_size=bs,
        max_epochs=250,
        patience=25,
        seed=seed,
        device="cpu",
    ).fit(X_tr, X_va)

    def _score_all(X_sc: np.ndarray) -> dict[str, np.ndarray]:
        p = pca_det.score_components(X_sc)
        return {
            "pca_t2": p["pca_t2"],
            "pca_q": p["pca_q"],
            "pca_phi": p["pca_phi"],
            "mahalanobis": maha_det.score(X_sc),
            "isoforest": if_det.score(X_sc),
            "ocsvm": ocsvm_det.score(X_sc),
            "autoencoder": ae_det.score(X_sc),
        }

    val_scores = _score_all(X_va)
    thresholds = {m: compute_thresholds(val_scores[m]) for m in MODEL_NAMES}

    all_eval_scores: dict[str, dict[str, np.ndarray]] = {"val_normal": val_scores}
    for name, X_raw in eval_dict.items():
        all_eval_scores[name] = _score_all(scaler.transform(X_raw))

    return thresholds, all_eval_scores


def run_e1_raw_mems() -> tuple[pd.DataFrame, pd.DataFrame]:
    raw_csv = os.path.join(OUT_DIR, "wtg3_raw_windows_30s.csv")
    df = pd.read_csv(raw_csv)

    df_tr = df[df["split"] == "train_normal"].reset_index(drop=True)
    df_va = df[df["split"] == "val_normal"].reset_index(drop=True)
    df_ho = df[df["split"] == "test_normal_holdout"].reset_index(drop=True)
    df_sh = df[df["split"] == "field_install_shock"].reset_index(drop=True)
    df_pk = df[df["split"] == "field_parked"].reset_index(drop=True)

    print("=== THI NGHIEM E1: RAW MEMS 30s WINDOW PIPELINE ===")
    print(
        f"Splits: train={len(df_tr)} | val={len(df_va)} | holdout_normal={len(df_ho)} "
        f"| install_shock={len(df_sh)} | parked={len(df_pk)}"
    )

    rows = []
    score_df = df[["filename", "win_idx", "t_start", "split", "label", "wind_ms", "rotor_rpm", "tilt_deg"]].copy()
    filt = StreamAlarmFilter(k=DEFAULT_ALARM_K, m=DEFAULT_ALARM_M)

    for fs_name, feat_cols in [("with_tilt_18", E1_FULL_18), ("dynamic_only_17", E1_DYNAMIC_17)]:
        thresholds, scores_map = fit_and_score_suite(
            df_tr[feat_cols].to_numpy(dtype=np.float64),
            df_va[feat_cols].to_numpy(dtype=np.float64),
            {
                "holdout": df_ho[feat_cols].to_numpy(dtype=np.float64),
                "shock": df_sh[feat_cols].to_numpy(dtype=np.float64),
                "parked": df_pk[feat_cols].to_numpy(dtype=np.float64),
                "all": df[feat_cols].to_numpy(dtype=np.float64),
            },
        )

        for m in MODEL_NAMES:
            s_ho = scores_map["holdout"][m]
            s_sh = scores_map["shock"][m]
            s_pk = scores_map["parked"][m]
            th_info = thresholds[m]
            mu_v = float(th_info["val_score_mean"])
            tau_p99 = float(th_info["p99"])
            tau_p95 = float(th_info["p95"])
            span = max(tau_p99 - mu_v, 1e-12)

            if fs_name == "with_tilt_18":
                score_df[f"tilt18__{m}__norm_p99"] = (scores_map["all"][m] - mu_v) / span
            else:
                score_df[f"dyn17__{m}__norm_p99"] = (scores_map["all"][m] - mu_v) / span

            # ROC-AUC / PR-AUC cho 2 nhom bat thuong thuc te vs holdout_normal
            y_sh = np.concatenate([np.zeros(len(s_ho)), np.ones(len(s_sh))])
            p_sh = np.concatenate([s_ho, s_sh])
            roc_sh = float(roc_auc_score(y_sh, p_sh))
            pr_sh = float(average_precision_score(y_sh, p_sh))

            y_pk = np.concatenate([np.zeros(len(s_ho)), np.ones(len(s_pk))])
            p_pk = np.concatenate([s_ho, s_pk])
            roc_pk = float(roc_auc_score(y_pk, p_pk))
            pr_pk = float(average_precision_score(y_pk, p_pk))

            for tk, tau in [("p99", tau_p99), ("p95", tau_p95)]:
                far_ho = float(np.mean(s_ho > tau))
                rec_sh = float(np.mean(s_sh > tau))
                rec_pk = float(np.mean(s_pk > tau))

                # Ap dung bo loc k=2/3 theo tung tep ghi tren holdout
                df_tmp = df_ho[["filename", "win_idx"]].copy()
                df_tmp["_raw"] = s_ho > tau
                km_ho = []
                for _, grp in df_tmp.groupby("filename", sort=False):
                    g_s = grp.sort_values("win_idx")
                    km_ho.append(filt.filter_sequence(g_s["_raw"].to_numpy()))
                far_ho_km = float(np.mean(np.concatenate(km_ho)))

                rows.append(
                    {
                        "feature_set": fs_name,
                        "n_features": len(feat_cols),
                        "model": m,
                        "threshold_key": tk,
                        "threshold": round(tau, 6),
                        "far_holdout_raw": round(far_ho, 5),
                        "far_holdout_km": round(far_ho_km, 5),
                        "shock_roc_auc": round(roc_sh, 5),
                        "shock_pr_auc": round(pr_sh, 5),
                        "shock_recall": round(rec_sh, 5),
                        "parked_roc_auc": round(roc_pk, 5),
                        "parked_pr_auc": round(pr_pk, 5),
                        "parked_recall": round(rec_pk, 5),
                    }
                )

    df_e1 = pd.DataFrame(rows)
    df_e1.to_csv(os.path.join(OUT_DIR, "e1_overall_metrics.csv"), index=False)
    score_df.to_csv(os.path.join(OUT_DIR, "e1_window_scores.csv"), index=False)

    print("\nE1 Summary @ p99 (with_tilt_18 vs dynamic_only_17):")
    print(
        df_e1[df_e1["threshold_key"] == "p99"][
            ["feature_set", "model", "far_holdout_raw", "far_holdout_km", "shock_roc_auc", "shock_recall", "parked_roc_auc", "parked_recall"]
        ].to_string(index=False)
    )
    return df_e1, score_df


def run_e2_and_e3() -> tuple[pd.DataFrame, pd.DataFrame]:
    sim_df = pd.read_csv(os.path.join(DATA_DIR, "simulated_healthy_test.csv"))
    fld_df = pd.read_csv(os.path.join(DATA_DIR, "field_features.csv"))

    # Tap calib quay binh thuong (bo 11 khoang dung may rotor_rpm < 1)
    fld_cal_turn = fld_df[(fld_df["split"] == "calib") & (fld_df["rotor_rpm"] >= 1.0)].sort_values("dt").reset_index(drop=True)
    fld_holdout = fld_df[fld_df["split"] == "holdout"].sort_values("dt").reset_index(drop=True)

    # Split calib thanh train (39 mau dau) va val (10 mau cuoi)
    n_cal_tr = 39
    fld_tr = fld_cal_turn.iloc[:n_cal_tr].reset_index(drop=True)
    fld_va = fld_cal_turn.iloc[n_cal_tr:].reset_index(drop=True)

    # Split simulated_healthy_test.csv (2000 mau) thanh 1700 train + 300 val
    rng = np.random.default_rng(DEFAULT_SEED)
    idx = rng.permutation(len(sim_df))
    sim_tr = sim_df.iloc[idx[:1700]].reset_index(drop=True)
    sim_va = sim_df.iloc[idx[1700:]].reset_index(drop=True)

    print("\n=== THI NGHIEM E2 (SIM-TO-REAL) & E3 (SEMI-SYNTHETIC STIFFNESS LOSS) ===")
    print(f"Sim: train={len(sim_tr)}, val={len(sim_va)} | Real calib turning: train={len(fld_tr)}, val={len(fld_va)} | Real holdout={len(fld_holdout)}")

    e2_rows = []
    e3_rows = []

    for fs_name, feat_cols in [("full_9", E2_FULL_9), ("freq_shape_6", E2_FREQ_SHAPE_6)]:
        # E2a: FEM -> Real (Sim-to-Real)
        th_sim, sc_sim = fit_and_score_suite(
            sim_tr[feat_cols].to_numpy(dtype=np.float64),
            sim_va[feat_cols].to_numpy(dtype=np.float64),
            {"real_holdout": fld_holdout[feat_cols].to_numpy(dtype=np.float64)},
        )
        # E2b: Real -> Real (Domain-Adapted)
        # Chuan bi cac ban sao ban tong hop suy giam do cung cho E3
        eval_e3_dict = {"real_holdout": fld_holdout[feat_cols].to_numpy(dtype=np.float64)}
        dmg_levels = [("EI_minus_5pct", 0.05), ("EI_minus_10pct", 0.10), ("EI_minus_20pct", 0.20)]
        for dmg_name, delta_ei in dmg_levels:
            scale_f = float(np.sqrt(1.0 - delta_ei))
            df_dmg = fld_holdout[feat_cols].copy()
            df_dmg["f1_hz"] = df_dmg["f1_hz"] * scale_f
            df_dmg["f2_hz"] = df_dmg["f2_hz"] * scale_f
            eval_e3_dict[dmg_name] = df_dmg[feat_cols].to_numpy(dtype=np.float64)

        th_real, sc_real = fit_and_score_suite(
            fld_tr[feat_cols].to_numpy(dtype=np.float64),
            fld_va[feat_cols].to_numpy(dtype=np.float64),
            eval_e3_dict,
        )

        for m in MODEL_NAMES:
            for regime, th_map, s_ho in [
                ("sim_to_real", th_sim, sc_sim["real_holdout"][m]),
                ("real_to_real", th_real, sc_real["real_holdout"][m]),
            ]:
                for tk in ("p99", "p95"):
                    tau = float(th_map[m][tk])
                    mu_v = float(th_map[m]["val_score_mean"])
                    sd_v = max(float(th_map[m]["val_score_std"]), 1e-12)
                    far = float(np.mean(s_ho > tau))
                    mean_z = float(np.mean((s_ho - mu_v) / sd_v))
                    e2_rows.append(
                        {
                            "feature_set": fs_name,
                            "n_features": len(feat_cols),
                            "domain_regime": regime,
                            "model": m,
                            "threshold_key": tk,
                            "threshold": round(tau, 6),
                            "far_real_holdout": round(far, 5),
                            "mean_z_shift_vs_val": round(mean_z, 3),
                        }
                    )

            # E3: semi-synthetic tren mo hinh real_to_real
            s_ho = sc_real["real_holdout"][m]
            for dmg_name, delta_ei in dmg_levels:
                s_dmg = sc_real[dmg_name][m]
                y_pair = np.concatenate([np.zeros(len(s_ho)), np.ones(len(s_dmg))])
                p_pair = np.concatenate([s_ho, s_dmg])
                roc = float(roc_auc_score(y_pair, p_pair))
                pr = float(average_precision_score(y_pair, p_pair))
                for tk in ("p99", "p95"):
                    tau = float(th_real[m][tk])
                    e3_rows.append(
                        {
                            "feature_set": fs_name,
                            "n_features": len(feat_cols),
                            "model": m,
                            "damage_scenario": dmg_name,
                            "stiffness_loss_pct": int(round(delta_ei * 100)),
                            "threshold_key": tk,
                            "roc_auc": round(roc, 5),
                            "pr_auc": round(pr, 5),
                            "far_holdout": round(float(np.mean(s_ho > tau)), 5),
                            "recall_semisynth": round(float(np.mean(s_dmg > tau)), 5),
                        }
                    )

    df_e2 = pd.DataFrame(e2_rows)
    df_e3 = pd.DataFrame(e3_rows)
    df_e2.to_csv(os.path.join(OUT_DIR, "e2_sim_to_real.csv"), index=False)
    df_e3.to_csv(os.path.join(OUT_DIR, "e3_semisynthetic_sensitivity.csv"), index=False)

    print("\nE2 Sim-to-Real FAR on real holdout (n=39) @ p99:")
    e2_p99 = df_e2[df_e2["threshold_key"] == "p99"].pivot(
        index="model", columns=["feature_set", "domain_regime"], values="far_real_holdout"
    )
    print(e2_p99.round(4).to_string())

    print("\nE3 Semi-Synthetic ROC-AUC (full_9 & freq_shape_6, Real->Real):")
    e3_p99 = df_e3[df_e3["threshold_key"] == "p99"].pivot(
        index="model", columns=["feature_set", "damage_scenario"], values="roc_auc"
    )
    print(e3_p99.round(4).to_string())
    return df_e2, df_e3


def main() -> None:
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    df_e1, _ = run_e1_raw_mems()
    df_e2, df_e3 = run_e2_and_e3()

    summary = {
        "track": "02_External_Independent_Validation",
        "dataset": "WTG3 onshore wind turbine tower (107 m, ADXL355 MEMS, CC BY 4.0, doi:10.5281/zenodo.25674869)",
        "has_true_structural_damage_labels": False,
        "e1_dynamic17_p99": df_e1[(df_e1["feature_set"] == "dynamic_only_17") & (df_e1["threshold_key"] == "p99")].to_dict(orient="records"),
        "e2_p99_summary": df_e2[df_e2["threshold_key"] == "p99"].to_dict(orient="records"),
        "e3_freq6_p99": df_e3[(df_e3["feature_set"] == "freq_shape_6") & (df_e3["threshold_key"] == "p99")].to_dict(orient="records"),
        "elapsed_s": round(time.time() - t0, 2),
    }
    with open(os.path.join(OUT_DIR, "external_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    print(f"\nHoan tat Nhanh 2 (E1-E3) trong {summary['elapsed_s']:.2f}s.")


if __name__ == "__main__":
    main()
