# Giai đoạn 5 – Kiểm thử, Đánh giá & Kiểm chứng Độc lập

Thư mục này được **tách rạch ròi thành 2 nhánh độc lập** nhằm đảm bảo chuẩn mực khoa học, chống rò rỉ dữ liệu và minh bạch khi trình bày trước hội đồng:

1. **[`01_Internal_Bridge_Validation/`](01_Internal_Bridge_Validation/)** — **Kiểm thử độc lập trên bộ dữ liệu cầu dây văng 540 m (cùng hệ kết cấu huấn luyện ở GĐ1–4):**
   - Mở khóa tập kiểm thử đã khóa hoàn toàn trong suốt GĐ4: `test_normal` (18 tệp / 126 cửa sổ) + `test_anomaly` (100 tệp / 700 cửa sổ thuộc 5 kịch bản hư hỏng `D1_T10`, `D1_T20`, `D2_T45`, `D2_EI25`, `D3_CUT`) + luồng chuyển tiếp `features_transition.csv` (61 cửa sổ).
   - **Tuyệt đối không huấn luyện lại hay hiệu chỉnh lại ngưỡng $\tau$**: nạp trực tiếp trọng số và `thresholds.json` đã khóa từ `04_MoHinh_PhatHienBatThuong/artifacts/` (`StandardScaler`) và `artifacts_robust/` (`RobustScaler`) qua `AnomalyInferenceEngine`.
   - Đánh giá đầy đủ: ROC-AUC, PR-AUC, Precision, Recall, F1, FAR (toàn tập và xe tải nặng), độ nhạy theo từng cấp độ hư hỏng, thí nghiệm Ablation (3 tập đặc trưng), độ trễ phát hiện trên luồng chuyển tiếp (`StreamAlarmFilter(2, 3)`), đối chiếu RMSE tần số FFT với $F_{\text{base}}$ và tốc độ suy luận CPU.

2. **[`02_External_Independent_Validation/`](02_External_Independent_Validation/)** — **Kiểm chứng độc lập trên bộ dữ liệu thực tế ngoài (`dataset độc lập/`):**
   - Dành riêng cho bộ dữ liệu thực địa độc lập trong thư mục `dataset độc lập/` (khảo sát và triển khai riêng sau khi hoàn tất nhánh 1).
   - Hoàn toàn tách biệt về dữ liệu, pipeline và báo cáo để không lẫn lộn giữa kiểm thử nội bộ (cầu 540 m) và kiểm chứng ngoại vi (dữ liệu thực tế công trình khác).
