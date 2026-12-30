# Giai đoạn 6 – Demo Giám sát IoT Trực tuyến (`06_Demo_IoT_Online`)

Web Dashboard giám sát sức khỏe công trình thời gian thực cho **cả hai nhánh độc lập của Giai đoạn 5**:
1. **Tab 1 – Cầu dây văng 540 m (Live 100 Hz):** Tái sử dụng trực tiếp `signal_features.py` (GĐ3) và `AnomalyInferenceEngine` + `StreamAlarmFilter(2, 3)` (GĐ4) trên artifact `traffic_invariant_no_redundant` (`StandardScaler`, $d = 29$, ngưỡng `p99`). Tái dựng chính xác quỹ đạo **xe tải & gió** từ `seed` gốc của FEM GĐ2 để đồng bộ vật lý 100% với sóng gia tốc.
2. **Tab 2 – MEMS thực địa WTG3 (Replay):** Phát lại kết quả thực địa từ `e1_window_scores.csv` (`05_DanhGia_KiemChung/02_External_Independent_Validation/results/`, không phụ thuộc tệp zip 195 MB), áp `StreamAlarmFilter(2, 3)` và reset bộ lọc mỗi khi đổi tệp.

## 1. Cấu trúc thư mục
```text
06_Demo_IoT_Online/
├── requirements_demo.txt
├── backend/
│   ├── config.py             # Đường dẫn repo, artifact chốt GĐ5, 4 kịch bản chuẩn
│   ├── schemas.py            # Pydantic schema cho POST /api/control
│   ├── excitation_replay.py  # Tái dựng xe tải & gió từ seed gốc FEM GĐ2
│   ├── bridge_engine.py      # RingBuffer(3000,10) + FFT + OCSVM/PCA Phi/PCA Q + k=2/3
│   ├── bridge_streamer.py    # Đọc CSV GĐ2, pre-roll 30 s, đóng gói 10 Hz
│   ├── wtg3_replayer.py      # Phát lại WTG3 theo đúng quy tắc GĐ5
│   ├── mqtt_client.py        # Wrapper paho-mqtt (tùy chọn --transport mqtt)
│   └── app.py                # FastAPI + WebSocket (/ws/bridge, /ws/wtg3)
├── frontend/
│   ├── index.html            # Giao diện Vanilla HTML5 2 Tab (Technical Minimalism)
│   ├── styles.css            # Light mode độ tương phản cao, tabular-nums
│   └── js/                   # ws_client.js, bridge_svg.js, charts_bridge.js, charts_wtg3.js, main.js
└── tests/
    └── test_parity_gd5.py    # Kiểm thử tự động đối chiếu Parity GĐ5
```

## 2. Cách chạy (2 chế độ)

### Chế độ chuẩn dự phòng 1 lệnh (`local` — không cần Mosquitto)
```bash
cd 06_Demo_IoT_Online
python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000
```
Mở trình duyệt tại: `http://localhost:8000`

### Chế độ MQTT chuẩn IoT (khi có Mosquitto cục bộ `localhost:1883`)
```powershell
cd 06_Demo_IoT_Online
pip install paho-mqtt
$env:SHM_TRANSPORT="mqtt"
python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000
```

## 3. Chạy kiểm thử Parity GĐ5
```bash
python -m pytest 06_Demo_IoT_Online/tests/test_parity_gd5.py -v
```

## 4. Kịch bản Demo 3 phút trước hội đồng
1. **Phút 1 – `BASE_HEAVY` (2014,9 kN, 6 xe tải):** Nhấn *Bắt đầu* → hội đồng thấy trực tiếp 6 xe tải nặng chạy qua mặt cầu 540 m, sóng gia tốc rung mạnh nhưng đèn giữ **Xanh** (`BÌNH THƯỜNG`).
2. **Phút 2 – `TRANS_BASE_TO_D3_CUT`:** Nhấn *Bắt đầu* → `t = 45,0 s` dây `4030` đứt đột ngột (chuyển nét đứt đỏ trên sơ đồ), mở tab **Phổ FFT** thấy mất đỉnh `0,895 Hz`, `t = 46,0 s` bật **Vàng (1/3)**, `t = 47,0 s` chốt **Đỏ (2/3)** với độ trễ đúng **2,0 s**.
3. **Phút 3 – `D2_T45` & Tab `WTG3 Replay`:** Chuyển sang `D2_T45` thấy đỉnh tần số dây tụt xuống `~0,735 Hz` và báo **Đỏ**. Chuyển sang Tab 2 nhấn *Bắt đầu* trên `holdout_then_shock`: quét 778 cửa sổ bình thường đạt **FAR = 0,00%** rồi bật **Đỏ** khi gặp sự cố va đập lắp đặt.
