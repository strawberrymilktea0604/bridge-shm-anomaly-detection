# -*- coding: utf-8 -*-
"""
Tao bo 4 bieu do kiem chung doc lap Giai doan 5 (Nhanh 2 - Du lieu MEMS thuc dia WTG3):
1. fig1_e1_raw_mems_timeline.png       - Anomaly Score theo thoi gian thuc (20 gio, 2350 cua so 30s)
2. fig2_e1_roc_and_far_summary.png     - ROC-AUC tren bat thuong that & FAR holdout (raw vs k=2/3)
3. fig3_e2_sim_to_real_far.png         - So sanh FAR Sim-to-Real vs Real-to-Real (tac dong co mau n_val)
4. fig4_e3_semisynthetic_roc_heatmap.png - Do nhay ban tong hop suy giam do cung -5%, -10%, -20% EI
"""
from __future__ import annotations

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RES_DIR = os.path.join(HERE, "results")
FIG_DIR = os.path.join(HERE, "figures")

MODEL_ORDER = ["pca_t2", "pca_q", "pca_phi", "mahalanobis", "isoforest", "ocsvm", "autoencoder"]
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
        "legend.fontsize": 8.4,
        "figure.dpi": 200,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
    }
)


def plot_fig1_timeline() -> None:
    df = pd.read_csv(os.path.join(RES_DIR, "e1_window_scores.csv"))
    df["dt"] = pd.to_datetime(df["t_start"])
    df = df.sort_values("dt").reset_index(drop=True)

    models_show = [
        ("ocsvm", "One-Class SVM (ML nhẹ) – dynamic_only_17"),
        ("pca_t2", "PCA T² (Thống kê) – dynamic_only_17"),
        ("autoencoder", "Autoencoder (Deep Learning) – dynamic_only_17"),
    ]

    fig, axes = plt.subplots(3, 1, figsize=(14.5, 9.2), sharex=True)
    # To nen cac giai doan thoi gian
    spans = [
        ("2025-07-16 04:31", "2025-07-16 07:39", "#dc3545", 0.10, "Lắp đặt/va đập\n(shock thật)"),
        ("2025-07-16 07:40", "2025-07-16 09:22", "#fd7e14", 0.10, "Dừng máy\n(parked)"),
        ("2025-07-16 09:22", "2025-07-16 16:00", "#007bff", 0.06, "train_normal\n(n=778)"),
        ("2025-07-16 16:00", "2025-07-16 17:40", "#17a2b8", 0.10, "val_normal\n(n=200)"),
        ("2025-07-16 17:40", "2025-07-17 00:10", "#28a745", 0.07, "test_holdout\n(n=778, FAR_km=0%)"),
    ]

    for ax, (m, title) in zip(axes, models_show):
        col = f"dyn17__{m}__norm_p99"
        y = df[col].to_numpy(dtype=np.float64)
        for t0, t1, c, al, lbl in spans:
            ax.axvspan(pd.Timestamp(t0), pd.Timestamp(t1), color=c, alpha=al)
            if ax is axes[0]:
                tm = pd.Timestamp(t0) + (pd.Timestamp(t1) - pd.Timestamp(t0)) / 2
                ax.text(tm, 0.96, lbl, transform=ax.get_xaxis_transform(), ha="center", va="top",
                        fontsize=8.2, fontweight="bold", color="#222222",
                        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec=c, alpha=0.85))

        ax.plot(df["dt"], y, color=MODEL_COLORS[m], linewidth=0.95, alpha=0.9, label=MODEL_LABELS[m])
        ax.axhline(1.0, color="#dc3545", linestyle="--", linewidth=1.4, label="Ngưỡng khóa τ (p99 → norm = 1.0)")
        ax.set_title(title)
        ax.set_ylabel("Norm Score\n(symlog)")
        ax.set_yscale("symlog", linthresh=1.5)
        ax.grid(True, alpha=0.25)
        ax.legend(loc="upper right", bbox_to_anchor=(0.995, 0.78), frameon=True, framealpha=0.92)

    axes[-1].set_xlabel("Thời gian đo thực tế UTC+7 (16–17/07/2025)")
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    axes[-1].xaxis.set_major_locator(mdates.HourLocator(interval=2))

    fig.suptitle(
        "Hình 1 (E1). Giám sát bất thường trên chuỗi gia tốc MEMS thô WTG3 (2.350 cửa sổ 30 s, không dùng góc nghiêng tĩnh)",
        fontsize=12.6,
        fontweight="bold",
        y=1.01,
    )
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig1_e1_raw_mems_timeline.png"))
    plt.close(fig)


def plot_fig2_e1_summary() -> None:
    df = pd.read_csv(os.path.join(RES_DIR, "e1_overall_metrics.csv"))
    d99_dyn = df[(df["feature_set"] == "dynamic_only_17") & (df["threshold_key"] == "p99")].set_index("model").loc[MODEL_ORDER]
    d99_tilt = df[(df["feature_set"] == "with_tilt_18") & (df["threshold_key"] == "p99")].set_index("model").loc[MODEL_ORDER]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.8, 5.4))
    x = np.arange(len(MODEL_ORDER))
    w = 0.25

    # Trai: Recall tren bat thuong thuc te shock (n=375)
    b1 = ax1.bar(x - w / 2, d99_tilt["shock_recall"] * 100, width=w, color="#0056b3", alpha=0.9, label="Có tilt_deg (18 đặc trưng)")
    b2 = ax1.bar(x + w / 2, d99_dyn["shock_recall"] * 100, width=w, color="#17a2b8", alpha=0.9, label="Thuần động học (17 đặc trưng)")
    for bars in (b1, b2):
        for b in bars:
            v = b.get_height()
            ax1.text(b.get_x() + b.get_width() / 2, v + 1.0, f"{v:.0f}%", ha="center", va="bottom", fontsize=7.8)
    ax1.set_xticks(x)
    ax1.set_xticklabels([MODEL_LABELS[m] for m in MODEL_ORDER], rotation=20, ha="right")
    ax1.set_ylim(0, 114)
    ax1.set_ylabel("Recall phát hiện bất thường thật (%)")
    ax1.set_title("A. Recall phát hiện sự cố lắp đặt/va đập thật (n = 375, ROC-AUC ≥ 0.994)")
    ax1.grid(True, axis="y", alpha=0.25)
    ax1.legend(loc="lower right", frameon=True, framealpha=0.92)

    # Phai: FAR tren holdout_normal (n=778) raw vs loc k=2/3 (dynamic_only_17)
    b3 = ax2.bar(x - w / 2, d99_dyn["far_holdout_raw"] * 100, width=w, color="#fd7e14", alpha=0.9, label="FAR thô (cửa sổ 30 s)")
    b4 = ax2.bar(x + w / 2, d99_dyn["far_holdout_km"] * 100, width=w, color="#28a745", alpha=0.9, label="FAR sau lọc bền vững k=2/3")
    ax2.axhline(1.0, color="red", linestyle=":", linewidth=1.2, label="Mục tiêu lý thuyết p99 (1.0%)")
    for b in b3:
        v = b.get_height()
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.05, f"{v:.2f}%", ha="center", va="bottom", fontsize=7.8)
    for b in b4:
        ax2.text(b.get_x() + b.get_width() / 2, 0.04, "0.00%", ha="center", va="bottom", fontsize=7.4, color="#155724", fontweight="bold")
    ax2.set_xticks(x)
    ax2.set_xticklabels([MODEL_LABELS[m] for m in MODEL_ORDER], rotation=20, ha="right")
    ax2.set_ylim(0, 2.0)
    ax2.set_ylabel("Tỷ lệ báo động giả – FAR (%)")
    ax2.set_title("B. FAR thực địa trên test_holdout (n = 778, dynamic_only_17 @ p99)")
    ax2.grid(True, axis="y", alpha=0.25)
    ax2.legend(loc="upper right", frameon=True, framealpha=0.92)

    fig.suptitle(
        "Hình 2 (E1). Hiệu năng phát hiện bất thường thật và kiểm soát báo động giả trên dữ liệu MEMS WTG3",
        fontsize=12.6,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig2_e1_roc_and_far_summary.png"))
    plt.close(fig)


def plot_fig3_e2_sim_to_real() -> None:
    df = pd.read_csv(os.path.join(RES_DIR, "e2_sim_to_real.csv"))
    d99 = df[(df["threshold_key"] == "p99") & (df["feature_set"] == "full_9")]
    s2r = d99[d99["domain_regime"] == "sim_to_real"].set_index("model").loc[MODEL_ORDER]
    r2r = d99[d99["domain_regime"] == "real_to_real"].set_index("model").loc[MODEL_ORDER]

    fig, ax = plt.subplots(figsize=(11.2, 5.2))
    x = np.arange(len(MODEL_ORDER))
    w = 0.34
    b1 = ax.bar(x - w / 2, s2r["far_real_holdout"] * 100, width=w, color="#0056b3", alpha=0.9, label="Sim-to-Real: Train FEM (n_tr=1700, n_val=300) → Test thật (n=39)")
    b2 = ax.bar(x + w / 2, r2r["far_real_holdout"] * 100, width=w, color="#fd7e14", alpha=0.9, label="Real-to-Real: Train đo thật ít mẫu (n_tr=39, n_val=10) → Test thật (n=39)")
    for bars in (b1, b2):
        for b in bars:
            v = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, v + 0.9, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.3, fontweight="bold")

    ax.axhline(5.0, color="#28a745", linestyle="--", linewidth=1.2, alpha=0.8, label="Mốc tham chiếu FAR = 5%")
    ax.set_xticks(x)
    ax.set_xticklabels([MODEL_LABELS[m] for m in MODEL_ORDER], rotation=18, ha="right")
    ax.set_ylim(0, 68)
    ax.set_ylabel("FAR trên tập holdout thực địa (%)")
    ax.set_title("Hình 3 (E2). So sánh FAR trên dữ liệu thực địa WTG3: Sim-to-Real vs Real-to-Real ít mẫu (9 đặc trưng, p99)")
    ax.grid(True, axis="y", alpha=0.25)
    ax.legend(loc="upper right", frameon=True, framealpha=0.94)
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig3_e2_sim_to_real_far.png"))
    plt.close(fig)


def plot_fig4_e3_semisynth() -> None:
    df = pd.read_csv(os.path.join(RES_DIR, "e3_semisynthetic_sensitivity.csv"))
    dmg_order = ["EI_minus_5pct", "EI_minus_10pct", "EI_minus_20pct"]
    dmg_labels = ["−5% độ cứng EI\n(Δf ≈ −2.5%)", "−10% độ cứng EI\n(Δf ≈ −5.1%)", "−20% độ cứng EI\n(Δf ≈ −10.6%)"]

    fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.2), sharey=True)
    for ax, fs_name, title in [
        (axes[0], "full_9", "A. ROC-AUC – Đầy đủ 9 đặc trưng vật lý"),
        (axes[1], "freq_shape_6", "B. ROC-AUC – Chỉ tần số & hình dáng mode (6 đặc trưng)"),
    ]:
        sub = df[(df["feature_set"] == fs_name) & (df["threshold_key"] == "p99")]
        piv = sub.pivot(index="model", columns="damage_scenario", values="roc_auc").loc[MODEL_ORDER, dmg_order]
        mat = piv.to_numpy(dtype=np.float64)
        im = ax.imshow(mat, aspect="auto", cmap="YlGnBu", vmin=0.55, vmax=1.00)
        ax.set_xticks(np.arange(len(dmg_order)))
        ax.set_xticklabels(dmg_labels, fontsize=9.2)
        ax.set_yticks(np.arange(len(MODEL_ORDER)))
        ax.set_yticklabels([MODEL_LABELS[m] for m in MODEL_ORDER], fontsize=9.4)
        ax.set_title(title, pad=8)
        for i in range(mat.shape[0]):
            for j in range(mat.shape[1]):
                val = mat[i, j]
                col = "white" if val > 0.82 else "#111111"
                ax.text(j, i, f"{val:.3f}", ha="center", va="center", color=col, fontsize=9.5, fontweight="bold")
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)

    fig.suptitle(
        "Hình 4 (E3). Kiểm thử bán tổng hợp: Độ nhạy phát hiện suy giảm độ cứng EI trên nền nhiễu đo thực địa WTG3",
        fontsize=12.4,
        fontweight="bold",
        y=1.02,
    )
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig4_e3_semisynthetic_roc_heatmap.png"))
    plt.close(fig)


def main() -> None:
    os.makedirs(FIG_DIR, exist_ok=True)
    plot_fig1_timeline()
    plot_fig2_e1_summary()
    plot_fig3_e2_sim_to_real()
    plot_fig4_e3_semisynth()
    print("Da tao 4 hinh tai:", FIG_DIR)
    for f in sorted(os.listdir(FIG_DIR)):
        print(" -", f)


if __name__ == "__main__":
    main()
