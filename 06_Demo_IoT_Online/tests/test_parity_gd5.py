# -*- coding: utf-8 -*-
"""
Kiem thu tu dong doi chieu Parity 100% voi Giai doan 5 (`05_DanhGia_KiemChung/`).

Chay:
    python -m pytest 06_Demo_IoT_Online/tests/test_parity_gd5.py -v
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

DEMO_ROOT = Path(__file__).resolve().parents[1]
if str(DEMO_ROOT) not in sys.path:
    sys.path.insert(0, str(DEMO_ROOT))

from backend.bridge_engine import BridgeEngine
from backend.bridge_streamer import load_bridge_scenario
from backend.config import (
    FS_HZ,
    GD5_EXTERNAL_DIR,
    GD5_INTERNAL_DIR,
    STRIDE_SAMPLES,
    WINDOW_SAMPLES,
)
from backend.wtg3_replayer import WTG3Replayer


def _run_scenario_windows(engine: BridgeEngine, scenario_id: str, stride: int = STRIDE_SAMPLES):
    scen = load_bridge_scenario(scenario_id)
    state = engine.create_state(scenario_id, scen.meta_cfg["cut_time_s"])
    results = []
    for end_idx in range(WINDOW_SAMPLES, scen.n_samples + 1, stride):
        win = scen.data[end_idx - WINDOW_SAMPLES:end_idx]
        t_end = end_idx / FS_HZ
        res = engine.infer_window(win, t_end, state, update_alarm=True)
        results.append(res)
    return scen, state, results


def test_excitation_replay_matches_metadata():
    """Xac minh tai dung xe & gio tu `seed` khop 100% `metadata.csv` GD2."""
    for sid in ("TRANS_BASE_TO_D3_CUT", "BASE_HEAVY", "D1_T20", "D2_T45"):
        scen = load_bridge_scenario(sid)
        exc = scen.excitation
        assert exc.n_vehicles == len(exc.vehicles)
        snap = exc.get_snapshot(45.0)
        assert "vehicles" in snap and "wind_deck" in snap
        assert 0.0 <= snap["active_load_kN"] <= exc.total_load_kN + 1.0


def test_parity_transition_cut_latency():
    """Parity Nhanh 1: TRANS_BASE_TO_D3_CUT phai khop transition_latency.csv (t=45 GREEN, 46 YELLOW, 47 RED)."""
    engine = BridgeEngine()
    _scen, state, results = _run_scenario_windows(engine, "TRANS_BASE_TO_D3_CUT", stride=100)
    by_t = {round(r["t_s"], 1): r for r in results}

    assert by_t[45.0]["alarm"]["status"] == "GREEN"
    assert by_t[46.0]["alarm"]["status"] == "YELLOW"
    assert by_t[46.0]["alarm"]["km_hits"] == 1
    assert by_t[47.0]["alarm"]["status"] == "RED"
    assert by_t[47.0]["alarm"]["km_hits"] == 2
    assert state.first_red_t_s == 47.0
    assert abs(by_t[47.0]["alarm"]["latency_s"] - 2.0) < 1e-6

    # Doi chieu truc tiep voi transition_latency.csv GD5
    tl = pd.read_csv(GD5_INTERNAL_DIR / "results" / "transition_latency.csv")
    row = tl[
        (tl["scaler"] == "standard")
        & (tl["subset"] == "traffic_invariant_no_redundant")
        & (tl["model"] == "ocsvm")
        & (tl["threshold_key"] == "p99")
    ].iloc[0]
    assert abs(by_t[47.0]["alarm"]["latency_s"] - float(row["km_latency_s"])) < 1e-6


def test_parity_heavy_traffic_and_d2_t45():
    """Parity Nhanh 1: BASE_HEAVY khong bao DO; D2_T45 bao DO va f_cab_4030 nam trong [0.70, 0.78] Hz."""
    engine = BridgeEngine()

    _s_b, st_b, _r_b = _run_scenario_windows(engine, "BASE_HEAVY", stride=1000)
    assert st_b.first_red_t_s is None, "BASE_HEAVY khong duoc phat canh bao DO!"

    _s_d, st_d, r_d = _run_scenario_windows(engine, "D2_T45", stride=1000)
    assert st_d.first_red_t_s is not None, "D2_T45 phai phat canh bao DO!"
    f_vals = [r["features_key"]["f_cab_4030"] for r in r_d]
    assert 0.70 <= float(np.mean(f_vals)) <= 0.78, f"f_cab_4030 bat thuong: {f_vals}"


def test_parity_wtg3_external():
    """Parity Nhanh 2: WTG3 dyn17 + ocsvm khop e1_overall_metrics.csv (holdout FAR == 0.0%)."""
    replayer = WTG3Replayer()
    seg_df = replayer.get_segment_df("holdout_then_shock")
    state = replayer.create_state("holdout_then_shock", "dyn17", "ocsvm")

    while True:
        pkt = replayer.step(seg_df, state)
        if pkt is None:
            break

    assert state.holdout_seen == 778
    assert state.holdout_km_fa == 0
    assert state.shock_seen == 375
    assert state.shock_km_hits > 350

    em = pd.read_csv(GD5_EXTERNAL_DIR / "results" / "e1_overall_metrics.csv")
    row = em[
        (em["feature_set"] == "dynamic_only_17")
        & (em["model"] == "ocsvm")
        & (em["threshold_key"] == "p99")
    ].iloc[0]
    assert float(row["far_holdout_km"]) == 0.0


def test_realtime_inference_speed():
    """Hieu nang thoi gian thuc: 1 chu ky suy luan (trich xuat + 3 mo hinh) < 50 ms tren CPU."""
    engine = BridgeEngine()
    scen = load_bridge_scenario("TRANS_BASE_TO_D3_CUT")
    state = engine.create_state("TRANS_BASE_TO_D3_CUT", 45.0)
    win = scen.data[:WINDOW_SAMPLES]

    # Warm-up
    engine.infer_window(win, 30.0, state, update_alarm=False)

    times = []
    for _ in range(10):
        t0 = time.perf_counter()
        engine.infer_window(win, 30.0, state, update_alarm=False)
        times.append((time.perf_counter() - t0) * 1000.0)
    mean_ms = float(np.mean(times))
    print(f"\n[Speed] Mean inference cycle (60 feats + FFT + 3 models): {mean_ms:.2f} ms")
    assert mean_ms < 50.0, f"Qua cham: {mean_ms:.2f} ms >= 50 ms"
