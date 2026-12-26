# -*- coding: utf-8 -*-
"""
Module loi tien xu ly tin hieu & trich xuat dac trung (Giai doan 3).

Dung chung 1 ham `extract_window_features(win_10ch, fs)` cho ca:
- Huan luyen & danh gia offline (Giai doan 4 - 5)
- Luong giam sat IoT thoi gian thuc (Giai doan 6)

Thu tu 10 kenh dau vao chuan (dong bo voi `02_SinhDuLieu_TimeHistory/sensor_layout.json`):
0: ax_T1_top     | 1: ax_T2_top
2: ay_main_1q    | 3: ay_main_mid   | 4: ay_main_3q
5: ax_T1_bear    | 6: ax_T2_bear    | 7: ax_A2_bear
8: at_cab_4030   | 9: at_cab_4020
"""
from __future__ import annotations

import numpy as np
from scipy.signal import butter, detrend, sosfiltfilt
from scipy.stats import kurtosis

EPS = 1e-12
DEFAULT_FS = 100.0
DEFAULT_NFFT = 16384

SENSOR_NAMES = [
    "ax_T1_top",
    "ax_T2_top",
    "ay_main_1q",
    "ay_main_mid",
    "ay_main_3q",
    "ax_T1_bear",
    "ax_T2_bear",
    "ax_A2_bear",
    "at_cab_4030",
    "at_cab_4020",
]
CH_IDX = {name: i for i, name in enumerate(SENSOR_NAMES)}

TIME_CHANNELS = [
    "ax_T1_top",
    "ax_T2_top",
    "ay_main_1q",
    "ay_main_mid",
    "ay_main_3q",
    "at_cab_4030",
]

ENERGY_LH_CHANNELS = [
    "ax_T1_top",
    "ax_T2_top",
    "ay_main_1q",
    "ay_main_mid",
    "ay_main_3q",
    "at_cab_4030",
    "at_cab_4020",
]

# Dai tan so tim dinh cac mode chinh cua cau va day vang
MODE_BANDS = {
    "f_m1": ("ay_main_mid", 0.20, 0.33),
    "f_m2": ("ay_main_1q", 0.33, 0.46),
    "f_m3": ("ay_main_mid", 0.55, 0.71),
    "f_m5": ("ay_main_mid", 0.80, 0.95),
    "f_m11": ("ay_main_mid", 1.48, 1.68),
}
CABLE_BAND = (0.55, 1.15)
CABLE_SPLIT_HZ = 0.875
CABLE_NOISE_FLOOR_BAND = (1.20, 2.50)

# Cache bo loc Butterworth SOS theo fs de tang toc khi goi lap lai
_SOS_CACHE: dict[tuple[float, float, float, int], np.ndarray] = {}


def _get_sos(fs: float, low_hz: float, high_hz: float, order: int = 4) -> np.ndarray:
    key = (float(fs), float(low_hz), float(high_hz), int(order))
    if key not in _SOS_CACHE:
        _SOS_CACHE[key] = butter(order, [low_hz, high_hz], btype="bandpass", fs=fs, output="sos")
    return _SOS_CACHE[key]


def preprocess_window(
    win_10ch: np.ndarray,
    fs: float = DEFAULT_FS,
    bp_low: float = 0.10,
    bp_high: float = 25.0,
    sp_low: float = 0.15,
    sp_high: float = 5.0,
    order: int = 4,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Tien xu ly 1 cua so tin hieu 10 kenh (shape: [n_samples, 10]).

    Buoc 1: Khu troi tuyen tinh (linear detrend) tung kenh.
    Buoc 2: Loc thong dai Butterworth SOS zero-phase:
            - `x_bp` (0.10 - 25.0 Hz): dung cho dac trung mien thoi gian & tan so.
            - `x_sp` (0.15 - 5.0 Hz): dai ket cau hep cho Spatial Ratio (han che nhieu MEMS o ax_T1_bear).
    """
    x = np.asarray(win_10ch, dtype=np.float64)
    if x.ndim != 2 or x.shape[1] != len(SENSOR_NAMES):
        raise ValueError(f"Expected shape (n_samples, {len(SENSOR_NAMES)}), got {x.shape}")

    x_dt = detrend(x, axis=0, type="linear")
    sos_bp = _get_sos(fs, bp_low, bp_high, order=order)
    sos_sp = _get_sos(fs, sp_low, sp_high, order=order)
    x_bp = sosfiltfilt(sos_bp, x_dt, axis=0)
    x_sp = sosfiltfilt(sos_sp, x_dt, axis=0)
    return x_bp, x_sp


def _peak_freq_parabolic(freqs: np.ndarray, mag_sq: np.ndarray, fmin: float, fmax: float) -> tuple[float, float]:
    """
    Tim dinh tan so (noi suy parabol tren log-pho) va gia tri bien do dinh trong [fmin, fmax].
    """
    mask = (freqs >= fmin) & (freqs <= fmax)
    idx_cand = np.where(mask)[0]
    if len(idx_cand) == 0:
        return 0.5 * (fmin + fmax), 0.0

    local_pos = int(np.argmax(mag_sq[idx_cand]))
    k = int(idx_cand[local_pos])
    peak_val = float(mag_sq[k])

    # Noi suy parabol tren 3 diem log-pho neu khong nam o bien mang
    if 0 < local_pos < len(idx_cand) - 1:
        y1 = float(np.log(max(mag_sq[k - 1], EPS)))
        y2 = float(np.log(max(mag_sq[k], EPS)))
        y3 = float(np.log(max(mag_sq[k + 1], EPS)))
        denom = (y1 - 2.0 * y2 + y3)
        if abs(denom) > 1e-12:
            delta = 0.5 * (y1 - y3) / denom
            delta = float(np.clip(delta, -0.5, 0.5))
            df = float(freqs[1] - freqs[0])
            f_peak = float(freqs[k] + delta * df)
            return f_peak, peak_val
    return float(freqs[k]), peak_val


def _spectral_centroid(freqs: np.ndarray, mag_sq: np.ndarray, fmin: float, fmax: float) -> float:
    mask = (freqs >= fmin) & (freqs <= fmax)
    p = mag_sq[mask]
    denom = float(np.sum(p))
    if denom <= EPS:
        return 0.5 * (fmin + fmax)
    return float(np.sum(freqs[mask] * p) / denom)


def _band_energy(freqs: np.ndarray, mag_sq: np.ndarray, fmin: float, fmax: float) -> float:
    mask = (freqs >= fmin) & (freqs <= fmax)
    return float(np.sum(mag_sq[mask]))


def _band_peak(freqs: np.ndarray, mag_sq: np.ndarray, fmin: float, fmax: float) -> float:
    mask = (freqs >= fmin) & (freqs <= fmax)
    if not np.any(mask):
        return 0.0
    return float(np.max(mag_sq[mask]))


def _band_median(freqs: np.ndarray, mag_sq: np.ndarray, fmin: float, fmax: float) -> float:
    mask = (freqs >= fmin) & (freqs <= fmax)
    if not np.any(mask):
        return EPS
    return float(max(np.median(mag_sq[mask]), EPS))


def get_feature_schema() -> list[dict]:
    """
    Danh sach tuong minh 60 dac trung (24 A + 22 B + 14 C) kem nhan phan loai (tags)
    de GD4 (huan luyen) va GD5 (ablation, phan tich do nhay) tai su dung nhat quan.
    """
    schema: list[dict] = []

    def add(name: str, group: str, uses_cable: bool, traffic_sensitive: bool, collinear_redundant: bool, desc: str):
        schema.append(
            dict(
                name=name,
                group=group,
                uses_cable=uses_cable,
                traffic_sensitive=traffic_sensitive,
                collinear_redundant=collinear_redundant,
                desc=desc,
            )
        )

    # --- Nhom A: Mien thoi gian (24 dac trung)
    for ch in TIME_CHANNELS:
        is_cab = ch.startswith("at_cab_")
        add(f"{ch}_rms", "time", is_cab, True, False, f"Gia toc hieu dung RMS kenh {ch} (0.1-25 Hz)")
        add(f"{ch}_peak", "time", is_cab, True, False, f"Gia toc dinh tuyet doi kenh {ch} (0.1-25 Hz)")
        add(f"{ch}_crest", "time", is_cab, True, False, f"He so dinh Crest Factor kenh {ch}")
        add(f"{ch}_kurt", "time", is_cab, True, False, f"Do nhon excess Kurtosis kenh {ch}")

    # --- Nhom B: Mien tan so (22 dac trung)
    add("f_m1", "freq", False, False, False, "Tan so dinh mode 1 uon dung doi xung (0.20-0.33 Hz)")
    add("f_m2", "freq", False, False, False, "Tan so dinh mode 2 uon dung phan xung (0.33-0.46 Hz)")
    add("f_m3", "freq", False, False, False, "Tan so dinh mode 3 uon dung doi xung (0.55-0.71 Hz)")
    add("f_m5", "freq", False, False, False, "Tan so dinh mode 5 uon dung doi xung (0.80-0.95 Hz)")
    add("f_m11", "freq", False, False, False, "Tan so dinh mode 11 uon dung doi xung (1.48-1.68 Hz)")

    add("f_cab_4030", "freq", True, False, False, "Tan so dinh dao dong ngang day 4030 (0.55-1.15 Hz)")
    add("f_cab_4020", "freq", True, False, False, "Tan so dinh dao dong ngang day 4020 (0.55-1.15 Hz)")
    add("f_cent_4030", "freq", True, False, False, "Trong tam pho dai 0.55-1.15 Hz day 4030")
    add("f_cent_4020", "freq", True, False, False, "Trong tam pho dai 0.55-1.15 Hz day 4020")
    add("eband_ratio_4030", "freq", True, False, False, "Log10 ty so nang luong E[0.55-0.875]/E[0.875-1.15] day 4030")
    add("snr_cab_4030_db", "freq", True, False, False, "Do noi dinh SNR (dB) day 4030 so voi nen 1.20-2.50 Hz")
    add("snr_cab_4020_db", "freq", True, False, False, "Do noi dinh SNR (dB) day 4020 so voi nen 1.20-2.50 Hz")

    for ch in ENERGY_LH_CHANNELS:
        is_cab = ch.startswith("at_cab_")
        add(f"e_lh_{ch}", "freq", is_cab, True if not is_cab else False, False,
            f"Log10 ty so nang luong thap/cao tan E[0.1-2.5]/E[2.5-25] kenh {ch}")

    add("f_ratio_m3_m1", "freq", False, False, False, "Ty so tan so khang nhiet f_m3 / f_m1")
    add("f_ratio_m5_m1", "freq", False, False, False, "Ty so tan so khang nhiet f_m5 / f_m1 (nhay D2_EI25)")
    add("f_ratio_m11_m1", "freq", False, False, False, "Ty so tan so khang nhiet f_m11 / f_m1 (nhay D2_EI25)")

    # --- Nhom C: Lien cam bien - Spatial Ratio (14 dac trung)
    add("log_rms_T2_T1", "spatial", False, False, False, "Log10 RMS(ax_T2_top) / RMS(ax_T1_top) tren dai 0.15-5 Hz")
    add("log_rms_mid_1q", "spatial", False, False, False, "Log10 RMS(ay_main_mid) / RMS(ay_main_1q) tren dai 0.15-5 Hz")
    add("log_rms_mid_3q", "spatial", False, False, False, "Log10 RMS(ay_main_mid) / RMS(ay_main_3q) tren dai 0.15-5 Hz")
    add("log_rms_3q_1q", "spatial", False, False, True, "Log10 RMS(ay_main_3q) / RMS(ay_main_1q) (du thua toan hoc)")
    add("log_rms_bT2_bT1", "spatial", False, False, False, "Log10 RMS(ax_T2_bear) / RMS(ax_T1_bear) tren dai 0.15-5 Hz")
    add("log_rms_cab_4030_4020", "spatial", True, False, False, "Log10 RMS(at_cab_4030) / RMS(at_cab_4020) tren dai 0.15-5 Hz")

    add("log_p_cab_4030_4020", "spatial", True, False, False, "Log10 nang luong pho 0.55-1.15 Hz day 4030 / 4020")
    add("f_ratio_cab", "spatial", True, False, False, "Ty so tan so doi xung f_cab_4030 / f_cab_4020 (khang nhiet)")
    add("f_diff_cab", "spatial", True, False, True, "Hieu tan so doi xung f_cab_4030 - f_cab_4020 (cong tuyen f_ratio_cab)")

    add("log_p_m1_mid_1q", "spatial", False, False, False, "Log10 dinh pho mode 1 giua ay_main_mid / ay_main_1q")
    add("log_p_m2_3q_1q", "spatial", False, False, False, "Log10 dinh pho mode 2 giua ay_main_3q / ay_main_1q")
    add("log_p_m3_mid_1q", "spatial", False, False, False, "Log10 dinh pho mode 3 giua ay_main_mid / ay_main_1q")
    add("log_p_m5_mid_avg", "spatial", False, False, False, "Log10 dinh pho mode 5 ay_main_mid / TB(1q, 3q)")
    add("log_p_m11_mid_avg", "spatial", False, False, False, "Log10 dinh pho mode 11 ay_main_mid / TB(1q, 3q)")

    return schema


FEATURE_SCHEMA = get_feature_schema()
FEATURE_NAMES = [f["name"] for f in FEATURE_SCHEMA]


def extract_window_features(
    win_10ch: np.ndarray,
    fs: float = DEFAULT_FS,
    nfft: int = DEFAULT_NFFT,
) -> dict[str, float]:
    """
    Ham trich xuat dac trung dung chung cho 1 cua so 10 kenh (mac dinh 30 s = 3000 mau @ 100 Hz).
    Tra ve dict gom dung 60 dac trung theo `FEATURE_NAMES`.
    """
    x_bp, x_sp = preprocess_window(win_10ch, fs=fs)
    n_samples = x_bp.shape[0]
    feats: dict[str, float] = {}

    # ------------------------------------------------------------ A. Mien thoi gian (24)
    for ch in TIME_CHANNELS:
        sig = x_bp[:, CH_IDX[ch]]
        rms = float(np.sqrt(np.mean(sig * sig)))
        peak = float(np.max(np.abs(sig)))
        crest = float(peak / max(rms, EPS))
        kurt = float(kurtosis(sig, fisher=True, bias=False)) if rms > EPS else 0.0
        feats[f"{ch}_rms"] = rms
        feats[f"{ch}_peak"] = peak
        feats[f"{ch}_crest"] = crest
        feats[f"{ch}_kurt"] = kurt

    # ------------------------------------------------------------ Pho Hann + zero-padding
    hann = np.hanning(n_samples)
    x_win = x_bp * hann[:, None]
    n_fft_use = max(nfft, 1 << int(np.ceil(np.log2(n_samples))))
    freqs = np.fft.rfftfreq(n_fft_use, d=1.0 / fs)
    spec = np.fft.rfft(x_win, n=n_fft_use, axis=0)
    mag_sq = (spec.real * spec.real + spec.imag * spec.imag)

    # ------------------------------------------------------------ B. Mien tan so (22)
    for fname, (ch, fmin, fmax) in MODE_BANDS.items():
        fp, _ = _peak_freq_parabolic(freqs, mag_sq[:, CH_IDX[ch]], fmin, fmax)
        feats[fname] = fp

    m4030 = mag_sq[:, CH_IDX["at_cab_4030"]]
    m4020 = mag_sq[:, CH_IDX["at_cab_4020"]]
    f_4030, p_peak_4030 = _peak_freq_parabolic(freqs, m4030, CABLE_BAND[0], CABLE_BAND[1])
    f_4020, p_peak_4020 = _peak_freq_parabolic(freqs, m4020, CABLE_BAND[0], CABLE_BAND[1])

    feats["f_cab_4030"] = f_4030
    feats["f_cab_4020"] = f_4020
    feats["f_cent_4030"] = _spectral_centroid(freqs, m4030, CABLE_BAND[0], CABLE_BAND[1])
    feats["f_cent_4020"] = _spectral_centroid(freqs, m4020, CABLE_BAND[0], CABLE_BAND[1])

    e_lo_4030 = _band_energy(freqs, m4030, CABLE_BAND[0], CABLE_SPLIT_HZ)
    e_hi_4030 = _band_energy(freqs, m4030, CABLE_SPLIT_HZ, CABLE_BAND[1])
    feats["eband_ratio_4030"] = float(np.log10((e_lo_4030 + EPS) / (e_hi_4030 + EPS)))

    flr_4030 = _band_median(freqs, m4030, CABLE_NOISE_FLOOR_BAND[0], CABLE_NOISE_FLOOR_BAND[1])
    flr_4020 = _band_median(freqs, m4020, CABLE_NOISE_FLOOR_BAND[0], CABLE_NOISE_FLOOR_BAND[1])
    feats["snr_cab_4030_db"] = float(10.0 * np.log10((p_peak_4030 + EPS) / (flr_4030 + EPS)))
    feats["snr_cab_4020_db"] = float(10.0 * np.log10((p_peak_4020 + EPS) / (flr_4020 + EPS)))

    for ch in ENERGY_LH_CHANNELS:
        ms = mag_sq[:, CH_IDX[ch]]
        e_l = _band_energy(freqs, ms, 0.10, 2.50)
        e_h = _band_energy(freqs, ms, 2.50, 25.0)
        feats[f"e_lh_{ch}"] = float(np.log10((e_l + EPS) / (e_h + EPS)))

    f_m1_safe = max(feats["f_m1"], EPS)
    feats["f_ratio_m3_m1"] = float(feats["f_m3"] / f_m1_safe)
    feats["f_ratio_m5_m1"] = float(feats["f_m5"] / f_m1_safe)
    feats["f_ratio_m11_m1"] = float(feats["f_m11"] / f_m1_safe)

    # ------------------------------------------------------------ C. Lien cam bien - Spatial Ratio (14)
    rms_sp = {name: float(np.sqrt(np.mean(x_sp[:, idx] ** 2))) for name, idx in CH_IDX.items()}

    feats["log_rms_T2_T1"] = float(np.log10((rms_sp["ax_T2_top"] + EPS) / (rms_sp["ax_T1_top"] + EPS)))
    feats["log_rms_mid_1q"] = float(np.log10((rms_sp["ay_main_mid"] + EPS) / (rms_sp["ay_main_1q"] + EPS)))
    feats["log_rms_mid_3q"] = float(np.log10((rms_sp["ay_main_mid"] + EPS) / (rms_sp["ay_main_3q"] + EPS)))
    feats["log_rms_3q_1q"] = float(np.log10((rms_sp["ay_main_3q"] + EPS) / (rms_sp["ay_main_1q"] + EPS)))
    feats["log_rms_bT2_bT1"] = float(np.log10((rms_sp["ax_T2_bear"] + EPS) / (rms_sp["ax_T1_bear"] + EPS)))
    feats["log_rms_cab_4030_4020"] = float(np.log10((rms_sp["at_cab_4030"] + EPS) / (rms_sp["at_cab_4020"] + EPS)))

    e_cab_4030 = _band_energy(freqs, m4030, CABLE_BAND[0], CABLE_BAND[1])
    e_cab_4020 = _band_energy(freqs, m4020, CABLE_BAND[0], CABLE_BAND[1])
    feats["log_p_cab_4030_4020"] = float(np.log10((e_cab_4030 + EPS) / (e_cab_4020 + EPS)))
    feats["f_ratio_cab"] = float(f_4030 / max(f_4020, EPS))
    feats["f_diff_cab"] = float(f_4030 - f_4020)

    ms_1q = mag_sq[:, CH_IDX["ay_main_1q"]]
    ms_mid = mag_sq[:, CH_IDX["ay_main_mid"]]
    ms_3q = mag_sq[:, CH_IDX["ay_main_3q"]]

    p1_mid = _band_peak(freqs, ms_mid, 0.20, 0.33)
    p1_1q = _band_peak(freqs, ms_1q, 0.20, 0.33)
    feats["log_p_m1_mid_1q"] = float(np.log10((p1_mid + EPS) / (p1_1q + EPS)))

    p2_3q = _band_peak(freqs, ms_3q, 0.33, 0.46)
    p2_1q = _band_peak(freqs, ms_1q, 0.33, 0.46)
    feats["log_p_m2_3q_1q"] = float(np.log10((p2_3q + EPS) / (p2_1q + EPS)))

    p3_mid = _band_peak(freqs, ms_mid, 0.55, 0.71)
    p3_1q = _band_peak(freqs, ms_1q, 0.55, 0.71)
    feats["log_p_m3_mid_1q"] = float(np.log10((p3_mid + EPS) / (p3_1q + EPS)))

    p5_mid = _band_peak(freqs, ms_mid, 0.80, 0.95)
    p5_avg = 0.5 * (_band_peak(freqs, ms_1q, 0.80, 0.95) + _band_peak(freqs, ms_3q, 0.80, 0.95))
    feats["log_p_m5_mid_avg"] = float(np.log10((p5_mid + EPS) / (p5_avg + EPS)))

    p11_mid = _band_peak(freqs, ms_mid, 1.48, 1.68)
    p11_avg = 0.5 * (_band_peak(freqs, ms_1q, 1.48, 1.68) + _band_peak(freqs, ms_3q, 1.48, 1.68))
    feats["log_p_m11_mid_avg"] = float(np.log10((p11_mid + EPS) / (p11_avg + EPS)))

    return feats
