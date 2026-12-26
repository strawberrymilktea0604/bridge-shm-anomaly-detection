# -*- coding: utf-8 -*-
"""
Tao 5 bieu do chan doan & kiem chung du lieu Time-History Giai doan 2.
Luu vao `02_SinhDuLieu_TimeHistory/figures/`.

Chay: python plot_diagnostics.py
"""
import json
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.signal import welch, spectrogram

from bridge_fem_v2 import BridgeModelV2, SCENARIOS, G

HERE = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.join(HERE, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.size": 9.5,
    "axes.titlesize": 10.5,
    "axes.titleweight": "bold",
    "axes.grid": True,
    "grid.alpha": 0.3,
    "figure.facecolor": "white",
})


def load_signal(rel_path):
    df = pd.read_csv(os.path.join(HERE, rel_path))
    return df["t_s"].to_numpy(), df.drop(columns=["t_s"])


def fig1_modal_cable_check(summary):
    scens = list(SCENARIOS.keys())
    mc = summary["modal_cable_check"]
    f_ana = [mc[s]["f1_4030_ana"] for s in scens]
    f_fem = [mc[s]["f1_4030_fem"] for s in scens]
    f_ref = [mc[s]["f1_4020_fem"] for s in scens]
    err = [mc[s]["err_4030_pct"] for s in scens]

    x = np.arange(len(scens))
    w = 0.26
    fig, ax = plt.subplots(figsize=(9.5, 4.6), dpi=160)
    b1 = ax.bar(x - w, f_ana, w, label="Dây 4030 – Giải tích taut-string", color="#4C78A8")
    b2 = ax.bar(x,     f_fem, w, label="Dây 4030 – FEM chia 8 phần tử + Kg(T)", color="#E45756")
    b3 = ax.bar(x + w, f_ref, w, label="Dây 4020 – Đối xứng T1 (FEM)", color="#54A24B")

    for i in range(len(scens)):
        if f_fem[i] > 0:
            ax.text(x[i], f_fem[i] + 0.015, f"{f_fem[i]:.3f}\n({err[i]:+.2f}%)", ha="center", va="bottom", fontsize=7.5)
        ax.text(x[i] + w, f_ref[i] + 0.015, f"{f_ref[i]:.3f}", ha="center", va="bottom", fontsize=7.5, color="#2E6B29")

    ax.set_xticks(x)
    ax.set_xticklabels(scens)
    ax.set_ylabel("Tần số cơ bản dây f1 (Hz)")
    ax.set_ylim(0, 1.22)
    ax.set_title("Hình 1. Kiểm chứng tần số dao động cục bộ dây văng (GĐ2 – FEM chia 8 phần tử)")
    ax.legend(loc="upper center", ncol=3, fontsize=8.2, frameon=True)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG_DIR, "fig1_modal_cable_check.png"))
    plt.close(fig)


def fig2_time_history_channels(meta):
    row = meta[meta["scenario"] == "BASE"].iloc[0]
    t, df = load_signal(row["filename"])
    cols = list(df.columns)

    fig, axes = plt.subplots(5, 2, figsize=(12, 9.2), dpi=150, sharex=True)
    axes = axes.ravel()
    colors = plt.cm.tab10(np.linspace(0, 1, len(cols)))

    for i, col in enumerate(cols):
        y = df[col].to_numpy()
        rms_mg = np.std(y) / G * 1000.0
        axes[i].plot(t, y, lw=0.6, color=colors[i])
        axes[i].set_title(f"{col}  (RMS = {rms_mg:.2f} mg)", fontsize=9, loc="left")
        axes[i].set_ylabel("m/s²", fontsize=8)
        if i >= 8:
            axes[i].set_xlabel("Thời gian t (s)", fontsize=8.5)

    fig.suptitle(
        f"Hình 2. Chuỗi gia tốc 10 kênh mẫu BASE_001 (fs = 100 Hz, T = {row['duration_s']} s, "
        f"{int(row['n_vehicles'])} xe, T_env = {row['temp_C']} °C)",
        fontsize=11.5, fontweight="bold", y=0.995
    )
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    fig.savefig(os.path.join(FIG_DIR, "fig2_time_history_channels.png"))
    plt.close(fig)


def fig3_psd_damage_sensitivity(meta):
    fs = 100.0
    scens = ["BASE", "D1_T10", "D1_T20", "D2_T45", "D2_EI25", "D3_CUT"]
    palette = {
        "BASE": "#1f77b4",
        "D1_T10": "#2ca02c",
        "D1_T20": "#ff7f0e",
        "D2_T45": "#d62728",
        "D2_EI25": "#9467bd",
        "D3_CUT": "#111111",
    }
    channels = [
        ("at_cab_4030", "Phổ PSD dây 4030 (T2 – hư hỏng): dịch rõ f1 từ 0.90 → 0.74 Hz"),
        ("ay_main_1q", "Phổ PSD dầm 1/4 nhịp chính (x = 195 m): nhạy mode 2 & mất đối xứng"),
        ("ay_main_mid", "Phổ PSD dầm giữa nhịp (x = 270 m): nhạy mode 1, 3, 5 & D3_CUT"),
    ]

    fig, axes = plt.subplots(3, 1, figsize=(10.5, 8.8), dpi=160, sharex=True)
    for ax, (ch, title) in zip(axes, channels):
        for sc in scens:
            sub = meta[meta["scenario"] == sc]
            if len(sub) == 0:
                continue
            psds = []
            for rel in sub["filename"].iloc[:min(12, len(sub))]:
                _, df = load_signal(rel)
                sig = df[ch].to_numpy()
                sig = sig - np.mean(sig)
                f, pxx = welch(sig, fs=fs, nperseg=4096, noverlap=2048)
                psds.append(pxx)
            psd_mean = np.mean(psds, axis=0)
            ax.semilogy(f, psd_mean + 1e-14, lw=1.35, color=palette[sc], label=sc)
        ax.set_xlim(0.1, 2.2)
        ax.set_ylabel("PSD ((m/s²)²/Hz)")
        ax.set_title(title, loc="left")
        ax.legend(ncol=6, fontsize=8, loc="upper right")

    axes[-1].set_xlabel("Tần số (Hz)")
    fig.suptitle("Hình 3. Trung bình mật độ phổ công suất (Welch PSD) theo 6 trạng thái kết cấu", fontsize=11.5, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    fig.savefig(os.path.join(FIG_DIR, "fig3_psd_damage_sensitivity.png"))
    plt.close(fig)


def fig4_transition_base_to_cut(meta):
    tr = meta[meta["split"] == "demo_transition"].iloc[0]
    t, df = load_signal(tr["filename"])
    fs = 100.0

    fig, axes = plt.subplots(4, 1, figsize=(11, 8.5), dpi=160, sharex=True)
    for ax, ch, col in zip(axes[:3], ["ay_main_mid", "ax_T2_top", "at_cab_4030"], ["#1f77b4", "#d62728", "#2ca02c"]):
        ax.plot(t, df[ch].to_numpy(), lw=0.6, color=col)
        ax.axvline(45.0, color="k", ls="--", lw=1.2, label="Đứt dây 4030 (t = 45 s)")
        ax.set_ylabel("m/s²")
        ax.set_title(f"Kênh {ch}", loc="left", fontsize=9.5)
        ax.legend(loc="upper left", fontsize=8)

    sig = df["ay_main_mid"].to_numpy()
    sig = sig - np.mean(sig)
    f, tt, sxx = spectrogram(sig, fs=fs, nperseg=512, noverlap=448)
    mask = f <= 2.0
    pcm = axes[3].pcolormesh(tt, f[mask], 10 * np.log10(sxx[mask] + 1e-12), shading="gouraud", cmap="inferno")
    axes[3].axvline(45.0, color="cyan", ls="--", lw=1.3)
    axes[3].set_ylabel("Tần số (Hz)")
    axes[3].set_xlabel("Thời gian t (s)")
    axes[3].set_title("Phổ thời gian-tần số (STFT) của ay_main_mid", loc="left", fontsize=9.5)
    fig.colorbar(pcm, ax=axes[3], orientation="vertical", pad=0.01, fraction=0.02, label="dB")

    fig.suptitle("Hình 4. Kịch bản chuyển tiếp đột ngột BASE → D3_CUT (t = 45 s, phục vụ Demo IoT GĐ6)", fontsize=11.5, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    fig.savefig(os.path.join(FIG_DIR, "fig4_transition_base_to_cut.png"))
    plt.close(fig)


def fig5_dataset_overview(meta):
    m = meta[meta["split"].isin(["train_normal", "test_anomaly"])].copy()
    fig, axes = plt.subplots(2, 2, figsize=(10.2, 6.8), dpi=150)

    items = [
        ("temp_C", "Nhiệt độ môi trường (°C)"),
        ("total_load_kN", "Tổng tải trọng xe trong bản ghi (kN)"),
        ("wind_rms_kN_m", "Cường độ gió nền RMS (kN/m)"),
        ("mems_noise_mg", "Nhiễu trắng cảm biến MEMS (mg)"),
    ]
    for ax, (col, label) in zip(axes.ravel(), items):
        n_vals = m[m["split"] == "train_normal"][col]
        a_vals = m[m["split"] == "test_anomaly"][col]
        ax.hist(n_vals, bins=12, alpha=0.65, label=f"Normal – train (n={len(n_vals)})", color="#4C78A8", edgecolor="white")
        ax.hist(a_vals, bins=12, alpha=0.65, label=f"Anomaly – test (n={len(a_vals)})", color="#E45756", edgecolor="white")
        ax.set_xlabel(label)
        ax.set_ylabel("Số bản ghi")
        ax.legend(fontsize=8)

    fig.suptitle("Hình 5. Phân bố điều kiện môi trường, tải xe và nhiễu cảm biến trong tập dữ liệu GĐ2", fontsize=11.2, fontweight="bold", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(os.path.join(FIG_DIR, "fig5_dataset_overview.png"))
    plt.close(fig)


def main():
    meta = pd.read_csv(os.path.join(HERE, "metadata.csv"))
    with open(os.path.join(HERE, "dataset_summary.json"), encoding="utf-8") as fh:
        summary = json.load(fh)

    fig1_modal_cable_check(summary)
    fig2_time_history_channels(meta)
    fig3_psd_damage_sensitivity(meta)
    fig4_transition_base_to_cut(meta)
    fig5_dataset_overview(meta)
    print(f"Da xuat 5 hinh chan doan vao: {FIG_DIR}")

    # Kiem tra nhanh kenh chet & thong ke
    print("\n--- Kiem tra 10 kenh tren toan bo tap BASE ---")
    for ch, val in summary["avg_std_m_s2_BASE"].items():
        status = "OK" if val > 0.005 else "CANH BAO THAP"
        print(f"  {ch:<14}: {val:.5f} m/s2 ({val / G * 1000:.2f} mg)  [{status}]")


if __name__ == "__main__":
    main()
