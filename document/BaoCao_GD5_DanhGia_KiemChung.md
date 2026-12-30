# ĐỀ TÀI NGHIÊN CỨU KHOA HỌC
# ĐÁNH GIÁ SỨC KHỎE CÔNG TRÌNH CẦU DÂY VĂNG (SHM)

## BÁO CÁO GIAI ĐOẠN 5
### KIỂM THỬ, ĐÁNH GIÁ MÔ HÌNH VÀ KIỂM CHỨNG ĐỘC LẬP

* **Công trình nghiên cứu chính (Nhánh 1):** Cầu dây văng 2 tháp, 3 nhịp $120 + 300 + 120 = 540\text{ m}$, 40 dây văng *semi-fan* (mở khóa tập kiểm thử GĐ1–4: 118 tệp / 826 cửa sổ + 61 cửa sổ chuyển tiếp).
* **Dữ liệu kiểm chứng độc lập ngoài (Nhánh 2):** Tháp tua-bin gió trên bờ cao 107 m (`WTG3`), cảm biến gia tốc MEMS 3 trục **ADXL355** ($\approx 889\text{ Hz}$) kết hợp SCADA trong 1 ngày (16–17/07/2025), giấy phép CC BY 4.0, DOI: `10.5281/zenodo.25674869` (Đại học Xây dựng Hà Nội – HUCE).
* **Công cụ thực hiện:** Python, module suy luận dùng chung `AnomalyInferenceEngine` (`inference.py`) và bộ lọc bền vững `StreamAlarmFilter(2, 3)` nạp trực tiếp trọng số và ngưỡng khóa từ Giai đoạn 4.
* **Sản phẩm đầu ra:** Bộ kết quả định lượng Nhánh 1 (`overall_metrics.csv`, `scenario_sensitivity.csv`, `transition_latency.csv`, `fft_rmse_verification.csv`, `inference_speed.csv`), Nhánh 2 (`e1_overall_metrics.csv`, `e2_sim_to_real.csv`, `e3_semisynthetic_sensitivity.csv`) và 10 biểu đồ kiểm chứng (`images_gd5/`).
* **Thời gian & địa điểm:** Hà Nội, tháng 12/2026.

> *Ghi chú: Bản Markdown này đồng bộ nội dung với `BaoCao_GD5_DanhGia_KiemChung.tex` (thuần `pdflatex` cho Overleaf) và `BaoCao_GD5_DanhGia_KiemChung.pdf`, đặt trong thư mục `document/` để xem trực tiếp trên GitHub và ghép vào báo cáo tổng kết Giai đoạn 6.*

---

## 1. Mục tiêu, phạm vi và nguyên tắc tách hai nhánh kiểm chứng

Sau khi khóa hoàn toàn 826 cửa sổ kiểm thử và toàn bộ trọng số mô hình ở Giai đoạn 4, **Giai đoạn 5** thực hiện đánh giá khách quan hiệu năng thực tế của hệ thống trước khi đóng gói vào Demo IoT trực tuyến (Giai đoạn 6). Để đảm bảo chuẩn mực khoa học và tránh lẫn lộn giữa bài toán mô phỏng cầu dây văng với dữ liệu đo thực địa từ công trình khác, Giai đoạn 5 được tách thành **hai nhánh độc lập**:

1. **Nhánh 1 — Kiểm thử độc lập trên cầu dây văng 540 m (`01_Internal_Bridge_Validation/`):** Mở khóa tập `test_normal` (18 tệp / 126 cửa sổ) và `test_anomaly` (100 tệp / 700 cửa sổ thuộc 5 kịch bản `D1_T10`, `D1_T20`, `D2_T45`, `D2_EI25`, `D3_CUT`) cùng luồng chuyển tiếp `features_transition.csv` (61 cửa sổ trượt bước 1 s). **Tuyệt đối không huấn luyện lại hay hiệu chỉnh lại ngưỡng $\tau$**: toàn bộ trọng số và `thresholds.json` được nạp nguyên trạng từ `artifacts/` (`StandardScaler`) và `artifacts_robust/` (`RobustScaler`).
2. **Nhánh 2 — Kiểm chứng độc lập trên dữ liệu MEMS thực địa `WTG3` (`02_External_Independent_Validation/`):** Kiểm tra khả năng tổng quát hóa của **pipeline xử lý tín hiệu và 3 họ mô hình GĐ3–4** khi chạy trên tín hiệu cảm biến MEMS thật ngoài hiện trường (không tái sử dụng trọng số của cầu 540 m). Nhóm nêu rõ giới hạn học thuật: tháp `WTG3` ở trạng thái nguyên vẹn (**không có nhãn hư hỏng kết cấu thật**), do đó nhánh này tập trung kiểm chứng độ ổn định báo động giả trên nhiễu thật (E1), khả năng chuyển giao từ mô phỏng sang thực tế *Sim-to-Real* (E2) và độ nhạy suy giảm độ cứng $EI$ bán tổng hợp trên nền nhiễu thật (E3).

---

## 2. Nhánh 1 — Kiểm thử độc lập trên cầu dây văng 540 m

### 2.1. Tổng quan hiệu năng 7 mô hình, thí nghiệm Ablation và tác động của bộ chuẩn hóa

Tập kiểm thử nội bộ gồm 826 cửa sổ độc lập ở mức tệp (`anti_leakage_verified = true`), trong đó `test_normal` có 56 cửa sổ chịu hoạt tải xe tải nặng ($\ge 1\,500\text{ kN}$), 35 cửa sổ xe siêu nặng ($\ge Q_{75} = 1\,828{,}5\text{ kN}$) và 35 cửa sổ gió mạnh ($\ge Q_{75} = 1{,}716\text{ kN/m}$). Bảng 1 tổng hợp kết quả tại ngưỡng mặc định `p99` trên bộ đầy đủ `no_redundant` ($d = 58$) cho cả hai bộ chuẩn hóa, và Bảng 2 đối chiếu trực tiếp 3 tập *ablation*.

**Bảng 1. Kết quả kiểm thử 7 mô hình trên cấu hình chính `no_redundant` ($d = 58$) tại ngưỡng `p99`**

| Mô hình | Scaler | ROC-AUC | PR-AUC | Precision | Recall | F1 | FAR | FAR xe $\ge 1500\text{ kN}$ | FAR `k=2/3` (cửa sổ / tệp) | Recall `k=2/3` (tệp) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `pca_t2` | Standard | 0,7978 | 0,9579 | 0,9814 | 0,4514 | 0,6184 | 4,76% | 8,93% | 0,79% / 5,56% | 46,0% |
| `pca_q` | Standard | 0,8056 | 0,9604 | 0,9904 | 0,4414 | 0,6107 | **2,38%** | **3,57%** | **0,00% / 0,00%** | 45,0% |
| `pca_phi` | Standard | **0,8199** | **0,9626** | 0,9743 | **0,4871** | **0,6495** | 7,14% | 12,50% | 3,18% / 11,11% | **54,0%** |
| `mahalanobis` | Standard | 0,8168 | 0,9619 | 0,9711 | 0,4800 | 0,6425 | 7,94% | 12,50% | 1,59% / 11,11% | 53,0% |
| `isoforest` | Standard | 0,7856 | 0,9464 | 0,9703 | 0,1400 | 0,2447 | 2,38% | 3,57% | 0,00% / 0,00% | 24,0% |
| `ocsvm` | Standard | 0,8101 | 0,9615 | 0,9849 | 0,4671 | 0,6337 | 3,97% | 7,14% | 1,59% / 5,56% | 51,0% |
| `autoencoder` | Standard | 0,7927 | 0,9569 | 0,9756 | 0,4571 | 0,6226 | 6,35% | 8,93% | 0,79% / 5,56% | 49,0% |
| `pca_phi` | Robust | **0,8198** | **0,9625** | 0,9744 | **0,4900** | **0,6521** | 7,14% | 12,50% | 3,18% / 11,11% | **54,0%** |
| `ocsvm` | Robust | 0,8071 | 0,9606 | **0,9907** | 0,4571 | 0,6256 | **2,38%** | **3,57%** | **0,00% / 0,00%** | 47,0% |
| `autoencoder` | Robust | 0,7831 | 0,9546 | 0,9721 | 0,4471 | 0,6125 | 7,14% | 10,71% | 0,79% / 5,56% | 46,0% |

**Bảng 2. So sánh thí nghiệm Ablation trên `StandardScaler` tại ngưỡng `p99` (và `p975` cho cấu hình tối ưu)**

| Tập đặc trưng (*subset*) | Mô hình | Ngưỡng | ROC-AUC | PR-AUC | Recall | FAR | FAR xe $\ge 1500\text{ kN}$ | FAR `k=2/3` (cửa sổ / tệp) | Recall `k=2/3` (tệp) |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `no_cable_no_redundant` ($d=42$) | `pca_phi` | `p99` | 0,5477 | 0,8575 | 0,0429 | 6,35% | 10,71% | 0,00% / 0,00% | 6,0% |
| `no_cable_no_redundant` ($d=42$) | `mahalanobis` | `p99` | 0,5512 | 0,8572 | 0,0429 | 7,14% | 12,50% | 0,79% / 5,56% | 5,0% |
| `no_cable_no_redundant` ($d=42$) | `ocsvm` | `p99` | 0,5422 | 0,8566 | 0,0586 | 8,73% | 12,50% | 2,38% / 11,11% | 9,0% |
| `no_redundant` ($d=58$) | `pca_phi` | `p99` | 0,8199 | 0,9626 | 0,4871 | 7,14% | 12,50% | 3,18% / 11,11% | 54,0% |
| `no_redundant` ($d=58$) | `ocsvm` | `p99` | 0,8101 | 0,9615 | 0,4671 | 3,97% | 7,14% | 1,59% / 5,56% | 51,0% |
| `traffic_invariant` ($d=29$) | `pca_q` | `p99` | 0,8219 | 0,9643 | 0,4871 | 3,97% | 5,36% | 3,18% / 11,11% | 55,0% |
| `traffic_invariant` ($d=29$) | `pca_phi` | `p99` | 0,8306 | 0,9655 | 0,5000 | 7,94% | 12,50% | 4,76% / 16,67% | 58,0% |
| `traffic_invariant` ($d=29$) | `mahalanobis` | `p99` | 0,8233 | 0,9639 | 0,5100 | 7,94% | 12,50% | 3,97% / 16,67% | **61,0%** |
| `traffic_invariant` ($d=29$) | `isoforest` | `p99` | 0,8319 | 0,9635 | 0,4757 | 3,97% | **3,57%** | 3,18% / 11,11% | 50,0% |
| **`traffic_invariant` ($d=29$)** | **`ocsvm`** | **`p99`** | **0,8345** | **0,9670** | **0,4900** | **3,18%** | **3,57%** | **0,79% / 5,56%** | **56,0%** |
| `traffic_invariant` ($d=29$) | `ocsvm` | `p975` | 0,8345 | 0,9670 | 0,5586 | 7,14% | 10,71% | 4,76% / 16,67% | 65,0% |
| `traffic_invariant` ($d=29$) | `autoencoder` | `p99` | 0,8041 | 0,9603 | 0,4929 | 6,35% | 8,93% | 2,38% / 11,11% | 55,0% |

Từ Bảng 1, Bảng 2, Hình 1 và Hình 2 rút ra bốn kết luận định lượng quan trọng:

1. **Cảm biến trên dây văng mang tính quyết định:** Khi loại bỏ các đặc trưng dây văng (`no_cable_no_redundant`), ROC-AUC của cả 7 mô hình tụt mạnh xuống **$0{,}513\text{–}0{,}552$** (gần mức đoán ngẫu nhiên $0{,}50$) và Recall mức tệp chỉ còn $3\%\text{–}9\%$. Kết quả này khớp hoàn toàn với phân tích cơ học ở GĐ1 và phép chiếu PCA ở GĐ3.
2. **Tập kháng hoạt tải xe (`traffic_invariant_no_redundant`, $d=29$) đạt hiệu năng tổng thể cao nhất:** Việc bỏ các đặc trưng biên độ thô nhạy với khối lượng xe giúp đồng thời nâng ROC-AUC ở mọi họ mô hình (đặc biệt `isoforest` tăng nhảy vọt từ Recall $14{,}0\%$ lên $47{,}6\%$ và ROC-AUC từ $0{,}7856$ lên $0{,}8319$). Cấu hình cân bằng tốt nhất toàn cục tại ngưỡng `p99` là **`One-Class SVM` (`Standard`, `traffic_invariant`)** với **ROC-AUC = 0,8345**, **PR-AUC = 0,9670**, **FAR toàn tập = 3,18%**, **FAR xe tải nặng = 3,57%** (0,00% dưới gió mạnh $\ge Q_{75}$), và sau lọc `StreamAlarmFilter(2, 3)` FAR mức cửa sổ chỉ còn **0,79%** (1/18 tệp).
3. **Vai trò của `StreamAlarmFilter(2, 3)` và `RobustScaler`:** Bộ lọc xác nhận $2/3$ cửa sổ liên tiếp giảm mạnh báo động giả thoáng qua — trên `no_redundant`, `pca_q` (Standard/Robust) và `ocsvm` (Robust) đều đạt **0,00% FAR ở cả mức cửa sổ lẫn mức bản ghi 90 s**. Nhìn chung `StandardScaler` và `RobustScaler` cho ROC-AUC gần tương đương nhau (chênh $< 0{,}01$), nhưng `RobustScaler` giúp `ocsvm` trên bộ 58 đặc trưng giảm FAR xe tải nặng từ $7{,}14\%$ xuống $3{,}57\%$.
4. **Cân bằng ngưỡng `p99` và `p975`:** Hạ ngưỡng từ `p99` xuống `p975` trên `ocsvm` (`traffic_invariant`) giúp tăng Recall mức tệp từ $56{,}0\%$ lên $65{,}0\%$, nhưng đẩy FAR xe tải nặng từ $3{,}57\%$ lên $10{,}71\%$. Do đó trong vận hành giám sát cầu liên tục, **`p99` kết hợp `StreamAlarmFilter(2, 3)`** là lựa chọn an toàn hơn để tránh hiện tượng "nhờn cảnh báo".

![Hình 1. Đường cong ROC và Precision-Recall của 7 mô hình trên tập kiểm thử khóa](images_gd5/fig01_internal_roc_pr.png)

*Hình 1. Đường cong ROC và Precision–Recall của 7 mô hình phát hiện bất thường trên 826 cửa sổ kiểm thử cầu dây văng 540 m.*

![Hình 2. So sánh thí nghiệm Ablation và tỷ lệ báo động giả dưới tải xe nặng](images_gd5/fig06_internal_ablation_far.png)

*Hình 2. Đối chiếu hiệu năng giữa 3 tập con đặc trưng (`no_redundant`, `no_cable`, `traffic_invariant`) và tỷ lệ báo động giả (FAR) khi có xe tải nặng $\ge 1\,500\text{ kN}$ đi qua cầu bình thường.*

---

### 2.2. Phân tích độ nhạy theo 5 cấp độ hư hỏng và bản chất con số Recall tổng thể

Con số Recall tổng thể ở mức $\approx 49\%$ (mức cửa sổ) hay $56\%\text{–}61\%$ (mức tệp) tại ngưỡng `p99` **không phản ánh mô hình yếu**, mà là trung bình cộng trên 5 kịch bản có mức độ hư hỏng chênh lệch rất xa nhau (từ nhẹ `-10%` lực căng đến đứt hoàn toàn dây). Bảng 3, Hình 3 và Hình 4 tách rõ độ nhạy trên từng kịch bản để thấy đúng bản chất vật lý.

**Bảng 3. Độ nhạy theo từng kịch bản hư hỏng trên `traffic_invariant_no_redundant` (`Standard`, `p99`; mỗi kịch bản 20 tệp / 140 cửa sổ)**

| Kịch bản | Mức độ hư hỏng | `ocsvm` ROC-AUC / Recall (cửa sổ / tệp `k=2/3`) | `pca_phi` ROC-AUC / Recall (cửa sổ / tệp `k=2/3`) | `mahalanobis` ROC-AUC / Recall (cửa sổ / tệp `k=2/3`) | `autoencoder` ROC-AUC / Recall (cửa sổ / tệp `k=2/3`) |
|---|---|---|---|---|---|
| **`D3_CUT`** | Nặng: Đứt dây `4030` | **1,0000** / **100% / 100%** | **1,0000** / **100% / 100%** | **1,0000** / **100% / 100%** | **1,0000** / **100% / 100%** |
| **`D2_T45`** | Trung bình: Chùng 45% dây `4030` | **0,9999** / **100% / 100%** | **1,0000** / **100% / 100%** | **1,0000** / **100% / 100%** | **0,9999** / **100% / 100%** |
| **`D1_T20`** | Nhẹ: Chùng 20% dây `4030` | **0,9056** / 35,7% / **65,0%** | 0,8747 / 37,1% / **65,0%** | 0,8708 / **41,4% / 85,0%** | 0,8183 / 32,1% / 55,0% |
| `D1_T10` | Rất nhẹ: Chùng 10% dây `4030` | 0,6569 / 3,6% / 5,0% | 0,6791 / 7,1% / 10,0% | 0,6426 / 5,7% / 5,0% | 0,6089 / 5,7% / 5,0% |
| `D2_EI25` | Cục bộ: Giảm 25% $EI$ đoạn 12 m | 0,6101 / 5,7% / 10,0% | 0,5993 / 5,7% / 15,0% | 0,6031 / 7,9% / 15,0% | 0,5934 / 8,6% / 15,0% |

* **Hư hỏng trung bình và nặng (`D2_T45`, `D3_CUT`):** Toàn bộ các mô hình chính (PCA, Mahalanobis, OCSVM, Autoencoder) đạt **100% Recall ở cả mức cửa sổ lẫn mức tệp**, với ROC-AUC từ $0{,}9999$ đến $1{,}0000$ và kích thước hiệu ứng Cohen's $d$ đạt $3{,}5\text{–}7{,}2$. Hệ thống phát hiện chắc chắn tuyệt đối mọi sự cố đứt dây hoặc chùng dây nghiêm trọng.
* **Ngưỡng bắt đầu phát hiện ổn định (`D1_T20` — giảm 20% lực căng dây):** Hệ thống bắt đầu phát hiện rõ ở mức chùng 20% lực căng (`ocsvm` đạt **ROC-AUC = 0,9056**, `mahalanobis` đạt **85% Recall mức tệp `k=2/3`**, `ocsvm` và `pca_phi` đạt **65% Recall mức tệp `k=2/3`**; ở mức cảnh báo thô từng tệp, cả 4 mô hình đạt **95%**).
* **Giới hạn vật lý ở `D1_T10` và `D2_EI25`:** Ở `D1_T10` (tần số dây đổi $-3{,}7\%$) và đặc biệt `D2_EI25` (giảm 25% độ cứng uốn trên đoạn chỉ dài 12 m / 300 m nhịp chính, làm tần số cầu đổi $< 0{,}5\%$), tín hiệu hư hỏng nằm trong cùng dải biến thiên với **hiệu ứng nhiệt độ môi trường** ($-10\,^\circ\text{C}$ đến $+40\,^\circ\text{C}$, làm tần số trôi $0{,}4\%\text{–}1{,}0\%$) và nhiễu tải xe. Đây là giới hạn vật lý kinh điển của hệ SHM chỉ dùng cảm biến gia tốc không bù nhiệt; muốn bắt ổn định `D1_T10` và `D2_EI25` ở mức FAR thấp cần kết hợp thêm cảm biến nhiệt độ để hồi quy khử trôi môi trường hoặc đo biến dạng cục bộ (strain gauge) tại mặt cắt giữa nhịp.

![Hình 3. Bản đồ nhiệt độ nhạy phát hiện theo 5 kịch bản hư hỏng](images_gd5/fig02_internal_scenario_heatmap.png)

*Hình 3. Bản đồ nhiệt ROC-AUC và Recall theo từng kịch bản hư hỏng (`D1_T10`, `D1_T20`, `D2_T45`, `D2_EI25`, `D3_CUT`) cho thấy ranh giới phát hiện vật lý rất rõ của hệ thống.*

![Hình 4. Ma trận nhầm lẫn của các mô hình nổi bật trên tập kiểm thử](images_gd5/fig03_internal_confusion_matrices.png)

*Hình 4. Ma trận nhầm lẫn (Confusion Matrix) ở mức cửa sổ và mức bản ghi sau lọc `StreamAlarmFilter(2, 3)` cho các mô hình tiêu biểu.*

---

### 2.3. Kiểm định phổ FFT đối chiếu $F_{\text{base}}$, độ trễ phát hiện đứt dây và tốc độ CPU

Để trả lời trực tiếp yêu cầu đối chiếu sai số tần số trích xuất qua FFT với tần số lý thuyết $F_{\text{base}}$, Bảng 4 tổng hợp chỉ số RMSE trên toàn bộ 126 cửa sổ `test_normal` và theo dõi tần số dây `4030` qua các kịch bản còn dây (có đối chiếu nhiệt độ thực tế từng bản ghi).

**Bảng 4. Kiểm định sai số RMSE của tần số trích xuất qua FFT so với $F_{\text{base}}$ (RM Bridge & FEM v2)**

| Tập đánh giá | Đặc trưng tần số | Trung bình FFT (Hz) | Tham chiếu RM (Hz) | Tham chiếu FEM v2 (Hz) | RMSE vs RM (Hz / %) | RMSE vs FEM v2 (Hz / %) |
|---|---|---:|---:|---:|---:|---:|
| `test_normal` ($n=126$) | `f_m1` (Mode 1 cầu) | 0,2753 | 0,2680 | 0,2707 | 0,0166 (6,18%) | 0,0156 (5,75%) |
| `test_normal` ($n=126$) | `f_m2` (Mode 2 cầu) | 0,3888 | 0,3870 | 0,3889 | 0,0143 (3,70%) | 0,0142 (3,65%) |
| `test_normal` ($n=126$) | `f_m3` (Mode 3 cầu) | 0,6572 | 0,6520 | 0,6524 | 0,0154 (2,36%) | 0,0153 (2,34%) |
| `test_normal` ($n=126$) | `f_m5` (Mode 5 cầu) | 0,8699 | 0,8790 | 0,8746 | 0,0258 (2,94%) | 0,0246 (2,81%) |
| `test_normal` ($n=126$) | `f_m11` (Mode 11 cầu) | 1,5896 | 1,5900 | 1,5908 | 0,0254 (1,60%) | 0,0254 (1,60%) |
| `test_normal` ($n=126$) | `f_cab_4030` (Dây `4030`) | 0,8902 | 0,8955 | 0,9007 | 0,0183 (2,05%) | 0,0204 (2,27%) |
| `test_normal` ($n=126$) | `f_cab_4020` (Dây `4020`) | 0,8918 | 0,8955 | 0,9007 | 0,0183 (2,05%) | 0,0200 (2,22%) |
| `test_D1_T10` ($n=140$) | `f_cab_4030` (so lý thuyết theo $T$) | 0,8732 | 0,8628 | 0,8628 | 0,0162 (1,87%) | 0,0162 (1,87%) |
| `test_D1_T20` ($n=140$) | `f_cab_4030` (so lý thuyết theo $T$) | 0,8442 | 0,8280 | 0,8280 | 0,0254 (3,07%) | 0,0254 (3,07%) |
| `test_D2_T45` ($n=140$) | `f_cab_4030` (so lý thuyết theo $T$) | 0,7367 | 0,7352 | 0,7352 | 0,0231 (3,14%) | 0,0231 (3,14%) |

Sai số tuyệt đối của các mode cầu và dây nằm trong khoảng $0{,}014\text{–}0{,}026\text{ Hz}$, nhỏ hơn độ phân giải bước tần số của cửa sổ 30 s ($\Delta f = 1/30 \approx 0{,}033\text{ Hz}$) nhờ nội suy đỉnh phổ parabolic trong `signal_features.py`. Riêng `f_m1` có sai số tương đối 6,18% chủ yếu vì mẫu số nhỏ ($0{,}268\text{ Hz}$). Hình 5 minh họa rõ sự dịch chuyển đỉnh phổ trước và sau khi dây `4030` bị chùng/đứt.

![Hình 5. So sánh phổ FFT trước và sau hư hỏng dây văng 4030](images_gd5/fig04_internal_fft_spectrum.png)

*Hình 5. Phổ FFT trên dây văng `4030` và dầm giữa nhịp giữa trạng thái bình thường (`BASE`) và các kịch bản hư hỏng, thể hiện rõ sự tụt tần số dây và mất đỉnh phổ khi đứt dây.*

Trên luồng chuyển tiếp đột ngột `TRANS_BASE_TO_D3_CUT.csv` (61 cửa sổ bước 1 s, cắt dây `4030` tại đúng $t = 45{,}0\text{ s}$), Bảng 5 và Hình 6 ghi nhận đồng thời độ trễ phát hiện và tốc độ suy luận trên CPU ($n = 120$ lượt chạy, $d = 58$).

**Bảng 5. Độ trễ phát hiện trên luồng `BASE -> D3_CUT` (`Standard`, `no_redundant`, `p99`) và tốc độ suy luận CPU**

| Mô hình | Báo động giả trước cắt (thô / `k=2/3`) | Độ trễ thô (s) | Độ trễ bền vững `k=2/3` (s) | Recall sau cắt (thô / `k=2/3`) | Đỉnh $z$-score sau cắt | Tốc độ CPU TB / `p95` (ms/cửa sổ) |
|---|---:|---:|---:|---:|---:|---:|
| `pca_t2` | 1 / **0** | **1,0** | **2,0** | 100% / 97,8% | 13 207,2 | 0,127 / 0,189 |
| `pca_q` | **0 / 0** | **1,0** | **2,0** | 100% / 97,8% | 112 720,4 | 0,128 / 0,184 |
| `pca_phi` | 1 / **0** | **1,0** | **2,0** | 100% / 97,8% | 74 746,3 | 0,140 / 0,191 |
| `mahalanobis` | 1 / **0** | **1,0** | **2,0** | 100% / 97,8% | 973,7 | 0,256 / 0,391 |
| `isoforest` | **0 / 0** | **1,0** | **2,0** | 100% / 97,8% | 9,0 | 8,915 / 10,159 |
| `ocsvm` | **0 / 0** | **1,0** | **2,0** | 100% / 97,8% | 4,4 | 0,150 / 0,166 |
| `autoencoder` | **0 / 0** | **1,0** | **2,0** | 100% / 97,8% | 21,7 | 0,400 / 0,587 |

Cả 7 mô hình đều đạt **0 báo động giả sau lọc `k=2/3`** trong suốt 16 cửa sổ trước thời điểm đứt dây, bật cảnh báo thô ngay tại giây $t = 46{,}0\text{ s}$ (trễ **1,0 s**) và chốt cảnh báo ĐỎ bền vững tại $t = 47{,}0\text{ s}$ (trễ **2,0 s**). Với tốc độ suy luận dưới **0,5 ms/cửa sổ** cho 6/7 mô hình trên CPU thông thường, hệ thống dư sức chạy thời gian thực theo bước trượt 1 s ở Giai đoạn 6.

![Hình 6. Diễn biến điểm bất thường theo thời gian trên kịch bản đứt dây đột ngột](images_gd5/fig05_internal_transition_score.png)

*Hình 6. Diễn biến Anomaly Score vượt ngưỡng $\tau$ (`p99`) theo thời gian thực khi dây `4030` đứt đột ngột tại $t = 45{,}0\text{ s}$, kết hợp trạng thái đèn cảnh báo bền vững `StreamAlarmFilter(2, 3)`.*

---

## 3. Nhánh 2 — Kiểm chứng độc lập trên dữ liệu MEMS thực địa `WTG3`

### 3.1. Nguồn dữ liệu và tuyên bố minh bạch về phạm vi kiểm chứng

Để trả lời câu hỏi phản biện quan trọng của hội đồng — *"Pipeline GĐ3–4 có chạy ổn định trên tín hiệu cảm biến MEMS thực tế ngoài công trình chứ không chỉ trên dữ liệu FEM mô phỏng hay không?"* — nhóm thực hiện kiểm chứng độc lập trên bộ dữ liệu công khai **`WTG3`** (`dataset độc lập/`): dao động đỉnh tháp tua-bin gió trên bờ cao 107 m, đo bằng cảm biến gia tốc MEMS 3 trục **ADXL355** ($\approx 889\text{ Hz}$) đồng bộ SCADA trong 1 ngày (16–17/07/2025, CC BY 4.0, DOI: `10.5281/zenodo.25674869`, HUCE).

**Minh bạch học thuật:** Tháp `WTG3` đang khai thác bình thường và **không có nhãn hư hỏng kết cấu thật** (*no known structural damage*). Do đó, Nhánh 2 kiểm chứng **tính tổng quát hóa của phương pháp và thuật toán GĐ3–4** (huấn luyện riêng trên dữ liệu `WTG3`, không dùng lại trọng số cầu 540 m) thông qua 3 thí nghiệm bổ trợ nhau: **E1** (dữ liệu MEMS thô cửa sổ 30 s), **E2** (chuyển giao *Sim-to-Real* trên 9 đặc trưng vật lý) và **E3** (suy giảm độ cứng $EI$ bán tổng hợp trên nền nhiễu thật).

---

### 3.2. Thí nghiệm E1 — Pipeline cửa sổ 30 s trên MEMS thô (2.350 cửa sổ)

Dữ liệu thô từ 14 bản ghi ADXL355 được cắt thành **2.350 cửa sổ 30 s không chồng lấn** (`0` giá trị lỗi) và chia theo trình tự thời gian chống rò rỉ: `train_normal = 778`, `val_normal = 200`, `test_normal_holdout = 778`, kết hợp hai trạng thái bất thường vận hành thực địa ghi nhận trong nhật ký đo là `field_install_shock = 375` (giai đoạn lắp đặt/va đập cảm biến) và `field_parked = 219` (trạng thái dừng rotor). Nhóm đánh giá trên cả bộ 18 đặc trưng (`with_tilt_18`) và bộ **chỉ giữ đặc trưng động lực học thuần túy** (`dynamic_only_17`, đã bỏ góc nghiêng tĩnh `tilt_deg` để tránh bắt lỗi quá dễ nhờ độ lệch lắp đặt).

**Bảng 6. Kết quả Thí nghiệm E1 trên 2.350 cửa sổ MEMS thật `WTG3` tại ngưỡng `p99`**

| Bộ đặc trưng | Mô hình | FAR holdout thô ($n=778$) | FAR holdout `k=2/3` | Shock ROC-AUC ($n=375$) | Shock Recall | Parked ROC-AUC ($n=219$) | Parked Recall |
|---|---|---:|---:|---:|---:|---:|---:|
| `with_tilt_18` | `pca_t2` | 1,29% | **0,00%** | 0,9985 | **100,0%** | 0,9880 | 76,7% |
| `with_tilt_18` | `mahalanobis` | 1,29% | **0,00%** | 0,9986 | **100,0%** | 0,9881 | 71,2% |
| `with_tilt_18` | `ocsvm` | 0,90% | **0,00%** | **1,0000** | **100,0%** | 0,9843 | 47,9% |
| `with_tilt_18` | `autoencoder` | 1,54% | **0,00%** | 0,9984 | **100,0%** | 0,9920 | **92,2%** |
| `dynamic_only_17` | `pca_t2` | 1,03% | **0,00%** | 0,9953 | 96,8% | 0,9864 | 64,4% |
| `dynamic_only_17` | `pca_q` | 0,90% | **0,00%** | 0,9944 | 75,5% | 0,9920 | **78,5%** |
| `dynamic_only_17` | `pca_phi` | 1,29% | **0,00%** | 0,9948 | 73,6% | 0,9888 | 62,6% |
| `dynamic_only_17` | `mahalanobis` | 1,29% | **0,00%** | 0,9949 | 83,7% | 0,9885 | 69,9% |
| `dynamic_only_17` | `isoforest` | **0,13%** | **0,00%** | 0,9972 | 66,1% | **0,9969** | 39,3% |
| **`dynamic_only_17`** | **`ocsvm`** | **0,64%** | **0,00%** | **0,9998** | **100,0%** | 0,9848 | 45,7% |
| `dynamic_only_17` | `autoencoder` | 0,64% | **0,00%** | 0,9972 | 69,9% | 0,9918 | 53,0% |

Kết quả E1 khẳng định hai điểm rất mạnh trên dữ liệu MEMS thật (Hình 7, Hình 8):
* **FAR sau lọc `StreamAlarmFilter(2, 3)` bằng đúng 0,00% trên cả 7 mô hình** xuyên suốt 778 cửa sổ kiểm thử bình thường liên tục (gần 6,5 giờ đo thực địa), chứng minh ngưỡng `p99` kết hợp bộ lọc bền vững $2/3$ kiểm soát cực tốt nhiễu phần cứng ADXL355 và biến động gió thật.
* Ngay cả khi bỏ hẳn `tilt_deg` (`dynamic_only_17`), cả 7 mô hình vẫn đạt ROC-AUC **$0{,}994\text{–}1{,}000$** khi phát hiện sự cố va đập/lắp đặt thật (`field_install_shock`), riêng **`ocsvm` đạt Recall 100,0%**.

![Hình 7. Diễn biến điểm bất thường trên chuỗi thời gian MEMS thực địa WTG3 (E1)](images_gd5/fig07_wtg3_e1_timeline.png)

*Hình 7. Chuỗi thời gian kiểm thử E1 trên cảm biến ADXL355 thực địa (`WTG3`): trạng thái lắp đặt/va đập và dừng rotor tách biệt rõ khỏi vùng khai thác bình thường ổn định.*

![Hình 8. Tổng hợp ROC-AUC và FAR của 7 mô hình trên thí nghiệm E1](images_gd5/fig08_wtg3_e1_roc_far.png)

*Hình 8. So sánh ROC-AUC và tỷ lệ báo động giả trước/sau lọc `StreamAlarmFilter(2, 3)` trên tập kiểm thử độc lập `WTG3` (E1).*

---

### 3.3. Thí nghiệm E2 (Sim-to-Real) và E3 (Bán tổng hợp suy giảm độ cứng $EI$)

Thí nghiệm **E2** sử dụng bộ 9 đặc trưng vật lý chu kỳ 10 phút (`field_features.csv` và `simulated_healthy_test.csv`) để so sánh trực tiếp hai kịch bản huấn luyện: **`sim_to_real`** (học từ 1 700 mẫu mô phỏng FEM Digital Twin, chỉnh ngưỡng trên 300 mẫu mô phỏng $\to$ kiểm thử trên 39 mẫu thực địa `holdout`) và **`real_to_real`** (học trực tiếp từ 39 mẫu thực địa, chỉnh ngưỡng trên 10 mẫu thực địa $\to$ kiểm thử trên 39 mẫu `holdout`). Thí nghiệm **E3** tiếp tục bơm dịch chuyển tần số tương ứng mức suy giảm độ cứng $-5\%$, $-10\%$ và $-20\%\,EI$ ($\Delta f \approx -2{,}5\%$, $-5{,}1\%$, $-10{,}6\%$) lên nền nhiễu thật của 39 mẫu `holdout`.

**Bảng 7. Kết quả E2 (FAR trên 39 mẫu thực địa `holdout` tại `p99`) và E3 (ROC-AUC / PR-AUC bán tổng hợp trên `freq_shape_6`)**

| Mô hình | E2 `full_9` FAR (`sim_to_real`) | E2 `full_9` FAR (`real_to_real`) | E3 ROC-AUC ($-5\%\,EI$) | E3 ROC-AUC ($-10\%\,EI$) | E3 ROC-AUC ($-20\%\,EI$) |
|---|---:|---:|---:|---:|---:|
| `pca_t2` | 12,82% | 43,59% | 0,9112 | **1,0000** | **1,0000** |
| `pca_q` | **2,56%** | **12,82%** | 0,6154* | 0,8994* | 0,9993* |
| `pca_phi` | **5,13%** | 15,39% | 0,9112 | **1,0000** | **1,0000** |
| `mahalanobis` | 12,82% | 38,46% | 0,8757 | **1,0000** | **1,0000** |
| `isoforest` | 17,95% | 25,64% | 0,6562 | 0,7692 | 0,7758 |
| `ocsvm` | 30,77% | 38,46% | **0,9172** | **1,0000** | **1,0000** |
| `autoencoder` | 28,21% | 51,28% | 0,8277 | 0,9987 | **1,0000** |

> *Ghi chú kỹ thuật quan trọng cho E2–E3:*
> 1. Trên tập con 6 chiều `freq_shape_6` ($d=6$), quy tắc giữ $\ge 95\%$ phương sai của PCA đã giữ lại đủ cả 6 thành phần chính khiến không gian phần dư $Q \equiv 0$ (ngưỡng `pca_q = 0.0` trong `e2_sim_to_real.csv`). Do đó các giá trị đánh dấu `*` của `pca_q` ở bảng trên chỉ mang ý nghĩa tham khảo; với không gian đặc trưng rất ít chiều ($d \le 6$), nên dùng `pca_t2`, `pca_phi` hoặc `mahalanobis`.
> 2. Ở E2 (`full_9`), nhánh **`sim_to_real` đạt FAR thấp hơn hẳn `real_to_real` trên cả 7/7 mô hình** (nổi bật `pca_q` chỉ **2,56%** và `pca_phi` **5,13%** so với $12{,}82\%\text{–}51{,}28\%$ ở `real_to_real`). Nguyên nhân cốt lõi là tập hiệu chỉnh thực địa `real_to_real` chỉ có $n_{\text{val}} = 10$ mẫu nên phân vị `p99` bị thiếu độ bao phủ khi điều kiện gió/nhiệt độ thay đổi trong ngày; điều này cũng lý giải vì sao trong E3 cần báo cáo chỉ số **độc lập ngưỡng (ROC-AUC / PR-AUC)** thay vì chỉ nhìn Recall tại `p99` trên nhánh `real_to_real`.

![Hình 9. So sánh tỷ lệ báo động giả Sim-to-Real và Real-to-Real trên tập WTG3 (E2)](images_gd5/fig09_wtg3_e2_sim2real.png)

*Hình 9. Đối chiếu FAR trên 39 mẫu thực địa `holdout` giữa mô hình huấn luyện bằng Digital Twin (`sim_to_real`) và mô hình huấn luyện ít mẫu thực địa (`real_to_real`).*

![Hình 10. Bản đồ nhiệt ROC-AUC cho kiểm thử bán tổng hợp suy giảm độ cứng EI (E3)](images_gd5/fig10_wtg3_e3_semisynth.png)

*Hình 10. Độ nhạy ROC-AUC theo 3 mức suy giảm độ cứng kết cấu ($-5\%$, $-10\%$, $-20\%\,EI$) trên nền nhiễu cảm biến thực địa `WTG3` (E3).*

---

## 4. Kết luận Giai đoạn 5 và cấu hình chốt bàn giao sang Giai đoạn 6

Giai đoạn 5 đã hoàn tất kiểm chứng định lượng trên cả **hai nhánh độc lập** (cầu dây văng 540 m và tháp tua-bin gió thực địa `WTG3`), đáp ứng trọn vẹn toàn bộ tiêu chí trong lộ trình nghiên cứu và cung cấp đủ cơ sở khoa học để chốt cấu hình triển khai cho **Giai đoạn 6 (Demo IoT trực tuyến)**:

1. **Cấu hình mô hình chốt cho Demo IoT Giai đoạn 6:**
   * **Tập đặc trưng & chuẩn hóa:** `traffic_invariant_no_redundant` ($d = 29$) kết hợp `StandardScaler` (`artifacts/traffic_invariant_no_redundant/`).
   * **Mô hình cảnh báo chính:** **`One-Class SVM`** (ROC-AUC $= 0{,}8345$, PR-AUC $= 0{,}9670$, FAR xe tải nặng $= 3{,}57\%$, FAR sau lọc $2/3$ mức cửa sổ $= 0{,}79\%$, Recall $= 100\%$ cho `D2_T45`/`D3_CUT`, suy luận CPU **$0{,}15\text{ ms}$**, đồng thời đạt Recall 100% / FAR 0,00% trên E1 `WTG3`).
   * **Mô hình song hành giải thích vật lý:** **`PCA` ($\Phi$ và $Q$)** (ROC-AUC $= 0{,}8306$, suy luận $0{,}13\text{–}0{,}14\text{ ms}$, rất mạnh ở kiểm chứng *Sim-to-Real* E2 với FAR $2{,}56\%\text{–}5{,}13\%$) để hiển thị song song trên bảng điều khiển giúp kỹ sư cầu đường hiểu rõ nguyên nhân lệch ngưỡng.
   * **Cơ chế kích hoạt đèn cảnh báo:** Ngưỡng `p99` kết hợp bộ lọc bền vững **`StreamAlarmFilter(2, 3)`** — cân bằng tối ưu giữa chống báo động giả xe tải nặng (FAR $\le 0{,}79\%$ trên cầu, $0{,}00\%$ trên MEMS thật) và tốc độ phản ứng sự cố đứt dây (**2,0 giây**).
2. **Định hướng trực tiếp cho Giai đoạn 6:** Đóng gói luồng phát giả lập cảm biến (`TRANS_BASE_TO_D3_CUT.csv` và các kịch bản `BASE`/`D2_T45`) qua MQTT/WebSocket về Web Dashboard thời gian thực sử dụng đúng `signal_features.py` và `AnomalyInferenceEngine`, sau đó ghép nối báo cáo GĐ1–GĐ6 thành bản thuyết minh NCKH hoàn chỉnh.
