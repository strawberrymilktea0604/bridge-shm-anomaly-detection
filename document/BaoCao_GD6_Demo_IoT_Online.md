# ĐỀ TÀI NGHIÊN CỨU KHOA HỌC
# ĐÁNH GIÁ SỨC KHỎE CÔNG TRÌNH CẦU DÂY VĂNG (SHM)

## BÁO CÁO GIAI ĐOẠN 6
### ĐÓNG GÓI LUỒNG DEMO GIÁM SÁT IoT TRỰC TUYẾN VÀ KIỂM THỬ ĐỒNG NHẤT (PARITY)

* **Công trình giám sát trực tuyến (Nhánh 1):** Cầu dây văng 2 tháp, 3 nhịp $120 + 300 + 120 = 540\text{ m}$, 10 kênh gia tốc $f_s = 100\text{ Hz}$, sử dụng nguyên trạng cấu hình chốt Giai đoạn 5 (`traffic_invariant_no_redundant`, $d = 29$, `StandardScaler`, ngưỡng `p99`, mô hình chính `One-Class SVM`, mô hình giải thích song hành `PCA` $\Phi, Q$, bộ lọc bền vững `StreamAlarmFilter(2, 3)`).
* **Dữ liệu kiểm chứng thực địa (Nhánh 2):** Phát lại 2.350 cửa sổ 30 s từ cảm biến gia tốc MEMS 3 trục **ADXL355** ($\approx 889\text{ Hz}$) trên tháp tua-bin gió 107 m `WTG3` (HUCE, CC BY 4.0, DOI: `10.5281/zenodo.25674869`) đọc trực tiếp từ `e1_window_scores.csv`.
* **Kiến trúc triển khai:** Backend Python **FastAPI + Uvicorn + WebSocket** (`/ws/bridge`, `/ws/wtg3`), hỗ trợ giao vận kép **`local`** (1 lệnh dự phòng không cần broker) và **`mqtt`** (`paho-mqtt`, `localhost:1883`), kết nối Frontend **Vanilla HTML5/CSS/JS + SVG + Chart.js 4.4.7** theo phong cách *Technical Minimalism*.
* **Sản phẩm đầu ra:** Mã nguồn hoàn chỉnh `06_Demo_IoT_Online/` (9 module backend, 7 tệp frontend, bộ kiểm thử tự động `tests/test_parity_gd5.py` đạt **5/5 PASS**), 7 hình ảnh thực tế (`images_gd6/`: 3 ảnh chụp giao diện Frontend 2 tab + 4 biểu đồ trích xuất từ lõi vận hành) và kịch bản trình diễn 3 phút trước hội đồng.
* **Thời gian & địa điểm:** Hà Nội, tháng 12/2026.

> *Ghi chú: Bản Markdown này đồng bộ nội dung và số liệu với `BaoCao_GD6_Demo_IoT_Online.tex` (thuần `pdflatex` cho Overleaf) và `BaoCao_GD6_Demo_IoT_Online.pdf`, sẵn sàng đặt trong thư mục `document/` để xem trên GitHub và ghép vào báo cáo tổng kết NCKH.*

---

## 1. Mục tiêu, phạm vi và nguyên tắc thiết kế Giai đoạn 6

Sau khi hoàn tất kiểm chứng định lượng trên cả hai nhánh độc lập ở Giai đoạn 5, **Giai đoạn 6** đóng gói toàn bộ thuật toán xử lý tín hiệu và phát hiện bất thường thành một **hệ thống giám sát sức khỏe công trình (SHM) trực tuyến** có giao diện trực quan để trình diễn trước hội đồng. Hệ thống tuân thủ 4 nguyên tắc kỹ thuật cốt lõi:

1. **Đồng nhất tuyệt đối với Giai đoạn 3–5 (*100% Parity*):** Backend `06_Demo_IoT_Online` nhập và gọi trực tiếp `preprocess_window`, `extract_window_features` từ `03_XuLyTinHieu_DacTrung/signal_features.py`, `AnomalyInferenceEngine` từ `04_MoHinh_PhatHienBatThuong/inference.py` và `StreamAlarmFilter(k=2, m=3)` từ `calibration.py` trên đúng thư mục trọng số khóa `04_MoHinh_PhatHienBatThuong/artifacts/traffic_invariant_no_redundant/`. Không viết lại hay xấp xỉ công thức ở phía trình duyệt.
2. **Đồng bộ vật lý tải trọng với sóng gia tốc:** Module `excitation_replay.py` tái dựng chính xác quỹ đạo từng xe tải (số trục, trọng lượng, vận tốc, chiều chạy) và tín hiệu gió từ đúng `seed` gốc của mô phỏng FEM Giai đoạn 2 (`metadata.csv`), giúp người xem nhìn trực tiếp xe tải nặng chạy qua mặt cầu 540 m đồng bộ với sóng rung mà không làm thay đổi một bit nào của chuỗi gia tốc hay điểm số AI.
3. **Kiến trúc IoT chuẩn kèm chế độ dự phòng 1 lệnh:** Hỗ trợ truyền gói dữ liệu thô qua MQTT Broker (`paho-mqtt`, topic `bridge/shm/raw`, cổng `1883`) khi có Mosquitto cục bộ (`SHM_TRANSPORT=mqtt`), đồng thời mặc định chạy chế độ `local` 1 lệnh (`uvicorn`) có cơ chế tự động quay về `local` nếu kết nối MQTT quá hạn 2,0 s — loại bỏ rủi ro lỗi mạng khi bảo vệ trước hội đồng.
4. **Hợp nhất cả 2 nhánh kiểm chứng trên 1 bảng điều khiển:** Giao diện tách rõ 2 tab độc lập (**Tab 1 — Cầu dây văng 540 m Live** và **Tab 2 — MEMS thực địa WTG3 Replay**); bộ điều phối `DemoController` bảo đảm chỉ chạy một luồng tích cực tại một thời điểm để giữ CPU ổn định và tránh nhiễu băng thông WebSocket.

---

## 2. Kiến trúc hệ thống và tổ chức mã nguồn (`06_Demo_IoT_Online/`)

### 2.1. Tổng quan luồng dữ liệu thời gian thực

Luồng xử lý của Nhánh 1 mô phỏng trọn vẹn vòng đời một bản tin cảm biến SHM: tệp chuỗi gia tốc 10 kênh ($f_s = 100\text{ Hz}$, độ dài $90\text{ s}$) được nạp kèm đoạn *pre-roll* $30\text{ s}$ đầu tiên vào bộ đệm vòng `RingBuffer(3000, 10)`, sau đó phát liên tục theo từng gói $10$ mẫu ($0{,}1\text{ s} \Leftrightarrow 10\text{ Hz}$) kèm ảnh chụp vị trí xe tải và cường độ gió. Cứ mỗi $100$ mẫu ($1{,}0\text{ s} \Leftrightarrow 1\text{ Hz}$), lõi `BridgeEngine` lấy toàn bộ cửa sổ $3\,000$ mẫu gần nhất, chạy tiền xử lý khử trôi + lọc thông dải Butterworth, trích xuất 60 đặc trưng, tính phổ FFT rút gọn ($0{,}10\text{–}2{,}50\text{ Hz}$, cửa sổ Hanning, `nfft = 4096`) và suy luận song song 3 mô hình (`ocsvm`, `pca_phi`, `pca_q`) trước khi qua bộ lọc `StreamAlarmFilter(2, 3)` để cập nhật đèn cảnh báo lên WebSocket `/ws/bridge`.

![Hình 1. Kiến trúc tổng thể hệ thống giám sát SHM trực tuyến Giai đoạn 6](images_gd6/fig01_architecture_iot_gd6.png)

*Hình 1. Kiến trúc 4 tầng của hệ thống Demo IoT trực tuyến (`06_Demo_IoT_Online/`), kết nối luồng cảm biến ảo 100 Hz (Nhánh 1) và phát lại MEMS thực địa `WTG3` (Nhánh 2) tới giao diện 2 tab qua WebSocket.*

### 2.2. Tổ chức mã nguồn và giao diện API

Bảng 1 tổng hợp vai trò của từng module trong thư mục `06_Demo_IoT_Online/`. Toàn bộ 10 tệp Python đã được kiểm tra cú pháp và chạy kiểm thử tích hợp không lỗi.

**Bảng 1. Cấu trúc mã nguồn và giao diện truyền thông của `06_Demo_IoT_Online/`**

| Thành phần | Tệp mã nguồn | Chức năng chính & Thông số kỹ thuật |
|---|---|---|
| Cấu hình trung tâm | `backend/config.py` | Khai báo 10 kênh cảm biến, $F_{\text{base}}$, đường dẫn artifact chốt GĐ5 (`d=29`, `p99`), 4 kịch bản cầu và 4 phân đoạn `WTG3`. |
| Tái dựng tải trọng | `backend/excitation_replay.py` | Tái dựng quỹ đạo xe tải ($0\text{–}540\text{ m}$) và lực gió từ `seed` gốc FEM GĐ2, phục vụ hiển thị đồng bộ trên sơ đồ cầu. |
| Cảm biến IoT ảo | `backend/bridge_streamer.py` | Đọc CSV 10 kênh từ GĐ2, đóng gói *pre-roll* 30 s và gói sóng cuộn 10 Hz (`BATCH_SAMPLES = 10`). |
| Lõi suy luận AI | `backend/bridge_engine.py` | `RingBuffer(3000, 10)`, gọi `signal_features.py` + `AnomalyInferenceEngine` (`ocsvm`, `pca_phi`, `pca_q`), `StreamAlarmFilter(2, 3)` và FFT preview. |
| Giao vận MQTT | `backend/mqtt_client.py` | Wrapper `paho-mqtt` publish/subscribe topic `bridge/shm/raw` trên `localhost:1883`, tự động chuyển về `local` khi timeout 2 s. |
| Phát lại thực địa | `backend/wtg3_replayer.py` | Đọc `e1_window_scores.csv` + `wtg3_raw_windows_30s.csv` (không cần tệp zip 195 MB), reset bộ lọc `k=2/3` khi đổi tệp đo. |
| Máy chủ & WS | `backend/app.py`, `schemas.py` | FastAPI + `WsHub` + `DemoController`; cung cấp `GET /`, `GET /api/health`, `POST /api/control`, `WS /ws/bridge`, `WS /ws/wtg3`. |
| Giao diện 2 tab | `frontend/index.html`, `styles.css`, `js/*.js` | Sơ đồ mặt đứng SVG (`bridge_svg.js`), đồ thị sóng/FFT/điểm AI (`charts_bridge.js`, `charts_wtg3.js`), kết nối tự khôi phục (`ws_client.js`). |
| Kiểm thử Parity | `tests/test_parity_gd5.py` | 5 bài kiểm thử tự động xác minh khớp 100% với `transition_latency.csv`, `e1_overall_metrics.csv` và ngưỡng tốc độ CPU $< 50\text{ ms}$. |

---

## 3. Thiết kế giao diện Web Dashboard 2 tab

Giao diện được xây dựng bằng HTML5/CSS/JS thuần kết hợp SVG và Chart.js 4.4.7 theo phong cách sáng độ tương phản cao (*Technical Minimalism*, sử dụng phông chữ `Inter` và `JetBrains Mono` với `tabular-nums` để số liệu thời gian thực không bị giật khung khi cập nhật).

* **Thanh điều hướng trên cùng (Topbar):** Hiển thị tên hệ thống, nút chuyển đổi giữa 2 tab độc lập, thẻ trạng thái giao vận (`LOCAL` hoặc `MQTT`) và đèn báo kết nối WebSocket (`WS: Connected` / `Reconnecting`).
* **Tab 1 — Cầu dây văng 540 m (Live):**
  * *Thanh điều khiển:* Chọn 1 trong 4 kịch bản chuẩn (`TRANS_BASE_TO_D3_CUT`, `BASE_HEAVY`, `D1_T20`, `D2_T45`), nút *Bắt đầu / Tạm dừng / Đặt lại*, chọn tốc độ `1x` hoặc `2x`, đèn cảnh báo 3 trạng thái (**Xanh** `BÌNH THƯỜNG`, **Vàng** `THEO DÕI (1/3)`, **Đỏ** `CẢNH BÁO ĐỎ (2/3)`), cùng các chip theo dõi bộ lọc `k/m`, mốc thời gian `t` và thời gian CPU (ms).
  * *Lưới hiển thị 2×2:* (1) Sơ đồ mặt đứng cầu 540 m bằng SVG hiển thị xe tải di chuyển, cường độ gió, trạng thái đứt dây `4030` (chuyển nét đứt đỏ tại $t = 45{,}0\text{ s}$) và 4 ô chỉ số tức thời (`f_cab_4030`, `f_cab_4020`, `f_m1`, `rms_mid`); (2) Đồ thị chuyển đổi linh hoạt giữa *Sóng gia tốc 10 Hz* và *Phổ FFT trực tuyến*; (3) Đồ thị *Điểm bất thường* `norm_score` của `OCSVM` và `PCA` $\Phi$ so với đường ngưỡng $\tau = 1{,}00$; (4) *Nhật ký sự kiện* ghi lại 6 mốc chuyển trạng thái gần nhất.
* **Tab 2 — MEMS thực địa WTG3 (Replay):**
  * Cho phép chọn phân đoạn (`holdout_then_shock`, `test_normal_holdout`, `field_install_shock`, `field_parked`), tốc độ phát lại (`10`, `20`, `40 Hz`), bộ đặc trưng (`dyn17` hoặc `tilt18`) và mô hình AI.
  * Hiển thị đồ thị `norm_p99` theo thang logarit đối chiếu ngưỡng $\tau = 1{,}00$ cùng các bộ đếm trực tiếp số cửa sổ bình thường đã quét, tỷ lệ báo động giả (`FAR`) và tỷ lệ phát hiện sự cố (`Recall`).

![Hình 2. Giao diện Frontend Tab 1 — Kịch bản BASE_HEAVY (đèn Xanh, 6 xe tải nặng)](images_gd6/ui_01_tab1_base_heavy.png)

*Hình 2. Ảnh chụp giao diện Web Dashboard Tab 1 (`06_Demo_IoT_Online/frontend/`) khi chạy `BASE_HEAVY` tại $t = 52{,}0\text{ s}$: xe tải di chuyển trên sơ đồ SVG 540 m, sóng gia tốc 10 Hz rung mạnh nhưng `OCSVM = -0,58` nằm dưới ngưỡng `p99 (1,0)` và đèn giữ Xanh (`BÌNH THƯỜNG`, `CPU: 8,3 ms`).*

![Hình 3. Giao diện Frontend Tab 1 — Kịch bản TRANS_BASE_TO_D3_CUT (đứt dây 4030, đèn Đỏ)](images_gd6/ui_02_tab1_trans_cut_red.png)

*Hình 3. Ảnh chụp giao diện Web Dashboard Tab 1 khi chạy `TRANS_BASE_TO_D3_CUT` tại $t = 54{,}0\text{ s}$: dây `4030` trên tháp 2 chuyển nét đứt đỏ, xung đứt dây thể hiện rõ trên sóng gia tốc, `OCSVM = 1,51` vượt ngưỡng, đèn chốt Đỏ (`3/3`) kèm `Độ trễ: 2,0 s` và nhật ký sự kiện đầy đủ.*

![Hình 4. Giao diện Frontend Tab 2 — Phát lại dữ liệu MEMS thực địa WTG3](images_gd6/ui_03_tab2_wtg3_replay.png)

*Hình 4. Ảnh chụp giao diện Web Dashboard Tab 2 (`MEMS thực địa WTG3 Replay`) sau khi quét trọn bộ 1.153 cửa sổ `holdout_then_shock`: 3 thẻ KPI xác nhận `778/778` cửa sổ bình thường đạt `FAR = 0,00%`, `370/375` cửa sổ va đập bật Đỏ (`98,67%`) và biểu đồ log `norm_p99` tách biệt hai vùng rõ rệt.*

---

## 4. Kết quả kiểm thử tự động Parity GĐ5 và hiệu năng thời gian thực

### 4.1. Xác minh tự động 5 bài kiểm thử Parity (`tests/test_parity_gd5.py`)

Chạy trực tiếp bộ kiểm thử `python -m pytest 06_Demo_IoT_Online/tests/test_parity_gd5.py -v` trên môi trường Python 3.11 (`scikit-learn 1.7.0`, `PyTorch CPU`), toàn bộ **5/5 bài kiểm thử đều vượt qua (`PASSED`) trong 3,58 giây**:
1. `test_excitation_replay_matches_metadata`: Khớp 100% số xe và giới hạn tải trọng với `metadata.csv` GĐ2 trên cả 4 kịch bản.
2. `test_parity_transition_cut_latency`: Khớp chính xác đến sai số $< 10^{-6}\text{ s}$ với `transition_latency.csv` GĐ5 (`t = 45,0 s` `GREEN`, `t = 46,0 s` `YELLOW 1/3`, `t = 47,0 s` `RED 2/3`, độ trễ đúng **2,0 s**).
3. `test_parity_heavy_traffic_and_d2_t45`: `BASE_HEAVY` giữ `GREEN` tuyệt đối (0 cảnh báo Đỏ); `D2_T45` bật Đỏ với tần số dây `4030` nằm đúng dải `[0,70; 0,78] Hz`.
4. `test_parity_wtg3_external`: `WTG3Replayer` (`dyn17`, `ocsvm`) đạt **0/778 báo động giả (`FAR = 0,00%`)**, khớp 100% `e1_overall_metrics.csv` GĐ5.
5. `test_realtime_inference_speed`: Chu kỳ suy luận toàn phần đạt **8,25–8,45 ms**, thấp hơn rất nhiều so với ngưỡng kiểm thử `50 ms`.

### 4.2. Kết quả định lượng 4 kịch bản Nhánh 1 qua `BridgeEngine`

Bảng 2 và Bảng 3 tổng hợp số liệu chạy thực tế qua `BridgeEngine` (cửa sổ 30 s, bước trượt 1 s $\to$ 61 cửa sổ/kịch bản) cùng diễn biến từng giây quanh thời điểm đứt dây `4030` tại $t = 45{,}0\text{ s}$.

**Bảng 2. Kết quả vận hành trực tuyến 4 kịch bản chuẩn Nhánh 1 qua `BridgeEngine` (`Standard`, `traffic_invariant`, `p99`)**

| Kịch bản | Tải xe / Gió / Nhiệt độ | Cửa sổ Xanh / Vàng / Đỏ | Mốc chốt Đỏ | `OCSVM` `norm_score` (TB / Max) | `PCA` $\Phi$ Max | $f_{\text{cab,4030}}$ TB (Hz) |
|---|---|---:|---:|---:|---:|---:|
| `BASE_HEAVY` (`BASE_001`) | 6 xe (2.014,9 kN) · 1,32 kN/m · 28,6 °C | **61 / 0 / 0** | Không | $-0{,}067$ / **0,521** | 0,490 | 0,8856 |
| `TRANS_BASE_TO_D3_CUT` | 5 xe (1.584,5 kN) · 1,20 kN/m · 25,0 °C | 16 / 1 / **44** | **47,0 s** (trễ 2,0 s) | 1,129 / **1,601** | 68,514 | 0,8894* |
| `D1_T20` (`D1_T20_001`) | 2 xe (600,6 kN) · 2,06 kN/m · 29,4 °C | 6 / 3 / **52** | 31,0 s | 1,220 / **1,589** | 9,251 | **0,8351** |
| `D2_T45` (`D2_T45_011`) | 6 xe (1.916,7 kN) · 1,88 kN/m · 16,0 °C | 0 / 1 / **60** | 31,0 s | 1,573 / **1,593** | 9,793 | **0,7366** |

*\*Ghi chú: Trên `TRANS_BASE_TO_D3_CUT`, giá trị `f_cab_4030` trước khi đứt ổn định quanh $0{,}904\text{ Hz}$; sau khi đứt dây hoàn toàn tại $45{,}0\text{ s}$, năng lượng phổ tại dải dây suy giảm mạnh và mất đỉnh cộng hưởng sắc nét (xem Hình 6A).*

**Bảng 3. Diễn biến từng giây quanh thời điểm đứt dây `4030` ($t = 45{,}0\text{ s}$) trên `TRANS_BASE_TO_D3_CUT`**

| Mốc thời gian $t$ (s) | Trạng thái đèn | Bộ lọc `k/m` | `OCSVM` `norm_score` | `PCA` $\Phi$ `norm_score` | `PCA` $Q$ `norm_score` | Ghi chú sự kiện |
|---:|---|---:|---:|---:|---:|---|
| 43,0 | `GREEN` | 0/3 | 0,0787 | 0,0259 | 0,0010 | Cầu khai thác bình thường |
| 44,0 | `GREEN` | 0/3 | $-0{,}0092$ | 0,0351 | 0,0763 | Cầu khai thác bình thường |
| **45,0** | `GREEN` | 0/3 | 0,0202 | 0,0652 | 0,0931 | **Thời điểm đứt dây `4030`** |
| **46,0** | **`YELLOW`** | **1/3** | **1,3017** | **5,2099** | **1,7073** | Vượt ngưỡng $\tau = 1{,}00$ (trễ thô 1,0 s) |
| **47,0** | **`RED`** | **2/3** | **1,3539** | **7,7958** | **3,3635** | **Chốt cảnh báo ĐỎ (độ trễ đúng 2,0 s)** |
| 48,0 | `RED` | 3/3 | 1,3870 | 4,4023 | 2,1745 | Duy trì cảnh báo Đỏ bền vững |
| 60,0 | `RED` | 3/3 | 1,5418 | 10,8260 | 11,6574 | Trạng thái hư hỏng ổn định |

![Hình 5. So sánh luồng trực tuyến BASE_HEAVY và TRANS_BASE_TO_D3_CUT từ BridgeEngine](images_gd6/fig02_bridge_live_trans_vs_heavy.png)

*Hình 5. Kết quả vận hành trực tiếp qua `BridgeEngine`: (A–B) `BASE_HEAVY` có 6 xe tải nặng (2.014,9 kN) nhưng `OCSVM` luôn dưới ngưỡng $\tau = 1{,}00$ (0 báo động Đỏ); (C–D) `TRANS_BASE_TO_D3_CUT` chuyển chính xác `GREEN` $\to$ `YELLOW` (46,0 s) $\to$ `RED` (47,0 s, trễ 2,0 s).*

### 4.3. Phổ FFT trực tuyến, tốc độ CPU và phát lại thực địa `WTG3`

* **Phổ FFT trực tuyến (`_compute_fft_preview`):** Hình 6A xác nhận phổ rút gọn gửi qua WebSocket bảo toàn sắc nét sự dịch chuyển đỉnh tần số dây `4030` từ $0{,}896\text{ Hz}$ (`BASE_HEAVY`) xuống $\approx 0{,}835\text{ Hz}$ (`D1_T20`), $\approx 0{,}737\text{ Hz}$ (`D2_T45`) và mất đỉnh khi đứt dây (`D3_CUT`).
* **Tốc độ xử lý thời gian thực trên CPU:** Đo thực tế qua $n = 50$ chu kỳ liên tiếp sau *warm-up* (Hình 6B), trọn vẹn 1 chu kỳ (tiền xử lý + trích xuất 60 đặc trưng + tính phổ FFT + suy luận đồng thời 3 mô hình `ocsvm`, `pca_phi`, `pca_q`) chỉ mất trung bình **8,45 ms** ($\pm 0{,}68\text{ ms}$, trung vị **8,28 ms**, `p95 = 9,00 ms`, cực đại **12,28 ms**), tương đương **< 0,9%** quỹ thời gian $1\,000\text{ ms}$ của bước trượt $1\text{ Hz}$.
* **Phát lại dữ liệu MEMS thực địa `WTG3` (`WTG3Replayer`):** Trên phân đoạn `holdout_then_shock` (1.153 cửa sổ, cấu hình `dyn17` + `ocsvm`, Hình 7), hệ thống quét qua toàn bộ **778 cửa sổ bình thường liên tục với 0 báo động giả (`FAR k=2/3 = 0,00%`)**, sau đó bật cảnh báo Đỏ trên **370/375 cửa sổ va đập lắp đặt (`Recall k=2/3 = 98,67%`;** 5 cửa sổ đầu tệp không bật ngay vì cơ chế reset bộ lọc `k=2/3` khi chuyển tệp đo, khớp hoàn toàn logic GĐ5). Trên phân đoạn `field_parked`, bộ lọc ghi nhận **101/219 cửa sổ Đỏ (46,12%)**.

![Hình 6. Phổ FFT trực tuyến theo 4 kịch bản và phân bố thời gian xử lý CPU](images_gd6/fig03_bridge_fft_and_cpu.png)

*Hình 6. (A) Phổ FFT trực tuyến dây `4030` do `BridgeEngine` gửi lên Dashboard; (B) Phân bố thời gian hoàn thành 1 chu kỳ suy luận đầy đủ trên CPU ($n = 50$ lượt, trung bình 8,45 ms).*

![Hình 7. Phát lại luồng dữ liệu MEMS thực địa WTG3 qua /ws/wtg3](images_gd6/fig04_wtg3_replay_live.png)

*Hình 7. Luồng phát lại `holdout_then_shock` trên Tab 2 (`WTG3Replayer`, `dyn17`, `ocsvm`): 778 cửa sổ bình thường đạt `FAR k=2/3 = 0,00%`, sau đó chuyển sang cảnh báo Đỏ rõ rệt khi gặp 375 cửa sổ va đập lắp đặt.*

---

## 5. Kịch bản trình diễn 3 phút trước hội đồng và kết luận Giai đoạn 6

### 5.1. Hướng dẫn khởi chạy và kịch bản Demo 3 phút

Để trình diễn ổn định trong phòng bảo vệ không phụ thuộc mạng ngoài, khởi chạy chế độ `local` bằng 1 lệnh từ thư mục `06_Demo_IoT_Online/`:

```bash
python -m uvicorn backend.app:app --host 0.0.0.0 --port 8000
```

*(Khi cần chứng minh giao thức broker chuẩn IoT, bật Mosquitto cục bộ tại `localhost:1883` và đặt biến môi trường `SHM_TRANSPORT=mqtt` trước lệnh trên.)*

1. **Phút 1 — Chống báo động giả dưới tải xe nặng (`BASE_HEAVY`):** Mở `http://localhost:8000`, chọn `BASE_HEAVY` và nhấn *Bắt đầu*. Hội đồng quan sát trực tiếp 6 xe tải nặng (tổng tải 2.014,9 kN) lần lượt qua nhịp chính 300 m, sóng gia tốc rung mạnh nhưng `OCSVM` luôn dưới $0{,}53$ và đèn giữ **Xanh** (`BÌNH THƯỜNG`).
2. **Phút 2 — Phát hiện sự cố đứt dây đột ngột (`TRANS_BASE_TO_D3_CUT`):** Chuyển kịch bản và nhấn *Bắt đầu*. Đến $t = 45{,}0\text{ s}$, dây `4030` trên sơ đồ SVG chuyển nét đứt đỏ; mở chế độ **Phổ FFT** thấy mất đỉnh $0{,}895\text{ Hz}$; đồng thời tại $t = 46{,}0\text{ s}$ đèn chuyển **Vàng (1/3)** và tại $t = 47{,}0\text{ s}$ chốt **Đỏ (2/3)** với độ trễ đúng **2,0 giây**.
3. **Phút 3 — Chùng dây 45% (`D2_T45`) và kiểm chứng thực địa (`Tab 2 WTG3`):** Chuyển nhanh sang `D2_T45` để chỉ rõ đỉnh phổ dây tụt về $\approx 0{,}737\text{ Hz}$ kèm đèn Đỏ. Cuối cùng chuyển sang Tab 2 nhấn *Bắt đầu* trên `holdout_then_shock` (tốc độ `40 Hz`): hệ thống quét qua 778 cửa sổ MEMS ADXL355 thực địa với **FAR = 0,00%** rồi lập tức báo Đỏ khi vào vùng va đập lắp đặt.

### 5.2. Kết luận Giai đoạn 6

Giai đoạn 6 đã hoàn thiện trọn vẹn sản phẩm **Demo IoT giám sát sức khỏe cầu dây văng trực tuyến**, khép kín chuỗi 6 giai đoạn nghiên cứu từ mô hình số FEM (`RM Bridge` + `Python`), sinh dữ liệu chuỗi thời gian, trích xuất đặc trưng kháng hoạt tải, huấn luyện 3 họ mô hình AI, kiểm chứng song song hai nhánh (cầu 540 m + MEMS thực địa `WTG3`) đến ứng dụng Web Dashboard thời gian thực. Toàn bộ 5/5 bài kiểm thử Parity đều đạt, tốc độ suy luận CPU dưới $10\text{ ms}$ và hệ thống đã sẵn sàng ghép nối với các báo cáo GĐ1–GĐ5 để biên tập báo cáo tổng kết NCKH hoàn chỉnh.
