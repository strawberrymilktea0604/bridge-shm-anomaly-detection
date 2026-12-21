# Giai đoạn 1 – Mô hình cầu dây văng 2 tháp trên RM Bridge (số liệu giả định, theo TCVN 11823:2017 / AASHTO LRFD)

Ngày lập: 02/12/2026. Tài liệu gốc (`Sức khỏe kết cấu new (1).pdf`) không có kích thước cầu, nên toàn bộ thông số dưới đây là **giả định**. Vật liệu, tải trọng và kiểm toán lấy theo TCVN 11823:2017 (tương đương AASHTO LRFD). Muốn đổi thông số thì sửa biến `P` ở đầu `gen_cdv.py`, rồi chạy lại.

## 1. Thông số giả định

| Hạng mục | Giá trị |
|---|---|
| Sơ đồ | 3 nhịp liên tục 120 + 300 + 120 = 540 m, 2 tháp, 2 mặt phẳng dây, dây dạng semi-fan |
| Mô hình | Phẳng 2D (X dọc cầu, Y hướng lên): 223 nút, 260 phần tử (180 dầm dài 3 m, 40 tháp, 40 dây) |
| Bê tông C50 (TCVN 11823-5) | f'c = 50 MPa. γc = 2240 + 2,29·f'c + 80 (cốt thép) = 2 435 kg/m³, tức 23,88 kN/m³. Ec = 0,043·K1·γc^1,5·√f'c = 34 738 MPa. G = E/2,4 = 14 474 MPa |
| Dầm chủ | BTCT DƯL 2 sườn biên, B = 25 m: A = 12,0 m², Iz = 8,0 m⁴ |
| Tĩnh tải phần 2 | DC2 (lan can, gờ, tiện ích) = 25 kN/m. DW (lớp phủ 75 mm × 22,5 m × 22,07 kN/m³) = 37,25 kN/m |
| Đối trọng nhịp biên | 228,4 kN/m |
| Tháp | BTCT C50. Chân tháp ở cao độ −40 m, đỉnh tháp ở +80 m. Phần trên mặt cầu A = 26,9 m², Iz = 110 m⁴. Phần dưới A = 30,1 m², Iz = 166 m⁴ |
| Neo dây | Trên tháp: 10 neo ở cao độ 55 → 77,5 m. Trên dầm: nhịp chính cách tháp 30 + 12k m, nhịp biên cách tháp 30 + 9k m |
| Dây văng | Tao 7 sợi D15.2 (140 mm²), fpu = 1 860 MPa, Ep = 197 000 MPa (TCVN 11823-5). γ quy đổi = 7 850·g·1,15 = 88,56 kN/m³. Mỗi dây có 52–140 tao (tính cả 2 mặt phẳng), chọn để σ(DL+LL) ≤ 0,45 fpu |
| Hoạt tải | HL-93 (TCVN 11823-3): xe tải 35 + 145 + 145 kN, xe hai trục 2 × 110 kN, tải làn 9,3 kN/m, IM = 33%. 6 làn với m = 0,65 nên hệ số làn × số làn = 3,9 |
| Liên kết | Chân tháp ngàm. Mố A1 (điểm 6) giữ X và Y. Mố A2 (điểm 7) giữ Y. Gối dầm tại 2 tháp (điểm 3, 4) giữ Y |
| Trạng thái lý tưởng | Lực căng mục tiêu tính theo diện tích chịu tải. Dây nhịp biên cân bằng lực ngang tại từng neo tháp. FX0 được hiệu chỉnh bình phương tối thiểu để dầm gần như không võng. Mô đun dây hiệu chỉnh theo Ernst |

**Kiểm toán (TCVN 11823 / AASHTO):**
- Độ võng do hoạt tải HL-93 + IM (Điều 2.5.2.6.2, giới hạn L/800): nhịp chính 363 mm ≤ 375 mm, **đạt**. Nhịp biên 91 mm ≤ 150 mm, **đạt**.
- Ứng suất dây ở trạng thái sử dụng: σDL lớn nhất 0,405 fpu, σ(DL+LL) lớn nhất 0,450 fpu ≤ 0,45 fpu, **đạt** (PTI DC45.1, được AASHTO tham chiếu).
- Trạng thái lý tưởng: dầm võng từ −4,6 đến +1,6 mm, đỉnh tháp lệch ±2,7 mm. Tổng tĩnh tải 395 343 kN.

**Điểm quan trắc:** 1 = đỉnh T1 (nút 2021); 2 = đỉnh T2 (3021); 3 = gối dầm T1 (1041); 4 = gối dầm T2 (1141); 5 = giữa nhịp chính (1091); 6 = mố A1 (1001); 7 = mố A2 (1181).

**Dây giả định bị hỏng:** 4030, thuộc T2 phía nhịp chính, ngoài cùng. Dài 158,3 m, 132 tao, T = 13 404 kN, f1 = 0,895 Hz.

## 2. Kịch bản

| File TCL | Kịch bản | T dây 4030 (kN) |
|---|---|---|
| `CDV_BASE.tcl` | Lý tưởng | 13 404 |
| `CDV_D1_T10.tcl` / `CDV_D1_T20.tcl` | Nhẹ: giảm 10% / 20% lực căng (giảm FX0 và E Ernst) | 12 438 / 11 470 |
| `CDV_D2_T45.tcl` | Trung bình: giảm 45% lực căng | 9 018 |
| `CDV_D2_EI25.tcl` | Trung bình: giảm 25% EI dầm trong đoạn 270 ± 6 m | 13 417 |
| `CDV_D3_CUT.tcl` | Nặng: đứt dây 4030 (bỏ phần tử) | 0 |

## 3. Kết quả RM Bridge (đối chiếu với FEM Python)

Cả 6 kịch bản đều chạy trên RM Bridge Enterprise 2025 (v26.00.00.35), 0 lỗi. Tần số RM và Python lệch nhau tối đa 0,34%. Võng giữa nhịp chênh dưới 0,6 mm.

**Fbase (RM):**

| Mode | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|
| f (Hz) | 0,268 | 0,387 | 0,652 | 0,741 | 0,879 | 1,120 | 1,187 |
| Dạng | Uốn đứng đối xứng | Phản xứng | Đối xứng | Phản xứng | Đối xứng | Phản xứng | Dọc cầu (MX = 51%) |

**Độ nhạy (Δf so với BASE; chuyển vị lấy từ RM):**

| Kịch bản | Δf mode 2 | Δf mode 3 | Δf mode 5 | Võng giữa nhịp (mm) | ux T1 / T2 (mm) |
|---|---|---|---|---|---|
| BASE | – | – | – | −3,1 | 2,6 / −2,6 |
| D1_T10 | 0,00% | 0,00% | 0,00% | −22,1 | 8,9 / 6,8 |
| D1_T20 | 0,00% | −0,02% | 0,00% | −41,1 | 15,1 / 16,2 |
| D2_T45 | −0,03% | −0,06% | −0,01% | −88,7 | 30,8 / 40,0 |
| D2_EI25 | −0,03% | −0,25% | −0,60% | −5,3 | 2,8 / −2,8 |
| D3_CUT | −3,17% | −5,06% | −1,03% | −256,7 | 86,5 / 131,2 |

**Nhận xét:**
- Giảm lực căng ở mức nhẹ và trung bình làm tần số tổng thể đổi dưới 0,1%. Mức hư hỏng này thấy được qua tần số riêng của dây (−3,7% đến −18%), chuyển vị tĩnh và độ mất đối xứng T1/T2.
- Đứt dây làm tần số mode 2–3 giảm 3–5%.
- Giảm 25% EI làm tần số đổi khoảng 0,6%.

## 4. Cách chạy lại

1. `python gen_cdv.py` sinh 6 file TCL và FEM Python đối chứng. Sau đó chạy `python them_plot.py` để chèn khối vẽ RMPLOT/DoPlot vào các TCL.
2. Mở OBD → `CDV_NCKH.obdx` → Standalone → nhóm CDV_SHM → Analysis → RM Bridge. Không gọi `rme.exe` trực tiếp được.
3. Trong RM: File > Read TCL Project Data → New project → Yes. Sau đó Recalculate → bỏ chọn Influence lines và Time effects → Run.
4. Lưu kết quả: `bash lay_kq_rm.sh <KB>` lấy eigen.lst. `bash xuat_hinh_rm.sh <KB>` xuất các file .pl do RM vẽ sang PDF/PNG (lệnh `tdvcrt.exe -pdf -sil`). Cuối cùng chạy `python so_sanh.py` và `python ve_hinh.py`.
5. `chup_cua_so.ps1 <process> <file.png>` chụp cửa sổ bất kỳ (PrintWindow).

Lưu ý: RM Bridge đang chạy bản "Demo/Evaluation (International)", trên bản vẽ có dòng "Not for commercial use".
