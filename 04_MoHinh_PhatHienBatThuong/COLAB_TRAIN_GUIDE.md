# Hướng dẫn Huấn luyện Giai đoạn 4 trên Google Colab

Tài liệu này hướng dẫn chạy trọn bộ huấn luyện `04_MoHinh_PhatHienBatThuong/train_all.py` trên Google Colab (CPU hoặc GPU T4) và đồng bộ thư mục `artifacts/` về máy cục bộ phục vụ GĐ5 & GĐ6.

> **Lưu ý dung lượng:** GĐ4 **chỉ cần ~2 MB dữ liệu đầu vào** từ GĐ3 (`features.csv`, `features_transition.csv`, `feature_schema.json`), **không cần** tải ~200 MB file CSV thô của GĐ2 lên Colab.

---

## Bước 1. Chuẩn bị Runtime trên Colab

1. Mở [Google Colab](https://colab.research.google.com/) và tạo Notebook mới.
2. Vào **Runtime → Change runtime type**:
   - **Hardware accelerator:** chọn `T4 GPU` (tăng tốc Autoencoder) hoặc `CPU` (vẫn đủ chạy toàn bộ 3 tập ablation trong ~1–2 phút vì `train_normal` chỉ có 588 cửa sổ).

---

## Bước 2. Lấy mã nguồn & dữ liệu GĐ3

Chọn **1 trong 2 cách**:

### Cách A — Clone trực tiếp từ GitHub (khuyên dùng)
```python
!git clone https://github.com/<USERNAME>/bridge-shm-anomaly-detection.git
%cd /content/bridge-shm-anomaly-detection
```

### Cách B — Gắn Google Drive (nếu chưa đẩy lên GitHub)
Upload thư mục dự án (chỉ cần `03_XuLyTinHieu_DacTrung/features*.csv`, `feature_schema.json` và `04_MoHinh_PhatHienBatThuong/`) lên `MyDrive/bridge-shm-anomaly-detection/`, rồi chạy:
```python
from google.colab import drive
drive.mount('/content/drive')
%cd /content/drive/MyDrive/bridge-shm-anomaly-detection
```

---

## Bước 3. Đồng bộ phiên bản thư viện (tránh lỗi `joblib` khi mang về máy)

Máy cục bộ chạy `scikit-learn==1.7.0` và `joblib==1.5.1`. Cài đồng bộ trước khi train để file `.joblib` nạp không lỗi ở GĐ5/GĐ6:

```python
!pip install -q "scikit-learn==1.7.0" "joblib==1.5.1"
```

Kiểm tra nhanh môi trường & thiết bị:
```python
import torch, sklearn, numpy, pandas, joblib
print("Device:", "cuda (" + torch.cuda.get_device_name(0) + ")" if torch.cuda.is_available() else "cpu")
print(f"sklearn={sklearn.__version__} | numpy={numpy.__version__} | pandas={pandas.__version__} | joblib={joblib.__version__} | torch={torch.__version__}")
```

---

## Bước 4. Kiểm tra dữ liệu đầu vào GĐ3

```python
import os
for rel in [
    "03_XuLyTinHieu_DacTrung/features.csv",
    "03_XuLyTinHieu_DacTrung/features_transition.csv",
    "03_XuLyTinHieu_DacTrung/feature_schema.json",
]:
    assert os.path.exists(rel), f"Thieu file: {rel}"
    print(f"OK: {rel} ({os.path.getsize(rel)/1024:.1f} KB)")
```

---

## Bước 5. Chạy huấn luyện trọn bộ 3 họ mô hình × 3 tập Ablation

```python
!python 04_MoHinh_PhatHienBatThuong/train_all.py \
    --data-dir 03_XuLyTinHieu_DacTrung \
    --out-dir 04_MoHinh_PhatHienBatThuong/artifacts \
    --seed 20261226
```

Sau khi chạy xong, kiểm tra tóm tắt huấn luyện và ngưỡng hiệu chỉnh trên `val_normal`:
```python
import json
with open("04_MoHinh_PhatHienBatThuong/artifacts/train_summary.json", encoding="utf-8") as f:
    summary = json.load(f)
print(json.dumps(summary, indent=2, ensure_ascii=False))
```

*(Tùy chọn)* Thử so sánh với `RobustScaler`:
```python
!python 04_MoHinh_PhatHienBatThuong/train_all.py \
    --scaler robust \
    --out-dir 04_MoHinh_PhatHienBatThuong/artifacts_robust \
    --seed 20261226
```

---

## Bước 6. Kiểm thử nhanh `inference.py` trước khi tải về

Đảm bảo toàn bộ artifact vừa train load được bằng CPU và trả đúng hợp đồng `{score, threshold, ratio, is_anomaly}`:

```python
import sys, pandas as pd
sys.path.insert(0, "04_MoHinh_PhatHienBatThuong")
from inference import AnomalyInferenceEngine, StreamAlarmFilter

df = pd.read_csv("03_XuLyTinHieu_DacTrung/features.csv")
sample = df[df["split"] == "val_normal"].iloc[0].to_dict()

engine = AnomalyInferenceEngine("04_MoHinh_PhatHienBatThuong/artifacts/no_redundant")
for m in engine.list_models():
    print(m, "->", engine.score_window(sample, m))

alarm = StreamAlarmFilter(k=2, m=3)
print("Demo k-of-m (2/3):", alarm.filter_sequence([False, True, False, True, True]))
```

---

## Bước 7. Đóng gói & tải `artifacts/` về máy cục bộ

- **Nếu dùng Cách B (Google Drive):** `artifacts/` đã nằm sẵn trên Drive, chỉ cần đồng bộ về thư mục `04_MoHinh_PhatHienBatThuong/artifacts/` trên máy.
- **Nếu dùng Cách A (Colab local disk):** Nén và tải về máy:
```python
!zip -r /content/gd4_artifacts.zip 04_MoHinh_PhatHienBatThuong/artifacts
from google.colab import files
files.download("/content/gd4_artifacts.zip")
```
Giải nén vào đúng đường dẫn `04_MoHinh_PhatHienBatThuong/artifacts/` trong repo trên máy tính.

---

## Lưu ý xử lý sự cố thường gặp

- **`InconsistentVersionWarning` khi load `.joblib` ở máy cục bộ:** Kiểm tra `artifacts/env_versions.json` xem `scikit-learn` trên Colab đã đúng `1.7.0` chưa; nếu khác, chạy lại từ Bước 3.
- **Lỗi `Attempting to deserialize object on a CUDA device` khi chạy máy không có GPU:** `models_ae.py` đã chuyển trọng số về CPU trước khi `torch.save()` và `inference.py` luôn nạp bằng `map_location="cpu", weights_only=True`.
- **Mất kết nối Colab giữa chừng:** Toàn bộ pipeline chạy chỉ ~1–2 phút nên hiếm khi timeout; nếu muốn lưu dài hạn không lo mất file, ưu tiên dùng **Cách B (Google Drive)**.
