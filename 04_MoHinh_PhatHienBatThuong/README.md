# Giai đoạn 4 – Xây dựng & Huấn luyện mô hình phát hiện bất thường

Thư mục này triển khai pipeline huấn luyện 3 họ mô hình phát hiện bất thường **chỉ học trên trạng thái bình thường (`train_normal`)** và hiệu chỉnh ngưỡng trên `val_normal`, sẵn sàng bàn giao sang GĐ5 (đánh giá) và GĐ6 (Demo IoT thời gian thực).

## 1. Cấu trúc tệp

- `config.py`: Siêu tham số cố định (`SEED = 20261226`), đường dẫn mặc định và danh sách 3 tập con đặc trưng.
- `models_stat.py`: `PCAT2QDetector` (`pca_t2`, `pca_q`, `pca_phi`) và `MahalanobisDetector` (Ledoit-Wolf shrinkage).
- `models_ml.py`: `IsolationForestDetector` và `OneClassSVMDetector` (RBF, có tùy chọn clip `[-6, 6]`).
- `models_ae.py`: `AutoencoderDetector` (PyTorch Denoising MLP Autoencoder co giãn kiến trúc theo số chiều `d`, early stopping trên `val_normal`, lưu trọng số trên CPU).
- `calibration.py`: Tính 4 mức ngưỡng (`p95`, `p975`, `p99`, `mu_plus_3sigma`) trên `val_normal` và bộ lọc bền vững thời gian `StreamAlarmFilter(k, m)`.
- `train_all.py`: Script huấn luyện trọn bộ trên 3 tập ablation (`no_redundant`, `no_cable_no_redundant`, `traffic_invariant_no_redundant`). Tập `test_normal` và `test_anomaly` **bị khóa hoàn toàn**.
- `inference.py`: Giao diện suy luận dùng chung (`AnomalyInferenceEngine`, `score_window`, `StreamAlarmFilter`) cho GĐ5 và GĐ6.
- `COLAB_TRAIN_GUIDE.md`: Hướng dẫn từng bước chạy huấn luyện trên Google Colab.

## 2. Chạy huấn luyện

```bash
python 04_MoHinh_PhatHienBatThuong/train_all.py \
    --data-dir 03_XuLyTinHieu_DacTrung \
    --out-dir 04_MoHinh_PhatHienBatThuong/artifacts \
    --seed 20261226
```

Sau khi chạy xong, toàn bộ mô hình và ngưỡng được lưu trong `04_MoHinh_PhatHienBatThuong/artifacts/<subset>/` gồm:
`scaler.joblib`, `pca_t2q.joblib`, `mahalanobis.joblib`, `isoforest.joblib`, `ocsvm.joblib`, `autoencoder.pt`, `ae_meta.json`, `thresholds.json`.
