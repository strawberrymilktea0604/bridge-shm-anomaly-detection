# -*- coding: utf-8 -*-
"""
Cau hinh tap trung cho Demo IoT Online Giai doan 6 (`06_Demo_IoT_Online/`).

Tai su dung truc tiep:
- `03_XuLyTinHieu_DacTrung/signal_features.py`
- `04_MoHinh_PhatHienBatThuong/inference.py` & `calibration.py`
- `05_DanhGia_KiemChung/02_External_Independent_Validation/results/e1_window_scores.csv`
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

DEMO_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = DEMO_ROOT.parent
GD2_DIR = REPO_ROOT / "02_SinhDuLieu_TimeHistory"
GD3_DIR = REPO_ROOT / "03_XuLyTinHieu_DacTrung"
GD4_DIR = REPO_ROOT / "04_MoHinh_PhatHienBatThuong"
GD5_INTERNAL_DIR = REPO_ROOT / "05_DanhGia_KiemChung" / "01_Internal_Bridge_Validation"
GD5_EXTERNAL_DIR = REPO_ROOT / "05_DanhGia_KiemChung" / "02_External_Independent_Validation"

# Chen duong dan module loi GD3 & GD4 dung 1 lan
for _p in (str(GD3_DIR), str(GD4_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

FRONTEND_DIR = DEMO_ROOT / "frontend"

# Artifact khoa tu GD4 / chot o GD5 (StandardScaler, d=29, p99)
ARTIFACT_SUBSET = "traffic_invariant_no_redundant"
ARTIFACT_DIR = GD4_DIR / "artifacts" / ARTIFACT_SUBSET
ENV_VERSIONS_PATH = GD4_DIR / "artifacts" / "env_versions.json"
DEFAULT_THRESHOLD_KEY = "p99"
PRIMARY_MODEL = "ocsvm"
EXPLAIN_MODELS = ("pca_phi", "pca_q")
INFERENCE_MODELS = (PRIMARY_MODEL, *EXPLAIN_MODELS)

# Thong so tin hieu & bo dem vong (khop 100% GD2-GD5)
FS_HZ = 100.0
WINDOW_S = 30.0
WINDOW_SAMPLES = int(FS_HZ * WINDOW_S)  # 3000 mau
BATCH_SAMPLES = 10                      # 10 mau = 0.1 s (10 Hz)
STRIDE_SAMPLES = 100                    # 100 mau = 1.0 s (1 Hz)
BRIDGE_LENGTH_M = 540.0
BURN_IN_S = 10.0

# Tan so nen ly thuyet (RM Bridge baseline GD1)
F_BASE = {
    "f_m1": 0.268,
    "f_m2": 0.387,
    "f_m3": 0.652,
    "f_cab_4030": 0.8955,
    "f_cab_4020": 0.8955,
}

# Duong dan du lieu GD2
METADATA_CSV = GD2_DIR / "metadata.csv"
SENSOR_LAYOUT_JSON = GD2_DIR / "sensor_layout.json"

# 4 kich ban chuan cho Tab 1 (deu thuoc test_normal / test_anomaly / demo_transition da khoa o GD3)
BRIDGE_SCENARIOS: dict[str, dict] = {
    "TRANS_BASE_TO_D3_CUT": {
        "id": "TRANS_BASE_TO_D3_CUT",
        "label": "TRANS_BASE_TO_D3_CUT (Đứt dây 4030 @ 45,0 s)",
        "short_label": "Đứt dây 4030 @ 45s",
        "rel_csv": "data/demo_transition/TRANS_BASE_TO_D3_CUT.csv",
        "cut_time_s": 45.0,
        "damage_type": "cut",
        "expected_alarm": "RED",
        "description": "Cầu bình thường có 5 xe tải (1584,5 kN) đến t = 45,0 s thì dây 4030 đứt đột ngột.",
    },
    "BASE_HEAVY": {
        "id": "BASE_HEAVY",
        "label": "BASE_HEAVY — BASE_001 (6 xe tải nặng, 2014,9 kN)",
        "short_label": "Cầu khỏe · Xe nặng 2015 kN",
        "rel_csv": "data/train_normal/BASE_001.csv",
        "cut_time_s": None,
        "damage_type": "none",
        "expected_alarm": "GREEN",
        "description": "Tệp test_normal nặng nhất (2014,9 kN, 6 xe, gió 1,32 kN/m) — kiểm chứng kháng báo động giả.",
    },
    "D1_T20": {
        "id": "D1_T20",
        "label": "D1_T20 — D1_T20_001 (Chùng 20% dây 4030)",
        "short_label": "Chùng 20% dây 4030",
        "rel_csv": "data/test_anomaly/D1_T20_001.csv",
        "cut_time_s": None,
        "damage_type": "slack_20",
        "expected_alarm": "RED",
        "description": "Giảm 20% lực căng dây 4030 (tần số dây tụt từ 0,896 Hz xuống 0,827 Hz).",
    },
    "D2_T45": {
        "id": "D2_T45",
        "label": "D2_T45 — D2_T45_011 (Chùng 45% dây 4030, xe nặng)",
        "short_label": "Chùng 45% dây 4030",
        "rel_csv": "data/test_anomaly/D2_T45_011.csv",
        "cut_time_s": None,
        "damage_type": "slack_45",
        "expected_alarm": "RED",
        "description": "Giảm 45% lực căng dây 4030 (tần số dây tụt xuống 0,735 Hz), kèm 6 xe tải (1916,7 kN).",
    },
}
DEFAULT_BRIDGE_SCENARIO = "TRANS_BASE_TO_D3_CUT"

# Duong dan du lieu Nhanh 2 - WTG3 (khong phu thuoc file zip 195 MB)
WTG3_SCORES_CSV = GD5_EXTERNAL_DIR / "results" / "e1_window_scores.csv"
WTG3_RAW_WINDOWS_CSV = GD5_EXTERNAL_DIR / "results" / "wtg3_raw_windows_30s.csv"
WTG3_METRICS_CSV = GD5_EXTERNAL_DIR / "results" / "e1_overall_metrics.csv"

WTG3_SEGMENTS: dict[str, dict] = {
    "holdout_then_shock": {
        "id": "holdout_then_shock",
        "label": "holdout_then_shock (778 Holdout → 375 Va đập)",
        "splits": ["test_normal_holdout", "field_install_shock"],
    },
    "test_normal_holdout": {
        "id": "test_normal_holdout",
        "label": "test_normal_holdout (778 cửa sổ bình thường)",
        "splits": ["test_normal_holdout"],
    },
    "field_install_shock": {
        "id": "field_install_shock",
        "label": "field_install_shock (375 cửa sổ va đập lắp đặt)",
        "splits": ["field_install_shock"],
    },
    "field_parked": {
        "id": "field_parked",
        "label": "field_parked (219 cửa sổ tua-bin dừng)",
        "splits": ["field_parked"],
    },
}
DEFAULT_WTG3_SEGMENT = "holdout_then_shock"
DEFAULT_WTG3_FEATURE_SET = "dyn17"
DEFAULT_WTG3_MODEL = "ocsvm"

# Cau hinh MQTT mac dinh
MQTT_HOST = os.getenv("SHM_MQTT_HOST", "localhost")
MQTT_PORT = int(os.getenv("SHM_MQTT_PORT", "1883"))
MQTT_TOPIC_RAW = os.getenv("SHM_MQTT_TOPIC", "bridge/shm/raw")
DEFAULT_TRANSPORT = os.getenv("SHM_TRANSPORT", "local")

# 10 cam bien chuan (khop 100% sensor_layout.json GD2)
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
