# Nhánh 1 – Kiểm thử Độc lập trên Bộ Dữ Liệu Cầu Dây Văng 540 m (`Internal Bridge Validation`)

## 1. Nguyên tắc chống rò rỉ dữ liệu
- **Phân vùng kiểm thử đã khóa từ GĐ4:** `test_normal` (18 tệp / 126 cửa sổ) + `test_anomaly` (100 tệp / 700 cửa sổ = 5 kịch bản $\times$ 20 tệp) + luồng chuyển tiếp `features_transition.csv` (61 cửa sổ, cắt dây `4030` tại $t = 45{,}0\text{ s}$).
- **Trọng số & ngưỡng khóa tuyệt đối:** Nạp trực tiếp từ `04_MoHinh_PhatHienBatThuong/artifacts/` (`StandardScaler`) và `artifacts_robust/` (`RobustScaler`) qua `AnomalyInferenceEngine`; không `fit` lại mô hình hay chỉnh lại $\tau$.

## 2. Chạy tái lập
```bash
python 05_DanhGia_KiemChung/01_Internal_Bridge_Validation/evaluate_internal.py
python 05_DanhGia_KiemChung/01_Internal_Bridge_Validation/plot_internal_evaluation.py
```

## 3. Cấu trúc kết quả
- `results/overall_metrics.csv`: Bảng tổng hợp 7 mô hình $\times$ 3 tập *ablation* $\times$ 2 bộ chuẩn hóa $\times$ 4 ngưỡng (`p95`, `p975`, `p99`, `mu_plus_3sigma`), gồm ROC-AUC, PR-AUC, Precision, Recall, F1, FAR, FAR xe tải nặng ($\ge 1500\text{ kN}$), FAR/Recall sau lọc `StreamAlarmFilter(2, 3)` mức cửa sổ và mức bản ghi 90 s.
- `results/scenario_sensitivity.csv`: Độ nhạy (ROC-AUC, PR-AUC, Cohen's $d$, Window Recall, File-level `k=2/3` Recall) riêng từng kịch bản `D1_T10`, `D1_T20`, `D2_T45`, `D2_EI25`, `D3_CUT`.
- `results/transition_latency.csv`: Độ trễ phát hiện thô và bền vững (`k=2, m=3`) trên luồng chuyển tiếp `BASE -> D3_CUT`.
- `results/fft_rmse_verification.csv`: Đối chiếu RMSE tần số trích xuất qua FFT với $F_{\text{base}}$ (RM Bridge & FEM v2) và tần số lý thuyết có hiệu ứng nhiệt độ.
- `results/inference_speed.csv`: Thời gian suy luận trung bình & `p95` (ms/cửa sổ trên CPU) phục vụ GĐ6 IoT.
- `figures/fig1..fig6*.png`: Bộ 6 biểu đồ kiểm chứng phục vụ báo cáo GĐ5 & bảo vệ hội đồng.
