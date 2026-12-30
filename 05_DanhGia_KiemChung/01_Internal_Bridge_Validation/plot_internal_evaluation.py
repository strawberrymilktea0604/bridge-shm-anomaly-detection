# -*- coding: utf-8 -*-
"""
Tao bo 6 bieu do kiem chung Giai doan 5 (Nhanh 1 - Cau day vang 540 m):
1. fig1_roc_pr_curves_main.png            - Duong cong ROC & PR (no_redundant vs traffic_invariant)
2. fig2_scenario_sensitivity_heatmap.png  - Do nhay theo 5 kich ban hu hong & Ablation
3. fig3_confusion_matrices_top_models.png - Ma tran nham lan (Window & File k-of-m) cua 3 ho mo hinh
4. fig4_fft_spectrum_before_after.png     - Pho FFT truoc va sau khi chung/dut day vang + doi chieu F_base
5. fig5_transition_anomaly_score.png      - Anomaly Score theo thoi gian vuot nguong tau tren luong chuyen tiep
6. fig6_ablation_and_heavy_traffic_far.png - So sanh Ablation & FAR duoi xe tai nang
"""
from __future__ import annotations

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, confusion_matrix, precision_recall_curve, roc_auc_score, roc_curve

HERE = os.path.dirname(os.path.abspath(__file__))
GD5_DIR = os.path.dirname(HERE)
ROOT = os.path.dirname(GD5_DIR)
GD2_DIR = os.path.join(ROOT, "02_SinhDuLieu_TimeHistory")
GD3_DIR = os.path.join(ROOT, "03_XuLyTinHieu_DacTrung")
GD4_DIR = os.path.join(ROOT, "04_MoHinh_PhatHienBatThuong")
RES_DIR = os.path.join(HERE, "results")
FIG_DIR = os.path.join(HERE, "figures")

for p in (GD3_DIR, GD4_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from calibration import StreamAlarmFilter  # noqa: E402
from config import MODEL_NAMES  # noqa: E402
from inference import AnomalyInferenceEngine  # noqa: E402
from signal_features import CH_IDX, DEFAULT_FS, DEFAULT_NFFT, SENSOR_NAMES, preprocess_window  # noqa: E402

SCENARIO_ORDER = ["D1_T10", "D1_T20", "D2_T45", "D2_EI25", "D3_CUT"]
SCENARIO_LABELS = {
    "D1_T10": "D1_T10\n(-10% T)",
    "D1_T20": "D1_T20\n(-20% T)",
    "D2_T45": "D2_T45\n(-45% T)",
    "D2_EI25": "D2_EI25\n(-25% EI)",
    "D3_CUT": "D3_CUT\n(Đứt dây)",
}
MODEL_LABELS = {
    "pca_t2": "PCA T²",
    "pca_q": "PCA Q (SPE)",
    "pca_phi": "PCA Φ",
    "mahalanobis": "Mahalanobis",
    "isoforest": "Isolation Forest",
    "ocsvm": "One-Class SVM",
    "autoencoder": "Autoencoder",
}
MODEL_COLORS = {
    "pca_t2": "#6c757d",
    "pca_q": "#17a2b8",
    "pca_phi": "#0056b3",
    "mahalanobis": "#6610f2",
    "isoforest": "#fd7e14",
    "ocsvm": "#28a745",
    "autoencoder": "#dc3545",
}

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
        "legend.fontsize": 8.5,
        "figure.dpi": 200,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
    }
)


def plot_fig1_roc_pr(df_test: pd.DataFrame) -> None:
    y_true = df_test["label"].to_numpy(dtype=int)
    configs = [
        ("no_redundant", "Tập chính no_redundant (d = 58, Standard)"),
        ("traffic_invariant_no_redundant", "Tập kháng tải xe traffic_invariant (d = 29, Standard)"),
    ]

    fig, axes = plt.subplots(2, 2, figsize=(13.5, 10.2))
    for row_idx, (subset_name, title_prefix) in enumerate(configs):
        eng = AnomalyInferenceEngine(os.path.join(GD4_DIR, "artifacts", subset_name), device="cpu")
        scores_map = eng.score_all_models_df(df_test)

        ax_roc = axes[row_idx, 0]
        ax_pr = axes[row_idx, 1]

        for m in MODEL_NAMES:
            s = scores_map[m]
            fpr, tpr, _ = roc_curve(y_true, s)
            auc_val = roc_auc_score(y_true, s)
            lw = 2.4 if m in ("ocsvm", "pca_phi", "autoencoder") else 1.5
            ls = "-" if m in ("ocsvm", "pca_phi", "autoencoder", "isoforest") else "--"
            ax_roc.plot(
                fpr,
                tpr,
                color=MODEL_COLORS[m],
                linewidth=lw,
                linestyle=ls,
                label=f"{MODEL_LABELS[m]} (AUC = {auc_val:.3f})",
            )

            prec, rec, _ = precision_recall_curve(y_true, s)
            ap_val = average_precision_score(y_true, s)
            ax_pr.plot(
                rec,
                prec,
                color=MODEL_COLORS[m],
                linewidth=lw,
                linestyle=ls,
                label=f"{MODEL_LABELS[m]} (AP = {ap_val:.3f})",
            )

        ax_roc.plot([0, 1], [0, 1], "k:", alpha=0.5, linewidth=1.1)
        ax_roc.set_title(f"ROC Curve – {title_prefix}")
        ax_roc.set_xlabel("Tỷ lệ báo động giả (FAR / FPR)")
        ax_roc.set_ylabel("Độ nhạy (Recall / TPR)")
        ax_roc.set_xlim(-0.02, 1.02)
        ax_roc.set_ylim(-0.02, 1.02)
        ax_roc.grid(True, alpha=0.25)
        ax_roc.legend(loc="lower right", frameon=True, framealpha=0.92)

        baseline_prevalence = float(np.mean(y_true))
        ax_pr.axhline(baseline_prevalence, color="k", linestyle=":", alpha=0.5, linewidth=1.1, label=f"Baseline ({baseline_prevalence:.2f})")
        ax_pr.set_title(f"Precision–Recall – {title_prefix}")
        ax_pr.set_xlabel("Độ nhạy (Recall)")
        ax_pr.set_ylabel("Độ chính xác (Precision)")
        ax_pr.set_xlim(-0.02, 1.02)
        ax_pr.set_ylim(0.75, 1.015)
        ax_pr.grid(True, alpha=0.25)
        ax_pr.legend(loc="lower left", frameon=True, framealpha=0.92)

    fig.suptitle(
        "Hình 1. Đường cong ROC và Precision–Recall của 7 mô hình trên tập Test đã khóa (n = 826 cửa sổ)",
        fontsize=13,
        fontweight="bold",
        y=1.01,
    )
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig1_roc_pr_curves_main.png"))
    plt.close(fig)


def _draw_heatmap(ax, mat: np.ndarray, row_labels: list[str], col_labels: list[str], title: str, vmin: float, vmax: float, cmap: str, fmt: str = "{:.2f}") -> None:
    im = ax.imshow(mat, aspect="auto", cmap=cmap, vmin=vmin, vmax=vmax)
    ax.set_xticks(np.arange(len(col_labels)))
    ax.set_xticklabels(col_labels, fontsize=8.8)
    ax.set_yticks(np.arange(len(row_labels)))
    ax.set_yticklabels(row_labels, fontsize=9.2)
    ax.set_title(title, pad=8)

    mid = 0.5 * (vmin + vmax)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            val = mat[i, j]
            color = "white" if val < mid - 0.12 * (vmax - vmin) or val > vmax - 0.18 * (vmax - vmin) else "black"
            # With YlGnBu / RdYlGn, make high dark blue/green white, mid light black
            if cmap == "YlGnBu":
                color = "white" if val > vmin + 0.62 * (vmax - vmin) else "#111111"
            ax.text(j, i, fmt.format(val), ha="center", va="center", color=color, fontsize=8.8, fontweight="bold")
    return im


def plot_fig2_scenario_heatmaps(df_sc: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(16.5, 5.6), sharey=True)
    row_labels = [MODEL_LABELS[m] for m in MODEL_NAMES]
    col_labels = [SCENARIO_LABELS[s] for s in SCENARIO_ORDER]

    panels = [
        ("traffic_invariant_no_redundant", "standard", "roc_auc_vs_normal", "A. ROC-AUC – traffic_invariant (d = 29)", 0.45, 1.00),
        ("traffic_invariant_no_redundant", "standard", "recall_km_file", "B. File Recall (k=2/3 @ p99) – traffic_invariant", 0.00, 1.00),
        ("no_cable_no_redundant", "standard", "roc_auc_vs_normal", "C. ROC-AUC – Bỏ cảm biến dây (d = 42)", 0.45, 1.00),
    ]

    for idx, (subset, scaler, col, title, vmin, vmax) in enumerate(panels):
        sub = df_sc[(df_sc["subset"] == subset) & (df_sc["scaler"] == scaler) & (df_sc["threshold_key"] == "p99")]
        piv = sub.pivot(index="model", columns="scenario", values=col).loc[MODEL_NAMES, SCENARIO_ORDER]
        mat = piv.to_numpy(dtype=np.float64)
        im = _draw_heatmap(axes[idx], mat, row_labels, col_labels, title, vmin, vmax, cmap="YlGnBu", fmt="{:.2f}")
        cbar = fig.colorbar(im, ax=axes[idx], fraction=0.046, pad=0.03)
        cbar.ax.tick_params(labelsize=8.5)

    fig.suptitle(
        "Hình 2. Độ nhạy phát hiện theo từng cấp độ hư hỏng và kiểm chứng vai trò cảm biến dây văng (StandardScaler)",
        fontsize=13,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig2_scenario_sensitivity_heatmap.png"))
    plt.close(fig)


def plot_fig3_confusion_matrices(df_test: pd.DataFrame) -> None:
    # 3 dai dien 3 ho mo hinh tren traffic_invariant (d=29, Standard) @ p99
    subset = "traffic_invariant_no_redundant"
    eng = AnomalyInferenceEngine(os.path.join(GD4_DIR, "artifacts", subset), device="cpu")
    scores_map = eng.score_all_models_df(df_test)
    y_true = df_test["label"].to_numpy(dtype=int)

    rep_models = [
        ("pca_phi", "Họ Thống kê: PCA Φ"),
        ("ocsvm", "Họ ML nhẹ: One-Class SVM"),
        ("autoencoder", "Họ Deep Learning: Autoencoder"),
    ]

    fig, axes = plt.subplots(2, 3, figsize=(15.0, 8.4))
    for col_idx, (m, label) in enumerate(rep_models):
        tau = eng.get_threshold(m, "p99")
        y_pred = (scores_map[m] > tau).astype(int)
        cm_win = confusion_matrix(y_true, y_pred, labels=[0, 1])

        # File-level k=2, m=3
        filt = StreamAlarmFilter(k=2, m=3)
        df_tmp = df_test[["filename", "win_idx", "label"]].copy()
        df_tmp["_raw"] = y_pred == 1
        f_true, f_pred = [], []
        for _, grp in df_tmp.groupby("filename", sort=False):
            grp_s = grp.sort_values("win_idx")
            km = filt.filter_sequence(grp_s["_raw"].to_numpy())
            f_true.append(int(grp_s["label"].iloc[0]))
            f_pred.append(1 if np.any(km) else 0)
        cm_file = confusion_matrix(f_true, f_pred, labels=[0, 1])

        for row_idx, (cm, unit_name) in enumerate([(cm_win, "Cửa sổ (n=826)"), (cm_file, "Bản ghi 90s, k=2/3 (n=118)")]):
            ax = axes[row_idx, col_idx]
            row_sums = cm.sum(axis=1, keepdims=True)
            cm_pct = cm / np.maximum(row_sums, 1) * 100.0
            ax.imshow(cm_pct, cmap="Blues", vmin=0, vmax=100)
            ax.set_xticks([0, 1])
            ax.set_xticklabels(["Dự báo: Bình thường", "Dự báo: Bất thường"], fontsize=8.8)
            ax.set_yticks([0, 1])
            ax.set_yticklabels(["Thực tế: Bình thường", "Thực tế: Bất thường"], fontsize=8.8)
            if col_idx > 0:
                ax.set_yticklabels([])

            tn, fp, fn, tp = cm.ravel()
            far = fp / max(fp + tn, 1) * 100.0
            rec = tp / max(tp + fn, 1) * 100.0
            ax.set_title(f"{label}\n{unit_name} | Rec={rec:.1f}%, FAR={far:.1f}%", fontsize=9.3)

            cell_tags = [["TN", "FP"], ["FN", "TP"]]
            for i in range(2):
                for j in range(2):
                    val = cm[i, j]
                    pct = cm_pct[i, j]
                    txt_col = "white" if pct > 55 else "#111111"
                    ax.text(
                        j,
                        i,
                        f"{cell_tags[i][j]} = {val}\n({pct:.1f}%)",
                        ha="center",
                        va="center",
                        color=txt_col,
                        fontsize=10.5,
                        fontweight="bold",
                    )

    fig.suptitle(
        "Hình 3. Ma trận nhầm lẫn của 3 họ mô hình đại diện trên traffic_invariant (d = 29, Standard, ngưỡng khóa p99)",
        fontsize=12.8,
        fontweight="bold",
        y=1.01,
    )
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig3_confusion_matrices_top_models.png"))
    plt.close(fig)


def _compute_avg_psd(csv_path: str, channel_name: str) -> tuple[np.ndarray, np.ndarray]:
    df_sig = pd.read_csv(csv_path)
    arr = df_sig[SENSOR_NAMES].to_numpy(dtype=np.float64)
    # Lay 3 cua so 30s lien tiep (0-30, 30-60, 60-90) de lay pho trung binh muot
    ch_i = CH_IDX[channel_name]
    win_len = int(30.0 * DEFAULT_FS)
    hann = np.hanning(win_len)
    psd_list = []
    for start in (0, 3000, 6000):
        seg = arr[start : start + win_len]
        x_bp, _ = preprocess_window(seg, fs=DEFAULT_FS)
        sig = x_bp[:, ch_i] * hann
        spec = np.fft.rfft(sig, n=DEFAULT_NFFT)
        psd = (np.abs(spec) ** 2) / (DEFAULT_FS * np.sum(hann**2))
        psd_list.append(psd)
    freqs = np.fft.rfftfreq(DEFAULT_NFFT, d=1.0 / DEFAULT_FS)
    return freqs, np.mean(psd_list, axis=0)


def plot_fig4_fft_before_after() -> None:
    sample_files = [
        ("BASE (Bình thường)", os.path.join(GD2_DIR, "data", "train_normal", "BASE_001.csv"), "#1f77b4", "-"),
        ("D1_T20 (-20% lực căng)", os.path.join(GD2_DIR, "data", "test_anomaly", "D1_T20_001.csv"), "#ff7f0e", "-"),
        ("D2_T45 (-45% lực căng)", os.path.join(GD2_DIR, "data", "test_anomaly", "D2_T45_001.csv"), "#2ca02c", "-"),
        ("D3_CUT (Đứt dây 4030)", os.path.join(GD2_DIR, "data", "test_anomaly", "D3_CUT_001.csv"), "#d62728", "--"),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.2, 5.4))

    # Trai: Pho tren day vang at_cab_4030
    for label, fpath, col, ls in sample_files:
        freqs, psd = _compute_avg_psd(fpath, "at_cab_4030")
        mask = (freqs >= 0.40) & (freqs <= 1.35)
        psd_db = 10.0 * np.log10(np.maximum(psd[mask], 1e-12))
        ax1.plot(freqs[mask], psd_db, label=label, color=col, linestyle=ls, linewidth=2.0)

    for f_ref, y_pos, x_off, ha_align, txt, col in [
        (0.8955, 2.5, 0.015, "left", "BASE\n0.896 Hz", "#1f77b4"),
        (0.8283, 2.5, 0.0, "center", "D1_T20\n0.828 Hz", "#ff7f0e"),
        (0.7345, 2.5, -0.015, "right", "D2_T45\n0.735 Hz", "#2ca02c"),
    ]:
        ax1.axvline(f_ref, color=col, linestyle=":", alpha=0.75, linewidth=1.3)
        ax1.text(f_ref + x_off, y_pos, txt, color=col, fontsize=8.2, ha=ha_align, va="top", fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.22", fc="white", ec=col, alpha=0.9))

    ax1.set_title("A. Phổ FFT cảm biến dây văng at_cab_4030 (dịch tần & sụp phổ khi đứt)")
    ax1.set_xlabel("Tần số f (Hz)")
    ax1.set_ylabel("Mật độ phổ công suất PSD (dB rel. (m/s²)²/Hz)")
    ax1.set_xlim(0.45, 1.30)
    ax1.set_ylim(-68, 5.5)
    ax1.grid(True, alpha=0.25)
    ax1.legend(loc="lower left", frameon=True, framealpha=0.92)

    # Phai: Pho tren giua nhip chinh ay_main_mid doi chieu voi F_base (RM Bridge)
    for label, fpath, col, ls in [sample_files[0], sample_files[2], sample_files[3]]:
        freqs, psd = _compute_avg_psd(fpath, "ay_main_mid")
        mask = (freqs >= 0.15) & (freqs <= 1.90)
        psd_db = 10.0 * np.log10(np.maximum(psd[mask], 1e-12))
        ax2.plot(freqs[mask], psd_db, label=label, color=col, linestyle=ls, linewidth=1.9)

    f_base_rm = [
        (0.268, "f₁=0.268"),
        (0.387, "f₂=0.387"),
        (0.652, "f₃=0.652"),
        (0.879, "f₅=0.879"),
        (1.590, "f₁₁=1.590"),
    ]
    for f_rm, lbl in f_base_rm:
        ax2.axvline(f_rm, color="#333333", linestyle=":", alpha=0.65, linewidth=1.1)
        ax2.text(f_rm, -4.5, lbl, rotation=90, fontsize=8.0, color="#222222", ha="right", va="top")

    ax2.set_title("B. Phổ FFT giữa nhịp chính ay_main_mid đối chiếu F_base (RM Bridge)")
    ax2.set_xlabel("Tần số f (Hz)")
    ax2.set_ylabel("Mật độ phổ công suất PSD (dB rel. (m/s²)²/Hz)")
    ax2.set_xlim(0.15, 1.85)
    ax2.set_ylim(-65, -2)
    ax2.grid(True, alpha=0.25)
    ax2.legend(loc="lower right", frameon=True, framealpha=0.92)

    fig.suptitle(
        "Hình 4. Biến đổi phổ FFT trước và sau hư hỏng dây văng 4030 & đối chiếu các mode chuẩn F_base",
        fontsize=12.8,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig4_fft_spectrum_before_after.png"))
    plt.close(fig)


def plot_fig5_transition_stream() -> None:
    df_tr = pd.read_csv(os.path.join(GD3_DIR, "features_transition.csv")).sort_values("win_idx").reset_index(drop=True)
    eng = AnomalyInferenceEngine(os.path.join(GD4_DIR, "artifacts", "traffic_invariant_no_redundant"), device="cpu")
    t_scores = eng.score_all_models_df(df_tr)
    t_end = df_tr["t_end_s"].to_numpy(dtype=np.float64)

    models_show = [
        ("ocsvm", "One-Class SVM (ML nhẹ)"),
        ("pca_phi", "PCA Φ (Thống kê)"),
        ("mahalanobis", "Mahalanobis LW (Thống kê)"),
        ("autoencoder", "Autoencoder (Deep Learning)"),
    ]

    fig, axes = plt.subplots(2, 2, figsize=(13.8, 8.6), sharex=True)
    for ax, (m, title) in zip(axes.ravel(), models_show):
        s = t_scores[m]
        tau = eng.get_threshold(m, "p99")
        mu_v = float(eng.thresholds[m]["val_score_mean"])
        span = max(tau - mu_v, 1e-12)
        norm_s = (s - mu_v) / span  # 0 tai val_mean, 1.0 tai nguong p99

        raw_flags = s > tau
        km_flags = StreamAlarmFilter(k=2, m=3).filter_sequence(raw_flags)

        # To nen vung canh bao DO ben vung (k=2/3)
        post_km = np.where((t_end > 45.0) & km_flags)[0]
        if len(post_km) > 0:
            t_alarm = t_end[post_km[0]]
            ax.axvspan(t_alarm, t_end[-1], color="#dc3545", alpha=0.12, label=f"Cảnh báo ĐỎ k=2/3 (t={t_alarm:.0f}s, trễ +{t_alarm-45:.0f}s)")

        ax.axvline(45.0, color="black", linestyle="--", linewidth=1.6, label="Thời điểm đứt dây (t = 45 s)")
        ax.axhline(1.0, color="#dc3545", linestyle=":", linewidth=1.8, label="Ngưỡng khóa τ (p99 → norm = 1.0)")

        ax.plot(t_end, norm_s, color=MODEL_COLORS[m], linewidth=2.1, marker="o", markersize=3.2, label="Điểm bất thường chuẩn hóa")
        # Danh dau cua so raw > tau
        if np.any(raw_flags):
            ax.scatter(t_end[raw_flags], norm_s[raw_flags], color="#dc3545", s=22, zorder=5)

        ax.set_title(title)
        ax.set_ylabel("Norm Score  (s − μ_val) / (τ_p99 − μ_val)")
        ax.grid(True, alpha=0.25)

        # Gioi han y hop ly neu gia tri post-cut rat lon (vd pca_phi)
        ymax = float(np.max(norm_s))
        if ymax > 15.0:
            ax.set_yscale("symlog", linthresh=2.0)
            ax.set_ylabel("Norm Score (thang symlog)")
            ax.legend(loc="upper left", fontsize=8.0, frameon=True, framealpha=0.92)
        elif m == "ocsvm":
            ax.set_ylim(-0.55, 2.05)
            ax.legend(loc="lower right", fontsize=8.0, frameon=True, framealpha=0.94)
        else:
            ax.legend(loc="upper left", fontsize=8.0, frameon=True, framealpha=0.92)

    axes[1, 0].set_xlabel("Thời điểm cuối cửa sổ trượt 30 s (giây)")
    axes[1, 1].set_xlabel("Thời điểm cuối cửa sổ trượt 30 s (giây)")

    fig.suptitle(
        "Hình 5. Diễn biến Anomaly Score vượt ngưỡng τ (p99) và bộ lọc k=2/3 trên luồng chuyển tiếp BASE → D3_CUT (d = 29)",
        fontsize=12.6,
        fontweight="bold",
        y=1.01,
    )
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig5_transition_anomaly_score.png"))
    plt.close(fig)


def plot_fig6_ablation_and_far(df_ov: pd.DataFrame) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15.0, 5.6))

    # Trai: ROC-AUC theo 3 tap Ablation (Standard)
    sub_std = df_ov[(df_ov["scaler"] == "standard") & (df_ov["threshold_key"] == "p99")]
    subsets = [
        ("traffic_invariant_no_redundant", "traffic_invariant (d = 29)", "#28a745"),
        ("no_redundant", "no_redundant (d = 58)", "#007bff"),
        ("no_cable_no_redundant", "no_cable (d = 42, bỏ dây)", "#6c757d"),
    ]
    x = np.arange(len(MODEL_NAMES))
    width = 0.26
    for i, (s_key, s_lbl, col) in enumerate(subsets):
        vals = [
            float(sub_std[(sub_std["subset"] == s_key) & (sub_std["model"] == m)]["roc_auc"].iloc[0])
            for m in MODEL_NAMES
        ]
        bars = ax1.bar(x + (i - 1) * width, vals, width=width, label=s_lbl, color=col, alpha=0.88, edgecolor="white")
        for b, v in zip(bars, vals):
            ax1.text(b.get_x() + b.get_width() / 2.0, v + 0.008, f"{v:.2f}", ha="center", va="bottom", fontsize=7.5, rotation=90)

    ax1.axhline(0.5, color="red", linestyle=":", alpha=0.5, linewidth=1.1, label="Ngẫu nhiên (0.50)")
    ax1.set_xticks(x)
    ax1.set_xticklabels([MODEL_LABELS[m] for m in MODEL_NAMES], rotation=22, ha="right")
    ax1.set_ylim(0.45, 1.02)
    ax1.set_ylabel("ROC-AUC trên tập Test khóa")
    ax1.set_title("A. Thí nghiệm Ablation: Tác động chọn đặc trưng & cảm biến dây")
    ax1.grid(True, axis="y", alpha=0.25)
    ax1.legend(loc="upper center", ncol=2, frameon=True, framealpha=0.92, fontsize=8.2)

    # Phai: FAR tong, FAR xe tai nang (>=1500 kN), va FAR sau loc k=2/3 (cua so) tren traffic_invariant (Standard, p99)
    sub_ti = df_ov[
        (df_ov["scaler"] == "standard")
        & (df_ov["subset"] == "traffic_invariant_no_redundant")
        & (df_ov["threshold_key"] == "p99")
    ]
    far_metrics = [
        ("far", "FAR toàn tập test_normal (cửa sổ)", "#17a2b8"),
        ("far_heavy_1500kN", "FAR khi xe tải nặng ≥ 1500 kN (cửa sổ)", "#fd7e14"),
        ("far_km_win", "FAR sau lọc bền vững k=2/3 (cửa sổ)", "#28a745"),
    ]
    for i, (col_k, lbl, col) in enumerate(far_metrics):
        vals = [float(sub_ti[sub_ti["model"] == m][col_k].iloc[0]) * 100.0 for m in MODEL_NAMES]
        bars = ax2.bar(x + (i - 1) * width, vals, width=width, label=lbl, color=col, alpha=0.88, edgecolor="white")
        for b, v in zip(bars, vals):
            ax2.text(b.get_x() + b.get_width() / 2.0, v + 0.35, f"{v:.1f}%", ha="center", va="bottom", fontsize=7.5)

    ax2.set_xticks(x)
    ax2.set_xticklabels([MODEL_LABELS[m] for m in MODEL_NAMES], rotation=22, ha="right")
    ax2.set_ylim(0, 16.5)
    ax2.set_ylabel("Tỷ lệ báo động giả – FAR (%)")
    ax2.set_title("B. Báo động giả (FAR) dưới xe tải nặng & hiệu quả bộ lọc k=2/3 (d = 29, p99)")
    ax2.grid(True, axis="y", alpha=0.25)
    ax2.legend(loc="upper right", frameon=True, framealpha=0.92)

    fig.suptitle(
        "Hình 6. Phân tích Ablation (3 tập đặc trưng) và kiểm soát báo động giả dưới hoạt tải xe nặng",
        fontsize=12.8,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig6_ablation_and_heavy_traffic_far.png"))
    plt.close(fig)


def main() -> None:
    os.makedirs(FIG_DIR, exist_ok=True)
    df_all = pd.read_csv(os.path.join(GD3_DIR, "features.csv"))
    df_test = df_all[df_all["split"].isin(["test_normal", "test_anomaly"])].reset_index(drop=True)
    df_ov = pd.read_csv(os.path.join(RES_DIR, "overall_metrics.csv"))
    df_sc = pd.read_csv(os.path.join(RES_DIR, "scenario_sensitivity.csv"))

    plot_fig1_roc_pr(df_test)
    plot_fig2_scenario_heatmaps(df_sc)
    plot_fig3_confusion_matrices(df_test)
    plot_fig4_fft_before_after()
    plot_fig5_transition_stream()
    plot_fig6_ablation_and_far(df_ov)

    figs = sorted(os.listdir(FIG_DIR))
    print(f"Da tao {len(figs)} hinh tai {FIG_DIR}:")
    for f in figs:
        print(" -", f)


if __name__ == "__main__":
    main()
