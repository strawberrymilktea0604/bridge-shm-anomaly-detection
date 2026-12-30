# -*- coding: utf-8 -*-
"""
Bo phat lai du lieu MEMS thuc dia WTG3 (Nhanh 2 GD5).

Doc truc tiep `e1_window_scores.csv` + `wtg3_raw_windows_30s.csv` tu thu muc
`05_DanhGia_KiemChung/02_External_Independent_Validation/results/`
(khong phu thuoc tep `wtg3_accelerometer_raw.zip` 195 MB).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from .config import (
    DEFAULT_WTG3_FEATURE_SET,
    DEFAULT_WTG3_MODEL,
    DEFAULT_WTG3_SEGMENT,
    WTG3_RAW_WINDOWS_CSV,
    WTG3_SCORES_CSV,
    WTG3_SEGMENTS,
)
from calibration import StreamAlarmFilter


@dataclass
class WTG3SessionState:
    segment_id: str = DEFAULT_WTG3_SEGMENT
    feature_set: str = DEFAULT_WTG3_FEATURE_SET
    model: str = DEFAULT_WTG3_MODEL
    idx: int = 0
    prev_filename: str | None = None
    alarm_filter: StreamAlarmFilter = field(default_factory=lambda: StreamAlarmFilter(k=2, m=3))
    holdout_seen: int = 0
    holdout_km_fa: int = 0
    shock_seen: int = 0
    shock_km_hits: int = 0
    parked_seen: int = 0
    parked_km_hits: int = 0
    last_status: str = "GREEN"


class WTG3Replayer:
    """Quan ly nap & phat lai tung cua so 30 s tu ket qua kiem chung thuc dia GD5."""

    def __init__(self) -> None:
        scores_df = pd.read_csv(WTG3_SCORES_CSV)
        raw_df = pd.read_csv(WTG3_RAW_WINDOWS_CSV)[["filename", "win_idx", "x_rms", "y_rms", "f1_hz"]]
        merged = scores_df.merge(raw_df, on=["filename", "win_idx"], how="left")
        # Sap xep dung thu tu thoi gian thuc dia
        merged = merged.sort_values(["t_start", "filename", "win_idx"]).reset_index(drop=True)
        self.df = merged

    def get_segment_df(self, segment_id: str) -> pd.DataFrame:
        cfg = WTG3_SEGMENTS.get(segment_id, WTG3_SEGMENTS[DEFAULT_WTG3_SEGMENT])
        splits = cfg["splits"]
        parts = [self.df[self.df["split"] == sp].copy() for sp in splits]
        return pd.concat(parts, ignore_index=True)

    def create_state(
        self,
        segment_id: str = DEFAULT_WTG3_SEGMENT,
        feature_set: str = DEFAULT_WTG3_FEATURE_SET,
        model: str = DEFAULT_WTG3_MODEL,
    ) -> WTG3SessionState:
        return WTG3SessionState(segment_id=segment_id, feature_set=feature_set, model=model)

    def step(self, seg_df: pd.DataFrame, state: WTG3SessionState) -> dict[str, Any] | None:
        if state.idx >= len(seg_df):
            return None

        row = seg_df.iloc[state.idx]
        filename = str(row["filename"])

        # Bat buoc reset bo loc k-of-m khi chuyen tep (khop 100% logic danh gia GD5)
        if state.prev_filename is not None and filename != state.prev_filename:
            state.alarm_filter.reset()
        state.prev_filename = filename

        col = f"{state.feature_set}__{state.model}__norm_p99"
        norm_p99 = float(row[col])
        is_raw = norm_p99 > 1.0
        km_alarm = state.alarm_filter.update(is_raw)
        km_hits = int(sum(state.alarm_filter._buf))

        if km_alarm:
            status = "RED"
        elif km_hits == 1:
            status = "YELLOW"
        else:
            status = "GREEN"
        state.last_status = status

        split = str(row["split"])
        if split == "test_normal_holdout":
            state.holdout_seen += 1
            if km_alarm:
                state.holdout_km_fa += 1
        elif split == "field_install_shock":
            state.shock_seen += 1
            if km_alarm:
                state.shock_km_hits += 1
        elif split == "field_parked":
            state.parked_seen += 1
            if km_alarm:
                state.parked_km_hits += 1

        far_pct = (100.0 * state.holdout_km_fa / state.holdout_seen) if state.holdout_seen > 0 else 0.0

        def _opt_float(val: Any, nd: int = 3) -> float | None:
            try:
                f = float(val)
                if pd.isna(f):
                    return None
                return round(f, nd)
            except Exception:
                return None

        state.idx += 1
        return {
            "type": "wtg3_window",
            "idx": state.idx,
            "total": int(len(seg_df)),
            "filename": filename,
            "win_idx": int(row["win_idx"]),
            "t_start": str(row["t_start"]),
            "split": split,
            "feature_set": state.feature_set,
            "model": state.model,
            "norm_p99": round(norm_p99, 4),
            "is_raw_anomaly": bool(is_raw),
            "km_alarm": bool(km_alarm),
            "km_hits": km_hits,
            "km_text": f"{km_hits}/3",
            "status": status,
            "scada": {
                "wind_ms": _opt_float(row.get("wind_ms"), 2),
                "rotor_rpm": _opt_float(row.get("rotor_rpm"), 2),
                "tilt_deg": _opt_float(row.get("tilt_deg"), 3),
                "x_rms": _opt_float(row.get("x_rms"), 5),
                "y_rms": _opt_float(row.get("y_rms"), 5),
                "f1_hz": _opt_float(row.get("f1_hz"), 3),
            },
            "running_stats": {
                "holdout_seen": state.holdout_seen,
                "holdout_km_fa": state.holdout_km_fa,
                "holdout_km_far_pct": round(far_pct, 2),
                "shock_seen": state.shock_seen,
                "shock_km_hits": state.shock_km_hits,
                "parked_seen": state.parked_seen,
                "parked_km_hits": state.parked_km_hits,
            },
        }
