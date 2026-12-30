# -*- coding: utf-8 -*-
"""
Trich xuat dac trung cua so 30s truc tiep tu `dataset độc lập/wtg3_accelerometer_raw.zip`
theo dung tien xu ly cua Giai doan 3 (linear detrend + Butterworth SOS zero-phase).

Doc streaming truc tiep tu file ZIP (khong giai nen CSV 1 GB ra o dia),
giam mau anti-aliasing he so 10 (tu ~889 Hz -> ~88.9 Hz), chia cua so 30s khong chong lan
va gan nhan thoi gian dong bo voi `field_features.csv` va `wtg3_10min_features.csv`.
"""
from __future__ import annotations

import json
import os
import time
import zipfile
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
from scipy.signal import butter, decimate, detrend, sosfiltfilt
from scipy.stats import kurtosis

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DATA_DIR = os.path.join(ROOT, "dataset độc lập")
OUT_DIR = os.path.join(HERE, "results")

ZIP_PATH = os.path.join(DATA_DIR, "wtg3_accelerometer_raw.zip")
TIMES_PATH = os.path.join(DATA_DIR, "recording_times.json")
FIELD_FEAT_PATH = os.path.join(DATA_DIR, "field_features.csv")

DECIM_FACTOR = 10
WIN_S = 30.0
EPS = 1e-12
G_TO_MS2 = 9.80665

F1_BAND = (0.16, 0.28)
F2_BAND = (1.50, 1.90)
LOW_BAND = (0.10, 2.00)
HIGH_BAND = (2.00, 25.00)

_SOS_CACHE: dict[tuple[float, float, float, int], np.ndarray] = {}


def _get_sos(fs: float, low_hz: float, high_hz: float, order: int = 4) -> np.ndarray:
    key = (round(float(fs), 4), float(low_hz), float(high_hz), int(order))
    if key not in _SOS_CACHE:
        _SOS_CACHE[key] = butter(order, [low_hz, high_hz], btype="bandpass", fs=fs, output="sos")
    return _SOS_CACHE[key]


def _peak_freq_parabolic(freqs: np.ndarray, psd: np.ndarray, fmin: float, fmax: float) -> float:
    mask = (freqs >= fmin) & (freqs <= fmax)
    idx = np.where(mask)[0]
    if len(idx) == 0:
        return 0.5 * (fmin + fmax)
    k = int(idx[int(np.argmax(psd[idx]))])
    if 0 < k < len(freqs) - 1:
        y1 = np.log(max(psd[k - 1], EPS))
        y2 = np.log(max(psd[k], EPS))
        y3 = np.log(max(psd[k + 1], EPS))
        denom = y1 - 2.0 * y2 + y3
        if abs(denom) > EPS:
            delta = 0.5 * (y1 - y3) / denom
            delta = float(np.clip(delta, -0.5, 0.5))
            df = float(freqs[1] - freqs[0])
            return float(freqs[k] + delta * df)
    return float(freqs[k])


def _extract_one_window(seg_g: np.ndarray, fs_dec: float) -> dict[str, float]:
    """Trich xuat 18 dac trung vat ly cho 1 cua so 30s (x, y, z don vi g)."""
    # Goc nghieng tinh tu trung binh trong truong truoc khi detrend
    ax_m, ay_m, az_m = np.mean(seg_g, axis=0)
    horiz = float(np.sqrt(ax_m * ax_m + ay_m * ay_m))
    tilt_deg = float(np.degrees(np.arctan2(horiz, max(abs(az_m), 1e-6))))

    # Chuyen sang m/s^2 va tien xu ly giong GD3
    seg_ms2 = seg_g * G_TO_MS2
    x_dt = detrend(seg_ms2, axis=0, type="linear")
    sos_bp = _get_sos(fs_dec, 0.10, 25.0, order=4)
    sos_sp = _get_sos(fs_dec, 0.15, 5.0, order=4)
    x_bp = sosfiltfilt(sos_bp, x_dt, axis=0)
    x_sp = sosfiltfilt(sos_sp, x_dt, axis=0)

    out: dict[str, float] = {}
    rms_bp = {}
    for ch_i, cname in enumerate(("x", "y", "z")):
        sig = x_bp[:, ch_i]
        r = float(np.sqrt(np.mean(sig * sig)))
        p = float(np.max(np.abs(sig)))
        rms_bp[cname] = r
        out[f"{cname}_rms"] = r
        if cname in ("x", "y"):
            out[f"{cname}_peak"] = p
            out[f"{cname}_crest"] = float(p / max(r, EPS))
            out[f"{cname}_kurt"] = float(kurtosis(sig, fisher=True, bias=False))

    # Dac trung mien tan so tu FFT (cua so Hann + zero padding)
    n = x_bp.shape[0]
    nfft = 8192
    hann = np.hanning(n)
    norm = fs_dec * float(np.sum(hann * hann))
    freqs = np.fft.rfftfreq(nfft, d=1.0 / fs_dec)
    psd_list = []
    low_m = (freqs >= LOW_BAND[0]) & (freqs <= LOW_BAND[1])
    high_m = (freqs >= HIGH_BAND[0]) & (freqs <= HIGH_BAND[1])

    for ch_i, cname in enumerate(("x", "y", "z")):
        spec = np.fft.rfft(x_bp[:, ch_i] * hann, n=nfft)
        psd = (np.abs(spec) ** 2) / max(norm, EPS)
        psd_list.append(psd)
        e_low = float(np.sum(psd[low_m]))
        e_high = float(np.sum(psd[high_m]))
        out[f"e_lh_{cname}"] = float(np.log10(max(e_low, EPS) / max(e_high, EPS)))

    psd_xy = psd_list[0] + psd_list[1]
    f1 = _peak_freq_parabolic(freqs, psd_xy, F1_BAND[0], F1_BAND[1])
    f2 = _peak_freq_parabolic(freqs, psd_xy, F2_BAND[0], F2_BAND[1])
    out["f1_hz"] = f1
    out["f2_hz"] = f2
    out["f_ratio_21"] = float(f2 / max(f1, EPS))

    # Dac trung ty so khong gian (dai hep 0.15-5.0 Hz giong GD3)
    rx = float(np.sqrt(np.mean(x_sp[:, 0] ** 2)))
    ry = float(np.sqrt(np.mean(x_sp[:, 1] ** 2)))
    rz = float(np.sqrt(np.mean(x_sp[:, 2] ** 2)))
    rxy = float(np.sqrt(rx * rx + ry * ry))
    out["log_rms_yx"] = float(np.log10(max(ry, EPS) / max(rx, EPS)))
    out["log_rms_zxy"] = float(np.log10(max(rz, EPS) / max(rxy, EPS)))
    out["tilt_deg"] = tilt_deg
    return out


def _assign_split(ts: datetime, bin_map: dict[str, tuple[str, float, float]]) -> tuple[str, int, float, float]:
    """
    Gan phan vung thoi gian khong giao nhau (zero-overlap):
    - 04:30 -> 07:39 : field_install_shock (bat thuong thuc te luc lap dat/va dap)
    - 07:40 -> 09:20 : field_parked        (che do dung may, rotor_rpm < 1.0)
    - 09:30 -> 15:59 : train_normal        (van hanh binh thuong, dau ngay calib)
    - 16:00 -> 17:39 : val_normal          (hieu chinh nguong tau & early stop AE)
    - 17:40 -> 00:09 : test_normal_holdout (kiem thu FAR doc lap cuoi ngay)
    - >= 00:10       : tail_no_scada       (khong co SCADA, loai khoi danh gia)
    """
    b_floor = ts.replace(minute=(ts.minute // 10) * 10, second=0, microsecond=0)
    b_key = b_floor.strftime("%Y-%m-%d %H:%M:%S")

    if ts < datetime(2025, 7, 16, 7, 39, 0):
        return "field_install_shock", 1, np.nan, np.nan
    if ts >= datetime(2025, 7, 17, 0, 10, 0):
        return "tail_no_scada", -1, np.nan, np.nan

    if b_key in bin_map:
        orig_split, wind_ms, rotor_rpm = bin_map[b_key]
        if rotor_rpm < 1.0:
            return "field_parked", 1, wind_ms, rotor_rpm
        if orig_split == "holdout":
            return "test_normal_holdout", 0, wind_ms, rotor_rpm
        if ts < datetime(2025, 7, 16, 16, 0, 0):
            return "train_normal", 0, wind_ms, rotor_rpm
        return "val_normal", 0, wind_ms, rotor_rpm

    # Cac cua so chuyen tiep sat moc 07:39-07:40
    return "exclude_gap", -1, np.nan, np.nan


def main() -> None:
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)

    with open(TIMES_PATH, "r", encoding="utf-8") as fh:
        end_times = json.load(fh)["end_time"]

    ff = pd.read_csv(FIELD_FEAT_PATH)
    bin_map = {
        str(row["dt"]): (str(row["split"]), float(row["wind_ms"]), float(row["rotor_rpm"]))
        for _, row in ff.iterrows()
    }

    rows: list[dict] = []
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        for info in zf.infolist():
            fname = info.filename
            if not fname.lower().endswith(".csv"):
                continue
            ts_str = fname.replace("accel_", "").replace(".csv", "")
            t_start = datetime.strptime(ts_str, "%Y%m%d_%H%M%S")
            t_end = datetime.strptime(end_times[fname], "%Y-%m-%d %H:%M:%S")
            dur_s = (t_end - t_start).total_seconds()
            if dur_s < 60.0:
                print(f"  Skip short file {fname} ({dur_s:.0f}s)")
                continue

            tf0 = time.time()
            with zf.open(fname) as fh:
                df_raw = pd.read_csv(
                    fh,
                    usecols=[0, 1, 2],
                    names=["x", "y", "z"],
                    header=0,
                    on_bad_lines="skip",
                    dtype=str,
                )
            for c in ("x", "y", "z"):
                df_raw[c] = pd.to_numeric(df_raw[c], errors="coerce")
            df_raw = df_raw.dropna()
            arr = df_raw[["x", "y", "z"]].to_numpy(dtype=np.float64)
            n_raw = arr.shape[0]
            fs_raw = n_raw / dur_s

            # Giam mau anti-aliasing he so 10 (tu ~889 Hz -> ~88.9 Hz)
            arr_dec = decimate(arr, DECIM_FACTOR, axis=0, ftype="fir", zero_phase=True)
            fs_dec = fs_raw / DECIM_FACTOR
            win_len = int(round(WIN_S * fs_dec))
            n_wins = arr_dec.shape[0] // win_len

            kept = 0
            for wi in range(n_wins):
                s_idx = wi * win_len
                seg = arr_dec[s_idx : s_idx + win_len]
                w_start = t_start + timedelta(seconds=(s_idx / fs_dec))
                w_mid = w_start + timedelta(seconds=0.5 * WIN_S)
                split_name, label, wind_ms, rotor_rpm = _assign_split(w_mid, bin_map)
                if split_name in ("tail_no_scada", "exclude_gap"):
                    continue

                feats = _extract_one_window(seg, fs_dec)
                rec = {
                    "filename": fname,
                    "win_idx": wi,
                    "t_start": w_start.strftime("%Y-%m-%d %H:%M:%S"),
                    "split": split_name,
                    "label": label,
                    "wind_ms": wind_ms,
                    "rotor_rpm": rotor_rpm,
                    "fs_dec_hz": round(fs_dec, 4),
                }
                rec.update(feats)
                rows.append(rec)
                kept += 1
            print(f"  {fname:26s} | n_raw={n_raw:7d} | fs={fs_raw:6.2f}->{fs_dec:5.2f} Hz | kept={kept:3d} wins | {time.time()-tf0:.2f}s")

    df_out = pd.DataFrame(rows)
    out_csv = os.path.join(OUT_DIR, "wtg3_raw_windows_30s.csv")
    df_out.to_csv(out_csv, index=False)

    print(f"\n=== HOAN TAT TRICH XUAT WTG3 30s ===")
    print(f"Total windows: {len(df_out)} | NaN in features: {int(df_out.iloc[:, 8:].isna().sum().sum())}")
    print(df_out["split"].value_counts().to_string())
    print(f"Saved: {out_csv} ({time.time()-t0:.2f}s)")


if __name__ == "__main__":
    main()
