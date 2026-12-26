# ĐỀ TÀI NGHIÊN CỨU KHOA HỌC
# ĐÁNH GIÁ SỨC KHỎE CÔNG TRÌNH CẦU DÂY VĂNG (SHM)

## BÁO CÁO GIAI ĐOẠN 3
### TIỀN XỬ LÝ TÍN HIỆU VÀ TRÍCH XUẤT ĐẶC TRƯNG ĐA KÊNH

* **Công trình giả định:** Cầu dây văng 2 tháp, 3 nhịp $120 + 300 + 120 = 540\text{ m}$, 40 dây văng semi-fan (kế thừa Giai đoạn 1–2)
* **Tiêu chuẩn tham chiếu:** TCVN 11823:2017 – Thiết kế cầu đường bộ; AASHTO LRFD Bridge Design Specifications
* **Công cụ thực hiện:** Module lõi Python `signal_features.py` & `build_features.py` (NumPy, SciPy Signal/Stats, Pandas, xử lý song song đa tiến trình)
* **Sản phẩm đầu ra:** `features.csv` (1 540 cửa sổ × 72 cột), `features_transition.csv` (61 cửa sổ trượt 1 s), `feature_schema.json`, `feature_summary.json` và 4 hình kiểm chứng
* **Thời gian & địa điểm:** Hà Nội, tháng 12/2026

> *Ghi chú: Bản Markdown này đồng bộ nội dung với `BaoCao_GD3_XuLyTinHieu_DacTrung.tex` và `BaoCao_GD3_XuLyTinHieu_DacTrung.pdf`, đặt trong thư mục `document/` để thuận tiện xem trực tiếp trên GitHub và tổng hợp báo cáo Giai đoạn 6.*

---

## 1. Mục tiêu và phạm vi Giai đoạn 3

Theo lộ trình 6 giai đoạn của đề tài giám sát sức khỏe kết cấu (SHM) cầu dây văng kết hợp mô phỏng phần tử hữu hạn ngoại tuyến (Offline FEM) và luồng IoT trực tuyến (Online Streaming), **Giai đoạn 1** đã dựng và kiểm chứng mô hình cầu dây văng trên RM Bridge ($f_1 = 0{,}268\text{ Hz}$, sai lệch RM ↔ Python $\le 0{,}34\%$), còn **Giai đoạn 2** đã nâng cấp mô hình FEM 2D có dao động ngang cục bộ của dây văng (`bridge_fem_v2.py`) và sinh trọn vẹn **221 tệp CSV** gia tốc 10 kênh sạch ($f_s = 100\text{ Hz}$, $90\text{ s}$, 0 kênh chết, 0 `NaN`/`Inf`).

**Giai đoạn 3** thực hiện chuyển đổi chuỗi gia tốc thô đa kênh có chứa nhiễu MEMS và trôi DC thành bảng vector đặc trưng gọn, ổn định, ít phụ thuộc độ lớn hoạt tải xe chạy và sẵn sàng cho huấn luyện mô hình nhận diện bất thường ở Giai đoạn 4–5, với 4 mục tiêu cụ thể:

1. Xây dựng **một module lõi duy nhất** (`signal_features.py`) chứa hàm `preprocess_window()` và `extract_window_features()` dùng chung cho cả pipeline huấn luyện ngoại tuyến (GĐ4–5) và luồng giám sát IoT thời gian thực (GĐ6), loại trừ sai lệch cài đặt (*train–serve skew*).
2. Áp dụng quy trình **chia tập ở mức tệp (*file-level split*) trước khi cắt cửa sổ trượt** và giữ nguyên đặc trưng chưa chuẩn hóa nhằm chống rò rỉ dữ liệu (*data leakage*) triệt để.
3. Thiết kế bộ **60 đặc trưng vật lý** thuộc 3 nhóm (miền thời gian, miền tần số, liên cảm biến *Spatial Ratio*) kèm siêu dữ liệu phân nhóm tường minh (`feature_schema.json`) phục vụ các thí nghiệm kiểm chứng bỏ từng nhóm (*ablation study*).
4. Kiểm định định lượng độ chính xác trích xuất tần số FFT so với $F_{\text{base}}$ (RMSE), đánh giá độ tách biệt đặc trưng trên 5 kịch bản hư hỏng, kiểm chứng phép chiếu PCA 2D và xuất chuỗi đặc trưng cho bản ghi chuyển tiếp đột ngột `TRANS_BASE_TO_D3_CUT.csv`.

---

## 2. Chia tập chống rò rỉ dữ liệu và quy trình tiền xử lý tín hiệu

### 2.1. Chia tập mức tệp (*file-level split*) và cắt cửa sổ trượt

Với mỗi bản ghi dài $90\text{ s}$ ($9\,000$ mẫu ở $f_s = 100\text{ Hz}$), việc cắt cửa sổ trượt có chồng lấn (*overlap*) rồi mới chia ngẫu nhiên theo dòng sẽ khiến các cửa sổ kề nhau của cùng một tệp rơi vào cả tập huấn luyện và tập kiểm thử. Để triệt tiêu hoàn toàn nguy cơ rò rỉ dữ liệu này, `build_features.py` thực hiện **chia tập trên 120 tệp `BASE` trước khi cắt cửa sổ** với hạt giống cố định `SPLIT_SEED = 20261226`, theo đúng tỷ lệ `70% / 15% / 15%` trong lộ trình:

* **Kích thước cửa sổ chính:** $W = 30\text{ s}$ ($3\,000$ mẫu), bước trượt $\Delta t_{\text{step}} = 10\text{ s}$ (chồng lấn $66{,}7\%$), thu được đúng **7 cửa sổ/tệp**. Độ dài $30\text{ s}$ chứa khoảng $8{,}1$ chu kỳ của mode 1 ($0{,}2707\text{ Hz}$), cho độ phân giải tần số gốc $\Delta f = 1/30 \approx 0{,}0333\text{ Hz}$ đủ tách các mode tổng thể và các trạng thái lực căng dây.
* **Cửa sổ luồng chuyển tiếp Demo IoT:** Trên tệp `TRANS_BASE_TO_D3_CUT.csv` (đứt dây `4030` tại $t = 45{,}0\text{ s}$), giữ nguyên $W = 30\text{ s}$ nhưng trượt bước mịn $\Delta t_{\text{step}} = 1\text{ s}$ để tạo **61 cửa sổ** có mốc thời gian nhân quả $t_{\text{end}} \in [30{,}0;\,90{,}0]\text{ s}$ (gán `is_post_cut = 1` khi $t_{\text{end}} > 45{,}0\text{ s}$).
* **Không chuẩn hóa trước ở Giai đoạn 3:** Bảng `features.csv` lưu giữ giá trị vật lý nguyên gốc; bộ chuẩn hóa `StandardScaler`/`RobustScaler` sẽ được `fit` duy nhất trên `train_normal` tại Giai đoạn 4.

**Bảng 1. Phân bổ tệp và số lượng cửa sổ trượt trong đầu ra Giai đoạn 3 (`feature_summary.json`)**

| Tập con (`split`) | Kịch bản | Nhãn | Số tệp | Số cửa sổ | Ghi chú chống rò rỉ |
|---|---|---:|---:|---:|---|
| `train_normal` | `BASE` | `0` | 84 | 588 | Dùng duy nhất để huấn luyện & `fit` scaler (GĐ4) |
| `val_normal` | `BASE` | `0` | 18 | 126 | Dùng để hiệu chỉnh ngưỡng cảnh báo $\tau$ |
| `test_normal` | `BASE` | `0` | 18 | 126 | Đo tỷ lệ báo động giả (FAR) dưới xe tải nặng |
| `test_anomaly` | 5 kịch bản (20 tệp/kịch bản) | `1` | 100 | 700 | `D1_T10`, `D1_T20`, `D2_T45`, `D2_EI25`, `D3_CUT` (140 cửa sổ/kịch bản) |
| **Tổng `features.csv`** | **6 trạng thái** | **0 / 1** | **220** | **1 540** | **`overlap = 0` tệp giữa các tập; 0 `NaN`/`Inf`** |
| `demo_transition` | `BASE` $\to$ `D3_CUT` | 0 / 1 | 1 | 61 | Lưu riêng trong `features_transition.csv` (bước $1\text{ s}$) |

### 2.2. Chuỗi tiền xử lý hai nhánh và ước lượng phổ tần số

Mỗi cửa sổ 10 kênh $\mathbf{X} \in \mathbb{R}^{3000 \times 10}$ đi qua chuỗi tiền xử lý trong `preprocess_window()`:

1. **Khử trôi tuyến tính (*Linear Detrending*):** Áp dụng `scipy.signal.detrend(..., type='linear')` độc lập trên từng kênh nhằm loại bỏ độ lệch tĩnh (*DC offset*) và xu hướng trôi chậm của cảm biến MEMS.
2. **Lọc thông dải Butterworth SOS bậc 4 không dịch pha (`sosfiltfilt`):** Tách thành hai nhánh lọc tối ưu theo mục đích vật lý:
   * **Nhánh chính (`0,10–25,0 Hz`):** Dùng cho đặc trưng miền thời gian và phổ FFT; giữ trọn vùng làm việc của cầu đồng thời triệt tiêu thành phần trôi tần số siêu thấp ($< 0{,}10\text{ Hz}$) và nhiễu trắng tần số cao gần Nyquist ($25\text{–}50\text{ Hz}$).
   * **Nhánh kết cấu hẹp (`0,15–5,0 Hz`):** Dùng riêng cho các tỷ số RMS liên cảm biến (*Spatial Ratio*). Như minh họa ở hàng dưới Hình 1, kênh gối di động `ax_T1_bear` có tỷ số tín hiệu trên nhiễu (SNR) thấp; lọc hẹp $0{,}15\text{–}5{,}0\text{ Hz}$ loại bỏ hiệu quả nền nhiễu MEMS dải $5\text{–}25\text{ Hz}$, làm nổi rõ dao động kết cấu thực.
3. **Ước lượng phổ FFT và nội suy đỉnh parabol:** Tín hiệu sau lọc nhánh chính được nhân cửa sổ Hann ($w_{\text{Hann}}$) để giảm rò rỉ phổ, đệm không (*zero-padding*) lên $N_{\text{FFT}} = 16\,384$ (bước lưới $\Delta f_{\text{pad}} \approx 0{,}0061\text{ Hz}$) và tinh chỉnh đỉnh tần số bằng nội suy parabol 3 điểm trên log-phổ công suất $y_i = \ln(|X[k_i]|^2)$:
   $$\hat{f}_{\text{peak}} = f_k + \delta \cdot \Delta f_{\text{pad}}, \qquad \delta = \operatorname{clip}\!\left(\frac{y_{k-1} - y_{k+1}}{2\,(y_{k-1} - 2y_k + y_{k+1})},\;-0{,}5;\;0{,}5\right)$$

![Hình 1. Kiểm chứng tiền xử lý tín hiệu: khử trôi tuyến tính và lọc thông dải Butterworth SOS hai nhánh](images_gd3/fig1_preprocessing_check.png)

*Hình 1. Kiểm chứng hiệu quả khử trôi tuyến tính và lọc thông dải Butterworth SOS bậc 4 trên kênh giữa nhịp `ay_main_mid` (hàng trên) và kênh gối SNR thấp `ax_T1_bear` (hàng dưới) ở miền thời gian và phổ mật độ công suất PSD.*

---

## 3. Thiết kế bộ 60 đặc trưng và phân nhóm cho thí nghiệm Ablation

### 3.1. Cấu trúc 3 nhóm đặc trưng (`signal_features.py`)

Bộ `features.csv` gồm **72 cột**: 12 cột siêu dữ liệu (`filename`, `split`, `label`, `scenario`, `win_idx`, `t_start_s`, `t_end_s`, `total_load_kN`, `wind_rms_kN_m`, `temp_C`, `mems_noise_mg`, `f1_4030_true_Hz`) và **60 đặc trưng số** chia làm 3 nhóm đúng theo lộ trình (Bảng 2).

**Bảng 2. Cấu trúc chi tiết bộ 60 đặc trưng đa kênh trong `feature_schema.json`**

| Nhóm | Số lượng | Danh sách & định nghĩa vật lý |
|---|---:|---|
| **A. Miền thời gian** | 24 | 4 chỉ số (`rms`, `peak`, `crest = peak/rms`, excess `kurt`) trên 6 kênh chính: `ax_T1_top`, `ax_T2_top`, `ay_main_1q`, `ay_main_mid`, `ay_main_3q`, `at_cab_4030` (nhánh `0,10–25 Hz`). |
| **B. Miền tần số** | 22 | • **5 đỉnh mode tổng thể:** `f_m1` (`0,20–0,33 Hz`), `f_m2` (`0,33–0,46 Hz`), `f_m3` (`0,55–0,71 Hz`), `f_m5` (`0,80–0,95 Hz`), `f_m11` (`1,48–1,68 Hz`).<br>• **7 đặc trưng dao động dây (`0,55–1,15 Hz`):** đỉnh `f_cab_4030`, `f_cab_4020`; trọng tâm phổ `f_cent_4030`, `f_cent_4020`; tỷ lệ năng lượng chia dải `eband_ratio_4030` ($\log_{10} E_{[0{,}55;0{,}875]} / E_{[0{,}875;1{,}15]}$); độ nổi đỉnh `snr_cab_4030_db`, `snr_cab_4020_db` (dB so với trung vị nền `1,20–2,50 Hz`).<br>• **7 tỷ lệ năng lượng thấp/cao tần:** `e_lh_<ch>` ($\log_{10} E_{[0{,}1;2{,}5]} / E_{[2{,}5;25]}$) trên 7 kênh (`T1_top`, `T2_top`, `1q`, `mid`, `3q`, `4030`, `4020`).<br>• **3 tỷ số tần số kháng nhiệt:** `f_ratio_m3_m1`, `f_ratio_m5_m1`, `f_ratio_m11_m1`. |
| **C. Liên cảm biến (Spatial Ratio)** | 14 | • **6 tỷ số `log10` RMS (`0,15–5 Hz`):** `T2/T1`, `mid/1q`, `mid/3q`, `3q/1q`, `bT2/bT1`, `4030/4020`.<br>• **3 đối xứng cụm dây:** `log_p_cab_4030_4020` (năng lượng `0,55–1,15 Hz`), `f_ratio_cab` ($f_{4030}/f_{4020}$), `f_diff_cab` ($f_{4030} - f_{4020}$).<br>• **5 tỷ số `log10` biên độ đỉnh phổ theo mode:** `m1` (`mid/1q`), `m2` (`3q/1q`), `m3` (`mid/1q`), `m5` (`mid / TB(1q,3q)`), `m11` (`mid / TB(1q,3q)`). |

Hai lưu ý thiết kế cần làm rõ về mặt cơ học và thống kê:
* **Tính hợp lệ của mốc chia dải `CABLE_SPLIT_HZ = 0,875 Hz`:** Mốc $0{,}875\text{ Hz}$ trong đặc trưng `eband_ratio_4030` được thiết lập dựa trên tri thức thiết kế trạng thái lành $f_{1,\text{BASE}} \approx 0{,}8955\text{–}0{,}9007\text{ Hz}$ (tách vùng giảm quá $2{,}5\%$ dưới tần số chuẩn để theo dõi xu hướng dịch phổ về tần số thấp khi chùng dây), không sử dụng thông tin nhãn của tập kiểm thử hư hỏng.
* **Vai trò kênh `ax_A2_bear`:** Kênh `ax_A2_bear` vẫn được giữ trong đầu vào 10 kênh tiêu chuẩn của `preprocess_window()` nhằm đồng bộ tuyệt đối với `sensor_layout.json` (GĐ2) và phục vụ hiển thị trên Dashboard IoT (GĐ6), nhưng chưa đưa vào vector 60 đặc trưng do dao động dọc cầu tại gối mố A2 gần đồng biến với gối tháp `ax_T2_bear`.

### 3.2. Gắn nhãn thuộc tính và 6 tập con đặc trưng cho Giai đoạn 4–5

Để tránh hiện tượng ma trận hiệp phương sai suy biến (*ill-conditioned*) ở mô hình khoảng cách Mahalanobis và hỗ trợ phân tích độ nhạy khi không có cảm biến trên dây hoặc khi xe tải nặng đi qua, `feature_schema.json` gắn sẵn 3 cờ thuộc tính (`uses_cable`, `traffic_sensitive`, `collinear_redundant`) và định nghĩa 6 tập con chuẩn hóa (Bảng 3). Hai đặc trưng dư thừa cộng tuyến được đánh dấu là `log_rms_3q_1q` ($= \log_{10}(\text{mid/1q}) - \log_{10}(\text{mid/3q})$) và `f_diff_cab` (cộng tuyến mạnh với `f_ratio_cab`).

**Bảng 3. Các tập con đặc trưng được định nghĩa sẵn trong `feature_schema.json`**

| Tên tập con (`subsets`) | Số đặc trưng | Mục đích sử dụng ở Giai đoạn 4–5 |
|---|---:|---|
| `full` | 60 | Toàn bộ bộ đặc trưng chuẩn (tham chiếu cho PCA, Isolation Forest, Autoencoder) |
| `no_redundant` | 58 | Bỏ 2 đặc trưng đa cộng tuyến (`log_rms_3q_1q`, `f_diff_cab`) — ưu tiên cho Mahalanobis |
| `no_cable` | 43 | Bỏ 17 đặc trưng có dùng cảm biến dây — thí nghiệm *ablation* chứng minh giá trị cảm biến dây |
| `no_cable_no_redundant` | 42 | Bỏ đặc trưng dây và `log_rms_3q_1q` |
| `traffic_invariant` | 31 | Chỉ giữ đặc trưng tần số và tỷ số không gian ít nhạy độ lớn tải trọng xe |
| `traffic_invariant_no_redundant` | 29 | Tập gọn nhất, kháng tải trọng xe và không đa cộng tuyến (ưu tiên kiểm tra FAR) |

---

## 4. Đánh giá độ tách biệt đặc trưng theo kịch bản hư hỏng

Để đánh giá định lượng mức độ tách biệt của từng đặc trưng so với trạng thái lành `BASE`, `build_features.py` tính độ lệch trung bình chuẩn hóa theo độ lệch chuẩn của nhóm đối chứng `BASE`:

$$\Delta_{\text{Glass}} = \frac{\left|\,\mu_{\text{anom}} - \mu_{\text{BASE}}\,\right|}{\sigma_{\text{BASE}}}$$

> *Lưu ý thuật ngữ thống kê:* Trong mã nguồn `build_features.py`, hàm `compute_cohens_d_table()` sử dụng mẫu số là riêng $\sigma_{\text{BASE}}$ thay vì độ lệch chuẩn gộp (*pooled std*), nên về mặt thống kê chuẩn đây chính là chỉ số **Glass's $\Delta$**. Trong bài toán phát hiện bất thường một lớp (*One-Class Anomaly Detection*), dùng Glass's $\Delta$ là lựa chọn hợp lý vì nó đo trực tiếp số lần độ lệch chuẩn mà trạng thái hư hỏng dịch chuyển ra khỏi phân bố bình thường `BASE`.

**Bảng 4. Thống kê trung bình $\pm$ độ lệch chuẩn (và độ tách biệt Glass's $\Delta$ so với `BASE`) của các đặc trưng tiêu biểu**

| Đặc trưng | `BASE` | `D1_T10` ($\Delta$) | `D1_T20` ($\Delta$) | `D2_T45` ($\Delta$) | `D2_EI25` ($\Delta$) | `D3_CUT` ($\Delta$) |
|---|---:|---:|---:|---:|---:|---:|
| `f_cab_4030` (Hz) | $0{,}891 \pm 0{,}019$ | $0{,}873$ (0,98) | $0{,}844$ (2,53) | $0{,}737$ (**8,31**) | $0{,}889$ (0,14) | $0{,}858$ (1,78) |
| `f_cent_4030` (Hz) | $0{,}887 \pm 0{,}014$ | $0{,}869$ (1,24) | $0{,}835$ (**3,58**) | $0{,}739$ (**10,29**) | $0{,}882$ (0,34) | $0{,}854$ (2,26) |
| `eband_ratio_4030` | $-0{,}366 \pm 0{,}355$ | $+0{,}101$ (**1,32**) | $+0{,}781$ (3,24) | $+1{,}809$ (6,13) | $-0{,}263$ (0,29) | $+0{,}077$ (1,25) |
| `f_ratio_cab` | $0{,}999 \pm 0{,}027$ | $0{,}978$ (0,78) | $0{,}946$ (2,00) | $0{,}822$ (6,58) | $0{,}999$ (0,02) | $0{,}937$ (2,31) |
| `log_rms_cab_4030_4020` | $+0{,}030 \pm 0{,}126$ | $+0{,}068$ (0,30) | $-0{,}047$ (0,61) | $+0{,}071$ (0,32) | $+0{,}002$ (0,22) | $-1{,}828$ (**14,78**) |
| `snr_cab_4030_db` (dB) | $33{,}95 \pm 4{,}28$ | $36{,}65$ (0,63) | $32{,}38$ (0,37) | $32{,}67$ (0,30) | $32{,}62$ (0,31) | $6{,}61$ (**6,38**) |
| `f_m3` (Hz) | $0{,}656 \pm 0{,}016$ | $0{,}654$ (0,15) | $0{,}656$ (0,03) | $0{,}655$ (0,06) | $0{,}652$ (0,28) | $0{,}628$ (**1,75**) |
| `f_m11` (Hz) | $1{,}594 \pm 0{,}029$ | $1{,}586$ (0,28) | $1{,}588$ (0,20) | $1{,}591$ (0,10) | $1{,}581$ (**0,46**) | $1{,}589$ (0,16) |
| `log_rms_mid_1q` | $+0{,}029 \pm 0{,}060$ | $+0{,}014$ (0,24) | $+0{,}028$ (0,01) | $+0{,}029$ (0,01) | $+0{,}051$ (**0,37**) | $+0{,}009$ (0,33) |

![Hình 2. Phân bố 6 đặc trưng chủ chốt theo 6 kịch bản kết cấu](images_gd3/fig2_feature_distributions.png)

*Hình 2. Biểu đồ hộp phân bố 6 đặc trưng chủ chốt (`f_cab_4030`, `f_ratio_cab`, `snr_cab_4030_db`, `log_rms_cab_4030_4020`, `f_m3`, `log_rms_mid_1q`) qua 6 trạng thái kết cấu với $W = 30\text{ s}$, bước trượt $10\text{ s}$.*

Từ Bảng 4 và Hình 2 rút ra ba nhận xét quan trọng:
1. **Nhóm chùng dây (`D1_T10`, `D1_T20`, `D2_T45`):** Ba đặc trưng phổ dây `f_cent_4030`, `eband_ratio_4030` và `f_cab_4030` tách đơn điệu và rất mạnh ngay từ mức nhẹ `-10%` ($\Delta = 1{,}32$), tăng vọt ở `-20%` ($\Delta = 3{,}58$) và tách hoàn toàn ở `-45%` ($\Delta = 10{,}29$). Riêng ở `D1_T10`, `snr_cab_4030_db` tăng lên $36{,}65\text{ dB}$ (cao hơn `BASE` $33{,}95\text{ dB}$) — khớp hoàn toàn với hiện tượng cộng hưởng nội 1:1 dây–dầm đã phát hiện ở Giai đoạn 2.
2. **Kịch bản đứt dây (`D3_CUT`):** Do dây đứt chỉ còn nền nhiễu MEMS, `log_rms_cab_4030_4020` sụt sâu từ $+0{,}030$ xuống $-1{,}828$ ($\Delta = 14{,}78$), `snr_cab_4030_db` giảm từ $33{,}95\text{ dB}$ xuống $6{,}61\text{ dB}$ ($\Delta = 6{,}38$), đồng thời tần số tổng thể `f_m3` giảm rõ từ $0{,}656\text{ Hz}$ xuống $0{,}628\text{ Hz}$ ($\Delta = 1{,}75$).
3. **Thách thức ở kịch bản `D2_EI25`:** Giảm $25\%$ độ cứng uốn cục bộ trên $12\text{ m}$ giữa nhịp chỉ tạo độ tách đơn biến lớn nhất $\Delta = 0{,}457$ tại `f_m11` và $\Delta = 0{,}369$ tại `log_rms_mid_1q`. Điều này cho thấy các mô hình đa biến ở Giai đoạn 4 (kết hợp đồng thời nhiều đặc trưng toàn cục và không gian) sẽ đóng vai trò quyết định để cải thiện độ nhạy phát hiện `D2_EI25`.

## 5. Kiểm định tần số FFT, phép chiếu PCA và luồng chuyển tiếp

### 5.1. Kiểm định độ chính xác trích xuất tần số so với $F_{\text{base}}$

Theo yêu cầu mục 3 của Giai đoạn 5 trong lộ trình, `build_features.py` đã kiểm định sớm sai số căn bậc hai trung bình (RMSE) giữa các đỉnh tần số trích xuất qua FFT/parabolic trên toàn bộ `840` cửa sổ `BASE` (bao gồm cả biến thiên nhiệt độ $-10\text{..}+40\,^\circ\text{C}$, tải trọng xe di động và nhiễu MEMS) so với hai bộ tần số lý thuyết: FEM V2 (GĐ2) và RM Bridge (GĐ1). Kết quả được trình bày trong Bảng 5 và Hình 3.

**Bảng 5. Kiểm định sai số RMSE trích xuất tần số FFT (`BASE`, $W = 30\text{ s}$) so với tần số lý thuyết $F_{\text{base}}$**

| Mode / Dây | FFT TB $\pm$ ĐLC (Hz) | FEM V2 (Hz) | RMSE vs V2 (Hz) | RMSE vs V2 (%) | RM GĐ1 (Hz) | RMSE vs RM (%) |
|---|---:|---:|---:|---:|---:|---:|
| `f_m1` | $0{,}2733 \pm 0{,}0135$ | 0,2707 | 0,0137 | 5,08 | 0,2680 | 5,41 |
| `f_m2` | $0{,}3882 \pm 0{,}0182$ | 0,3889 | 0,0182 | 4,69 | 0,3870 | 4,72 |
| `f_m3` | $0{,}6560 \pm 0{,}0160$ | 0,6524 | 0,0164 | 2,52 | 0,6520 | 2,53 |
| `f_m5` | $0{,}8712 \pm 0{,}0228$ | 0,8746 | 0,0231 | 2,64 | 0,8790 | 2,74 |
| `f_m11` | $1{,}5938 \pm 0{,}0289$ | 1,5908 | 0,0290 | 1,82 | 1,5900 | 1,83 |
| `f_cab_4030` | $0{,}8914 \pm 0{,}0186$ | 0,9007 | 0,0208 | 2,31 | 0,8955 | 2,13 |
| `f_cab_4020` | $0{,}8923 \pm 0{,}0196$ | 0,9007 | 0,0213 | 2,37 | 0,8955 | 2,22 |

Kết quả cho thấy độ lệch trung bình (*bias*) so với FEM V2 rất nhỏ (chỉ từ $-0{,}0093$ đến $+0{,}0036\text{ Hz}$). Sai số tương đối ở Mode 1 ($5{,}08\%$) và Mode 2 ($4{,}69\%$) cao hơn các mode bậc cao ($1{,}82\text{–}2{,}64\%$) do độ phân giải gốc $\Delta f = 0{,}0333\text{ Hz}$ của cửa sổ $30\text{ s}$ chiếm tỷ lệ lớn hơn ở vùng tần số thấp, cộng thêm biên độ biến thiên nhiệt độ và kích thích cưỡng bức của xe chạy. Trên Hình 3B, khi theo dõi tần số dây `4030` qua toàn bộ 5 kịch bản còn dây (`BASE`, `D1_T10`, `D1_T20`, `D2_T45`, `D2_EI25`), các điểm trích xuất bám sát đường lý tưởng $y = x$ với tổng **$\text{RMSE} = 0{,}0212\text{ Hz}$**.

![Hình 3. Kiểm định độ chính xác trích xuất tần số FFT/parabolic so với lý thuyết F_base và theo dõi dây 4030](images_gd3/fig3_fft_vs_fbase_rmse.png)

*Hình 3. Đối chiếu tần số trích xuất FFT trên tập `BASE` với lý thuyết RM Bridge (GĐ1) và FEM V2 (GĐ2) (trái), cùng biểu đồ theo dõi tần số dây `4030` theo nhiệt độ trên 5 kịch bản còn dây với $\text{RMSE} = 0{,}0212\text{ Hz}$ (phải).*

---

### 5.2. Phép chiếu PCA 2D và bằng chứng vai trò cảm biến dây văng

Hình 4 trình bày phép chiếu PCA 2D trong đó cả `StandardScaler` và `PCA` đều chỉ được `fit` trên tập `train_normal` (588 cửa sổ) để mô phỏng trung thực điều kiện không giám sát:

* **Bộ đầy đủ 60 đặc trưng (Hình 4A):** Hai thành phần chính đầu tiên giải thích $28{,}6\%$ phương sai ($\text{PC1} = 21{,}1\%$, $\text{PC2} = 7{,}5\%$). Các cụm `D3_CUT` (đen), `D2_T45` (đỏ) và `D1_T20` (cam) dịch chuyển tách biệt rõ rệt theo trục $\text{PC2}$ ra khỏi đám mây `Train/Test Normal`, trong khi `D1_T10` (xanh lá) bắt đầu lệch nhẹ và `D2_EI25` (tím) vẫn nằm gần vùng bình thường trên mặt phẳng 2 chiều.
* **Bộ chỉ dùng dầm/tháp — 43 đặc trưng `no_cable` (Hình 4B):** Dù 2 thành phần chính giải thích $33{,}4\%$ phương sai ($\text{PC1} = 24{,}8\%$, $\text{PC2} = 8{,}6\%$), toàn bộ các cụm hư hỏng (kể cả `D2_T45` và `D3_CUT`) đều chồng lấn mạnh lên vùng `Normal` trong không gian 2D. Kết quả này là bằng chứng thực nghiệm trực tiếp khẳng định tính bắt buộc của cảm biến gia tốc ngang trên dây văng đối với bài toán SHM cầu dây văng.

![Hình 4. Phép chiếu PCA 2D kiểm tra độ tách cụm có và không có cảm biến dây](images_gd3/fig4_pca_projection.png)

*Hình 4. Phép chiếu PCA 2D (`Scaler` & `PCA` chỉ `fit` trên `train_normal`) trên bộ 60 đặc trưng đầy đủ (trái) so với bộ 43 đặc trưng loại bỏ hoàn toàn cảm biến dây (phải).*

### 5.3. Kiểm chứng luồng chuyển tiếp đột ngột (`features_transition.csv`)

Trên tệp `features_transition.csv` (61 cửa sổ trượt bước $1\text{ s}$, gồm 16 cửa sổ trước đứt $t_{\text{end}} \in [30{,}0;\,45{,}0]\text{ s}$ và 45 cửa sổ sau đứt $t_{\text{end}} \in [46{,}0;\,90{,}0]\text{ s}$):
* **Trước thời điểm đứt ($t_{\text{end}} \le 45{,}0\text{ s}$):** Trạng thái ổn định quanh giá trị `BASE` với `at_cab_4030_rms` trung bình $0{,}2380\text{ m/s}^2$, `log_rms_cab_4030_4020` $= -0{,}1602$, `snr_cab_4030_db` $= 23{,}54\text{ dB}$ và `f_m3` $= 0{,}6540\text{ Hz}$.
* **Ngay sau thời điểm đứt ($t_{\text{end}} = 46{,}0\text{ s}$):** Chỉ $1\text{ s}$ sau sự cố, `log_rms_cab_4030_4020` đã giảm xuống $-0{,}2608$, `snr_cab_4030_db` giảm còn $21{,}58\text{ dB}$ và `f_m3` dịch xuống $0{,}6466\text{ Hz}$.
* **Khi cửa sổ trượt hoàn toàn sang vùng sau đứt ($t_{\text{end}} = 75{,}0\text{ s}$):** `at_cab_4030_rms` sụt xuống nền nhiễu $0{,}0071\text{ m/s}^2$, `log_rms_cab_4030_4020` tụt sâu còn $-2{,}8062$, `snr_cab_4030_db` giảm còn $2{,}13\text{ dB}$ và `f_m3` ổn định ở $0{,}6191\text{ Hz}$.

Diễn biến mượt và nhất quán này xác nhận `features_transition.csv` hoàn toàn sẵn sàng để đo **độ trễ phát hiện** (*detection latency*) ở Giai đoạn 5 và trình diễn cảnh báo thời gian thực ở Giai đoạn 6.

---

## 6. Kết luận và định hướng bàn giao sang Giai đoạn 4

Giai đoạn 3 đã hoàn thành trọn vẹn chuỗi tiền xử lý tín hiệu và trích xuất đặc trưng đa kênh, tạo ra bộ dữ liệu sạch gồm `features.csv` (1 540 cửa sổ × 72 cột, 0 `NaN`/`Inf`, 0 chồng lấn tệp giữa các tập), `features_transition.csv` (61 cửa sổ), `feature_schema.json`, `feature_summary.json`, module lõi `signal_features.py` và 4 biểu đồ kiểm chứng.

> **Định hướng triển khai ưu tiên cho Giai đoạn 4 (Huấn luyện mô hình nhận diện bất thường):**
> 1. **`Fit` bộ chuẩn hóa duy nhất trên `train_normal` (588 cửa sổ)** và chọn ngưỡng cảnh báo $\tau$ trên `val_normal` (126 cửa sổ, ví dụ phân vị $99\%$ hoặc $\mu + 3\sigma$) trước khi mở khóa tập `test_normal` + `test_anomaly`.
> 2. **Huấn luyện và so sánh 3 họ mô hình đúng lộ trình:** (a) Chuẩn thống kê: **PCA ($T^2, Q$-statistic)** và **Khoảng cách Mahalanobis** (ưu tiên dùng tập `no_redundant` 58 đặc trưng để tránh suy biến ma trận hiệp phương sai); (b) Machine Learning nhẹ: **Isolation Forest / One-Class SVM**; (c) Deep Learning: **Autoencoder**.
> 3. **Chạy thí nghiệm *ablation* theo `feature_schema.json`:** So sánh trực tiếp `no_redundant` (58 đặc trưng có dây) với `no_cable_no_redundant` (42 đặc trưng không dây) và `traffic_invariant_no_redundant` (29 đặc trưng kháng tải xe) nhằm định lượng mức cải thiện Recall trên `D1_T10`–`D3_CUT`, giảm báo động giả (FAR) dưới xe tải nặng, và đánh giá khả năng phát hiện đa biến đối với kịch bản khó `D2_EI25`.
