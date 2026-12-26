# -*- coding: utf-8 -*-
"""
Tao 4 bieu do kiem chung chat luong tien xu ly & dac trung Giai doan 3.
Luu vao `03_XuLyTinHieu_DacTrung/figures/`.

Chay: python 03_XuLyTinHieu_DacTrung/plot_feature_diagnostics.py
"""
from __future__ import annotations

import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.signal import welch
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler

from signal_features import SENSOR_NAMES, preprocess_window

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GD2_DIR = os.path.join(ROOT, "02_SinhDuLieu_TimeHistory")
FIG_DIR = os.path.join(HERE, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.size": 9.2,
    "axes.titlesize": 10.2,
    "axes.titleweight": "bold",
    "axes.grid": True,
    "grid.alpha": 0.28,
    "figure.facecolor": "white",
})

SCEN_ORDER = ["BASE", "D1_T10", "D1_T20", "D2_T45", "D2_EI25", "D3_CUT"]
SCEN_COLORS = {
    "BASE": "#1f77b4",
    "D1_T10": "#2ca02c",
    "D1_T20": "#ff7f0e",
    "D2_T45": "#d62728",
    "D2_EI25": "#9467bd",
    "D3_CUT": "#111111",
}


def fig1_preprocessing_check() -> None:
    sample_path = os.path.join(GD2_DIR, "data", "train_normal", "BASE_001.csv")
    df = pd.read_csv(sample_path)
    fs = 100.0
    t = df["t_s"].to_numpy()[:3000]
    raw = df[SENSOR_NAMES].to_numpy(dtype=np.float64)[:3000]
    x_bp, x_sp = preprocess_window(raw, fs=fs)

    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7.0), dpi=160)
    show_chs = [("ay_main_mid", 3, "Dầm giữa nhịp (ay_main_mid)"),
                ("ax_T1_bear", 5, "Gối dầm T1 – SNR thấp (ax_T1_bear)")]

    for row_i, (ch, idx, title) in enumerate(show_chs):
        # Mien thoi gian (zoom 10 s dau)
        sl = slice(0, 1000)
        ax_t = axes[row_i, 0]
        ax_t.plot(t[sl], raw[sl, idx] * 1000 / 9.81, lw=0.7, alpha=0.65, color="#888888", label="Thô (RAW + nhiễu + DC)")
        ax_t.plot(t[sl], x_bp[sl, idx] * 1000 / 9.81, lw=0.8, alpha=0.85, color="#1f77b4", label="SOS 0.1–25 Hz")
        if ch == "ax_T1_bear":
            ax_t.plot(t[sl], x_sp[sl, idx] * 1000 / 9.81, lw=1.0, color="#d62728", label="SOS 0.15–5 Hz (Spatial)")
        ax_t.set_title(f"{title} — Miền thời gian (10 s đầu)", loc="left")
        ax_t.set_ylabel("Gia tốc (mg)")
        ax_t.set_xlabel("Thời gian (s)")
        ax_t.legend(fontsize=7.5, loc="upper right")

        # Mien tan so (Welch PSD)
        ax_f = axes[row_i, 1]
        for sig, lbl, col, lw in [
            (raw[:, idx], "Thô (RAW)", "#888888", 0.9),
            (x_bp[:, idx], "SOS 0.1–25 Hz", "#1f77b4", 1.15),
            (x_sp[:, idx], "SOS 0.15–5 Hz", "#d62728", 1.15),
        ]:
            f, pxx = welch(sig, fs=fs, nperseg=2048, noverlap=1024)
            ax_f.semilogy(f, pxx + 1e-14, lw=lw, color=col, label=lbl)
        ax_f.set_xlim(0.0, 40.0)
        ax_f.set_title(f"{title} — Phổ công suất PSD", loc="left")
        ax_f.set_ylabel("PSD ((m/s²)²/Hz)")
        ax_f.set_xlabel("Tần số (Hz)")
        ax_f.legend(fontsize=7.5, loc="upper right")

    fig.suptitle("Hình 1. Kiểm chứng tiền xử lý: khử trôi tuyến tính & lọc thông dải Butterworth SOS", fontsize=11.5, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(os.path.join(FIG_DIR, "fig1_preprocessing_check.png"))
    plt.close(fig)


def fig2_feature_distributions(feat_df: pd.DataFrame) -> None:
    items = [
        ("f_cab_4030", "Tần số đỉnh dây 4030 (Hz)"),
        ("f_ratio_cab", "Tỷ số tần số f_4030 / f_4020"),
        ("snr_cab_4030_db", "Độ nổi đỉnh SNR dây 4030 (dB)"),
        ("log_rms_cab_4030_4020", "Log10 RMS(4030 / 4020)"),
        ("f_m3", "Tần số mode 3 dầm (Hz)"),
        ("log_rms_mid_1q", "Log10 RMS(mid / 1q) [0.15–5 Hz]"),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(13.2, 7.6), dpi=160)
    for ax, (col, title) in zip(axes.ravel(), items):
        groups = [feat_df[feat_df["scenario"] == sc][col].to_numpy() for sc in SCEN_ORDER]
        bp = ax.boxplot(groups, tick_labels=SCEN_ORDER, patch_artist=True, showfliers=False,
                        medianprops=dict(color="black", lw=1.3))
        for patch, sc in zip(bp["boxes"], SCEN_ORDER):
            patch.set_facecolor(SCEN_COLORS[sc])
            patch.set_alpha(0.68)
        ax.set_title(title, loc="left", fontsize=9.6)
        ax.tick_params(axis="x", rotation=18, labelsize=8.2)
    fig.suptitle("Hình 2. Phân bố 6 đặc trưng chủ chốt theo 6 kịch bản kết cấu (W = 30 s, step = 10 s)", fontsize=11.5, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(os.path.join(FIG_DIR, "fig2_feature_distributions.png"))
    plt.close(fig)


def fig3_fft_vs_fbase_rmse(summary: dict, feat_df: pd.DataFrame) -> None:
    rm = summary["freq_rmse_base"]
    modes = ["f_m1", "f_m2", "f_m3", "f_m5", "f_m11", "f_cab_4030", "f_cab_4020"]
    labels = ["Mode 1", "Mode 2", "Mode 3", "Mode 5", "Mode 11", "Dây 4030", "Dây 4020"]

    fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.9), dpi=160)

    # Panel trai: so sanh tan so FFT (BASE) vs FEM V2 & RM Bridge
    x = np.arange(len(modes))
    w = 0.26
    v_rm = [rm[m]["ref_rm_hz"] for m in modes]
    v_v2 = [rm[m]["ref_v2_hz"] for m in modes]
    v_fft = [rm[m]["mean_hz"] for m in modes]
    v_std = [rm[m]["std_hz"] for m in modes]
    v_pct = [rm[m]["rmse_vs_v2_pct"] for m in modes]

    ax = axes[0]
    ax.bar(x - w, v_rm, w, label="Lý thuyết RM Bridge (GĐ1)", color="#72B7B2")
    ax.bar(x, v_v2, w, label="Lý thuyết FEM V2 (GĐ2)", color="#4C78A8")
    ax.bar(x + w, v_fft, w, yerr=v_std, capsize=2.5, label="FFT trích xuất TB ± Std (BASE)", color="#E45756")
    for i in range(len(modes)):
        ax.text(x[i] + w, v_fft[i] + v_std[i] + 0.03, f"{v_pct[i]:.1f}%", ha="center", va="bottom", fontsize=7.0)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=15, fontsize=8.3)
    ax.set_ylabel("Tần số (Hz)")
    ax.set_ylim(0, 1.88)
    ax.set_title("A. Đối chiếu FFT (BASE) vs F_base (ghi % RMSE vs V2)", loc="left")
    ax.legend(fontsize=7.6, loc="upper left")

    # Panel phai: f_cab_4030 trich xuat vs ly thuyet (tren cac kich ban con day)
    ax2 = axes[1]
    sub = feat_df[feat_df["scenario"] != "D3_CUT"]
    for sc in ["BASE", "D1_T10", "D1_T20", "D2_T45", "D2_EI25"]:
        ss = sub[sub["scenario"] == sc]
        ax2.scatter(ss["f1_4030_true_Hz"], ss["f_cab_4030"], s=14, alpha=0.55, color=SCEN_COLORS[sc], label=sc)
    lims = [0.68, 0.96]
    ax2.plot(lims, lims, "k--", lw=1.1, label="y = x (lý tưởng)")
    rmse_all = float(np.sqrt(np.mean((sub["f_cab_4030"] - sub["f1_4030_true_Hz"]) ** 2)))
    ax2.set_xlim(lims)
    ax2.set_ylim(lims)
    ax2.set_xlabel("Tần số giải tích dây 4030 theo nhiệt độ (Hz)")
    ax2.set_ylabel("Tần số dây 4030 trích xuất từ FFT (Hz)")
    ax2.set_title(f"B. Theo dõi tần số dây 4030 (RMSE = {rmse_all:.4f} Hz)", loc="left")
    ax2.legend(fontsize=7.6, loc="upper left")

    fig.suptitle("Hình 3. Kiểm định độ chính xác trích xuất tần số FFT/parabolic so với lý thuyết", fontsize=11.5, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    fig.savefig(os.path.join(FIG_DIR, "fig3_fft_vs_fbase_rmse.png"))
    plt.close(fig)


def fig4_pca_projection(feat_df: pd.DataFrame, schema: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.4), dpi=160)
    configs = [
        ("full", "A. PCA 2D trên bộ đầy đủ (60 đặc trưng, có cảm biến dây)"),
        ("no_cable", "B. PCA 2D chỉ dùng dầm/tháp (bỏ toàn bộ đặc trưng dây)"),
    ]

    for ax, (sub_key, title) in zip(axes, configs):
        cols = schema["subsets"][sub_key]
        tr = feat_df[feat_df["split"] == "train_normal"]
        scaler = StandardScaler().fit(tr[cols].to_numpy(dtype=np.float64))
        pca = PCA(n_components=2, random_state=2026).fit(scaler.transform(tr[cols].to_numpy(dtype=np.float64)))
        var_sum = pca.explained_variance_ratio_.sum() * 100.0

        # Ve train_normal lam nen mo
        z_tr = pca.transform(scaler.transform(tr[cols].to_numpy(dtype=np.float64)))
        ax.scatter(z_tr[:, 0], z_tr[:, 1], s=10, alpha=0.22, color="#7f7f7f", label="Train Normal")

        for sc in ["BASE", "D1_T10", "D1_T20", "D2_T45", "D2_EI25", "D3_CUT"]:
            if sc == "BASE":
                ss = feat_df[feat_df["split"] == "test_normal"]
                lbl = "Test Normal"
            else:
                ss = feat_df[feat_df["scenario"] == sc]
                lbl = sc
            z = pca.transform(scaler.transform(ss[cols].to_numpy(dtype=np.float64)))
            # Cat outlier cuc do khi hien thi de khong ep cum chinh
            ax.scatter(z[:, 0], z[:, 1], s=18, alpha=0.68, color=SCEN_COLORS[sc], label=lbl)

        ax.set_xlabel(f"PC1 ({pca.explained_variance_ratio_[0]*100:.1f}%)")
        ax.set_ylabel(f"PC2 ({pca.explained_variance_ratio_[1]*100:.1f}%)")
        ax.set_title(f"{title}\n(Tổng phương sai giải thích: {var_sum:.1f}%)", loc="left", fontsize=9.3)
        ax.legend(fontsize=7.4, loc="best", frameon=True)

    fig.suptitle("Hình 4. Phép chiếu PCA 2D (Scaler & PCA chỉ fit trên Train Normal) kiểm tra độ tách cụm", fontsize=11.5, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(os.path.join(FIG_DIR, "fig4_pca_projection.png"))
    plt.close(fig)


def main() -> None:
    feat_df = pd.read_csv(os.path.join(HERE, "features.csv"))
    with open(os.path.join(HERE, "feature_schema.json"), encoding="utf-8") as fh:
        schema = json.load(fh)
    with open(os.path.join(HERE, "feature_summary.json"), encoding="utf-8") as fh:
        summary = json.load(fh)

    fig1_preprocessing_check()
    fig2_feature_distributions(feat_df)
    fig3_fft_vs_fbase_rmse(summary, feat_df)
    fig4_pca_projection(feat_df, schema)
    print(f"Da xuat 4 hinh kiem chung dac trung vao: {FIG_DIR}")


if __name__ == "__main__":
    main()
