# Giai đoạn 3 – Tiền xử lý tín hiệu & Trích xuất đặc trưng

Thư mục này triển khai **Giai đoạn 3** của đề tài phát hiện bất thường kết cấu cầu dây văng dựa trên `221` tệp CSV từ `02_SinhDuLieu_TimeHistory/`.

## 1. Cấu trúc tệp

- `signal_features.py`: Module lõi dùng chung cho cả huấn luyện (GĐ4) và luồng IoT thời gian thực (GĐ6), gồm `preprocess_window()`, `extract_window_features()` và `get_feature_schema()`.
- `build_features.py`: Script thực hiện file-level split (`seed = 20261226`), cắt cửa sổ trượt `W = 30 s`, trích xuất đặc trưng đa luồng cho toàn bộ `221` tệp và kiểm định RMSE tần số.
- `plot_feature_diagnostics.py`: Xuất 4 biểu đồ kiểm chứng chất lượng tiền xử lý và độ tách cụm đặc trưng.
- `features.csv`: **1 540** dòng × `72` cột (`12` cột metadata + `60` đặc trưng số). Không chứa `NaN`/`Inf` và **chưa** chuẩn hóa `StandardScaler` (sẽ fit riêng trên `train_normal` ở GĐ4 để tránh rò rỉ dữ liệu).
- `features_transition.csv`: **61** dòng trượt bước `1 s` trên `TRANS_BASE_TO_D3_CUT.csv`, dùng mốc thời gian nhân quả `t_end_s = 30,0..90,0 s` (cột `is_post_cut = 1` khi `t_end_s > 45,0 s`).
- `feature_schema.json`: Định nghĩa tường minh `60` đặc trưng kèm nhãn phân loại (`group`, `uses_cable`, `traffic_sensitive`, `collinear_redundant`) và các tập con `subsets` (`full`, `no_redundant`, `no_cable`, `traffic_invariant`, ...).
- `feature_summary.json`: Thống kê chia tập, kết quả kiểm định RMSE tần số so với $F_{\text{base}}$ và bảng độ tách biệt Cohen's $d$.
- `figures/`: `fig1_preprocessing_check.png` … `fig4_pca_projection.png`.

## 2. Quy trình tiền xử lý & chống rò rỉ dữ liệu

1. **File-level split trước khi cắt cửa sổ** (`seed = 20261226`, `overlap = 0` file):
   - `train_normal`: `84` tệp `BASE` → `588` cửa sổ
   - `val_normal`: `18` tệp `BASE` → `126` cửa sổ
   - `test_normal`: `18` tệp `BASE` → `126` cửa sổ
   - `test_anomaly`: `100` tệp (`5 × 20`) → `700` cửa sổ
2. **Tiền xử lý từng cửa sổ `W = 30 s` (`3 000` mẫu @ `100 Hz`):**
   - Khử trôi tuyến tính (`scipy.signal.detrend(..., type='linear')`).
   - Lọc thông dải **Butterworth SOS bậc 4 zero-phase** (`sosfiltfilt`):
     - Nhánh chính `0,10–25,0 Hz` cho đặc trưng miền thời gian & miền tần số.
     - Nhánh kết cấu hẹp `0,15–5,0 Hz` cho **Spatial Ratio** (giảm nhiễu nền MEMS ở kênh gối `ax_T1_bear`).
3. **Phổ tần số:** Cửa sổ Hann + zero-padding `nfft = 16384` + nội suy parabol đỉnh log-phổ.

## 3. Bộ 60 đặc trưng (`feature_schema.json`)

| Nhóm | Số lượng | Nội dung chính |
|---|---:|---|
| **A. Miền thời gian** | `24` | `rms`, `peak`, `crest`, `kurt` trên 6 kênh chính (`ax_T1_top`, `ax_T2_top`, `ay_main_1q`, `ay_main_mid`, `ay_main_3q`, `at_cab_4030`) |
| **B. Miền tần số** | `22` | Đỉnh tần số `f_m1`, `f_m2`, `f_m3`, `f_m5`, `f_m11`; `f_cab_4030`, `f_cab_4020`, trọng tâm phổ dây, `eband_ratio_4030`, `snr_cab_4030_db`, `snr_cab_4020_db`; tỷ lệ năng lượng thấp/cao tần `0,1–2,5 / 2,5–25 Hz` trên 7 kênh; 3 tỷ số tần số kháng nhiệt (`f_m3/f_m1`, `f_m5/f_m1`, `f_m11/f_m1`) |
| **C. Liên cảm biến** | `14` | `log10` tỷ số RMS (`0,15–5 Hz`) giữa các cặp nút (`T2/T1`, `mid/1q`, `mid/3q`, `3q/1q`, `bT2/bT1`, `4030/4020`); `log10` tỷ số năng lượng phổ dây, `f_ratio_cab`, `f_diff_cab`; 5 tỷ số biên độ đỉnh phổ mode 1, 2, 3, 5, 11 |

## 4. Kết quả kiểm định nhanh

**Đối chiếu tần số FFT (`BASE`, `W = 30 s`) so với $F_{\text{base}}$:**

| Mode / Dây | FFT TB ± Std (Hz) | FEM V2 (Hz) | RMSE vs V2 (Hz / %) | RM GĐ1 (Hz) | RMSE vs RM (Hz / %) |
|---|---:|---:|---:|---:|---:|
| `f_m1` | 0,2733 ± 0,0135 | 0,2707 | 0,0137 (5,08%) | 0,2680 | 0,0145 (5,41%) |
| `f_m2` | 0,3882 ± 0,0182 | 0,3889 | 0,0182 (4,69%) | 0,3870 | 0,0182 (4,72%) |
| `f_m3` | 0,6560 ± 0,0160 | 0,6524 | 0,0164 (2,52%) | 0,6520 | 0,0165 (2,53%) |
| `f_m5` | 0,8712 ± 0,0228 | 0,8746 | 0,0231 (2,64%) | 0,8790 | 0,0241 (2,74%) |
| `f_m11` | 1,5938 ± 0,0289 | 1,5908 | 0,0290 (1,82%) | 1,5900 | 0,0291 (1,83%) |
| `f_cab_4030` | 0,8914 ± 0,0186 | 0,9007 | 0,0208 (2,31%) | 0,8955 | 0,0191 (2,13%) |
| `f_cab_4020` | 0,8923 ± 0,0196 | 0,9007 | 0,0213 (2,37%) | 0,8955 | 0,0198 (2,22%) |

**Độ tách biệt nổi bật (Cohen's $d$ so với `BASE`):**
- `D1_T10`: `eband_ratio_4030` ($d = 1{,}32$), `f_cent_4030` ($d = 1{,}24$), `f_cab_4030` ($d = 0{,}98$)
- `D1_T20`: `f_cent_4030` ($d = 3{,}58$), `eband_ratio_4030` ($d = 3{,}24$), `f_cab_4030` ($d = 2{,}53$)
- `D2_T45`: `f_cent_4030` ($d = 10{,}29$), `f_cab_4030` ($d = 8{,}31$), `f_ratio_cab` ($d = 6{,}58$)
- `D2_EI25`: `f_m11` ($d = 0{,}46$), `log_rms_mid_1q` ($d = 0{,}37$), `f_m5` ($d = 0{,}36$)
- `D3_CUT`: `log_rms_cab_4030_4020` ($d = 14{,}78$), `log_p_cab_4030_4020` ($d = 13{,}53$), `snr_cab_4030_db` ($d = 6{,}38$), `f_m3` ($d = 1{,}75$)

## 5. Cách chạy lại

```bash
python 03_XuLyTinHieu_DacTrung/build_features.py
python 03_XuLyTinHieu_DacTrung/plot_feature_diagnostics.py
```
