# Nhánh 2 – Kiểm chứng Độc lập trên Bộ Dữ Liệu Thực Địa WTG3 (`External Independent Validation`)

## 1. Nguồn dữ liệu & phạm vi
- **Bộ dữ liệu:** `dataset độc lập/` — Dao động đỉnh tháp tua-bin gió trên bờ cao 107 m (`WTG3`), đo bằng cảm biến gia tốc MEMS 3 trục **ADXL355** (~889 Hz) kết hợp SCADA trong 1 ngày (16–17/07/2025). Giấy phép **CC BY 4.0**, DOI: `10.5281/zenodo.25674869` (Đại học Xây dựng Hà Nội – HUCE).
- **Giới hạn nhãn (minh bạch học thuật):** Tháp nguyên vẹn, **không có nhãn hư hỏng kết cấu thật** (*no known damage*). Do đó nhánh này kiểm chứng **tính tổng quát hóa của thuật toán GĐ3–4** trên dữ liệu MEMS thật (không dùng lại trọng số cầu 540 m).

## 2. Chạy tái lập
```bash
python 05_DanhGia_KiemChung/02_External_Independent_Validation/extract_wtg3_raw_windows.py
python 05_DanhGia_KiemChung/02_External_Independent_Validation/evaluate_external_wtg3.py
python 05_DanhGia_KiemChung/02_External_Independent_Validation/plot_external_evaluation.py
```

## 3. Cấu trúc thí nghiệm & kết quả
- **E1 – Pipeline cửa sổ 30 s trên MEMS thô (`results/e1_overall_metrics.csv`, `results/wtg3_raw_windows_30s.csv`):**
  - 2.350 cửa sổ 30 s không chồng lấn (`0` NaN), chia theo thời gian không rò rỉ: `train_normal = 778`, `val_normal = 200`, `test_normal_holdout = 778`, `field_install_shock = 375`, `field_parked = 219`.
  - **`FAR` sau lọc bền vững `StreamAlarmFilter(2, 3)` trên `test_normal_holdout` (778 cửa sổ) = `0,00%` ở cả 7 mô hình** trên cả hai tập `with_tilt_18` và `dynamic_only_17`.
  - Phát hiện sự cố lắp đặt/va đập thật (`field_install_shock`, $n=375$): ROC-AUC **0,994–1,000**; ngay cả khi bỏ `tilt_deg` (`dynamic_only_17`), **One-Class SVM** vẫn đạt Recall **100%**.
- **E2 – Đánh giá Sim-to-Real trên 9 đặc trưng vật lý (`results/e2_sim_to_real.csv`):**
  - `sim_to_real` (train FEM `n_tr=1700, n_val=300` → test thật `n=39`) đạt FAR rất thấp ở `pca_q` (**2,56%**) và `pca_phi` (**5,13%**), thấp hơn hẳn `real_to_real` ít mẫu (`n_tr=39, n_val=10`), chứng minh hiệu quả của huấn luyện dựa trên FEM Digital Twin và tầm quan trọng của cỡ mẫu `val_normal` đủ lớn khi hiệu chỉnh phân vị `p99`.
- **E3 – Kiểm thử bán tổng hợp suy giảm độ cứng $EI$ (`results/e3_semisynthetic_sensitivity.csv`):**
  - Trên nền nhiễu thật `holdout` ($n=39$), các mô hình tuyến tính/kernel/DL đạt ROC-AUC **0,80–0,93** ở mức −5% $EI$ ($\Delta f \approx -2{,}5\%$) và **0,999–1,000** ở mức −10% và −20% $EI$.
- **Biểu đồ kiểm chứng (`figures/`):**
  - `fig1_e1_raw_mems_timeline.png`
  - `fig2_e1_roc_and_far_summary.png`
  - `fig3_e2_sim_to_real_far.png`
  - `fig4_e3_semisynthetic_roc_heatmap.png`
