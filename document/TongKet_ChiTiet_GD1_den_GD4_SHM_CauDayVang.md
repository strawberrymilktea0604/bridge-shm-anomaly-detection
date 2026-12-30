# BÁO CÁO TỔNG KẾT CHI TIẾT GIAI ĐOẠN 1 – 4
## HỆ THỐNG GIÁM SÁT SỨC KHỎE CẦU DÂY VĂNG VÀ PHÁT HIỆN BẤT THƯỜNG TỰ ĐỘNG

* **Đối tượng nghiên cứu:** Cầu dây văng 2 tháp, 3 nhịp ($120 + 300 + 120 = 540\text{ m}$), 40 dây văng bố trí hình bán quạt (*semi-fan*), 6 làn xe.
* **Tiêu chuẩn kỹ thuật tham chiếu:** TCVN 11823:2017 (Thiết kế cầu đường bộ Việt Nam) và AASHTO LRFD (Hoa Kỳ).
* **Phạm vi tài liệu:** Tổng kết đầy đủ, chi tiết và diễn đạt dễ hiểu toàn bộ công việc, phương pháp, số liệu và phát hiện quan trọng từ **Giai đoạn 1 đến Giai đoạn 4**, làm cơ sở mở khóa kiểm thử ở Giai đoạn 5 và chạy thử trực tuyến ở Giai đoạn 6.
* **Thời gian:** Hà Nội, tháng 12/2026.

---

## 1. Bức tranh tổng thể: Đề tài giải quyết vấn đề gì và theo cách nào?

Với các cây cầu dây văng nhịp lớn, kết cấu làm việc dựa trên sự cân bằng tinh tế giữa dầm cầu, hai trụ tháp và hệ thống hàng chục sợi dây văng chịu kéo. Trong quá trình khai thác lâu dài, những hư hỏng nguy hiểm như **tuột neo làm chùng dây**, **đứt dây văng** hoặc **nứt cục bộ làm suy yếu dầm cầu** thường diễn ra âm thầm. Nếu chỉ dựa vào kiểm tra định kỳ bằng mắt thường, các dấu hiệu sớm rất dễ bị bỏ sót cho đến khi sự cố đã nghiêm trọng.

Ý tưởng cốt lõi của hệ thống **Giám sát sức khỏe công trình (SHM)** trong đề tài này có thể hình dung đơn giản như **khám nhịp tim liên tục cho cây cầu**:

1. **Lắng nghe nhịp rung của cầu:** Gắn các cảm biến đo gia tốc rung tại những vị trí nhạy cảm nhất trên đỉnh tháp, mặt cầu, gối cầu và trực tiếp trên thân dây văng.
2. **Học kỹ trạng thái "cầu khỏe":** Cho hệ thống máy tính quan sát thật nhiều dữ liệu khi cây cầu hoàn toàn bình thường — bao gồm cả lúc trời rất nóng hay rất lạnh, gió thổi mạnh hay có nhiều xe tải nặng chạy qua — để máy hiểu rằng *"xe nặng làm cầu rung mạnh hơn nhưng cầu vẫn khỏe"*.
3. **Tự động phát hiện bất thường:** Khi một sợi dây bị chùng/đứt hoặc dầm cầu bị yếu đi, tần số rung và sự cân đối giữa hai phía cầu sẽ thay đổi khỏi vùng quen thuộc; hệ thống lập tức phát tín hiệu cảnh báo.

Vì ngoài đời không thể chủ động cắt dây hay làm hỏng một cây cầu thật để lấy dữ liệu thử nghiệm, nhóm áp dụng kiến trúc kết hợp **mô phỏng kết cấu ngoại tuyến + giám sát trực tuyến**:
* **Giai đoạn 1–2:** Dựng bản sao số của cây cầu trên phần mềm chuyên ngành để tạo ra bộ dữ liệu rung động chuẩn xác về mặt vật lý cho cả trạng thái khỏe và 5 kịch bản hư hỏng.
* **Giai đoạn 3–4:** Xây dựng bộ xử lý lọc nhiễu, rút trích các chỉ số đặc trưng gọn nhẹ và huấn luyện 3 nhóm mô hình phát hiện bất thường chỉ từ dữ liệu cầu khỏe.
* **Giai đoạn 5–6 (sắp triển khai):** Mở khóa tập dữ liệu kiểm thử để chấm điểm khách quan các mô hình, đo tốc độ phản ứng khi đứt dây và đóng gói thành giao diện giám sát trực tuyến (Demo IoT).

![Hình 1. Tổng quan tiến độ 4 giai đoạn đã hoàn thành và lộ trình 2 giai đoạn tiếp theo](images_tongket_chitiet/hinh_01_lo_trinh_4gd.png)

*Hình 1. Sơ đồ chuỗi công việc xuyên suốt từ Giai đoạn 1 đến Giai đoạn 4 đã hoàn thành và hướng bàn giao sang Giai đoạn 5–6.*

**Bảng 1. Tóm tắt toàn cảnh mục tiêu, sản phẩm và kết quả đạt được qua 4 giai đoạn**

| Giai đoạn | Câu hỏi trọng tâm cần giải quyết | Sản phẩm đầu ra chính | Con số kiểm chứng nổi bật |
|---|---|---|---|
| **GĐ1: Mô hình cầu chuẩn** | Cây cầu giả định có đúng tiêu chuẩn kỹ thuật và phản ứng như cầu thật không? | Mô hình RM Bridge, mã Python đối chứng độc lập, bảng tần số chuẩn và 5 kịch bản hỏng | Sai lệch RM Bridge $\leftrightarrow$ Python $\le \mathbf{0{,}34\%}$; tần số cơ bản $f_1 = \mathbf{0{,}268\text{ Hz}}$; đạt chuẩn độ võng \& ứng suất dây |
| **GĐ2: Sinh dữ liệu rung** | Làm sao tạo dữ liệu rung đa dạng, có xe, gió, thời tiết và nhiễu như cảm biến thật? | **221 tệp CSV** (10 cảm biến hoạt động, 90 giây/tệp, 100 mẫu/giây) + bảng nhãn tái lập | 120 tệp khỏe, 100 tệp hỏng (5 kịch bản), 1 tệp đứt dây đột ngột; **0 lỗi số liệu**, **0 kênh chết** |
| **GĐ3: Lọc nhiễu \& chỉ số** | Làm sao biến hàng nghìn con số rung thô thành bộ chỉ số gọn, ít bị nhiễu xe cộ? | Bộ xử lý dùng chung `signal_features.py`, bảng `features.csv` và tệp chuyển tiếp | **1.540 khung 30 giây** $\times$ **60 chỉ số**; chia theo tệp ngay từ đầu (**0% rò rỉ dữ liệu**); sai số đo tần số dây chỉ $0{,}021\text{ Hz}$ |
| **GĐ4: Huấn luyện AI** | Làm sao dạy máy phát hiện hư hỏng khi chỉ được học từ dữ liệu cầu khỏe? | **3 nhóm mô hình** (7 chỉ số) $\times$ 3 bộ cảm biến $\times$ 2 cách chuẩn hóa + bộ suy luận `inference.py` | Học trên **588 khung khỏe**, chốt ngưỡng trên **126 khung khỏe**, **khóa kín 826 khung kiểm thử**; train dưới 1 phút |

---

## 2. Giai đoạn 1 – Dựng bản sao số của cây cầu dây văng

### 2.1. Quy mô cây cầu và tiêu chuẩn thiết kế

Do tài liệu đề cương ban đầu không cố định một cây cầu cụ thể, nhóm lựa chọn thiết kế một cây cầu dây văng 2 tháp cỡ trung bình rất phổ biến tại Việt Nam để đảm bảo tính thực tế:
* **Hình học tổng thể:** Tổng chiều dài **$540\text{ m}$** gồm 3 nhịp liên tục ($120 + 300 + 120\text{ m}$), mặt cầu rộng $25\text{ m}$ (6 làn xe), hai tháp bê tông cốt thép cao $80\text{ m}$ tính từ mặt cầu và tổng cộng **40 dây văng** (mỗi phía tháp có 10 dây nhịp chính và 10 dây nhịp biên).
* **Vật liệu & kiểm toán an toàn:** Bê tông cường độ cao C50, cáp thép cường độ cao $1\,860\text{ MPa}$, kiểm toán đầy đủ tải trọng xe thiết kế HL-93 theo TCVN 11823:2017 và AASHTO LRFD.
* **Trạng thái căng dây lý tưởng:** Lực căng ban đầu của cả 40 dây được hiệu chỉnh tối ưu sao cho dưới trọng lượng bản thân của cầu, **dầm cầu gần như phẳng hoàn toàn** (giữa nhịp chỉ võng $-3{,}13\text{ mm}$ trên chiều dài $300\text{ m}$) và **hai đỉnh tháp gần như thẳng đứng** (lệch chỉ $\pm 2{,}63\text{ mm}$).

**Bảng 2. Kết quả kiểm tra an toàn thiết kế của mô hình cầu Giai đoạn 1**

| Hạng mục kiểm tra | Kết quả tính toán | Giới hạn tiêu chuẩn | Đánh giá |
|---|---|---|---|
| Độ võng giữa nhịp chính ($300\text{ m}$) do xe thiết kế | $363{,}3\text{ mm}$ | $\le 375{,}0\text{ mm}$ ($L/800$) | Đạt |
| Độ võng giữa nhịp biên ($120\text{ m}$) do xe thiết kế | $90{,}6\text{ mm}$ | $\le 150{,}0\text{ mm}$ ($L/800$) | Đạt |
| Ứng suất làm việc lớn nhất của 40 dây văng | $0{,}450\,f_{pu}$ | $\le 0{,}450\,f_{pu}$ | Đạt (40/40 dây) |

![Hình 2. Sơ đồ tổng thể cầu dây văng 540 m, 7 điểm theo dõi và vị trí dây 4030 giả định hỏng](images_tongket_chitiet/hinh_02_sodo_cau.png)

*Hình 2. Bố trí tổng thể cầu dây văng 2 tháp $120 + 300 + 120\text{ m}$, 7 điểm quan trắc ban đầu và dây `4030` (dây dài nhất ở nhịp chính phía tháp T2) được chọn để giả lập sự cố.*

### 2.2. Kiểm chứng chéo bằng hai công cụ độc lập

Để đảm bảo mô hình dựng trên phần mềm chuyên ngành **RM Bridge** không bị sai sót khi nhập liệu, nhóm viết thêm một chương trình tính toán kết cấu độc lập hoàn toàn bằng **Python** và so sánh 12 dạng rung cơ bản đầu tiên của cây cầu (Hình 3):
* Tần số rung chậm nhất (dạng cơ bản thứ nhất) đạt **$0{,}268\text{ Hz}$** — tức là mỗi chu kỳ dao động kéo dài khoảng $3{,}7\text{ giây}$, nằm đúng trong dải thực tế của các cầu dây văng nhịp $300\text{ m}$ ($0{,}25\text{–}0{,}45\text{ Hz}$).
* Chênh lệch giữa RM Bridge và chương trình Python qua cả 12 dạng rung đầu tiên **không vượt quá $0{,}34\%$**, khẳng định mô hình số có độ tin cậy rất cao.

![Hình 3. Đối chiếu 12 tần số rung cơ bản giữa RM Bridge và chương trình Python độc lập](images_tongket_chitiet/hinh_03_doi_chung_rm_python.png)

*Hình 3. So sánh 12 tần số dao động riêng đầu tiên giữa phần mềm RM Bridge và bộ giải Python độc lập (sai lệch tối đa chỉ $0{,}34\%$, hai đường gần như trùng khít).*

### 2.3. Thiết kế 5 kịch bản hư hỏng và phát hiện quan trọng nhất của GĐ1

Nhóm chọn **dây `4030`** — sợi dây dài nhất ($158{,}3\text{ m}$) và chịu lực kéo lớn nhất ($13\,404\text{ kN}$) ở phía nhịp chính của tháp T2 — để xây dựng 5 kịch bản hư hỏng từ nhẹ đến nặng, cùng 1 kịch bản suy yếu dầm giữa nhịp (Bảng 3).

**Bảng 3. Tóm tắt 5 kịch bản hư hỏng và phản ứng tĩnh/động của cây cầu ở Giai đoạn 1**

| Mã kịch bản | Mức độ & Mô tả dễ hiểu | Võng giữa nhịp | Lệch đỉnh tháp T2 | Đổi tần số cầu (Mode 3) | Đổi tần số riêng dây `4030` |
|---|---|---:|---:|---:|---:|
| `BASE` | Cầu khỏe bình thường | $-3{,}1\text{ mm}$ | $-2{,}6\text{ mm}$ | $0{,}00\%$ | $0{,}0\%$ |
| `D1_T10` | **Nhẹ:** Giảm 10% lực căng dây `4030` | $-22{,}1\text{ mm}$ | $+6{,}8\text{ mm}$ | $0{,}00\%$ | **$-3{,}7\%$** |
| `D1_T20` | **Nhẹ:** Giảm 20% lực căng dây `4030` | $-41{,}1\text{ mm}$ | $+16{,}2\text{ mm}$ | $-0{,}02\%$ | **$-7{,}5\%$** |
| `D2_T45` | **Trung bình:** Giảm 45% lực căng dây `4030` | $-88{,}7\text{ mm}$ | $+40{,}0\text{ mm}$ | $-0{,}06\%$ | **$-18{,}0\%$** |
| `D2_EI25` | **Trung bình:** Giảm 25% độ cứng uốn đoạn $12\text{ m}$ giữa nhịp | $-5{,}3\text{ mm}$ | $-2{,}8\text{ mm}$ | $-0{,}25\%$ | $+0{,}05\%$ |
| `D3_CUT` | **Nặng:** Đứt hoàn toàn dây `4030` | **$-256{,}7\text{ mm}$** | **$+131{,}2\text{ mm}$** | **$-5{,}06\%$** | Mất tín hiệu dây |

Từ bảng số liệu và Hình 4 rút ra **bài học quyết định cho toàn bộ đề tài**:
* Khi dây văng mới bị chùng mức nhẹ đến trung bình ($10\%\text{–}45\%$), tần số rung tổng thể của cả cây cầu gần như **không đổi** (dưới $0{,}1\%$) vì cây cầu còn 39 sợi dây khác gánh đỡ.
* Ngược lại, **tần số rung riêng của chính sợi dây bị chùng giảm rất mạnh ($3{,}7\%\text{–}18\%$)** — giống như khi ta vặn lỏng một dây đàn guitar, âm thanh của chính sợi dây đó trầm xuống ngay lập tức dù thân đàn không đổi. Do đó, muốn phát hiện sớm hư hỏng dây văng, **bắt buộc phải gắn cảm biến trực tiếp trên dây** kết hợp với cảm biến trên dầm và tháp.

![Hình 4. So sánh độ nhạy giữa tần số rung tổng thể của cầu và tần số rung riêng của dây 4030](images_tongket_chitiet/hinh_04_do_nhay_day_vs_cau.png)

*Hình 4. Khi dây `4030` bị chùng từ 10% đến 45%, tần số tổng thể của cầu (Mode 3) gần như đứng yên, trong khi tần số rung riêng của chính sợi dây giảm sâu và rõ rệt.*

---

## 3. Giai đoạn 2 – Sinh bộ dữ liệu rung động gần với đời thực

### 3.1. Nâng cấp mô hình và bố trí 10 điểm cảm biến đều hoạt động

Ở GĐ1, mỗi sợi dây văng mới được mô hình như một thanh kéo thẳng đơn giản (chưa thấy được dao động rung lắc ngang của thân dây). Sang GĐ2, nhóm nâng cấp mô hình (`bridge_fem_v2.py`) bằng cách **chia nhỏ 4 sợi dây chủ chốt ở giữa nhịp (`4030`, `4020`, `4029`, `4019`) thành 8 đoạn con mỗi dây** có xét đến lực căng. Kết quả kiểm tra cho thấy tần số rung ngang của dây trong mô hình khớp với công thức vật lý lý thuyết trong vòng **$0{,}12\%\text{–}0{,}59\%$**.

Đồng thời, nhóm rà soát lại các vị trí gắn cảm biến: tại các gối cầu bị cố định theo phương thẳng đứng, nếu đặt cảm biến đo rung đứng thì tín hiệu sẽ bằng 0 (chỉ thu được nhiễu — gọi là *kênh chết*). Vì vậy nhóm thiết kế **mạng 10 cảm biến đều ghi nhận tín hiệu rõ nét** (Bảng 4).

**Bảng 4. Vai trò dễ hiểu của 10 kênh cảm biến trong bộ dữ liệu Giai đoạn 2**

| Nhóm vị trí | Các kênh cảm biến | Mục đích theo dõi |
|---|---|---|
| **2 đỉnh tháp** (đo rung dọc cầu) | `ax_T1_top`, `ax_T2_top` | So sánh sự cân đối rung lắc giữa tháp 1 và tháp 2 |
| **3 điểm trên nhịp chính** (đo rung đứng) | `ay_main_1q` ($1/4$ nhịp), `ay_main_mid` (giữa nhịp), `ay_main_3q` ($3/4$ nhịp) | Bắt các dạng uốn đối xứng/phản xứng của mặt cầu và phát hiện yếu dầm giữa nhịp |
| **3 gối di động** (đo rung dọc cầu) | `ax_T1_bear`, `ax_T2_bear`, `ax_A2_bear` | Theo dõi chuyển động dọc cầu tại các gối trượt tự do |
| **2 dây văng đối xứng** (đo rung ngang dây) | `at_cab_4030` (tháp T2 – giả định hỏng), `at_cab_4020` (tháp T1 – dây lành đối chứng) | Bắt trực tiếp tần số rung từng dây và so sánh đối xứng để loại trừ ảnh hưởng thời tiết |

### 3.2. Giả lập điều kiện khai thác thực tế và nhiễu cảm biến giá rẻ

Để mô hình AI sau này không bị "bối rối" khi gặp điều kiện thực tế, mỗi bản ghi rung động dài **90 giây** (lấy mẫu 100 lần/giây = 9.000 điểm đo/kênh, đã bỏ 10 giây khởi động ban đầu để tín hiệu ổn định) đều được thay đổi ngẫu nhiên nhiều yếu tố:
* **Dòng xe di động:** Từ 2 đến 6 xe tải nặng (gồm cả xe 3 trục và xe 2 trục với tải trọng thay đổi linh hoạt) chạy hai chiều qua cầu ở vận tốc $36\text{–}90\text{ km/h}$, có cộng thêm độ xóc do mặt đường không phẳng tuyệt đối.
* **Gió và thời tiết:** Gió thổi lên dầm, tháp và dây (gió trên hai tháp có độ tương đồng 70% giống thực tế); nhiệt độ môi trường thay đổi rộng từ **$-10\,^\circ\text{C}$ đến $+40\,^\circ\text{C}$** (nhiệt độ làm thay đổi độ cứng bê tông và lực căng dây một cách tự nhiên).
* **Đặc tính cảm biến IoT giá rẻ (MEMS):** Cộng thêm nhiễu nền ngẫu nhiên và hiện tượng trôi đường nền chậm theo thời gian giống phần cứng đo thực tế.

Tổng cộng nhóm tạo được **221 tệp dữ liệu sạch hoàn toàn** (0 giá trị lỗi, 0 kênh chết), gồm:
* **120 tệp trạng thái cầu khỏe (`BASE`)**;
* **100 tệp trạng thái hư hỏng** (20 tệp cho mỗi kịch bản trong 5 kịch bản ở Bảng 3);
* **1 tệp chuyển tiếp đột ngột (`TRANS_BASE_TO_D3_CUT.csv`)**: cầu đang có 5 xe chạy bình thường thì dây `4030` đứt bất ngờ tại đúng giây thứ 45 (Hình 5).

Một điểm kiểm tra rất kỹ của GĐ2 là **cân bằng điều kiện vận hành**: số xe trung bình ($\approx 4{,}0$ xe), tổng tải xe ($\approx 1\,200\text{ kN}$), cường độ gió và mức nhiễu giữa tập cầu khỏe và tập cầu hỏng gần như giống hệt nhau. Điều này bảo đảm mô hình AI sau này chỉ học đúng bản chất hư hỏng kết cấu chứ không đoán mò dựa vào việc "xe nặng hay nhẹ".

![Hình 5. Diễn biến tín hiệu rung khi dây 4030 đứt đột ngột ở giây thứ 45](images_tongket_chitiet/hinh_05_chuyen_tiep_dut_day.png)

*Hình 5. Kịch bản dây `4030` đứt bất ngờ tại giây thứ 45: cú giật giải phóng lực căng làm đỉnh tháp T2 và giữa nhịp rung mạnh tức thời, trong khi kênh trên dây `4030` tụt hẳn xuống mức nhiễu nền.*

### 3.3. Hai phát hiện vật lý đáng chú ý ở Giai đoạn 2

1. **Hiện tượng cộng hưởng dây–dầm ở mức chùng nhẹ `-10%` (`D1_T10`):** Khi dây `4030` giảm 10% lực căng, tần số rung của nó hạ xuống đúng gần tần số rung tự nhiên số 5 của dầm cầu ($0{,}864\text{ Hz}$ so với $0{,}875\text{ Hz}$), tạo ra cộng hưởng làm sợi dây rung mạnh hẳn lên (trung bình tăng từ $0{,}47$ lên $0{,}68\text{ m/s}^2$). Đây là dấu hiệu vật lý rất thú vị và hoàn toàn nhất quán với cơ học cầu dây văng.
2. **Chìa khóa nhận diện lỗi yếu dầm giữa nhịp (`D2_EI25`):** Vì đoạn dầm bị giảm độ cứng chỉ dài $12\text{ m}$ (chiếm 4% nhịp chính), tần số rung toàn cầu chỉ đổi dưới $0{,}5\%$ — nhỏ hơn cả mức dao động do trời nóng/lạnh ($0{,}4\%\text{–}1{,}0\%$). Tuy nhiên, **tỷ lệ độ rung giữa nhịp so với $1/4$ nhịp tăng rõ $+6{,}2\%$** (từ $1{,}077$ lên $1{,}144$), gợi ý trực tiếp cách thiết kế nhóm chỉ số so sánh không gian ở Giai đoạn 3.

---

## 4. Giai đoạn 3 – Làm sạch tín hiệu và rút trích 60 chỉ số đặc trưng

### 4.1. Chia tập chống rò rỉ dữ liệu và lọc nhiễu hai nhánh

Một lỗi rất hay gặp khi làm AI cho dữ liệu chuỗi thời gian là cắt tín hiệu thành các đoạn gối đầu lên nhau rồi mới chia ngẫu nhiên thành tập học và tập kiểm thử — khiến hai đoạn gần như giống hệt nhau rơi vào cả hai tập, làm kết quả đánh giá bị "ảo".

Để triệt tiêu hoàn toàn rủi ro này, GĐ3 thực hiện **chia nhóm ngay ở mức tệp trước khi cắt khung** (với hạt giống ngẫu nhiên cố định để luôn chạy lại được kết quả y hệt):
* **84 tệp khỏe (`train_normal`)** $\to$ **588 khung** (dùng duy nhất để dạy mô hình);
* **18 tệp khỏe (`val_normal`)** $\to$ **126 khung** (dùng để chọn vạch ngưỡng cảnh báo);
* **18 tệp khỏe (`test_normal`)** $\to$ **126 khung** (dùng kiểm tra tỷ lệ báo động giả);
* **100 tệp hỏng (`test_anomaly`)** $\to$ **700 khung** (dùng kiểm tra tỷ lệ phát hiện hư hỏng).

Mỗi tệp 90 giây được cắt thành **7 khung trượt dài 30 giây** (trượt mỗi 10 giây, tổng cộng **1.540 khung**; riêng tệp đứt dây đột ngột trượt mịn mỗi 1 giây tạo **61 khung** để đo độ trễ). Toàn bộ mã xử lý được đặt trong một module duy nhất (`signal_features.py`) để dùng chung từ GĐ3 đến tận Demo trực tuyến GĐ6.

Trên từng khung 30 giây, tín hiệu đi qua 2 bước làm sạch (Hình 6):
1. **Khử độ trôi đường nền:** Gỡ bỏ xu hướng lệch tĩnh và trôi chậm của cảm biến MEMS.
2. **Lọc nhiễu hai nhánh:** Nhánh chính (`0,10–25 Hz`) giữ trọn dải rung làm việc của cầu và dây, loại bỏ nhiễu tần số cao; nhánh hẹp (`0,15–5 Hz`) dành riêng cho tỷ số so sánh giữa các cảm biến (giúp tín hiệu yếu ở các gối cầu nổi rõ lên trên nền nhiễu).

![Hình 6. Hiệu quả khử trôi và lọc nhiễu hai nhánh trên kênh giữa nhịp và kênh gối cầu](images_tongket_chitiet/hinh_06_loc_nhieu_gd3.png)

*Hình 6. So sánh tín hiệu trước và sau khi lọc nhiễu: trên kênh giữa nhịp (hàng trên) tín hiệu rất sạch, còn trên kênh gối cầu có biên độ nhỏ (hàng dưới), bộ lọc hẹp giúp loại bỏ phần lớn nhiễu nền tần số cao.*

### 4.2. Thiết kế 60 chỉ số đặc trưng dễ hiểu và 3 bộ thử nghiệm

Thay vì dùng hàng nghìn con số thô, mỗi khung 30 giây được tóm gọn thành **60 chỉ số có ý nghĩa vật lý rõ ràng** (Bảng 5), giữ nguyên giá trị gốc chưa chuẩn hóa để tránh rò rỉ thông tin trước khi sang GĐ4.

**Bảng 5. Cấu trúc 3 nhóm trong bộ 60 chỉ số đặc trưng của Giai đoạn 3**

| Nhóm chỉ số | Số lượng | Nội dung dễ hiểu | Điểm mạnh chính |
|---|---:|---|---|
| **A. Miền thời gian** | 24 | Độ mạnh rung trung bình, đỉnh rung cực đại, độ sắc nhọn của xung rung trên 6 kênh chính | Nhạy khi có xung giật mạnh hoặc biên độ rung thay đổi bất thường |
| **B. Miền tần số** | 22 | 5 tần số rung chính của cầu, tần số riêng và độ rõ đỉnh phổ của 2 dây văng, tỷ lệ năng lượng rung chậm/nhanh | Bắt chính xác hiện tượng giảm tần số khi dây bị chùng hoặc đứt |
| **C. So sánh đối xứng giữa các cảm biến** | 14 | Tỷ số độ rung và tần số giữa 2 đỉnh tháp, giữa nhịp với $1/4$ nhịp, và giữa dây `4030` với dây lành đối xứng `4020` | **Kháng tải trọng xe và thời tiết:** xe nặng làm cả hai bên cùng rung nên tỷ số ít đổi, nhưng hỏng 1 bên làm mất cân đối ngay |

Ngoài ra, nhóm đánh dấu sẵn thuộc tính của từng chỉ số để tạo **3 bộ thử nghiệm (*ablation*)** phục vụ so sánh ở GĐ4–5 (đều đã bỏ 2 chỉ số bị lặp thông tin với nhau):
* **`no_redundant` (58 chỉ số – bộ chính):** Dùng đầy đủ cảm biến dầm, tháp và dây văng.
* **`no_cable_no_redundant` (42 chỉ số – bỏ cảm biến dây):** Dùng để chứng minh hiệu quả giảm đi bao nhiêu nếu không lắp cảm biến trên dây.
* **`traffic_invariant_no_redundant` (29 chỉ số – kháng tải xe):** Chỉ giữ các chỉ số tần số và tỷ số đối xứng, loại bỏ các chỉ số biên độ dễ tăng khi xe quá tải đi qua.

### 4.3. Kiểm chứng độ chính xác đo tần số và bằng chứng về cảm biến dây

* **Độ chính xác trích xuất tần số tự động:** Khi đo tự động trên toàn bộ 840 khung cầu khỏe (có đủ xe chạy, gió, nhiệt độ và nhiễu), tần số trích xuất bám rất sát giá trị lý thuyết; sai số tổng thể khi theo dõi tần số dây `4030` qua các kịch bản còn dây chỉ là **$0{,}0212\text{ Hz}$**.
* **Độ tách biệt theo mức hư hỏng:** Các chỉ số trên dây văng tách rất mạnh ngay từ mức chùng nhẹ `-10%`, tách cực rõ ở `-20%`, `-45%` và đứt dây `D3_CUT`. Riêng kịch bản **yếu dầm giữa nhịp (`D2_EI25`)** có mức thay đổi từng chỉ số riêng lẻ còn khiêm tốn, khẳng định vai trò cần thiết của các mô hình đa biến ở GĐ4 (kết hợp đồng thời nhiều chỉ số).
* **Bằng chứng trực quan về cảm biến dây (Hình 7):** Khi nén dữ liệu xuống mặt phẳng 2 chiều chỉ dựa trên dữ liệu cầu khỏe, bộ **có cảm biến dây** tách rõ các đám mây điểm hỏng (`D1_T20`, `D2_T45`, `D3_CUT`) ra khỏi vùng bình thường; ngược lại, khi **bỏ cảm biến dây**, hầu hết các trạng thái hỏng đều trộn lẫn vào vùng cầu khỏe.

![Hình 7. Phép chiếu 2 chiều so sánh độ tách biệt giữa cầu khỏe và cầu hỏng khi có và không có cảm biến dây](images_tongket_chitiet/hinh_07_pca_co_khong_day.png)

*Hình 7. Minh họa trực quan trên mặt phẳng 2 chiều: có cảm biến trên dây văng (trái) tách rõ các cụm hư hỏng khỏi trạng thái bình thường, còn khi bỏ cảm biến dây (phải) các điểm bị chồng lấn mạnh.*

---

## 5. Giai đoạn 4 – Huấn luyện mô hình phát hiện bất thường và chốt ngưỡng

### 5.1. Nguyên tắc học chỉ từ dữ liệu "cầu khỏe" và khóa kín tập kiểm thử

Trong thực tế quản lý cầu, ta thu được rất nhiều dữ liệu lúc cầu hoạt động bình thường nhưng gần như không có sẵn dữ liệu mẫu của đủ mọi kiểu hư hỏng. Do đó, GĐ4 xây dựng hệ thống theo hướng **phát hiện bất thường một lớp (không giám sát)**:
* **Chỉ học trên 588 khung cầu khỏe (`train_normal`)**;
* **Chỉ dùng 126 khung cầu khỏe riêng biệt (`val_normal`)** để đặt vạch ngưỡng cảnh báo và dừng huấn luyện đúng lúc;
* **Khóa tuyệt đối 826 khung kiểm thử** (`126` khung khỏe + `700` khung hỏng) — hoàn toàn không đọc tới trong suốt GĐ4 để bảo toàn tính khách quan cho GĐ5.

### 5.2. So sánh dễ hiểu 3 nhóm mô hình (7 chỉ số bất thường)

Mọi mô hình đều được quy về cùng một nguyên tắc: **điểm bất thường càng cao thì cây cầu càng lệch xa trạng thái khỏe mạnh**, và vượt qua vạch ngưỡng $\tau$ sẽ phát cảnh báo. Nhóm triển khai đồng thời 3 hướng tiếp cận đại diện cho 3 trường phái từ cổ điển đến hiện đại (Bảng 6).

**Bảng 6. Diễn giải dễ hiểu cách hoạt động của 3 nhóm mô hình trong Giai đoạn 4**

| Nhóm mô hình | Tên thuật toán (7 chỉ số) | Cách hoạt động theo ngôn ngữ đời thường | Ưu điểm nổi bật |
|---|---|---|---|
| **1. Thống kê truyền thống** | **PCA** ($T^2$, $Q$, $\Phi$) và **Mahalanobis** (có ổn định hiệp phương sai Ledoit–Wolf) | Tóm gọn 58 chỉ số thành khoảng 26–27 "trục quy luật chính" giải thích 95% biến thiên của cầu khỏe. Nếu dữ liệu mới đi ra ngoài vùng quy luật hoặc làm vỡ mối liên hệ giữa các cảm biến, điểm bất thường tăng vọt | Toán học rõ ràng, minh bạch, dễ giải thích cho kỹ sư cầu đường |
| **2. Học máy gọn nhẹ** | **Isolation Forest** (300 cây) và **One-Class SVM** | Isolation Forest tìm cách "cô lập" các điểm lạ nhanh hơn điểm bình thường; One-Class SVM vẽ một đường biên cong ôm gọn đám mây dữ liệu cầu khỏe | Chạy nhanh, ít đòi hỏi phần cứng, rất hợp triển khai trên thiết bị giám sát tại chỗ |
| **3. Học sâu (Deep Learning)** | **Denoising MLP Autoencoder** (PyTorch) | Học cách "nén nhỏ rồi khôi phục lại" 58 chỉ số của cầu khỏe (có thêm nhiễu nhẹ lúc học để tránh học thuộc lòng). Khi gặp cầu hỏng, mạng khôi phục bị lệch nhiều $\to$ sai số khôi phục tăng vọt | Nắm bắt được các mối liên hệ phi tuyến phức tạp giữa nhiều cảm biến cùng lúc |

### 5.3. Chuẩn hóa số liệu, chốt ngưỡng cảnh báo và lọc báo động giả

Để hệ thống hoạt động bền bỉ trước các xe quá tải bất ngờ, GĐ4 thiết kế thêm 3 cơ chế thực dụng:

1. **Thử nghiệm song song 2 cách chuẩn hóa số liệu:** Bên cạnh cách chuẩn hóa thông thường (`StandardScaler` – lưu ở `artifacts/`), nhóm chạy thêm một nhánh chuẩn hóa kháng ngoại lai (`RobustScaler` – lưu ở `artifacts_robust/`). Kết quả thực tế cho thấy:
   * **Isolation Forest hoàn toàn bất biến** giữa hai cách chuẩn hóa (mọi vạch ngưỡng trùng nhau tuyệt đối) — khớp hoàn toàn với bản chất cây quyết định.
   * **`RobustScaler` giúp nén tốt các đuôi ngoại lai do xe nặng**, làm giảm sai số tái tạo của Autoencoder trên cả 3 bộ cảm biến (ở bộ chính 58 chỉ số, sai số giảm từ $0{,}520$ xuống $0{,}422$) và giúp chỉ số sai số tái tạo $Q$ của PCA gọn hơn rõ rệt.
   * Trên cả 6 cấu hình, sai số trên tập học và tập chỉnh ngưỡng của Autoencoder bám rất sát nhau (lệch dưới $0{,}04$), chứng tỏ mạng **không bị học vẹt**.
2. **Chốt sẵn 4 mức vạch ngưỡng trên 126 khung cầu khỏe (`val_normal`):** Gồm `p95` (ngưỡng nhạy hơn), `p975`, **`p99` (ngưỡng mặc định – chỉ cho phép khoảng 1% khung khỏe vượt ngưỡng)** và ngưỡng 3 lần độ lệch chuẩn ($\mu + 3\sigma$). Hình 8 minh họa trực quan vùng an toàn của cầu khỏe và 4 vạch ngưỡng này.
3. **Bộ lọc xác nhận cảnh báo theo thời gian (`StreamAlarmFilter(2, 3)`):** Khi chạy giám sát liên tục, hệ thống **chỉ bật đèn ĐỎ nếu có ít nhất 2 trong 3 khung thời gian liền nhau cùng vượt ngưỡng**. Cơ chế đơn giản này giúp loại bỏ hiệu quả các báo động giả thoáng qua do một xe tải siêu nặng chạy ngang cầu.

**Bảng 7. Tóm tắt các mức ngưỡng mặc định `p99` và thông số chính trên bộ đầy đủ `no_redundant` (58 chỉ số)**

| Mô hình | Vạch ngưỡng `p99` (`StandardScaler`) | Vạch ngưỡng `p99` (`RobustScaler`) | Dung lượng tệp mô hình |
|---|---:|---:|---:|
| `pca_t2` (Lệch trong không gian chính) | 61,420 | 61,727 | 14,5 KB (chung 3 chỉ số PCA) |
| `pca_q` (Vỡ tương quan ngoài không gian chính) | 7,830 | 4,987 | — |
| `pca_phi` (Chỉ số gộp $T^2$ và $Q$) | 2,176 | 2,091 | — |
| `mahalanobis` (Khoảng cách đa biến) | 9,581 | 9,012 | 53,7 KB |
| `isoforest` (Rừng cô lập 300 cây) | 0,0075 | 0,0075 | 3,12 MB |
| `ocsvm` (Biên phi tuyến một lớp) | 0,295 | 0,310 | 37,4 KB |
| `autoencoder` (Sai số khôi phục mạng nơ-ron) | 1,109 | 0,997 | 27,8 KB |

![Hình 8. Vùng an toàn của dữ liệu cầu khỏe và 4 mức ngưỡng cảnh báo hiệu chỉnh trên 126 mẫu độc lập](images_tongket_chitiet/hinh_08_nguong_canh_bao_gd4.png)

*Hình 8. Minh họa vùng làm việc bình thường của cầu khỏe trong mặt phẳng kiểm soát PCA (trái) và biểu đồ phân bố điểm trên 126 khung cầu khỏe cùng 4 mức ngưỡng cảnh báo (phải).*

![Hình 9. So sánh hội tụ Autoencoder, dung lượng triển khai Edge IoT và thời gian huấn luyện](images_tongket_chitiet/hinh_09_hoi_tu_va_dung_luong_gd4.png)

*Hình 9. Tổng hợp 4 tiêu chí triển khai thực tế của GĐ4: (A) Autoencoder không bị học vẹt (Train $\approx$ Val); (B) Số vòng lặp hội tụ; (C) Dung lượng tệp mô hình siêu gọn cho thiết bị IoT; (D) Tổng thời gian huấn luyện chưa tới 1 phút trên GPU.*

---

## 6. Đánh giá tổng thể sau 4 giai đoạn và lộ trình Giai đoạn 5–6

### 6.1. Những điểm vững chắc đã đạt được

* **Chuỗi kỹ thuật liền mạch và có bằng chứng rõ ràng:** Mọi lựa chọn ở giai đoạn sau đều xuất phát từ phát hiện thực nghiệm của giai đoạn trước (từ việc thấy cần cảm biến dây ở GĐ1 $\to$ nâng cấp mô hình dây và 10 kênh ở GĐ2 $\to$ rút trích tỷ số đối xứng và chứng minh bằng PCA ở GĐ3 $\to$ thiết kế 3 bộ thử nghiệm và 2 cách chuẩn hóa ở GĐ4).
* **Quy trình chống rò rỉ dữ liệu đạt chuẩn nghiên cứu khoa học:** Chia nhóm ở mức tệp, tách riêng tập hiệu chỉnh ngưỡng, khóa chặt 826 khung kiểm thử và dùng chung 2 module lõi (`signal_features.py` và `inference.py`) giúp loại trừ sai lệch giữa lúc huấn luyện và lúc chạy thực tế.
* **Sẵn sàng cho triển khai thời gian thực:** Tốc độ huấn luyện nhanh ($43{,}8\text{–}53{,}6\text{ giây}$ cho trọn bộ), tệp mô hình rất nhẹ (chủ yếu dưới $60\text{ KB}$, riêng Autoencoder chỉ $27{,}8\text{ KB}$ và lưu sẵn cho CPU), không cần máy chủ cấu hình cao.

### 6.2. Các điểm nhỏ cần lưu ý và dọn dẹp song song

1. **Thử thách ở kịch bản yếu dầm giữa nhịp (`D2_EI25`):** Vì mức thay đổi đơn lẻ rất nhỏ, sang GĐ5 cần đo kỹ xem nhóm mô hình đa biến (Mahalanobis, PCA $Q/\Phi$, Autoencoder) kết hợp nhiều chỉ số cùng lúc cải thiện khả năng bắt lỗi này đến đâu.
2. **Đánh giá không phụ thuộc một ngưỡng duy nhất:** Vì tập chỉnh ngưỡng `val_normal` có 126 khung, ở GĐ5 nên báo cáo song song các chỉ số tổng thể (như ROC-AUC, PR-AUC) cùng tỷ lệ báo động giả trước và sau khi bật bộ lọc xác nhận 2/3 khung liên tiếp.
3. **Đồng bộ thư viện khi chạy trên máy cá nhân:** Các tệp mô hình `.joblib` được lưu từ Google Colab (`scikit-learn 1.7.0`, `numpy 2.4.6`), nên khi chạy GĐ5–6 trên máy cá nhân cần kiểm tra đồng bộ phiên bản thư viện để tránh cảnh báo tương thích.
4. **Hoàn thiện vệ sinh kho tài liệu trước khi nộp báo cáo cuối:** Thay 2 hình minh họa bị trùng ở báo cáo GĐ1 bằng ảnh đúng của kịch bản đứt dây `D3_CUT`, xóa tệp trung gian thừa `New File.obdx` ở thư mục GĐ1 và cập nhật trang `README.md` tổng thể ở thư mục gốc dự án.

### 6.3. Kế hoạch triển khai Giai đoạn 5 và Giai đoạn 6

* **Giai đoạn 5 – Kiểm thử, Đánh giá & Phân tích kết quả:**
  1. Mở khóa toàn bộ **826 khung kiểm thử** (`126` khỏe + `700` hỏng) để lập bảng so sánh công bằng 3 nhóm mô hình (độ chính xác, tỷ lệ phát hiện từng mức hư hỏng từ nhẹ `-10%` đến đứt dây, và tỷ lệ báo động giả khi xe tải nặng chạy qua).
  2. Đối chiếu trực tiếp 3 bộ cảm biến (`có dây` vs `không dây` vs `kháng tải xe`) và 2 cách chuẩn hóa (`Standard` vs `Robust`) để chốt mô hình tối ưu nhất.
  3. Đo **độ trễ phát hiện tính bằng giây** trên bản ghi đứt dây đột ngột `features_transition.csv` (61 khung trượt bước 1 giây).
  4. *(Mở rộng)* Nếu nhóm tích hợp thêm **bộ dữ liệu kiểm chứng độc lập bên ngoài**, đưa vào làm một mục kiểm chứng riêng trong GĐ5 nhằm tăng sức thuyết phục về khả năng tổng quát hóa trước hội đồng.
* **Giai đoạn 6 – Demo giám sát IoT trực tuyến & Hoàn thiện báo cáo tổng kết:**
  1. Xây dựng chương trình giả lập cảm biến phát luồng dữ liệu liên tục theo thời gian thực (qua MQTT/WebSocket) lên màn hình giám sát trực quan hiển thị sơ đồ cầu, đồ thị độ rung, phổ tần số và đèn cảnh báo chuyển từ **Xanh (An toàn)** sang **Đỏ (Bất thường)**.
  2. Ghép nối mạch lạc báo cáo của cả 6 giai đoạn thành bản thuyết minh nghiên cứu khoa học hoàn chỉnh.
