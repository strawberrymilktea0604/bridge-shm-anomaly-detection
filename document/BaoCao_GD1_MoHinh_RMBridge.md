# ĐỀ TÀI NGHIÊN CỨU KHOA HỌC
# ĐÁNH GIÁ SỨC KHỎE CÔNG TRÌNH CẦU

## BÁO CÁO GIAI ĐOẠN 1
### XÂY DỰNG MÔ HÌNH PHẦN TỬ HỮU HẠN TRÊN RM BRIDGE, PHÂN TÍCH DAO ĐỘNG RIÊNG VÀ CÁC KỊCH BẢN HƯ HỎNG

* **Công trình giả định:** Cầu dây văng 2 tháp, 3 nhịp $120 + 300 + 120\text{ m}$ (số liệu giả định)
* **Tiêu chuẩn áp dụng:** TCVN 11823:2017 – Thiết kế cầu đường bộ; AASHTO LRFD Bridge Design Specifications
* **Phần mềm:** RM Bridge Enterprise 2025 (v26.00.00.35); kiểm tra chéo bằng FEM Python
* **Thời gian & địa điểm:** Hà Nội, tháng 12/2026

> *Ghi chú: Bản Markdown này được chuyển đổi từ `document/BaoCao_GD1_MoHinh_RMBridge.pdf` để thuận tiện cho việc chỉnh sửa và tổng hợp báo cáo Giai đoạn 6.*

---

## 1. Mục tiêu và phạm vi

Tài liệu “Sức khỏe kết cấu” đặt ra quy trình đánh giá sức khỏe kết cấu (SHM) cầu dây văng gồm 6 giai đoạn. Giai đoạn 1 dựng mô hình cầu “lý tưởng” và lấy bộ tần số chuẩn $F_{\text{base}}$ (3–5 mode tổng thể đầu tiên và tần số từng dây văng), gắn 7 nút xuất dữ liệu và các nút giữa các dây văng, nhất là cụm dây tháp T2. Giai đoạn 2 sinh dữ liệu gia tốc “lý tưởng” và “bất thường” bằng phân tích lịch sử thời gian. Các giai đoạn sau xử lý dữ liệu, nhận diện bất thường và triển khai hệ thống giám sát. Báo cáo này trình bày Giai đoạn 1. Các kịch bản hư hỏng ở mục 8 được làm trước để chuẩn bị cho Giai đoạn 2.

Tài liệu gốc không cho kích thước cầu, nên nhóm tự giả định một cầu dây văng nhịp trung bình phổ biến ở Việt Nam. Vật liệu, tải trọng và kiểm toán theo TCVN 11823:2017 (tương đương AASHTO LRFD). Mô hình được dựng và tính trên RM Bridge. Một chương trình FEM viết bằng Python, độc lập với RM, được dùng để kiểm tra chéo.

* Dựng mô hình 2D cầu dây văng trên RM Bridge bằng file TCL do script sinh ra, có thể chạy lại.
* Tìm trạng thái lực căng “lý tưởng”: dưới tĩnh tải, dầm gần như không võng và tháp gần như không lệch.
* Kiểm toán độ võng do hoạt tải HL-93 và ứng suất dây theo TCVN 11823 / AASHTO.
* Phân tích 12 dạng dao động riêng ($F_{\text{base}}$), so sánh RM với Python.
* Chạy 5 kịch bản hư hỏng (nhẹ, trung bình, nặng) để đánh giá đặc trưng nào nhạy với hư hỏng.

---

## 2. Tiêu chuẩn và cơ sở tính toán

**Bảng 1. Điều khoản tiêu chuẩn áp dụng**

| Nội dung | Điều khoản | Áp dụng |
|---|---|---|
| Tỷ trọng bê tông | TCVN 11823-3 Bảng 3.5.1-1; AASHTO 3.5.1 | $\gamma_c = 2240 + 2{,}29 f'_c$ (+80 kg/m³ cho BTCT) |
| Mô đun đàn hồi bê tông | TCVN 11823-5 Điều 5.4.2.4; AASHTO 5.4.2.4 | $E_c = 0{,}043 \cdot K_1 \cdot \gamma_c^{1{,}5} \cdot \sqrt{f'_c}$, $K_1 = 1$ |
| Mô đun cáp/tao | TCVN 11823-5 Điều 5.4.4.2 | $E_p = 197\,000\text{ MPa}$, $f_{pu} = 1\,860\text{ MPa}$ |
| Tĩnh tải DC, DW | TCVN 11823-3 Điều 3.5.1 | DC (dầm, tháp, dây, DC2), DW (lớp phủ) |
| Hoạt tải HL-93 | TCVN 11823-3 Điều 3.6.1.2 | Xe tải $35 + 145 + 145\text{ kN}$, xe hai trục $2 \times 110\text{ kN}$, làn $9{,}3\text{ kN/m}$ |
| Lực xung kích IM | TCVN 11823-3 Điều 3.6.2 | $\text{IM} = 33\%$ (không áp cho tải làn) |
| Hệ số làn $m$ | TCVN 11823-3 Điều 3.6.1.1.2 | 6 làn: $m = 0{,}65$ |
| Độ võng do hoạt tải | TCVN 11823-2 Điều 2.5.2.6.2; 3.6.1.3.2 | $\delta_{LL+IM} \le L/800$ |
| Ứng suất dây (sử dụng) | PTI DC45.1, AASHTO tham chiếu | $\sigma \le 0{,}45 f_{pu}$ |

* **Bê tông C50** ($f'_c = 50\text{ MPa}$): $\gamma_c = 2\,354{,}5 + 80 = 2\,434{,}5\text{ kg/m}^3$, tương ứng $23{,}88\text{ kN/m}^3$. $E_c = 34\,738\text{ MPa}$. $G = E_c / 2{,}4 = 14\,474\text{ MPa}$.
* **Dây văng:** Dùng tao 7 sợi D15.2 ($140\text{ mm}^2$). Tỷ trọng quy đổi (thép + vỏ HDPE + nêm) $= 7\,850 \cdot g \cdot 1{,}15 = 88{,}56\text{ kN/m}^3$. Độ cứng dây tính theo mô đun tương đương Ernst:
  $$E_{\text{eq}} = \frac{E}{1 + \dfrac{(\gamma L_h)^2 E}{12 \sigma^3}}$$

---

## 3. Số liệu cầu giả định

**Bảng 2. Thông số hình học và vật liệu**

| Hạng mục | Giá trị |
|---|---|
| Sơ đồ | 3 nhịp liên tục $120 + 300 + 120 = 540\text{ m}$, 2 tháp, 2 mặt phẳng dây semi-fan, $4 \times 10 = 40$ dây |
| Dầm chủ | BTCT DƯL 2 sườn biên, $B = 25\text{ m}$ (6 làn xe). $A = 12{,}0\text{ m}^2$, $I_z = 8{,}0\text{ m}^4$ |
| Tháp | BTCT C50, cao độ $-40 \to +80\text{ m}$ (cao 80 m trên mặt cầu). Phần trên mặt cầu $A = 26{,}9\text{ m}^2$, $I_z = 110\text{ m}^4$. Phần dưới $A = 30{,}1\text{ m}^2$, $I_z = 166\text{ m}^4$ |
| Neo dây trên tháp | 10 neo, cao độ $55{,}0 \to 77{,}5\text{ m}$, bước $2{,}5\text{ m}$ |
| Neo dây trên dầm | Nhịp chính: cách tháp $30 + 12k\text{ m}$ ($k = 1\dots 10$). Nhịp biên: cách tháp $30 + 9k\text{ m}$ |
| Dây văng | 52–140 tao/dây (tính cả 2 mặt phẳng), dài 62,6–158,3 m |
| Tĩnh tải phần 2 | $\text{DC2} = 25{,}0\text{ kN/m}$ (lan can, gờ, tiện ích). $\text{DW} = 0{,}075\text{ m} \times 22{,}5\text{ m} \times 22{,}07\text{ kN/m}^3 = 37{,}25\text{ kN/m}$ |
| Đối trọng nhịp biên | $228{,}4\text{ kN/m}$ (cân bằng thành phần đứng của dây nhịp biên) |
| Liên kết | Chân tháp ngàm. Mố A1 giữ X, Y. Mố A2 giữ Y. Dầm kê lên dầm ngang tháp (giữ Y), tự do dọc cầu |

![Hình 1. Sơ đồ cầu, 7 điểm quan trắc theo tài liệu và dây 4030 giả định bị hỏng](images_gd1/hinh_01.png)

*Hình 1. Sơ đồ cầu, 7 điểm quan trắc theo tài liệu và dây 4030 giả định bị hỏng*

**Bảng 3. Vị trí 7 điểm quan trắc (cảm biến gia tốc)**

| Điểm | Vị trí | Nút mô hình | $x$ (m) | $y$ (m) |
|---|---|---|---|---|
| 1 | Đỉnh tháp T1 | 2021 | 120 | 80 |
| 2 | Đỉnh tháp T2 | 3021 | 420 | 80 |
| 3 | Gối dầm tại T1 | 1041 | 120 | 0 |
| 4 | Gối dầm tại T2 | 1141 | 420 | 0 |
| 5 | Giữa nhịp chính | 1091 | 270 | 0 |
| 6 | Mố A1 | 1001 | 0 | 0 |
| 7 | Mố A2 | 1181 | 540 | 0 |

**Bảng 4. Nút neo dây cụm tháp T2 (nút xuất dữ liệu bổ sung)**

| Dây | Phía | Nút neo trên dầm | $x$ neo dầm (m) | Nút neo trên tháp | $f_1$ dây (Hz) |
|---|---|---|---|---|---|
| 4021 | chính | 1131 | 390 | 3011 | 2,249 |
| 4022 | chính | 1127 | 378 | 3012 | 1,929 |
| 4023 | chính | 1123 | 366 | 3013 | 1,716 |
| 4024 | chính | 1119 | 354 | 3014 | 1,522 |
| 4025 | chính | 1115 | 342 | 3015 | 1,357 |
| 4026 | chính | 1111 | 330 | 3016 | 1,246 |
| 4027 | chính | 1107 | 318 | 3017 | 1,133 |
| 4028 | chính | 1103 | 306 | 3018 | 1,043 |
| 4029 | chính | 1099 | 294 | 3019 | 0,962 |
| 4030 | chính | 1095 | 282 | 3020 | 0,895 |
| 4031 | biên | 1151 | 450 | 3011 | 2,285 |
| 4032 | biên | 1154 | 459 | 3012 | 2,033 |
| 4033 | biên | 1157 | 468 | 3013 | 1,835 |
| 4034 | biên | 1160 | 477 | 3014 | 1,688 |
| 4035 | biên | 1163 | 486 | 3015 | 1,559 |
| 4036 | biên | 1166 | 495 | 3016 | 1,422 |
| 4037 | biên | 1169 | 504 | 3017 | 1,316 |
| 4038 | biên | 1172 | 513 | 3018 | 1,201 |
| 4039 | biên | 1175 | 522 | 3019 | 1,101 |
| 4040 | biên | 1178 | 531 | 3020 | 0,998 |

Ngoài 7 điểm chính, các nút neo dây trên dầm và trên tháp T2 (Bảng 4) là nút xuất dữ liệu bổ sung cho Giai đoạn 2. Chúng dùng để đo phản ứng cục bộ quanh dây 4030 và tần số riêng của từng dây. Tần số cơ bản của dây tính theo lý thuyết dây căng:
$$f_1 = \frac{1}{2L} \sqrt{\frac{T}{m}}$$

---

## 4. Mô hình trên RM Bridge

Mô hình phẳng 2D (X dọc cầu, Y hướng lên) gồm 223 nút và 260 phần tử: 180 phần tử dầm dài 3 m, 40 phần tử tháp và 40 phần tử dây (`CABLE`). File TCL do script `gen_cdv.py` sinh ra, chứa: nút, liên kết, vật liệu, tiết diện, phần tử, tải trọng (`QG`), khối lượng dao động (`ELMAS`), lực căng ban đầu (`FX0`) và lịch tính toán (Schedule). Lịch gồm Stage 1 tính tĩnh tải + căng dây (`LCDL`), Stage 2 tính 12 dạng dao động riêng (`Eigen`) trên độ cứng của trạng thái `LCDL`. Ngoài ra có các action `DoPlot` để RM tự vẽ mô hình, biến dạng, dạng dao động và nội lực.

RM Bridge Enterprise 2025 được mở từ OpenBridge Designer 2026 (`Analysis > RM Bridge`). Dùng `File > Read TCL Project Data` để nhập file, rồi `Recalculate` để tính. Các hình RM trong báo cáo là file `.pl` do RM vẽ, xuất sang PDF bằng `tdvcrt.exe` (bộ xem đồ họa CRT của RM). RM Bridge trên máy đang chạy ở chế độ Demo/Evaluation, nên các bản vẽ RM có dòng “Not for commercial use”.

![Hình 2. Giao diện RM Bridge sau khi tính](images_gd1/hinh_02.png)

*Hình 2. Giao diện RM Bridge sau khi tính: 4 trang vẽ dạng dao động 3, 4, 5, 6 do action DoPlot tạo ra*

![Hình 3. Mô hình phần tử cầu dây văng trong RM Bridge Modeler](images_gd1/hinh_03.png)

*Hình 3. Mô hình phần tử cầu dây văng chụp trực tiếp từ cửa sổ Modeler của RM Bridge (trạng thái lý tưởng, đủ 40 dây)*

---

## 5. Trạng thái lực căng lý tưởng

Lực căng mục tiêu của dây nhịp chính lấy bằng trọng lượng dầm trong phạm vi chịu tải của neo, chia cho sin góc nghiêng. Dây nhịp biên được chọn để cân bằng lực ngang tại từng neo trên tháp, nên tháp không chịu uốn do tĩnh tải. Đối trọng nhịp biên cân bằng phần thành phần đứng còn lại. Sau đó lực `FX0` (chiều dài không ứng suất) được hiệu chỉnh bằng bình phương tối thiểu: chuyển vị đứng của dầm và chuyển vị ngang đỉnh tháp được đưa về gần 0, đồng thời lực căng không lệch quá xa mục tiêu.

**Kết quả:** dưới tĩnh tải, dầm võng từ $-4{,}6$ đến $+1{,}6\text{ mm}$, giữa nhịp $-3{,}13\text{ mm}$ (RM). Đỉnh tháp lệch $\pm 2{,}63\text{ mm}$. Tổng phản lực tĩnh tải là $395\,343\text{ kN}$. Như vậy trạng thái lý tưởng đã đạt được.

![Hình 4. Lực căng dây ở trạng thái lý tưởng](images_gd1/hinh_04.png)

*Hình 4. Lực căng dây ở trạng thái lý tưởng (dây 4030 tô đỏ)*

![Hình 5. Lực dọc Nx trong các dây văng do RM Bridge vẽ](images_gd1/hinh_05.png)

*Hình 5. Lực dọc Nx trong các dây văng do RM Bridge vẽ, LC = LCDL (kN)*

![Hình 6. Biến dạng dưới tĩnh tải do RM Bridge vẽ](images_gd1/hinh_06.png)

*Hình 6. Biến dạng dưới tĩnh tải do RM Bridge vẽ (phóng đại 1000 lần): dầm gần như thẳng*

![Hình 7. Mô men Mz dầm chủ dưới tĩnh tải do RM Bridge vẽ](images_gd1/hinh_07.png)

*Hình 7. Mô men Mz dầm chủ dưới tĩnh tải do RM Bridge vẽ (kNm): mô men nhỏ, phân bố đều, đúng kiểu dầm tựa đàn hồi trên dây*

---

## 6. Kiểm toán theo TCVN 11823 / AASHTO LRFD

### 6.1. Độ võng do hoạt tải HL-93

Theo Điều 2.5.2.6.2 và 3.6.1.3.2, độ võng tính với giá trị lớn hơn của: (a) một xe tải thiết kế + IM; (b) 25% xe tải + IM cộng tải làn. Tải xếp trên toàn bộ làn và nhân hệ số làn. Đường ảnh hưởng chuyển vị đứng được tính từ ma trận độ cứng của mô hình (có mô đun Ernst). Xe tải và xe hai trục được dịch dọc cầu với bước $0{,}25\text{ m}$. Tải làn chất lên phần dương của đường ảnh hưởng. Hệ số làn × số làn $= 0{,}65 \times 6 = 3{,}9$.

**Bảng 5. Kiểm toán độ võng do hoạt tải**

| Vị trí | $\delta_{LL+IM}$ (mm) | Giới hạn $L/800$ (mm) | Kết luận |
|---|---|---|---|
| Giữa nhịp chính ($L = 300\text{ m}$) | 363,3 | 375,0 | Đạt |
| Giữa nhịp biên ($L = 120\text{ m}$) | 90,6 | 150,0 | Đạt |

### 6.2. Ứng suất dây ở trạng thái sử dụng

Số tao mỗi dây được chọn sao cho $\sigma(DL + LL + IM) \le 0{,}45 f_{pu}$. Tổ hợp sử dụng: tĩnh tải lý tưởng cộng hoạt tải HL-93 + IM, xếp bất lợi trên đường ảnh hưởng lực dây. Kết quả: $\sigma_{DL}$ lớn nhất $= 0{,}405 f_{pu}$, $\sigma(DL+LL)$ lớn nhất $= 0{,}450 f_{pu} \le 0{,}45 f_{pu}$, cả 40 dây đều đạt. Bảng 6 liệt kê một số dây đại diện; bảng đầy đủ ở Phụ lục A.

**Bảng 6. Ứng suất dây đại diện (tháp T2)**

| Dây | Phía | $L$ (m) | Số tao | $T_{DL}$ (kN) | $T_{LL+IM}$ (kN) | $\sigma_{DL}/f_{pu}$ | $\sigma_{(DL+LL)}/f_{pu}$ | KL |
|---|---|---|---|---|---|---|---|---|
| 4021 | chính | 62,65 | 82 | 8 233 | 1 332 | 0,386 | 0,448 | Đạt |
| 4025 | chính | 101,53 | 68 | 6 527 | 1 248 | 0,369 | 0,439 | Đạt |
| 4030 | chính | 158,27 | 132 | 13 404 | 2 052 | 0,390 | 0,450 | Đạt |
| 4031 | biên | 62,65 | 90 | 9 325 | 1 189 | 0,398 | 0,449 | Đạt |
| 4035 | biên | 92,63 | 70 | 7 379 | 803 | 0,405 | 0,449 | Đạt |
| 4040 | biên | 135,38 | 140 | 12 923 | 3 355 | 0,354 | 0,447 | Đạt |

---

## 7. Phân tích dao động riêng – $F_{\text{base}}$

Bài toán trị riêng được giải trên ma trận độ cứng của trạng thái `LCDL` (độ cứng dây theo Ernst) và ma trận khối lượng tập trung từ tải `ELMAS`. Khối lượng gồm dầm, tháp, dây, DC2, DW và đối trọng. Bảng 7 cho 12 dạng đầu và tỷ lệ khối lượng tham gia theo RM.

**Bảng 7. Tần số riêng trạng thái lý tưởng ($F_{\text{base}}$)**

| Mode | Dạng dao động | $f_{\text{RM}}$ (Hz) | $f_{\text{Python}}$ (Hz) | Sai lệch (%) | MX (%) | MY (%) |
|---|---|---|---|---|---|---|
| 1 | uốn đứng đối xứng | 0,268 | 0,2681 | -0,04 | 0,01 | 2,09 |
| 2 | uốn đứng phản xứng | 0,387 | 0,3883 | -0,33 | 4,19 | 0,0 |
| 3 | uốn đứng đối xứng | 0,652 | 0,6521 | -0,02 | 0,15 | 27,22 |
| 4 | uốn đứng phản xứng | 0,741 | 0,7409 | 0,01 | 0,48 | 0,0 |
| 5 | uốn đứng đối xứng | 0,879 | 0,8796 | -0,07 | 0,14 | 17,01 |
| 6 | uốn đứng phản xứng | 1,120 | 1,1209 | -0,08 | 6,98 | 0,01 |
| 7 | dọc cầu (dầm + tháp) | 1,187 | 1,1897 | -0,23 | 51,04 | 0,11 |
| 8 | uốn đứng đối xứng | 1,291 | 1,2921 | -0,09 | 2,42 | 0,01 |
| 9 | uốn đứng phản xứng | 1,371 | 1,3714 | -0,03 | 0,0 | 0,0 |
| 10 | uốn đứng đối xứng | 1,415 | 1,4198 | -0,34 | 4,03 | 0,2 |
| 11 | uốn đứng đối xứng | 1,590 | 1,5898 | 0,01 | 0,0 | 2,48 |
| 12 | tháp uốn dọc cầu | 1,673 | 1,6783 | -0,32 | 2,92 | 0,01 |

Tần số cơ bản $0{,}268\text{ Hz}$ (chu kỳ $3{,}7\text{ s}$) nằm trong dải thường gặp của cầu dây văng có nhịp chính $300\text{ m}$ (khoảng $0{,}25\text{–}0{,}45\text{ Hz}$). Các mode uốn đứng đối xứng 3 và 5 có khối lượng tham gia theo phương đứng lớn nhất (27% và 17%). Mode 7 là dao động dọc cầu ($\text{MX} = 51\%$) do dầm tự do dọc cầu tại tháp. Kết quả RM và Python lệch nhau tối đa $0{,}34\%$, cho thấy mô hình RM đã được nhập đúng.

![Hình 8. 6 dạng dao động đầu tiên do RM Bridge vẽ](images_gd1/hinh_08.png)

*Hình 8. 6 dạng dao động đầu tiên do RM Bridge vẽ (eigen#1–#6), trạng thái lý tưởng*

![Hình 9. So sánh tần số riêng giữa RM Bridge và FEM Python](images_gd1/hinh_09.png)

*Hình 9. So sánh tần số riêng giữa RM Bridge và FEM Python*

---

## 8. Các kịch bản hư hỏng

Dây giả định bị hỏng là **4030**: dây ngoài cùng phía nhịp chính của tháp T2, dài nhất ($158{,}3\text{ m}$) và chịu lực lớn nhất ($13\,404\text{ kN}$). Giảm lực căng (tuột neo, chùng dây) được mô phỏng bằng cách giảm `FX0` và giảm mô đun Ernst tương ứng. Đứt dây được mô phỏng bằng cách bỏ phần tử. Suy giảm độ cứng dầm (nứt) được mô phỏng bằng cách giảm 25% $EI$ trên đoạn $12\text{ m}$ ở giữa nhịp.

**Bảng 8. Kịch bản hư hỏng và kết quả tĩnh (RM Bridge)**

| Kịch bản | Mô tả | $T$ dây 4030 (kN) | Võng giữa nhịp (mm) | $u_x$ T1 (mm) | $u_x$ T2 (mm) |
|---|---|---|---|---|---|
| `BASE` | Lý tưởng | 13 404 | -3,13 | 2,63 | -2,63 |
| `D1_T10` | Nhẹ: −10% lực căng | 12 438 | -22,08 | 8,86 | 6,8 |
| `D1_T20` | Nhẹ: −20% lực căng | 11 470 | -41,05 | 15,1 | 16,24 |
| `D2_T45` | Trung bình: −45% lực căng | 9 018 | -88,74 | 30,78 | 39,97 |
| `D2_EI25` | Trung bình: −25% $EI$ giữa nhịp | 13 417 | -5,25 | 2,82 | -2,83 |
| `D3_CUT` | Nặng: đứt dây 4030 | 0 | -256,72 | 86,5 | 131,24 |

Do hệ siêu tĩnh phân phối lại nội lực, lực căng thực tế của dây 4030 chỉ giảm 7,2%, 14,4% và 32,7%, ít hơn mức danh nghĩa 10%, 20% và 45%. Khi đứt dây, nhịp chính võng thêm $254\text{ mm}$, cả hai tháp đều dịch chuyển theo chiều `+X`: tháp T1 nghiêng về phía nhịp chính ($u_x = +86{,}5\text{ mm}$), còn tháp T2 nghiêng **về phía nhịp biên** ($u_x = +131{,}24\text{ mm}$) do mất lực kéo của dây 4030 ở phía nhịp chính. *(Đã hiệu chỉnh câu diễn đạt so với bản PDF gốc trang 11).*

![Hình 10. Mô hình RM kịch bản D3](images_gd1/hinh_10.png)

*Hình 10. Mô hình RM kịch bản D3: dây 4030 đã bị bỏ (phía nhịp chính tháp T2 còn 9 dây)*

![Hình 11. Biến dạng dưới tĩnh tải khi đứt dây 4030](images_gd1/hinh_11.png)

*Hình 11. Biến dạng dưới tĩnh tải khi đứt dây 4030 do RM Bridge vẽ (phóng đại 50 lần) — lưu ý: bản PDF gốc dùng trùng ảnh xref với Hình 6, nên thay bằng ảnh xuất từ kịch bản `D3_CUT` khi hoàn thiện báo cáo*

![Hình 12. Mô men Mz dầm chủ khi đứt dây 4030](images_gd1/hinh_12.png)

*Hình 12. Mô men Mz dầm chủ khi đứt dây 4030 do RM Bridge vẽ: mô men tăng mạnh ở vùng neo dây bị đứt — lưu ý: bản PDF gốc dùng trùng ảnh xref với Hình 7, nên thay bằng ảnh xuất từ kịch bản `D3_CUT` khi hoàn thiện báo cáo*

![Hình 13. Chuyển vị đứng dọc dầm dưới tĩnh tải theo từng kịch bản](images_gd1/hinh_13.png)

*Hình 13. Chuyển vị đứng dọc dầm dưới tĩnh tải theo từng kịch bản*

![Hình 14. Chuyển vị dọc cầu đỉnh tháp](images_gd1/hinh_14.png)

*Hình 14. Chuyển vị dọc cầu đỉnh tháp (điểm 1, 2), kết quả RM Bridge*

### 8.1. Độ nhạy của tần số riêng

**Bảng 9. Thay đổi tần số so với lý tưởng (%), FEM Python 4 chữ số**

| Mode | $f_{\text{BASE}}$ (Hz) | `D1_T10` | `D1_T20` | `D2_T45` | `D2_EI25` | `D3_CUT` |
|---|---|---|---|---|---|---|
| 1 | 0,2681 | 0,0 | 0,0 | 0,0 | -0,11 | -0,75 |
| 2 | 0,3883 | 0,0 | 0,0 | -0,03 | -0,03 | -3,17 |
| 3 | 0,6521 | 0,0 | -0,02 | -0,06 | -0,25 | -5,06 |
| 4 | 0,7409 | 0,0 | 0,0 | 0,0 | 0,0 | -0,31 |
| 5 | 0,8796 | 0,0 | 0,0 | -0,01 | -0,6 | -1,03 |
| 6 | 1,1209 | 0,0 | 0,0 | 0,0 | -0,01 | -0,45 |
| 7 | 1,1897 | 0,0 | 0,0 | -0,01 | -0,01 | -0,35 |
| 8 | 1,2921 | 0,0 | 0,0 | 0,0 | -0,22 | -0,05 |

![Hình 15. Độ nhạy của 6 tần số đầu theo kịch bản hư hỏng](images_gd1/hinh_15.png)

*Hình 15. Độ nhạy của 6 tần số đầu theo kịch bản hư hỏng*

![Hình 16. Dạng dao động 2 và 3 khi đứt dây 4030](images_gd1/hinh_16.png)

*Hình 16. Dạng dao động 2 và 3 khi đứt dây 4030 do RM Bridge vẽ: dạng mode mất đối xứng về phía tháp T2*

![Hình 17. Dạng dao động 3 dọc dầm: lý tưởng và đứt dây 4030](images_gd1/hinh_17.png)

*Hình 17. Dạng dao động 3 dọc dầm: lý tưởng và đứt dây 4030*

![Hình 18. So sánh độ nhạy: tần số tổng thể mode 3 và tần số riêng của dây 4030](images_gd1/hinh_18.png)

*Hình 18. So sánh độ nhạy: tần số tổng thể mode 3 và tần số riêng của dây 4030*

---

## 9. Nhận xét và kiến nghị cho các giai đoạn tiếp theo

* Mô hình RM Bridge đạt trạng thái lý tưởng và thỏa các kiểm toán chính của TCVN 11823 / AASHTO: độ võng hoạt tải $\le L/800$, ứng suất dây $\le 0{,}45 f_{pu}$. Kết quả RM khớp với FEM Python độc lập: tần số lệch $\le 0{,}34\%$, võng chênh dưới $0{,}6\text{ mm}$.
* Giảm lực căng ở mức nhẹ và trung bình (10–45%) làm tần số tổng thể đổi dưới 0,1%. Lực căng chỉ ảnh hưởng độ cứng qua hiệu ứng võng của dây (Ernst), mà với dây căng cao thì hiệu ứng này rất nhỏ. Vì vậy, nếu chỉ dùng FFT gia tốc tại 7 điểm thì khó phát hiện hư hỏng mức nhẹ.
* Hư hỏng mức nhẹ và trung bình lại thấy rõ ở: (a) tần số riêng của chính dây hỏng (giảm 3,7–18%), nên cần cảm biến gia tốc trên dây; (b) chuyển vị tĩnh: giữa nhịp võng thêm 19–86 mm, đỉnh tháp lệch 7–40 mm; (c) độ mất đối xứng giữa T1 và T2. Kết quả này ủng hộ đặc trưng “tỷ số không gian” (điểm 1 / điểm 2) nêu trong tài liệu.
* Đứt dây (mức nặng) làm mode 2 giảm 3,2% và mode 3 giảm 5,1%. Mức này vượt xa sai số do nhiệt độ thông thường (khoảng 1–2%), nên FFT thông thường phát hiện được.
* Giảm 25% $EI$ cục bộ chỉ làm tần số đổi tối đa 0,6% (mode 5). Muốn phát hiện loại hư hỏng này cần đặc trưng nhạy hơn, như độ cong dạng mode, MAC/COMAC, hoặc thêm điểm đo dọc dầm.
* Kiến nghị cho Giai đoạn 2: dùng mô hình này để sinh tín hiệu gia tốc tại 7 điểm (tải xe ngẫu nhiên và gió), có thêm nhiễu và biến thiên nhiệt độ. Bổ sung kênh đo trên dây và đo chuyển vị đỉnh tháp (GNSS hoặc inclinometer).

---

## Phụ lục A. Bảng dây văng trạng thái lý tưởng

**Bảng 10. Thông số và kiểm toán 40 dây văng**

| Dây | Tháp | Phía | $L$ (m) | Góc (°) | Số tao | $T$ (kN) | $f_1$ (Hz) | $\sigma_{DL}/f_{pu}$ | $\sigma_{(DL+LL)}/f_{pu}$ |
|---|---|---|---|---|---|---|---|---|---|
| 4001 | T1 | biên | 62,65 | 61,4 | 90 | 9 325 | 2,285 | 0,398 | 0,449 |
| 4002 | T1 | biên | 69,48 | 55,9 | 62 | 6 254 | 2,033 | 0,387 | 0,441 |
| 4003 | T1 | biên | 76,84 | 51,3 | 66 | 6 634 | 1,835 | 0,386 | 0,439 |
| 4004 | T1 | biên | 84,59 | 47,6 | 68 | 7 007 | 1,688 | 0,396 | 0,445 |
| 4005 | T1 | biên | 92,63 | 44,6 | 70 | 7 379 | 1,559 | 0,405 | 0,449 |
| 4006 | T1 | biên | 100,90 | 42,0 | 74 | 7 706 | 1,422 | 0,400 | 0,444 |
| 4007 | T1 | biên | 109,34 | 39,8 | 76 | 7 951 | 1,316 | 0,402 | 0,446 |
| 4008 | T1 | biên | 117,92 | 37,9 | 80 | 8 118 | 1,201 | 0,390 | 0,443 |
| 4009 | T1 | biên | 126,61 | 36,3 | 84 | 8 246 | 1,101 | 0,377 | 0,448 |
| 4010 | T1 | biên | 135,38 | 34,9 | 140 | 12 923 | 0,998 | 0,354 | 0,447 |
| 4011 | T1 | chính | 62,65 | 61,4 | 82 | 8 233 | 2,249 | 0,386 | 0,448 |
| 4012 | T1 | chính | 71,21 | 53,9 | 52 | 4 961 | 1,929 | 0,366 | 0,437 |
| 4013 | T1 | chính | 80,72 | 48,0 | 56 | 5 432 | 1,716 | 0,373 | 0,446 |
| 4014 | T1 | chính | 90,90 | 43,4 | 62 | 6 001 | 1,522 | 0,372 | 0,445 |
| 4015 | T1 | chính | 101,53 | 39,8 | 68 | 6 527 | 1,357 | 0,369 | 0,439 |
| 4016 | T1 | chính | 112,50 | 36,9 | 70 | 6 954 | 1,246 | 0,382 | 0,449 |
| 4017 | T1 | chính | 123,71 | 34,5 | 74 | 7 348 | 1,133 | 0,381 | 0,446 |
| 4018 | T1 | chính | 135,10 | 32,5 | 78 | 7 828 | 1,043 | 0,385 | 0,447 |
| 4019 | T1 | chính | 146,63 | 30,8 | 84 | 8 454 | 0,962 | 0,387 | 0,446 |
| 4020 | T1 | chính | 158,27 | 29,3 | 132 | 13 404 | 0,895 | 0,390 | 0,450 |
| 4021 | T2 | chính | 62,65 | 61,4 | 82 | 8 233 | 2,249 | 0,386 | 0,448 |
| 4022 | T2 | chính | 71,21 | 53,9 | 52 | 4 961 | 1,929 | 0,366 | 0,437 |
| 4023 | T2 | chính | 80,72 | 48,0 | 56 | 5 432 | 1,716 | 0,373 | 0,446 |
| 4024 | T2 | chính | 90,90 | 43,4 | 62 | 6 001 | 1,522 | 0,372 | 0,445 |
| 4025 | T2 | chính | 101,53 | 39,8 | 68 | 6 527 | 1,357 | 0,369 | 0,439 |
| 4026 | T2 | chính | 112,50 | 36,9 | 70 | 6 954 | 1,246 | 0,382 | 0,449 |
| 4027 | T2 | chính | 123,71 | 34,5 | 74 | 7 348 | 1,133 | 0,381 | 0,446 |
| 4028 | T2 | chính | 135,10 | 32,5 | 78 | 7 828 | 1,043 | 0,385 | 0,447 |
| 4029 | T2 | chính | 146,63 | 30,8 | 84 | 8 454 | 0,962 | 0,387 | 0,446 |
| 4030 | T2 | chính | 158,27 | 29,3 | 132 | 13 404 | 0,895 | 0,390 | 0,450 |
| 4031 | T2 | biên | 62,65 | 61,4 | 90 | 9 325 | 2,285 | 0,398 | 0,449 |
| 4032 | T2 | biên | 69,48 | 55,9 | 62 | 6 254 | 2,033 | 0,387 | 0,441 |
| 4033 | T2 | biên | 76,84 | 51,3 | 66 | 6 634 | 1,835 | 0,386 | 0,439 |
| 4034 | T2 | biên | 84,59 | 47,6 | 68 | 7 007 | 1,688 | 0,396 | 0,445 |
| 4035 | T2 | biên | 92,63 | 44,6 | 70 | 7 379 | 1,559 | 0,405 | 0,449 |
| 4036 | T2 | biên | 100,90 | 42,0 | 74 | 7 706 | 1,422 | 0,400 | 0,444 |
| 4037 | T2 | biên | 109,34 | 39,8 | 76 | 7 951 | 1,316 | 0,402 | 0,446 |
| 4038 | T2 | biên | 117,92 | 37,9 | 80 | 8 118 | 1,201 | 0,390 | 0,443 |
| 4039 | T2 | biên | 126,61 | 36,3 | 84 | 8 246 | 1,101 | 0,377 | 0,447 |
| 4040 | T2 | biên | 135,38 | 34,9 | 140 | 12 923 | 0,998 | 0,354 | 0,447 |
