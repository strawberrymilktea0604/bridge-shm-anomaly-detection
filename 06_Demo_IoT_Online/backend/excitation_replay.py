# -*- coding: utf-8 -*-
"""
Tai dung chinh xac 100% quy dao xe tai & tin hieu gio tu `seed` goc cua FEM GD2
(`02_SinhDuLieu_TimeHistory/generate_dataset.py` & `metadata.csv`).

Khong thay doi bat ky gia tri gia toc hay diem so AI nao — dam bao 100% Parity GD5
dong thoi giup Dashboard ve xe chay & gio thoi dong bo vat ly voi song gia toc.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy.signal import butter, filtfilt

from .config import BRIDGE_LENGTH_M, BURN_IN_S, FS_HZ, METADATA_CSV


@dataclass
class VehicleDef:
    veh_id: int
    n_axles: int
    weight_kN: float
    speed_ms: float
    direction: int       # +1 (trai -> phai) hoac -1 (phai -> trai)
    t_start_all: float   # moc khoi hanh trong he thoi gian t_all (gom burn_in 10 s)
    length_m: float      # khoang cach truc dau - cuoi


@dataclass
class ScenarioExcitation:
    scenario_id: str
    rel_csv: str
    seed: int
    temp_C: float
    wind_rms_kN_m: float
    total_load_kN: float
    n_vehicles: int
    f1_4030_true_hz: float
    vehicles: list[VehicleDef]
    wind_deck_t: np.ndarray   # (n_saved,) he so luc gio tren dam (kN/m quy doi)
    wind_T1_t: np.ndarray     # (n_saved,) gio ngang tren thap T1 (kN/m)
    wind_T2_t: np.ndarray     # (n_saved,) gio ngang tren thap T2 (kN/m)
    fs_hz: float = FS_HZ

    def get_snapshot(self, t_s: float) -> dict[str, Any]:
        """Lay vi tri chinh xac cac xe tren cau (0..540 m) & cuong do gio tai t_s."""
        t_all = t_s + BURN_IN_S
        active_vehicles: list[dict[str, Any]] = []
        active_load = 0.0

        for v in self.vehicles:
            dist = v.speed_ms * (t_all - v.t_start_all)
            if v.direction > 0:
                x_front = dist
                x_rear = dist - v.length_m
            else:
                x_front = BRIDGE_LENGTH_M - dist
                x_rear = x_front + v.length_m

            x_min = min(x_front, x_rear)
            x_max = max(x_front, x_rear)
            if x_max >= 0.0 and x_min <= BRIDGE_LENGTH_M:
                x_center = float(np.clip(0.5 * (x_min + x_max), 0.0, BRIDGE_LENGTH_M))
                active_vehicles.append({
                    "id": v.veh_id,
                    "x_m": round(x_center, 2),
                    "dir": v.direction,
                    "speed_kmh": round(v.speed_ms * 3.6, 1),
                    "weight_kN": round(v.weight_kN, 0),
                    "n_axles": v.n_axles,
                    "length_m": round(v.length_m, 1),
                })
                active_load += v.weight_kN

        idx = int(np.clip(round(t_s * self.fs_hz), 0, len(self.wind_deck_t) - 1))
        return {
            "vehicles": active_vehicles,
            "n_active": len(active_vehicles),
            "active_load_kN": round(active_load, 1),
            "wind_deck": round(float(self.wind_deck_t[idx]), 3),
            "wind_t1": round(float(self.wind_T1_t[idx]), 3),
            "wind_t2": round(float(self.wind_T2_t[idx]), 3),
            "wind_rms_kN_m": round(self.wind_rms_kN_m, 3),
            "temp_C": round(self.temp_C, 1),
        }


def _lowpass_noise(rng: np.random.Generator, n_steps: int, fs: float, cutoff_hz: float, rms_target: float) -> np.ndarray:
    raw = rng.standard_normal(n_steps)
    b, a = butter(3, cutoff_hz / (0.5 * fs), btype="low")
    sig = filtfilt(b, a, raw)
    std = float(np.std(sig))
    if std > 1e-12:
        sig = sig * (rms_target / std)
    return sig


def load_metadata_row(rel_csv: str) -> dict[str, Any]:
    df = pd.read_csv(METADATA_CSV)
    row = df[df["filename"] == rel_csv]
    if row.empty:
        raise FileNotFoundError(f"Khong tim thay '{rel_csv}' trong {METADATA_CSV}")
    return row.iloc[0].to_dict()


def reconstruct_excitation(scenario_id: str, rel_csv: str, duration_s: float = 90.0) -> ScenarioExcitation:
    """
    Giai ma dung thu tu goi RNG trong `generate_dataset.py` de tai dung
    chinh xac cac xe tai & tin hieu gio cho `rel_csv`.
    """
    meta = load_metadata_row(rel_csv)
    seed = int(meta["seed"])
    is_transition = (str(meta["split"]) == "demo_transition")

    fs = FS_HZ
    dt = 1.0 / fs
    n_burn = int(round(BURN_IN_S / dt))
    n_saved = int(round(duration_s * fs))
    t_all = np.arange(0.0, BURN_IN_S + duration_s, dt)
    n_steps = len(t_all)

    rng = np.random.default_rng(seed)
    v_range = (10.0, 25.0)
    tower_wind_corr = 0.70

    if is_transition:
        temp_C = 25.0
        n_veh = 5
        wind_rms = 1.2
    else:
        # Khop thu tu RNG cua `simulate_one` trong generate_dataset.py
        temp_C = float(rng.uniform(-10.0, 40.0))
        _noise_mg = float(rng.uniform(0.5, 2.0))
        _drift_mg = float(rng.uniform(0.2, 1.2))
        n_veh = int(rng.integers(2, 7))
        wind_rms = float(rng.uniform(0.6, 2.2))

    # --- 1) Tai dung danh sach xe tai dung thu tu RNG cua `build_excitation`
    vehicles: list[VehicleDef] = []
    total_load = 0.0
    for vid in range(1, n_veh + 1):
        v = float(rng.uniform(*v_range))
        direction = int(rng.choice([-1, 1]))
        if rng.random() < 0.7:
            scale = float(rng.uniform(0.65, 1.35))
            axles = [(35.0 * scale, 0.0), (145.0 * scale, 4.3), (145.0 * scale, 8.6)]
        else:
            scale = float(rng.uniform(0.75, 1.45))
            axles = [(110.0 * scale, 0.0), (110.0 * scale, 1.2 + float(rng.uniform(0.0, 2.5)))]

        span = max(o for _, o in axles)
        weight = sum(w for w, _ in axles)
        total_load += weight
        t_start_all = float(rng.uniform(-span / v, max(1.0, t_all[-1] - 0.3 * BRIDGE_LENGTH_M / v)))
        # Tieu thu 3 bien ngau nhien ripple de giu dong bo RNG voi phan gio phia sau
        _f_rip = float(rng.uniform(1.5, 4.5))
        _phi_rip = float(rng.uniform(0.0, 2.0 * math.pi))
        _amp_rip = float(rng.uniform(0.04, 0.12))

        vehicles.append(VehicleDef(
            veh_id=vid,
            n_axles=len(axles),
            weight_kN=weight,
            speed_ms=v,
            direction=direction,
            t_start_all=t_start_all,
            length_m=span,
        ))

    # --- 2) Tai dung tin hieu gio tren dam & 2 thap dung thu tu RNG
    # Trong generate_dataset.py: deck dx=6.0 -> rms_target = wind_rms * dx * 3.0; ta quy doi ve kN/m
    w_signals = [_lowpass_noise(rng, n_steps, fs, cutoff_hz=3.5, rms_target=wind_rms) for _ in range(6)]
    wind_deck_all = (
        0.55 * w_signals[0] + 0.45 * w_signals[1] + 0.35 * w_signals[2]
    )

    tw_common = _lowpass_noise(rng, n_steps, fs, cutoff_hz=2.2, rms_target=wind_rms * 0.9)
    w_loc = math.sqrt(max(0.0, 1.0 - tower_wind_corr * tower_wind_corr))
    tw_local_1 = _lowpass_noise(rng, n_steps, fs, cutoff_hz=2.2, rms_target=wind_rms * 0.9)
    tw_local_2 = _lowpass_noise(rng, n_steps, fs, cutoff_hz=2.2, rms_target=wind_rms * 0.9)
    tw1_all = tower_wind_corr * tw_common + w_loc * tw_local_1
    tw2_all = tower_wind_corr * tw_common + w_loc * tw_local_2

    end_idx = min(n_steps, n_burn + n_saved)
    return ScenarioExcitation(
        scenario_id=scenario_id,
        rel_csv=rel_csv,
        seed=seed,
        temp_C=round(temp_C, 2),
        wind_rms_kN_m=round(wind_rms, 3),
        total_load_kN=round(total_load, 1),
        n_vehicles=n_veh,
        f1_4030_true_hz=float(meta["f1_4030_Hz"]),
        vehicles=vehicles,
        wind_deck_t=wind_deck_all[n_burn:end_idx],
        wind_T1_t=tw1_all[n_burn:end_idx],
        wind_T2_t=tw2_all[n_burn:end_idx],
        fs_hz=fs,
    )
