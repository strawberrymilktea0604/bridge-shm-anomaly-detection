# ĐỀ TÀI NGHIÊN CỨU KHOA HỌC
# ĐÁNH GIÁ SỨC KHỎE CÔNG TRÌNH CẦU DÂY VĂNG (SHM)

## BÁO CÁO GIAI ĐOẠN 4
### XÂY DỰNG VÀ HUẤN LUYỆN MÔ HÌNH PHÁT HIỆN BẤT THƯỜNG KHÔNG GIÁM SÁT

* **Công trình giả định:** Cầu dây văng 2 tháp, 3 nhịp $120 + 300 + 120 = 540\text{ m}$, 40 dây văng semi-fan (kế thừa Giai đoạn 1–3)
* **Tiêu chuẩn tham chiếu:** TCVN 11823:2017 – Thiết kế cầu đường bộ; AASHTO LRFD Bridge Design Specifications
* **Công cụ thực hiện:** Python 3.13, `scikit-learn 1.7.0`, `PyTorch 2.14.1+cu130` (huấn luyện trên Google Colab GPU, `seed = 20261226`)
* **Sản phẩm đầu ra:** 3 họ mô hình (7 chỉ số bất thường) $\times$ 3 tập đặc trưng *ablation* $\times$ 2 bộ chuẩn hóa (`artifacts/` và `artifacts_robust/`), `thresholds.json`, module suy luận dùng chung `inference.py`, bộ lọc bền vững `StreamAlarmFilter(k, m)` và 4 hình kiểm chứng
* **Thời gian & địa điểm:** Hà Nội, tháng 12/2026

> *Ghi chú: Bản Markdown này đồng bộ nội dung với `BaoCao_GD4_MoHinh_PhatHienBatThuong.tex` và `BaoCao_GD4_MoHinh_PhatHienBatThuong.pdf`, đặt trong thư mục `document/` để thuận tiện xem trực tiếp trên GitHub và tổng hợp báo cáo Giai đoạn 6.*

---

## 1. Mục tiêu và phạm vi Giai đoạn 4

Kế thừa chuỗi dữ liệu sạch từ các giai đoạn trước — **Giai đoạn 1** dựng và kiểm chứng mô hình RM Bridge ($f_1 = 0{,}268\text{ Hz}$, sai lệch RM $\leftrightarrow$ Python $\le 0{,}34\%$), **Giai đoạn 2** sinh 221 tệp gia tốc 10 kênh sạch ($f_s = 100\text{ Hz}$, $90\text{ s}$) và **Giai đoạn 3** trích xuất bảng 60 đặc trưng vật lý chưa chuẩn hóa (`features.csv`: 1 540 cửa sổ $\times$ 72 cột, `overlap = 0` tệp giữa các tập) — **Giai đoạn 4** tập trung xây dựng, huấn luyện và hiệu chỉnh ngưỡng cho hệ thống mô hình phát hiện bất thường một lớp (*One-Class / Unsupervised Anomaly Detection*) với 4 mục tiêu trọng tâm:

1. **Thực thi quy trình chống rò rỉ dữ liệu nghiêm ngặt:** Khóa hoàn toàn 826 cửa sổ kiểm thử (`test_normal` và `test_anomaly`); mọi bộ chuẩn hóa (*scaler*) và trọng số mô hình chỉ được `fit` trên tập `train_normal` (588 cửa sổ / 84 tệp), còn việc dừng sớm (*early stopping*) và hiệu chỉnh ngưỡng cảnh báo $\tau$ chỉ sử dụng `val_normal` (126 cửa sổ / 18 tệp).
2. **Cài đặt đồng bộ 3 họ mô hình theo đúng lộ trình:** (a) Chuẩn thống kê: **PCA ($T^2, Q, \Phi$)** và **Khoảng cách Mahalanobis** điều chuẩn Ledoit–Wolf; (b) Machine Learning nhẹ cho biên IoT: **Isolation Forest** và **One-Class SVM**; (c) Deep Learning: **Denoising MLP Autoencoder** (PyTorch).
3. **Huấn luyện song song trên 3 tập con *ablation* và 2 bộ chuẩn hóa:** Thực hiện đầy đủ trên `no_redundant` ($d = 58$), `no_cable_no_redundant` ($d = 42$) và `traffic_invariant_no_redundant` ($d = 29$) với cả `StandardScaler` (`artifacts/`) lẫn `RobustScaler` (`artifacts_robust/`) nhằm chuẩn bị đối chứng toàn diện cho Giai đoạn 5.
4. **Đóng gói giao diện suy luận dùng chung (`inference.py`):** Chuẩn hóa quy ước chiều điểm số (*score càng cao = càng bất thường*), xuất 4 mức ngưỡng cảnh báo (`p95`, `p975`, `p99`, `mu_plus_3sigma`) kèm bộ lọc bền vững theo thời gian `StreamAlarmFilter(k, m)` để dùng thống nhất giữa Giai đoạn 5 (đánh giá ngoại tuyến) và Giai đoạn 6 (Demo IoT trực tuyến).

---

## 2. Quy trình chống rò rỉ dữ liệu, chuẩn hóa và cấu hình Ablation

### 2.1. Phân chia dữ liệu và cơ chế khóa tập kiểm thử

Trong `train_all.py`, trước khi bắt đầu huấn luyện, hàm `verify_zero_file_overlap()` tự động kiểm chứng lại tập tên tệp giữa 4 phân vùng của `features.csv` để đảm bảo không tồn tại bất kỳ tệp nào giao nhau. Tập kiểm thử gồm `test_normal` (126 cửa sổ) và `test_anomaly` (700 cửa sổ) bị **khóa hoàn toàn** trong suốt Giai đoạn 4 (Bảng 1).

**Bảng 1. Vai trò của từng phân vùng dữ liệu trong pipeline huấn luyện Giai đoạn 4 (`train_summary.json`)**

| Phân vùng (`split`) | Số tệp | Số cửa sổ | Vai trò trong Giai đoạn 4 | Ghi chú chống rò rỉ |
|---|---:|---:|---|---|
| `train_normal` | 84 | 588 | `fit` bộ chuẩn hóa và toàn bộ 3 họ mô hình | Duy nhất dùng để ước lượng tham số mô hình và $c_{T^2}, c_Q$ |
| `val_normal` | 18 | 126 | Hiệu chỉnh ngưỡng $\tau$ và *early stopping* Autoencoder | Không tham gia cập nhật trọng số hay ma trận hiệp phương sai |
| `test_normal` + `test_anomaly` | 118 | 826 | **Khóa hoàn toàn** (chỉ mở ở Giai đoạn 5) | Không đọc vào bất kỳ bước `fit`, chọn siêu tham số hay ngưỡng nào |

### 2.2. Ba tập con đặc trưng Ablation và hai chiến lược chuẩn hóa

Kế thừa siêu dữ liệu từ `feature_schema.json` (GĐ3), toàn bộ 3 họ mô hình được huấn luyện độc lập trên 3 tập con đã loại bỏ 2 đặc trưng đa cộng tuyến (`log_rms_3q_1q` và `f_diff_cab`):

* **`no_redundant` ($d = 58$, cấu hình chính):** Giữ đầy đủ đặc trưng thời gian, tần số và không gian trên cả dầm, tháp và dây văng.
* **`no_cable_no_redundant` ($d = 42$, kiểm chứng vai trò cảm biến dây):** Loại bỏ toàn bộ 16 đặc trưng có sử dụng tín hiệu dây `4030`/`4020` (cùng 1 đặc trưng dư thừa còn lại).
* **`traffic_invariant_no_redundant` ($d = 29$, kiểm chứng kháng hoạt tải xe):** Chỉ giữ các đặc trưng tần số và tỷ số không gian ít nhạy độ lớn tải trọng xe nhằm giảm báo động giả (FAR) khi xe tải nặng đi qua.

Để đánh giá độ nhạy của từng mô hình trước đuôi phân bố nặng của các đặc trưng thời gian (như `kurt` và `crest`), nhóm chạy song song hai cấu hình chuẩn hóa lưu riêng biệt:

1. **`StandardScaler` (`artifacts/`):** Chuẩn hóa theo trung bình và độ lệch chuẩn ($z = (x - \mu)/\sigma$) tính trên `train_normal`.
2. **`RobustScaler` (`artifacts_robust/`):** Chuẩn hóa theo trung vị và khoảng tứ phân vị ($z = (x - \text{median})/\text{IQR}$) tính trên `train_normal`, giúp hạn chế tác động của các cửa sổ có xe tải siêu nặng.

Riêng với **One-Class SVM** và **Autoencoder**, vector sau chuẩn hóa được cắt nhẹ (*clipping*) trong miền $[-6;\,6]$ (`DEFAULT_CLIP_VALUE = 6.0`) nhằm tránh bão hòa nhân RBF hoặc bùng nổ gradient do ngoại lai đơn lẻ; các mô hình thống kê (PCA, Mahalanobis) và Isolation Forest dùng trực tiếp vector đã chuẩn hóa.

---

## 3. Cơ sở toán học và kiến trúc 3 họ mô hình phát hiện bất thường

Toàn bộ 7 bộ phát hiện (*detectors*) được chuẩn hóa về chung một quy ước: **điểm số $s(\mathbf{x})$ càng lớn thì mức độ bất thường càng cao**, và kích hoạt cảnh báo thô khi $s(\mathbf{x}) > \tau$.

### 3.1. Họ 1 – Chuẩn thống kê (`models_stat.py`)

* **PCA ($T^2$, $Q$/SPE và $\Phi$ — `PCAT2QDetector`):** Phân rã SVD trên ma trận `train_normal` đã chuẩn hóa và giữ lại $k$ thành phần chính đầu tiên sao cho tổng phương sai tích lũy đạt $\ge 95\%$ (`PCA_VARIANCE_RATIO = 0.95`). Với mỗi mẫu $\mathbf{x} \in \mathbb{R}^d$, phép chiếu $\mathbf{z} = \mathbf{P}^\top (\mathbf{x} - \bar{\mathbf{x}})$ và tái tạo $\hat{\mathbf{x}} = \bar{\mathbf{x}} + \mathbf{P}\mathbf{z}$ cho ba chỉ số bổ trợ nhau:
  $$T^2(\mathbf{x}) = \sum_{j=1}^{k} \frac{z_j^2}{\lambda_j}, \qquad Q(\mathbf{x}) = \left\|\mathbf{x} - \hat{\mathbf{x}}\right\|_2^2, \qquad \Phi(\mathbf{x}) = \frac{Q(\mathbf{x})}{c_Q} + \frac{T^2(\mathbf{x})}{c_{T^2}}$$
  trong đó $T^2$ (Hotelling's $T^2$) đo độ lệch **trong** không gian con chính, $Q$ (SPE) đo sai số phá vỡ tương quan **ngoài** không gian con chính, còn $\Phi$ gộp hai thành phần bằng các hệ số chuẩn hóa $c_{T^2}, c_Q$ lấy tại phân vị $95\%$ trên `train_normal` (đảm bảo không rò rỉ `val_normal`).
* **Khoảng cách Mahalanobis điều chuẩn Ledoit–Wolf (`MahalanobisDetector`):** Với số chiều $d \in \{29, 42, 58\}$ và $n_{\text{train}} = 588$, ma trận hiệp phương sai mẫu có thể kém ổn định khi nghịch đảo. Mô hình áp dụng ước lượng co Ledoit–Wolf $\hat{\boldsymbol{\Sigma}}_{\text{LW}} = (1 - \lambda)\mathbf{S} + \lambda \mu_{\text{tr}}\mathbf{I}_d$ để tính khoảng cách Mahalanobis:
  $$D_M(\mathbf{x}) = \sqrt{(\mathbf{x} - \hat{\boldsymbol{\mu}})^\top \hat{\boldsymbol{\Sigma}}_{\text{LW}}^{-1} (\mathbf{x} - \hat{\boldsymbol{\mu}})}$$

![Hình 1. Đường cong phương sai tích lũy PCA và hệ số điều chuẩn Ledoit–Wolf](images_gd4/fig1_pca_variance_and_shrinkage.png)

*Hình 1. Đường cong phương sai tích lũy PCA trên tập `train_normal` với mốc cắt 95% (trái) và hệ số co hiệp phương sai Ledoit–Wolf $\lambda$ qua 3 tập con đặc trưng và 2 bộ chuẩn hóa (phải).*

### 3.2. Họ 2 – Machine Learning nhẹ cho biên IoT (`models_ml.py`)

* **Isolation Forest (`IsolationForestDetector`):** Xây dựng rừng $300$ cây phân hoạch ngẫu nhiên (`max_samples = 256`, `contamination = "auto"`, `random_state = 20261226`). Do điểm bất thường dễ bị cô lập ở độ sâu ngắn hơn, chỉ số bất thường được lấy bằng đảo dấu hàm quyết định: $s_{\text{IF}}(\mathbf{x}) = -\text{decision\_function}(\mathbf{x})$.
* **One-Class SVM (`OneClassSVMDetector`):** Sử dụng nhân phi tuyến RBF (`gamma = "scale"`, `nu = 0.03`, cắt miền $[-6;\,6]$) để bao quanh vùng mật độ cao của trạng thái `BASE` trong không gian đặc trưng. Chỉ số bất thường được tính tương tự bằng $s_{\text{OCSVM}}(\mathbf{x}) = -\text{decision\_function}(\mathbf{x})$.

### 3.3. Họ 3 – Deep Learning: Denoising MLP Autoencoder (`models_ae.py`)

Để tránh mạng tự mã hóa học hàm đồng nhất (*identity mapping*) trên tập huấn luyện cỡ vừa ($588$ cửa sổ), kiến trúc `MLPAutoencoder` áp dụng đồng thời bốn cơ chế điều chuẩn: (1) **nút cổ chai co giãn theo số chiều đầu vào $d$** ($[32, 16, 8]$ cho $d=58$; $[24, 12, 6]$ cho $d=42$; $[20, 10, 5]$ cho $d=29$); (2) chuẩn hóa `LayerNorm` + hàm kích hoạt mượt `SiLU`; (3) `Dropout(0.10)` ở các tầng ẩn; và (4) nhiễu Gaussian khử nhiễu $\tilde{\mathbf{x}} = \mathbf{x} + \boldsymbol{\epsilon}$ ($\sigma = 0{,}05$) trong lúc huấn luyện nhưng tối thiểu hóa MSE so với đầu vào sạch $\mathbf{x}$.

Mạng được tối ưu bằng `AdamW` ($\text{lr} = 10^{-3}$, `weight_decay` $= 10^{-4}$, `batch_size` $= 32$, `max_epochs` $= 300$, dừng sớm `patience` $= 25$ theo `val_mse` trên `val_normal`). Trọng số tốt nhất luôn được chuyển về CPU trước khi lưu (`autoencoder.pt`) để nạp an toàn không cần GPU ở GĐ5–6. Khi suy luận, điểm bất thường là sai số căn bậc hai trung bình (RMSE) tái tạo:

$$s_{\text{AE}}(\mathbf{x}) = \sqrt{\frac{1}{d}\sum_{i=1}^{d}\left(x_i - \hat{x}_i\right)^2}$$

**Bảng 2. Tổng hợp siêu tham số và thông số hội tụ của 3 họ mô hình trên 6 cấu hình huấn luyện (`train_summary.json`)**

| Bộ chuẩn hóa | Tập con (`subset`) | $d$ | PCA $k$ (% var) | LW $\lambda$ | Kiến trúc AE | AE Best Epoch | AE Train MSE | AE Best Val MSE | Thời gian (s) |
|---|---|---:|---:|---:|---|---:|---:|---:|---:|
| `Standard` | `no_redundant` | 58 | 27 (95,18%) | 0,0355 | `[32, 16, 8]` | 207 / 232 | 0,5198 | 0,5201 | 22,68 |
| `Standard` | `no_cable_no_redundant` | 42 | 20 (95,49%) | 0,0285 | `[24, 12, 6]` | 130 / 155 | 0,5632 | 0,5454 | 10,32 |
| `Standard` | `traffic_invariant_no_redundant` | 29 | 18 (96,00%) | 0,0648 | `[20, 10, 5]` | 257 / 282 | 0,5951 | 0,5734 | 18,21 |
| `Robust` | `no_redundant` | 58 | 26 (95,38%) | 0,0703 | `[32, 16, 8]` | 212 / 237 | 0,4190 | 0,4215 | 16,79 |
| `Robust` | `no_cable_no_redundant` | 42 | 19 (95,25%) | 0,0550 | `[24, 12, 6]` | **300 / 300** | 0,4164 | 0,4025 | 18,88 |
| `Robust` | `traffic_invariant_no_redundant` | 29 | 16 (95,35%) | 0,0885 | `[20, 10, 5]` | 96 / 121 | 0,5467 | 0,5101 | 8,02 |

---

## 4. Kết quả huấn luyện, hiệu chỉnh ngưỡng và phân tích kỹ thuật

### 4.1. Hiệu chỉnh 4 mức ngưỡng cảnh báo trên `val_normal`

Hàm `compute_thresholds()` trong `calibration.py` tính đồng thời 4 mức ngưỡng trên $n_{\text{val}} = 126$ cửa sổ bình thường: `p95`, `p975` (dự phòng ổn định cho kích thước mẫu validation vừa phải), `p99` (mặc định theo lộ trình) và $\mu + 3\sigma$. Bảng 3 và Hình 2 trình bày kết quả hiệu chỉnh chi tiết cho cấu hình chính `no_redundant` ($d = 58$).

**Bảng 3. Phân bố điểm trên `val_normal` ($n = 126$) và 4 mức ngưỡng cảnh báo $\tau$ cho cấu hình chính `no_redundant` ($d = 58$)**

| Mô hình | Scaler | Val TB $\pm$ ĐLC | Min – Max | `p95` | `p975` | **`p99`** | $\mu + 3\sigma$ |
|---|---|---:|---:|---:|---:|---:|---:|
| `pca_t2` | Standard | $26{,}720 \pm 11{,}674$ | 8,238 – 87,323 | 44,547 | 51,463 | **61,420** | 61,741 |
| `pca_q` | Standard | $3{,}001 \pm 1{,}328$ | 0,878 – 9,511 | 4,763 | 6,706 | **7,830** | 6,984 |
| `pca_phi` | Standard | $1{,}138 \pm 0{,}435$ | 0,467 – 3,661 | 1,962 | 2,098 | **2,176** | 2,441 |
| `mahalanobis` | Standard | $6{,}615 \pm 1{,}192$ | 4,125 – 12,026 | 8,645 | 9,217 | **9,581** | 10,192 |
| `isoforest` | Standard | $-0{,}076 \pm 0{,}029$ | $-0{,}122$ – 0,024 | $-0{,}021$ | $-0{,}009$ | **0,0075** | 0,0116 |
| `ocsvm` | Standard | $-0{,}320 \pm 0{,}264$ | $-0{,}894$ – 0,354 | 0,109 | 0,155 | **0,295** | 0,472 |
| `autoencoder` | Standard | $0{,}705 \pm 0{,}151$ | 0,397 – 1,145 | 0,985 | 1,027 | **1,109** | 1,160 |
| `pca_t2` | Robust | $25{,}789 \pm 11{,}744$ | 7,790 – 88,988 | 44,478 | 49,150 | **61,727** | 61,021 |
| `pca_q` | Robust | $2{,}109 \pm 0{,}938$ | 0,700 – 5,963 | 3,874 | 4,656 | **4,987** | 4,923 |
| `pca_phi` | Robust | $1{,}079 \pm 0{,}411$ | 0,437 – 3,377 | 1,868 | 1,901 | **2,091** | 2,313 |
| `mahalanobis` | Robust | $6{,}242 \pm 1{,}135$ | 3,875 – 11,249 | 8,007 | 8,547 | **9,012** | 9,648 |
| `isoforest` | Robust | $-0{,}076 \pm 0{,}029$ | $-0{,}122$ – 0,024 | $-0{,}021$ | $-0{,}009$ | **0,0075** | 0,0116 |
| `ocsvm` | Robust | $-0{,}325 \pm 0{,}260$ | $-0{,}877$ – 0,363 | 0,079 | 0,163 | **0,310** | 0,454 |
| `autoencoder` | Robust | $0{,}636 \pm 0{,}133$ | 0,362 – 1,068 | 0,853 | 0,933 | **0,997** | 1,035 |

![Hình 2. So sánh dải phân bố chuẩn hóa và 4 mức ngưỡng cảnh báo trên val_normal](images_gd4/fig2_val_score_thresholds_main.png)

*Hình 2. Phân bố chuẩn hóa $z = (s - \mu_{\text{val}})/\sigma_{\text{val}}$ trên tập `val_normal` ($n = 126$) cùng 4 mức ngưỡng hiệu chỉnh (`p95`, `p975`, `p99`, $\mu + 3\sigma$) cho 7 mô hình ở tập chính `no_redundant` với `StandardScaler` (trái) và `RobustScaler` (phải).*

### 4.2. So sánh hai bộ chuẩn hóa, 3 tập Ablation và tính sẵn sàng triển khai IoT

Đối chiếu Bảng 2, Bảng 3, Bảng 4 và Hình 3 rút ra năm nhận xét kỹ thuật quan trọng:

1. **Tính bất biến của Isolation Forest trước phép biến đổi tuyến tính:** Điểm số và toàn bộ 4 mức ngưỡng của `isoforest` giữa `StandardScaler` và `RobustScaler` trùng khớp tuyệt đối trên cả 3 tập con (ví dụ `p99 = 0,00747` ở `no_redundant`, `0,00463` ở `no_cable_no_redundant`, `-0,00230` ở `traffic_invariant_no_redundant`). Đây là hệ quả toán học đúng bản chất vì các nhánh rẽ cây quyết định chỉ phụ thuộc thứ tự đơn điệu của từng trục đặc trưng.
2. **Tác động của `RobustScaler` lên PCA, Mahalanobis và Autoencoder:** Chuẩn hóa bằng IQR nén hiệu quả các đuôi lệch phải do xung xe nặng, giúp giảm số thành phần PCA cần giữ ở mốc $95\%$ ($27 \to 26$, $20 \to 19$, $18 \to 16$), hạ mạnh sai số tái tạo $Q$ trên `val_normal` (`p99`: $7{,}830 \to 4{,}987$) và hạ `best_val_mse` của Autoencoder trên cả 3 tập con (từ $0{,}5201 \to 0{,}4215$ ở `no_redundant`). Đồng thời, hệ số co Ledoit–Wolf tăng nhẹ ($0{,}0355 \to 0{,}0703$) do phân bố sau IQR có độ nhọn đuôi lớn hơn.
3. **Autoencoder không bị quá khớp (*overfitting*):** Trên tất cả 6 cấu hình, `final_train_mse` và `best_val_mse` bám rất sát nhau (chênh lệch $< 0{,}04$), chứng tỏ cơ chế `Denoising + Dropout + LayerNorm + AdamW` kiểm soát tốt độ khái quát hóa dù chỉ có 588 cửa sổ huấn luyện. Lưu ý nhỏ: duy nhất nhánh `Robust / no_cable_no_redundant` đạt `best_epoch = 300/300` (chạm trần số epoch tối đa trước khi dừng sớm), có thể ghi nhận làm điểm đối chiếu hoặc mở rộng lên 400 epoch nếu cần tinh chỉnh thêm.
4. **Hành vi đuôi phân bố và lựa chọn ngưỡng:** Như thể hiện ở Hình 2 và Hình 4, các chỉ số thống kê (`pca_t2`, `pca_q`, `pca_phi`, `mahalanobis`) có đuôi lệch phải rõ (một vài cửa sổ `val_normal` có xe nặng đẩy $T^2$ lên tới $87{,}3$ và $Q$ tới $9{,}5$), trong khi `ocsvm` và `autoencoder` có đuôi gọn hơn ($z_{\max} \approx 2{,}6\text{–}3{,}2$). Do $n_{\text{val}} = 126$ tương đối nhỏ nên phân vị `p99` chỉ dựa trên $1\text{–}2$ giá trị đuôi lớn nhất; vì vậy GĐ5 nên đánh giá song song các chỉ số **độc lập ngưỡng** (ROC-AUC, PR-AUC) và so sánh FAR/Recall giữa `p99` với `p975`.
5. **Tốc độ huấn luyện và dung lượng phù hợp biên IoT:** Toàn bộ pipeline 3 tập con chạy trong **53,58 s** (`Standard`) và **43,78 s** (`Robust`) trên GPU Google Colab. Dung lượng tệp lưu trữ rất gọn: `scaler.joblib` ($1{,}6\text{ KB}$), `pca_t2q.joblib` ($14{,}5\text{ KB}$), `autoencoder.pt` ($27{,}8\text{ KB}$), `ocsvm.joblib` ($37{,}4\text{ KB}$), `mahalanobis.joblib` ($53{,}7\text{ KB}$), chỉ riêng `isoforest.joblib` (300 cây) là $3{,}12\text{ MB}$ — hoàn toàn đáp ứng triển khai suy luận thời gian thực trên thiết bị biên hoặc máy chủ IoT nhẹ.

**Bảng 4. Tóm tắt ngưỡng `p99` (và `p95` trong ngoặc) trên hai tập Ablation phụ (`train_summary.json`)**

| Mô hình | `no_cable` – Std | `no_cable` – Rob | `traffic_inv` – Std | `traffic_inv` – Rob |
|---|---:|---:|---:|---:|
| `pca_t2` | 49,867 (34,873) | 47,932 (35,215) | 42,045 (37,316) | 39,517 (35,707) |
| `pca_q` | 3,947 (3,396) | 3,227 (2,692) | 3,983 (2,973) | 3,386 (2,423) |
| `pca_phi` | 2,143 (1,655) | 2,104 (1,702) | 2,318 (2,103) | 1,946 (1,827) |
| `mahalanobis` | 8,317 (7,119) | 7,952 (6,951) | 7,066 (6,784) | 6,994 (6,661) |
| `isoforest` | 0,0046 (-0,0246) | 0,0046 (-0,0246) | -0,0023 (-0,0194) | -0,0023 (-0,0194) |
| `ocsvm` | 0,196 (0,073) | 0,178 (0,081) | 0,354 (0,184) | 0,288 (0,179) |
| `autoencoder` | 1,141 (1,005) | 1,030 (0,903) | 1,143 (1,063) | 1,186 (1,094) |

![Hình 3. So sánh hội tụ Autoencoder, dung lượng triển khai và thời gian huấn luyện](images_gd4/fig3_scaler_ablation_comparison.png)

*Hình 3. Đối chiếu toàn diện 3 tập con và 2 bộ chuẩn hóa: (A) MSE tái tạo Train so với Val của Autoencoder; (B) Số epoch hội tụ; (C) Dung lượng tệp mô hình phục vụ triển khai Edge IoT; (D) Thời gian huấn luyện trên Google Colab GPU.*

![Hình 4. Biểu đồ kiểm soát PCA (T2, Q, Phi) và hiệu chỉnh 4 mức ngưỡng trên val_normal](images_gd4/fig4_pca_t2_q_val_calibration.png)

*Hình 4. Phân bố các cửa sổ `train_normal` ($n = 588$) và `val_normal` ($n = 126$) trong mặt phẳng kiểm soát PCA $(T^2, Q)$ kèm biên ngưỡng `p95`, `p99` và đường đồng mức $\Phi$ (trái), cùng biểu đồ tần suất chỉ số $\Phi$ trên `val_normal` với 4 mức ngưỡng $\tau$ (phải).*

---

## 5. Kiến trúc suy luận dùng chung và lưu ý kỹ thuật chuyển giao

Module `inference.py` đóng gói toàn bộ luồng suy luận cho cả đánh giá ngoại tuyến (GĐ5) và giám sát trực tuyến (GĐ6):

* **Lớp `AnomalyInferenceEngine(artifact_dir)`:** Tự động nạp `scaler.joblib`, 5 tệp mô hình và `thresholds.json`. Hàm `score_window(feat_dict, model_name)` trả về từ điển chuẩn gồm `score`, `threshold`, `margin = score - threshold`, `z_score`, `norm_score` (chuẩn hóa về $0$ tại $\mu_{\text{val}}$ và $1$ tại $\tau$), `ratio` (chỉ tính khi $\tau > 10^{-12}$ để tránh đảo dấu với ngưỡng âm của `isoforest`/`ocsvm`) và cờ `is_anomaly`.
* **Bộ lọc bền vững thời gian `StreamAlarmFilter(k=2, m=3)`:** Chỉ bật cảnh báo ĐỎ khi có ít nhất $k = 2$ trong $m = 3$ cửa sổ trượt liên tiếp vượt ngưỡng $\tau$, giúp triệt tiêu báo động giả tức thời do xe tải nặng đơn lẻ đi qua mà vẫn đảm bảo phát hiện nhanh sự cố đứt dây.
* **Lưu ý tương thích môi trường triển khai (`env_versions.json`):** Do mô hình được huấn luyện trên Colab với `scikit-learn 1.7.0` và `numpy 2.4.6`, khi chạy GĐ5–6 trên máy cục bộ cần đồng bộ phiên bản `scikit-learn`/`numpy` tương thích để tránh cảnh báo `InconsistentVersionWarning` lúc giải tuần tự hóa `.joblib`, đồng thời bổ sung thư mục `04_MoHinh_PhatHienBatThuong` vào `sys.path` để nạp đúng các lớp tùy biến (`PCAT2QDetector`, `MahalanobisDetector`, `IsolationForestDetector`, `OneClassSVMDetector`).

---

## 6. Kết luận và định hướng bàn giao sang Giai đoạn 5

Giai đoạn 4 đã hoàn thiện trọn vẹn pipeline huấn luyện 3 họ mô hình phát hiện bất thường không giám sát trên 3 tập con đặc trưng và 2 bộ chuẩn hóa, tuân thủ nghiêm ngặt nguyên tắc khóa tập kiểm thử (`test_normal` và `test_anomaly` = 826 cửa sổ chưa từng chạm tới) và bàn giao đầy đủ trọng số, bảng ngưỡng `thresholds.json` cùng giao diện suy luận `inference.py`.

> **Định hướng triển khai ưu tiên cho Giai đoạn 5 (Kiểm thử, Đánh giá & Phân tích kết quả):**
> 1. **Mở khóa tập kiểm thử (`126` cửa sổ `test_normal` + `700` cửa sổ `test_anomaly`):** Lập bảng so sánh 7 mô hình theo **ROC-AUC**, **PR-AUC**, **Precision**, **Recall**, **F1-score** và **FAR** (tỷ lệ báo động giả dưới tải xe nặng) ở cả hai mức ngưỡng `p99` và `p975`, đối chiếu trực tiếp `StandardScaler` với `RobustScaler`.
> 2. **Phân tích độ nhạy theo từng cấp độ hư hỏng và thí nghiệm Ablation:** Đo Recall riêng cho từng kịch bản (`D1_T10`, `D1_T20`, `D2_T45`, `D2_EI25`, `D3_CUT`) trên cả 3 tập `no_redundant`, `no_cable_no_redundant` và `traffic_invariant_no_redundant` để chứng minh định lượng giá trị của cảm biến dây và khả năng phát hiện đa biến đối với kịch bản khó `D2_EI25`.
> 3. **Đo độ trễ phát hiện (*detection latency*) trên luồng chuyển tiếp:** Chạy `AnomalyInferenceEngine` kết hợp `StreamAlarmFilter(2, 3)` trên `features_transition.csv` (61 cửa sổ bước $1\text{ s}$) để vẽ đồ thị *Anomaly Score* vượt ngưỡng $\tau$ theo thời gian thực và chọn mô hình tốt nhất đưa vào Demo IoT Giai đoạn 6.
