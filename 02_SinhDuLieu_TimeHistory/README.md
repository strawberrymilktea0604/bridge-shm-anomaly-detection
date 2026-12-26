# Giai đoạn 2 – Sinh bộ dữ liệu lịch sử thời gian (Time-History) đa kênh

Thư mục này triển khai **Giai đoạn 2** của đề tài phát hiện bất thường kết cấu cầu dây văng dựa trên bộ giải FEM 2D kế thừa từ `01_MoHinh_RMBridge/gen_cdv.py` (đã đối chứng với RM Bridge Enterprise 2025, sai lệch tần số tối đa **0,34%**).

Không ghi đè hay chỉnh sửa bất kỳ file nào của Giai đoạn 1.

## 1. Hai nâng cấp kỹ thuật chính so với Giai đoạn 1

1. **Chia nhỏ 4 dây văng chủ chốt (`4019, 4020, 4029, 4030`)** thành `8` phần tử con/dây có kể ma trận độ cứng hình học $K_g(T)$ do lực căng dây:
   - Tổng mô hình nâng cấp: **251 nút**, **288 phần tử**, **714 bậc tự do tự do**.
   - Sinh được **dao động ngang cục bộ của dây** với sai lệch so với công thức giải tích taut-string chỉ **0,12% – 0,59%**:
     - `BASE`: `f1_4030 = 0,9007 Hz` (giải tích `0,8955 Hz`, `+0,59%`)
     - `D1_T10`: `f1_4030 = 0,8636 Hz` (`+0,12%`)
     - `D1_T20`: `f1_4030 = 0,8329 Hz` (`+0,54%`)
     - `D2_T45`: `f1_4030 = 0,7368 Hz` (`+0,31%`)
     - `D2_EI25`: `f1_4030 = 0,9012 Hz` (`+0,59%`)
     - `D3_CUT`: dây `4030` đứt, lực dồn sang dây đối xứng `4020` làm `f1_4020` tăng lên `0,9398 Hz`.
2. **Thiết kế 10 kênh cảm biến đều hoạt động (loại bỏ hoàn toàn kênh chết do khóa gối `uy = 0`)**:

| Kênh | Nút | Tọa độ (m) | Bậc tự do | Ý nghĩa |
|---|---|---|---|---|
| `ax_T1_top` | 2021 | (120, 80) | `ux` | Gia tốc dọc cầu đỉnh tháp T1 |
| `ax_T2_top` | 3021 | (420, 80) | `ux` | Gia tốc dọc cầu đỉnh tháp T2 |
| `ay_main_1q` | 1066 | (195, 0) | `uy` | Gia tốc đứng 1/4 nhịp chính (nhạy mode 2 & mất đối xứng) |
| `ay_main_mid` | 1091 | (270, 0) | `uy` | Gia tốc đứng giữa nhịp chính (nhạy mode 1, 3, 5) |
| `ay_main_3q` | 1116 | (345, 0) | `uy` | Gia tốc đứng 3/4 nhịp chính (gần vùng hư hỏng T2) |
| `ax_T1_bear` | 1041 | (120, 0) | `ux` | Gia tốc dọc cầu gối dầm T1 |
| `ax_T2_bear` | 1141 | (420, 0) | `ux` | Gia tốc dọc cầu gối dầm T2 |
| `ax_A2_bear` | 1181 | (540, 0) | `ux` | Gia tốc dọc cầu gối mố A2 |
| `at_cab_4030` | giữa 4030 | trên dây | `a_perp` | Gia tốc ngang cục bộ dây 4030 (T2 – hư hỏng) |
| `at_cab_4020` | giữa 4020 | trên dây | `a_perp` | Gia tốc ngang cục bộ dây 4020 (T1 – đối xứng lành) |

## 2. Cấu hình tích phân & nhiễu cảm biến

- **Bộ giải động lực học:** Newmark-β có tiêu tán số tần số cao (`γ = 0,55, β = 0,275625` — khử hoàn toàn rung giả tần số Nyquist 50 Hz) kết hợp phân tích thưa **Sparse LU (`splu`)** trên toàn bộ 714 bậc tự do.
- **Khởi động mượt (Burn-in):** `ramp-in` cosine trong `5 s` đầu (`F[0] = 0`) và cắt bỏ `10 s` quá độ ban đầu trước khi cộng nhiễu MEMS và lưu CSV.
- **Cản Rayleigh:** `C = αM + βK` với tỷ lệ cản `ζ = 1,5%`, neo tại `f1 = 0,268 Hz` và `f2 = 2,50 Hz`.
- **Tần số lấy mẫu:** `fs = 100 Hz`.
- **Lưu ý đối chiếu tần số:** do chia nhỏ 4 dây chủ chốt có $K_g(T)$, tần số mode 1 của mô hình GĐ2 là `0,2707 Hz` (lệch `+1,0%` so với `0,268 Hz` của RM Bridge GĐ1).
- **Tải trọng ngẫu nhiên cho mỗi bản ghi:**
  - `2–6` xe tải 2–3 trục di động (dựa trên HL-93 có scale), vận tốc `10–25 m/s`, có ripple động do gồ ghề mặt đường.
  - Gió nền lọc thông thấp (phổ Davenport đơn giản) trên dầm, tháp (tương quan không gian `70%` giữa T1–T2 để ổn định Spatial Ratio) và kích thích gió nhẹ trên 4 dây văng.
  - Biến thiên nhiệt độ `-10 °C` đến `+40 °C` (gốc `20 °C`), ảnh hưởng đến mô đun đàn hồi bê tông `Ec` (`±1,2–1,8%`) và lực căng dây.
- **Giả lập cảm biến MEMS:** cộng nhiễu trắng Gaussian RMS `0,5–2,0 mg` + trôi DC chậm `0,2–1,2 mg`.

## 3. Cấu trúc bộ dữ liệu đầu ra

- `data/train_normal/BASE_001.csv` … `BASE_120.csv`: **120** bản ghi trạng thái bình thường (`90 s`, `9000` mẫu/kênh) — dùng chia 70/15/15 theo file ở GĐ3–GĐ4.
- `data/test_anomaly/<SCENARIO>_001.csv` … `020.csv`: **100** bản ghi hư hỏng (`20` bản ghi × `5` kịch bản: `D1_T10`, `D1_T20`, `D2_T45`, `D2_EI25`, `D3_CUT`) — chỉ dùng kiểm thử.
- `data/demo_transition/TRANS_BASE_TO_D3_CUT.csv`: **1** bản ghi chuyển tiếp dài `90 s` (`BASE` từ `0–45 s`, đứt dây `4030` đột ngột tại `t = 45,0 s`, `D3_CUT` từ `45–90 s`) — phục vụ Demo IoT ở GĐ6.
- `metadata.csv`: bảng mô tả đầy đủ nhãn, kịch bản, số xe, vận tốc, tải trọng, gió, nhiệt độ, `Ec_scale`, `T_4030_kN`, `f1_4030_Hz`, mức nhiễu MEMS và `seed` tái lập.
- `sensor_layout.json` & `dataset_summary.json`: cấu hình cảm biến và thống kê tổng hợp.
- `figures/`: 5 biểu đồ kiểm chứng chất lượng dữ liệu.

## 4. Cách chạy lại

```bash
python 02_SinhDuLieu_TimeHistory/bridge_fem_v2.py      # Kiểm tra mô hình & tần số cục bộ dây
python 02_SinhDuLieu_TimeHistory/generate_dataset.py   # Sinh toàn bộ 221 file CSV + metadata
python 02_SinhDuLieu_TimeHistory/plot_diagnostics.py   # Xuất 5 hình kiểm chứng
```
