# ĐỀ TÀI NGHIÊN CỨU KHOA HỌC
# ĐÁNH GIÁ SỨC KHỎE CÔNG TRÌNH CẦU DÂY VĂNG (SHM)

## BÁO CÁO GIAI ĐOẠN 2
### SINH BỘ DỮ LIỆU GIA TỐC LỊCH SỬ THỜI GIAN (TIME-HISTORY) ĐA KÊNH

* **Công trình giả định:** Cầu dây văng 2 tháp, 3 nhịp $120 + 300 + 120 = 540\text{ m}$, 40 dây văng semi-fan (kế thừa Giai đoạn 1)
* **Tiêu chuẩn tham chiếu:** TCVN 11823:2017 – Thiết kế cầu đường bộ; AASHTO LRFD Bridge Design Specifications
* **Công cụ thực hiện:** Bộ giải FEM 2D Python (`bridge_fem_v2.py`), tích phân Newmark-$\beta$ thưa (SciPy Sparse LU)
* **Sản phẩm đầu ra:** 221 tệp CSV gia tốc 10 kênh ($f_s = 100\text{ Hz}$, $90\text{ s}$), `metadata.csv`, `sensor_layout.json`, `dataset_summary.json` và 5 hình kiểm chứng
* **Thời gian & địa điểm:** Hà Nội, tháng 12/2026

> *Ghi chú: Bản Markdown này đồng bộ nội dung với `document/BaoCao_GD2_SinhDuLieu_TimeHistory.pdf` và `BaoCao_GD2_SinhDuLieu_TimeHistory.tex`, đặt trong thư mục `document/` để thuận tiện xem trực tiếp trên GitHub và tổng hợp báo cáo Giai đoạn 6.*

---

## 1. Mục tiêu và phạm vi Giai đoạn 2

Theo lộ trình 6 giai đoạn của đề tài giám sát sức khỏe kết cấu (SHM) cầu dây văng kết hợp mô phỏng phần tử hữu hạn ngoại tuyến (Offline FEM) và luồng IoT trực tuyến (Online Streaming), **Giai đoạn 1** đã hoàn thiện mô hình cầu dây văng 2 tháp trên RM Bridge Enterprise 2025 và đối chứng độc lập với bộ giải FEM 2D bằng Python (`gen_cdv.py`). Sai lệch tần số riêng giữa hai công cụ không vượt quá $0{,}34\%$ qua 12 dạng dao động đầu tiên ($f_1 = 0{,}268\text{ Hz}$).

**Giai đoạn 2** tập trung tạo bộ dữ liệu chuỗi thời gian gia tốc đa kênh $a(t)$ đủ lớn, đa dạng về điều kiện khai thác và bám sát đặc tính cảm biến thực tế để phục vụ huấn luyện và kiểm thử mô hình phát hiện bất thường ở Giai đoạn 3–5, cụ thể:

1. Kế thừa nguyên vẹn thông số hình học, vật liệu, tiết diện và trạng thái cân bằng lực căng tĩnh từ Giai đoạn 1 mà **không ghi đè** bất kỳ tệp nào trong thư mục `01_MoHinh_RMBridge/`.
2. Nâng cấp mô hình FEM 2D (`bridge_fem_v2.py`) để mô phỏng được **dao động ngang cục bộ của dây văng** và thiết kế mạng **10 kênh cảm biến đều hoạt động** (loại bỏ hoàn toàn kênh chết tại các gối bị khóa chuyển vị đứng $u_y = 0$).
3. Sinh **120 bản ghi trạng thái lý tưởng (`BASE`)** dưới tổ hợp ngẫu nhiên của hoạt tải xe chạy, gió nền và nhiệt độ môi trường, kết hợp **100 bản ghi bất thường** (20 bản ghi cho mỗi kịch bản `D1_T10`, `D1_T20`, `D2_T45`, `D2_EI25`, `D3_CUT`).
4. Giả lập đặc tính phần cứng cảm biến gia tốc MEMS giá rẻ (nhiễu trắng Gaussian và thành phần trôi DC chậm) và tạo thêm **1 bản ghi chuyển tiếp đột ngột** (`BASE` $\to$ `D3_CUT` tại $t = 45{,}0\text{ s}$) phục vụ trình diễn IoT thời gian thực ở Giai đoạn 6.

---

## 2. Hai nâng cấp kỹ thuật của mô hình FEM 2D

### 2.1. Chia nhỏ 4 dây văng chủ chốt có kể độ cứng hình học $K_g(T)$

Ở Giai đoạn 1, mỗi dây văng được mô hình bằng 1 phần tử thanh chịu kéo sử dụng mô đun tương đương Ernst, đủ chính xác cho các dạng dao động tổng thể nhưng chưa thể hiện được dao động ngang cục bộ của thân dây. Sang Giai đoạn 2, 4 dây văng chủ chốt đối xứng ở ngoài cùng nhịp chính — gồm `4030` (dây giả định hư hỏng thuộc tháp T2), `4020` (dây đối xứng lành thuộc tháp T1) và hai dây kế cận `4029`, `4019` — được chia nhỏ thành $n_{\text{seg}} = 8$ phần tử con mỗi dây. Tổng quy mô mô hình nâng cấp đạt **251 nút**, **288 phần tử** và **714 bậc tự do tự do** (khóa bậc tự do xoay $r_z$ tại các nút nội bộ trên dây để tránh suy biến ma trận).

Mỗi phần tử con dây dài $L_e$ chịu lực căng tĩnh hiệu dụng $T_c$ được bổ sung ma trận độ cứng hình học ngang theo lý thuyết dây căng (*taut-string*) và ma trận khối lượng nhất quán:

$$K_{g,\perp} = \frac{T_c}{L_e} \begin{bmatrix} 1 & -1 \\ -1 & 1 \end{bmatrix}, \qquad M_{\text{loc},\parallel/\perp} = \frac{m_e}{6} \begin{bmatrix} 2 & 1 \\ 1 & 2 \end{bmatrix}, \qquad f_{1,\text{ana}} = \frac{1}{2L}\sqrt{\frac{T_c}{m}}$$

trong đó $m = \gamma_s A / g$ là khối lượng trên một đơn vị chiều dài dây và $L$ là tổng chiều dài dây văng.

Bảng 1 và Hình 1 trình bày kết quả đối chiếu tần số cơ bản cục bộ $f_1$ tính từ mô hình FEM chia 8 phần tử so với công thức giải tích trên cả 6 kịch bản. Sai lệch trên dây `4030` chỉ nằm trong khoảng **$+0{,}12\%$ đến $+0{,}59\%$**. Khi dây `4030` đứt hoàn toàn (`D3_CUT`), tải trọng phân bố lại sang dây đối xứng `4020` làm lực căng $T_{4020}$ tăng từ $13\,404{,}2\text{ kN}$ lên $14\,537{,}9\text{ kN}$ và kéo $f_{1,4020}$ tăng từ $0{,}9007\text{ Hz}$ lên $0{,}9398\text{ Hz}$. Lưu ý rằng do kể khối lượng và độ cứng phân bố của 4 dây chia nhỏ, tần số mode 1 toàn cục của mô hình GĐ2 đạt $0{,}2707\text{ Hz}$ (lệch $+1{,}0\%$ so với $0{,}268\text{ Hz}$ ở RM Bridge GĐ1).

**Bảng 1. Đối chiếu tần số dao động cục bộ cơ bản của dây `4030` (tháp T2) và dây đối xứng `4020` (tháp T1) qua 6 kịch bản**

| Kịch bản | $T_{4030}$ (kN) | $f_{1,4030}$ giải tích (Hz) | $f_{1,4030}$ FEM (Hz) | Sai lệch (%) | $T_{4020}$ (kN) | $f_{1,4020}$ FEM (Hz) | Sai lệch (%) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `BASE` | 13 404,2 | 0,8955 | 0,9007 | +0,59 | 13 404,2 | 0,9007 | +0,59 |
| `D1_T10` | 12 438,2 | 0,8626 | 0,8636 | +0,12 | 13 489,1 | 0,9077 | +1,05 |
| `D1_T20` | 11 470,0 | 0,8283 | 0,8329 | +0,54 | 13 574,2 | 0,9101 | +1,00 |
| `D2_T45` | 9 018,2 | 0,7345 | 0,7368 | +0,31 | 13 789,7 | 0,9167 | +0,93 |
| `D2_EI25` | 13 416,5 | 0,8959 | 0,9012 | +0,59 | 13 416,5 | 0,9012 | +0,59 |
| `D3_CUT` | 0,0 | 0,0000 | 0,0000 | 0,00 | 14 537,9 | 0,9398 | +0,78 |

![Hình 1. Kiểm chứng tần số cơ bản cục bộ dây 4030 và dây đối xứng 4020](images_gd2/fig1_modal_cable_check.png)

*Hình 1. Kiểm chứng tần số cơ bản cục bộ dây `4030` (giải tích so với FEM chia 8 phần tử) và phản ứng tăng tần số của dây đối xứng `4020`.*

### 2.2. Thiết kế mạng 10 kênh cảm biến hoạt động

Như đã phân tích trong tài liệu lộ trình, các điểm 3, 4 (gối dầm tại tháp T1, T2) và 6, 7 (hai mố A1, A2) bị khóa chuyển vị đứng ($u_y = 0$, riêng mố A1 khóa cả $u_x = 0$). Nếu đặt cảm biến gia tốc đứng tại các nút này sẽ tạo ra kênh chết chỉ chứa nhiễu nền. Do đó, Giai đoạn 2 thiết kế mạng **10 kênh cảm biến hoạt động** (Bảng 2): giữ gia tốc dọc cầu tại hai đỉnh tháp và ba gối di động (`T1`, `T2`, `A2`), bổ sung hai điểm gia tốc đứng ở $1/4$ và $3/4$ nhịp chính để bắt dạng dao động phản xứng và độ mất đối xứng, đồng thời lắp hai cảm biến gia tốc ngang cục bộ $a_{\perp}$ tại chính giữa dây `4030` và dây đối xứng `4020`.

**Bảng 2. Cấu hình 10 kênh cảm biến gia tốc trong bộ dữ liệu Giai đoạn 2 (`sensor_layout.json`)**

| Tên kênh | Nút | $x$ (m) | $y$ (m) | DOF | Vai trò vật lý trong giám sát SHM |
|---|---:|---:|---:|---|---|
| `ax_T1_top` | 2021 | 120,0 | 80,00 | $u_x$ | Gia tốc dọc cầu đỉnh tháp T1 (cặp đối xứng tháp) |
| `ax_T2_top` | 3021 | 420,0 | 80,00 | $u_x$ | Gia tốc dọc cầu đỉnh tháp T2 (gần vùng hư hỏng) |
| `ay_main_1q` | 1066 | 195,0 | 0,00 | $u_y$ | Gia tốc đứng $1/4$ nhịp chính (nhạy mode 2 & mất đối xứng) |
| `ay_main_mid` | 1091 | 270,0 | 0,00 | $u_y$ | Gia tốc đứng giữa nhịp chính (nhạy mode 1, 3, 5 & `D2_EI25`) |
| `ay_main_3q` | 1116 | 345,0 | 0,00 | $u_y$ | Gia tốc đứng $3/4$ nhịp chính (phía tháp T2) |
| `ax_T1_bear` | 1041 | 120,0 | 0,00 | $u_x$ | Gia tốc dọc cầu gối di động dầm tại tháp T1 |
| `ax_T2_bear` | 1141 | 420,0 | 0,00 | $u_x$ | Gia tốc dọc cầu gối di động dầm tại tháp T2 |
| `ax_A2_bear` | 1181 | 540,0 | 0,00 | $u_x$ | Gia tốc dọc cầu gối di động tại mố A2 |
| `at_cab_4030` | 50025 | 351,0 | 38,75 | $a_{\perp}$ | Gia tốc ngang cục bộ giữa dây `4030` (T2 – hư hỏng) |
| `at_cab_4020` | 50011 | 189,0 | 38,75 | $a_{\perp}$ | Gia tốc ngang cục bộ giữa dây `4020` (T1 – đối xứng lành) |

---

## 3. Phương pháp tích phân động lực học, tải trọng và giả lập cảm biến IoT

### 3.1. Tích phân Newmark-$\beta$ thưa và cản Rayleigh

Phương trình vi phân dao động của hệ 714 bậc tự do:

$$\mathbf{M}\ddot{\mathbf{u}}(t) + \mathbf{C}\dot{\mathbf{u}}(t) + \mathbf{K}\mathbf{u}(t) = \mathbf{F}(t)$$

được tích phân trực tiếp theo bước thời gian $\Delta t = 0{,}01\text{ s}$ ($f_s = 100\text{ Hz}$) bằng sơ đồ **Newmark-$\beta$ có tiêu tán số tần số cao** với $\gamma = 0{,}55$ và $\beta = \frac{1}{4}(\gamma + 0{,}5)^2 = 0{,}275625$. Cấu hình này đảm bảo ổn định vô điều kiện đồng thời triệt tiêu dao động giả gần tần số Nyquist ($50\text{ Hz}$). Ma trận độ cứng hiệu dụng $\mathbf{K}_{\text{eff}} = \mathbf{K} + a_0\mathbf{M} + a_1\mathbf{C}$ được phân tích một lần duy nhất bằng **Sparse LU (`scipy.sparse.linalg.splu`)**, giúp sinh trọn vẹn 221 bản ghi trong $290{,}2\text{ s}$.

Ma trận cản Rayleigh $\mathbf{C} = \alpha\mathbf{M} + \beta\mathbf{K}$ được xác định với tỷ số cản $\zeta = 1{,}5\%$ neo tại hai tần số $f_1 = 0{,}268\text{ Hz}$ và $f_2 = 2{,}50\text{ Hz}$. Để tránh xung số học tại $t = 0$, ngoại lực $\mathbf{F}(t)$ được nhân hệ số khởi động mượt cosine (*ramp-in*) trong $5\text{ s}$ đầu và toàn bộ $10\text{ s}$ quá độ ban đầu (*burn-in*) được cắt bỏ trước khi cộng nhiễu MEMS và xuất tệp $90\text{ s}$ ($9\,000$ mẫu/kênh).

### 3.2. Tải trọng vận hành, biến thiên môi trường và nhiễu cảm biến MEMS

Mỗi bản ghi được gán một hạt giống ngẫu nhiên độc lập (sinh từ `master_seed = 20261226`) để đảm bảo khả năng tái lập hoàn toàn và bao phủ rộng điều kiện khai thác bình thường:

* **Hoạt tải xe di động:** Từ $2$ đến $6$ xe tải chạy hai chiều với vận tốc $v \in [10;\,25]\text{ m/s}$, gồm $70\%$ xe 3 trục (nhân hệ số $0{,}65\text{–}1{,}35$ từ xe HL-93 $35/145/145\text{ kN}$) và $30\%$ xe 2 trục (nhân hệ số $0{,}75\text{–}1{,}45$ từ $110/110\text{ kN}$). Mỗi trục có cộng thêm thành phần xung động do gồ ghề mặt đường dạng sin ($1{,}5\text{–}4{,}5\text{ Hz}$, biên độ $4\text{–}12\%$).
* **Tải trọng gió nền:** Nhiễu lọc thông thấp Butterworth bậc 3 ($f_c = 3{,}5\text{ Hz}$ trên dầm với cường độ RMS $0{,}6\text{–}2{,}2\text{ kN/m}$; $f_c = 2{,}2\text{ Hz}$ trên hai tháp). Gió trên tháp T1 và T2 có hệ số tương quan không gian $70\%$ nhằm phản ánh đúng trường gió thực tế và giữ ổn định tỷ số không gian ở trạng thái bình thường. Bốn dây chia nhỏ được đặt kích thích gió vuông góc nhẹ ($0{,}08\text{–}0{,}22\text{ kN/nút}$, $f_c = 4{,}0\text{ Hz}$) để duy trì dao động nền cục bộ.
* **Biến thiên nhiệt độ môi trường:** $T_{\text{env}} \in [-10;\,+40]\,^\circ\text{C}$ (mốc chuẩn $20\,^\circ\text{C}$), áp dụng dải thử nghiệm khắc nghiệt theo AASHTO để kiểm chứng độ bền của mô hình SHM trước ảnh hưởng môi trường. Nhiệt độ làm biến đổi mô đun đàn hồi bê tông $E_{c,\text{scale}} = 1 - 0{,}0006\,(T_{\text{env}} - 20)$ ($\pm 1{,}2\text{–}1{,}8\%$) và lực căng dây $\Delta T / T = -0{,}00025\,(T_{\text{env}} - 20)$.
* **Giả lập cảm biến MEMS:** Cộng nhiễu trắng Gaussian có $\text{RMS} \in [0{,}5;\,2{,}0]\text{ mg}$ và trôi DC chậm $\in [0{,}2;\,1{,}2]\text{ mg}$ (gồm độ lệch tĩnh, độ dốc tuyến tính và sóng sin tần số rất thấp $0{,}005\text{–}0{,}02\text{ Hz}$).

**Bảng 3. Tổng hợp cấu hình tham số sinh dữ liệu Giai đoạn 2 (`generate_dataset.py`)**

| Nhóm tham số | Giá trị cấu hình | Ghi chú kỹ thuật |
|---|---|---|
| Lấy mẫu & thời lượng | $f_s = 100\text{ Hz}$, $T = 90\text{ s}$ | $9\,000$ mẫu/kênh/tệp; `ramp-in` $5\text{ s}$, `burn-in` $10\text{ s}$ |
| Newmark-$\beta$ | $\gamma = 0{,}55$, $\beta = 0{,}275625$ | Tiêu tán số tần số cao, ổn định vô điều kiện |
| Cản Rayleigh | $\zeta = 1{,}5\%$ tại $0{,}268$ & $2{,}50\text{ Hz}$ | $\mathbf{C} = \alpha\mathbf{M} + \beta\mathbf{K}$ trên 714 bậc tự do |
| Xe di động | $2\text{–}6$ xe, $v \in [10;\,25]\text{ m/s}$ | HL-93 nhân hệ số $0{,}65\text{–}1{,}45$, có ripple mặt đường |
| Gió & nhiệt độ | Gió $0{,}6\text{–}2{,}2\text{ kN/m}$; $T \in [-10;\,40]\,^\circ\text{C}$ | Tương quan gió 2 tháp $70\%$; $E_c$ biến thiên $\pm 1{,}2\text{–}1{,}8\%$ |
| Nhiễu MEMS | Trắng $0{,}5\text{–}2{,}0\text{ mg}$; trôi DC $0{,}2\text{–}1{,}2\text{ mg}$ | Mô phỏng cảm biến IoT gia tốc giá rẻ |
| Quy mô bộ dữ liệu | 120 Normal + 100 Anomaly + 1 Demo | Tổng 221 tệp CSV; `master_seed = 20261226` |

---

## 4. Cấu trúc bộ dữ liệu đầu ra và kiểm chứng chất lượng

Toàn bộ bộ dữ liệu được lưu trong `02_SinhDuLieu_TimeHistory/data/` kèm bảng nhãn `metadata.csv` (19 cột thông số tái lập), `sensor_layout.json` và `dataset_summary.json`:

* `data/train_normal/BASE_001.csv` … `BASE_120.csv`: 120 bản ghi trạng thái bình thường (nhãn `0`), phục vụ chia tách 70/15/15 theo tệp ở Giai đoạn 3–4.
* `data/test_anomaly/<SCENARIO>_001.csv` … `020.csv`: 100 bản ghi hư hỏng (nhãn `1`, 20 bản ghi/kịch bản cho 5 kịch bản), chỉ dùng cho tập kiểm thử.
* `data/demo_transition/TRANS_BASE_TO_D3_CUT.csv`: 1 bản ghi chuyển tiếp dài $90\text{ s}$ (đứt đột ngột dây `4030` tại $t = 45{,}0\text{ s}$), phục vụ Demo IoT Giai đoạn 6.

Kết quả kiểm tra tự động toàn bộ 221 tệp xác nhận: **221/221 tệp đầy đủ 9 000 mẫu, 0 giá trị `NaN`/`Inf` và 0 kênh chết**. Bảng 4 (và đối chiếu trực quan tại Hình 5) cho thấy phân bố các yếu tố môi trường, tải trọng xe và nhiễu cảm biến giữa tập bình thường và tập bất thường gần như trùng khớp, loại trừ nguy cơ rò rỉ phân bố tải trọng (*operational confounding*) khi huấn luyện mô hình học máy. Hình 2 minh họa chuỗi thời gian 10 kênh của bản ghi mẫu `BASE_001.csv`.

**Bảng 4. So sánh phân bố điều kiện vận hành và nhiễu giữa tập `train_normal` ($n=120$) và `test_anomaly` ($n=100$)**

| Biến vận hành / môi trường | Normal Min | Normal TB | Normal Max | Anomaly Min | Anomaly TB | Anomaly Max |
|---|---:|---:|---:|---:|---:|---:|
| Số xe trong bản ghi | 2,00 | 4,03 | 6,00 | 2,00 | 4,02 | 6,00 |
| Tổng tải xe (kN) | 439,9 | 1 200,0 | 2 093,0 | 422,7 | 1 220,9 | 2 230,8 |
| Gió nền RMS (kN/m) | 0,602 | 1,399 | 2,193 | 0,609 | 1,442 | 2,195 |
| Nhiệt độ môi trường ($^\circ$C) | -9,60 | 14,82 | 39,95 | -9,95 | 18,10 | 39,61 |
| Hệ số $E_{c,\text{scale}}$ | 0,988 | 1,003 | 1,018 | 0,988 | 1,001 | 1,018 |
| Nhiễu trắng MEMS (mg) | 0,501 | 1,204 | 1,997 | 0,500 | 1,253 | 1,984 |
| Trôi DC chậm (mg) | 0,204 | 0,689 | 1,197 | 0,204 | 0,695 | 1,191 |

![Hình 2. Chuỗi thời gian gia tốc 10 kênh mẫu BASE_001.csv](images_gd2/fig2_time_history_channels.png)

*Hình 2. Chuỗi thời gian gia tốc 10 kênh hoạt động của bản ghi mẫu `BASE_001.csv` ($f_s = 100\text{ Hz}$, $T = 90\text{ s}$, 6 xe, $T_{\text{env}} = 28{,}59\,^\circ\text{C}$).*

Bảng 5 thống kê độ lệch chuẩn (RMS) trung bình của từng kênh trên cả 6 kịch bản. Toàn bộ 10 kênh ở trạng thái `BASE` đều có biên độ dao động rõ nét (từ $1{,}37\text{ mg}$ tại gối T1 đến $47{,}9\text{ mg}$ trên dây văng), hoàn toàn vượt trội trên nền nhiễu MEMS ($0{,}5\text{–}2{,}0\text{ mg}$).

**Bảng 5. Độ lệch chuẩn gia tốc trung bình ($\text{m/s}^2$) của 10 kênh cảm biến qua 6 kịch bản**

| Kịch bản | `ax_T1` | `ax_T2` | `ay_1q` | `ay_mid` | `ay_3q` | `ax_bT1` | `ax_bT2` | `ax_bA2` | `at_4030` | `at_4020` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `BASE` | 0,0489 | 0,0501 | 0,0902 | 0,0969 | 0,0906 | 0,0135 | 0,0198 | 0,0209 | 0,4695 | 0,4383 |
| `D1_T10` | 0,0516 | 0,0528 | 0,0980 | 0,1006 | 0,0968 | 0,0144 | 0,0213 | 0,0225 | 0,6766 | 0,5642 |
| `D1_T20` | 0,0525 | 0,0529 | 0,0974 | 0,1048 | 0,0972 | 0,0133 | 0,0200 | 0,0212 | 0,4263 | 0,4736 |
| `D2_T45` | 0,0535 | 0,0526 | 0,0988 | 0,1060 | 0,0974 | 0,0142 | 0,0208 | 0,0219 | 0,5080 | 0,4219 |
| `D2_EI25` | 0,0476 | 0,0490 | 0,0882 | 0,1009 | 0,0886 | 0,0138 | 0,0198 | 0,0209 | 0,3950 | 0,4016 |
| `D3_CUT` | 0,0474 | 0,0489 | 0,0913 | 0,0947 | 0,0904 | 0,0140 | 0,0197 | 0,0207 | 0,0128 | 0,2817 |

---

## 5. Phân tích độ nhạy vật lý và kịch bản chuyển tiếp Demo IoT

### 5.1. Phổ mật độ công suất (Welch PSD) và hai phát hiện vật lý quan trọng

Hình 3 trình bày phổ mật độ công suất Welch trung bình của 3 kênh đại diện qua 6 trạng thái kết cấu. Nhóm hư hỏng dây văng (`D1_T10`, `D1_T20`, `D2_T45`, `D3_CUT`) thể hiện dấu hiệu tách bạch rất rõ trên kênh dây `at_cab_4030`: đỉnh phổ dịch chuyển đơn điệu từ $0{,}901\text{ Hz}$ (`BASE`) xuống $0{,}864\text{ Hz}$ (`D1_T10`), $0{,}833\text{ Hz}$ (`D1_T20`) và $0{,}737\text{ Hz}$ (`D2_T45`), trước khi biến mất hoàn toàn về nền nhiễu phẳng ($\approx 10^{-5}\text{ (m/s}^2)^2/\text{Hz}$) ở `D3_CUT`. Ngay cả khi xét toàn bộ dải nhiệt độ $-10\text{..}+40\,^\circ\text{C}$, dải tần số $f_{1,4030}$ ở `BASE` ($0{,}8932\text{–}0{,}8988\text{ Hz}$) vẫn tách biệt hoàn toàn khỏi `D1_T10` ($0{,}8604\text{–}0{,}8658\text{ Hz}$).

![Hình 3. Phổ mật độ công suất trung bình (Welch PSD) theo 6 trạng thái kết cấu](images_gd2/fig3_psd_damage_sensitivity.png)

*Hình 3. Phổ mật độ công suất trung bình (Welch PSD) theo 6 trạng thái kết cấu tại dây `4030`, dầm $1/4$ nhịp chính và dầm giữa nhịp chính.*

Phân tích sâu số liệu Giai đoạn 2 còn chỉ ra **hai đặc thù vật lý quan trọng** định hướng trực tiếp cho thiết kế đặc trưng ở Giai đoạn 3 và biện luận ở Giai đoạn 5:

1. **Cộng hưởng nội 1:1 dây – dầm ở `D1_T10`:** Khi giảm $10\%$ lực căng dây `4030`, tần số cục bộ $f_{1,4030} = 0{,}8636\text{ Hz}$ rơi sát tần số Mode 5 toàn cục của dầm ($0{,}875\text{–}0{,}882\text{ Hz}$), kích hoạt cộng hưởng nội làm RMS của `at_cab_4030` tăng vọt lên $0{,}6766\text{ m/s}^2$ (cao hơn cả `BASE` $0{,}4695\text{ m/s}^2$ và `D1_T20` $0{,}4263\text{ m/s}^2$), tương ứng đỉnh phổ màu xanh lá cao nhất trên Hình 3.
2. **Hạn chế của tần số toàn cục với `D2_EI25` và vai trò của Spatial Ratio:** Giảm $25\%$ độ cứng uốn $EI$ trên đoạn $12\text{ m}$ giữa nhịp ($4\%$ chiều dài nhịp chính) chỉ làm dịch tần số các mode toàn cục từ $-0{,}11\%$ đến $-0{,}50\%$, nhỏ hơn dải dịch tần số do biến thiên nhiệt độ $-10\text{..}+40\,^\circ\text{C}$ ở trạng thái `BASE` ($0{,}41\%\text{–}1{,}03\%$). Tuy nhiên, Bảng 6 cho thấy **tỷ số không gian `ay_main_mid / ay_main_1q`** tăng rõ rệt $+6{,}2\%$ (từ $1{,}077$ lên $1{,}144$) trong `D2_EI25`, chứng minh các đặc trưng liên cảm biến (Spatial Ratio) là chìa khóa bắt hư hỏng độ cứng cục bộ dầm khi tần số toàn cục bị nhiễu nhiệt độ che lấp.

**Bảng 6. Tỷ số RMS liên cảm biến trung bình ($\text{TB} \pm \text{ĐLC}$) qua 6 kịch bản**

| Kịch bản | `ax_T2 / ax_T1` | `ay_mid / ay_1q` | `ay_3q / ay_1q` | `at_4030 / at_4020` |
|---|---:|---:|---:|---:|
| `BASE` | $1{,}025 \pm 0{,}072$ | $1{,}077 \pm 0{,}100$ | $1{,}005 \pm 0{,}028$ | $1{,}091 \pm 0{,}205$ |
| `D1_T10` | $1{,}034 \pm 0{,}082$ | $1{,}037 \pm 0{,}092$ | $0{,}988 \pm 0{,}026$ | $1{,}226 \pm 0{,}308$ |
| `D1_T20` | $1{,}013 \pm 0{,}083$ | $1{,}073 \pm 0{,}102$ | $0{,}997 \pm 0{,}023$ | $0{,}927 \pm 0{,}213$ |
| `D2_T45` | $0{,}988 \pm 0{,}070$ | $1{,}079 \pm 0{,}090$ | $0{,}987 \pm 0{,}027$ | $1{,}229 \pm 0{,}395$ |
| `D2_EI25` | $1{,}019 \pm 0{,}082$ | **$1{,}144 \pm 0{,}114$** | $1{,}003 \pm 0{,}034$ | $1{,}010 \pm 0{,}210$ |
| `D3_CUT` | $1{,}031 \pm 0{,}064$ | $1{,}044 \pm 0{,}127$ | $0{,}988 \pm 0{,}023$ | **$0{,}047 \pm 0{,}019$** |

### 5.2. Kịch bản chuyển tiếp đột ngột `BASE` $\to$ `D3_CUT` cho Demo IoT

Bản ghi `TRANS_BASE_TO_D3_CUT.csv` (Hình 4) mô phỏng sự cố đứt dây `4030` đột ngột tại $t = 45{,}0\text{ s}$ dưới điều kiện 5 xe chạy, gió $1{,}2\text{ kN/m}$ và $T_{\text{env}} = 25\,^\circ\text{C}$. Tại thời điểm đứt, trạng thái động học $(\mathbf{u}, \dot{\mathbf{u}}, \ddot{\mathbf{u}})$ được chuyển tiếp liên tục sang mô hình `D3_CUT` kèm lực giải phóng $-T_{\text{release}} \approx 13\,404\text{ kN}$ tại hai đầu neo dây (ramp $0{,}03\text{ s}$ để tránh gai Dirac số học).

![Hình 4. Kịch bản chuyển tiếp đột ngột BASE sang D3_CUT tại t = 45 s](images_gd2/fig4_transition_base_to_cut.png)

*Hình 4. Kịch bản chuyển tiếp đột ngột `BASE` $\to$ `D3_CUT` tại $t = 45{,}0\text{ s}$ và phổ thời gian–tần số (STFT) của kênh `ay_main_mid`.*

Xung giải phóng lực căng tạo ra gia tốc tức thời cực đại $17{,}73\text{ m/s}^2$ ($\approx 1{,}8g$) tại `ax_T2_top` và $7{,}29\text{ m/s}^2$ tại `ay_main_mid`, đồng thời kênh `at_cab_4030` sụt đột ngột từ đỉnh $0{,}79\text{ m/s}^2$ xuống nền nhiễu MEMS ($\le 0{,}04\text{ m/s}^2$). Phổ STFT ở biểu đồ dưới cùng cho thấy sự chuyển dịch năng lượng tức thì tại $t = 45\text{ s}$. Lưu ý kỹ thuật cho Giai đoạn 6: khi hiển thị luồng trực tuyến trên Web Dashboard, trục tung của đồ thị gia tốc nên tự động co giãn theo cửa sổ trượt (*rolling window*) để dao động nền trước sự cố ($0{,}16\text{–}0{,}28\text{ m/s}^2$) hiển thị rõ ràng thay vì bị ép dẹt bởi đỉnh xung lúc đứt dây.

### 5.3. Kiểm chứng cân bằng phân bố điều kiện vận hành giữa tập huấn luyện và kiểm thử

Hình 5 đối chiếu trực quan biểu đồ tần suất của bốn biến điều kiện khai thác chính (nhiệt độ môi trường, tổng tải trọng xe trong bản ghi, cường độ gió nền và mức nhiễu trắng MEMS) giữa tập `train_normal` ($n=120$) và `test_anomaly` ($n=100$), bổ trợ cho Bảng 4. Hai tập có miền phủ gần như đồng nhất, đảm bảo mô hình học máy ở Giai đoạn 4 chỉ học bản chất hư hỏng kết cấu thay vì bị thiên lệch bởi độ lớn tải trọng hay điều kiện môi trường.

![Hình 5. Phân bố điều kiện môi trường, tải xe và nhiễu cảm biến trong tập dữ liệu GĐ2](images_gd2/fig5_dataset_overview.png)

*Hình 5. Phân bố nhiệt độ môi trường, tổng tải trọng xe, cường độ gió nền và nhiễu trắng MEMS giữa tập `train_normal` và `test_anomaly`.*

---

## 6. Kết luận và định hướng chuyển giao sang Giai đoạn 3

Giai đoạn 2 đã hoàn thành trọn vẹn mục tiêu xây dựng bộ dữ liệu gia tốc đa kênh sạch, nhất quán về mặt cơ học kết cấu và phản ánh sát điều kiện khai thác thực tế của cầu dây văng 2 tháp. Toàn bộ 221 tệp CSV, siêu dữ liệu tái lập và 5 hình kiểm chứng đã sẵn sàng bàn giao làm đầu vào trực tiếp cho Giai đoạn 3.

> **Định hướng trích xuất đặc trưng ưu tiên cho Giai đoạn 3:** Áp dụng cửa sổ trượt $10\text{–}30\text{ s}$ kết hợp khử trôi DC và lọc thông dải Butterworth ($0{,}1\text{–}25\text{ Hz}$). Ngoài bộ đặc trưng miền thời gian (RMS, đỉnh, Crest Factor, Kurtosis) và đỉnh FFT toàn cục theo lộ trình, nên ưu tiên đưa vào vector đặc trưng: (1) đỉnh tần số cục bộ $f_{1,4030}$, $f_{1,4020}$ và **tỷ số tần số đối xứng** $f_{1,4030}/f_{1,4020}$ nhằm triệt tiêu ảnh hưởng nhiệt độ khi bắt `D1_T10`–`D2_T45`; (2) **tỷ số không gian** `ay_main_mid / ay_main_1q` và `at_cab_4030 / at_cab_4020` nhằm nâng cao độ nhạy với `D2_EI25` và `D3_CUT`.
