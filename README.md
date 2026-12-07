# TrafficScope · Giao thông TP. Hồ Chí Minh

Khám phá tốc độ theo đoạn đường, đối chiếu cảnh báo ùn tắc với quan sát thực tế và xem cách tính mật độ xe từ ảnh drone. Dashboard Streamlit đọc kết quả đã xử lý bằng HDFS và Apache Spark. Bản bàn giao đã kèm dữ liệu để chạy demo trên máy cá nhân.

**[Tải bản demo (.zip)](https://github.com/HoaiNam2k5/traffic-dashboard/archive/refs/heads/main.zip)** · [Cài đặt trên Windows](#cài-đặt-trên-windows) · [Kịch bản demo](#kịch-bản-demo)

![Bản đồ tốc độ theo đoạn đường, biểu đồ theo giờ và các chỉ số giao thông tại TP.HCM trong tháng 4 năm 2021](docs/dashboard.png)

## Cài đặt trên Windows

Cần **Python 3.12** và mạng để tải thư viện lần đầu. Dashboard chạy độc lập với Docker và Spark. Nền bản đồ lấy trực tuyến, còn các bảng số liệu và kết quả mô hình nằm trong thư mục `outputs/`.

1. Tải ZIP ở đầu trang, chọn **Extract All** để giải nén. Nếu dùng Git, có thể chạy `git clone https://github.com/HoaiNam2k5/traffic-dashboard.git`.
2. Mở thư mục chứa **cả `app.py` và `requirements.txt`**. Bấm vào thanh địa chỉ của File Explorer, gõ `powershell` rồi nhấn Enter.
3. Chạy lần lượt ba lệnh dưới đây. Lệnh đầu tạo môi trường Python riêng, lệnh thứ hai cài đúng phiên bản thư viện, lệnh cuối mở dashboard.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Trình duyệt sẽ mở ở **[localhost:8501](http://localhost:8501)**. Giữ cửa sổ PowerShell mở trong suốt buổi demo. Nhấn **Ctrl+C** để dừng. Lần sau chỉ cần chạy lại lệnh cuối. Với bản clone bằng Git, chạy `git pull --ff-only` để nhận bản mới; với bản ZIP, tải và giải nén lại.

## Kịch bản demo

| Góc nhìn | Thao tác | Điểm cần giải thích |
|---|---|---|
| **Quan sát** | Chọn TP.HCM, tháng **2021-04**, tất cả các đường. Sau đó lọc một tên đường. | Tháng này có **2.791 lượt cập nhật**, **978 đoạn**, tốc độ trung vị **6,0 km/h**. Nét màu nối hai đầu đoạn. Biểu đồ giờ và bảng các đoạn chậm nhất dùng cùng bộ lọc. |
| **Dự báo 15 phút** | Chọn một đoạn trong tập kiểm tra và so sánh tốc độ quan sát với hai dự báo. | MAE là độ lệch tuyệt đối trung bình. Trên **127 mẫu**, giữ tốc độ gần nhất đạt **4,80 km/h**, thấp hơn Random Forest **7,14 km/h**. |
| **Cảnh báo LOS 30 phút** | Chọn **22/04/2021**, tìm đoạn **21263 – Trương Định**, xem hai khung **00:00** và **00:30**. | LOS thực tế là F ở cả hai khung. Random Forest bỏ sót cả hai; cách giữ trạng thái trước phát hiện đúng. Biểu đồ bốn ô cho biết số cảnh báo đúng, nhầm và bỏ sót trên toàn tập. |
| **Mật độ xe/km** | Chọn E1, đọc số xe và chiều dài, rồi chuyển sang E2. | E1 có **3 xe được nhận diện trên 16,2 m**, tương ứng **185,2 xe/km**. E2 có **0 xe được nhận diện trên 15,3 m**. Đây là hai vùng ngắn trong **một khung ảnh** tại vòng xoay. |
| **Los Angeles** | Đổi bộ dữ liệu ở thanh bên, chọn cảm biến, ngày và đơn vị. | Thực nghiệm METR-LA dùng ngưỡng **30 mph** làm chỉ báo tốc độ thấp. Kết quả được đánh giá riêng với TP.HCM. |

**Cách đọc kết quả LOS.** Đồ án quy ước E/F là cảnh báo cho khung 30 phút kế tiếp trên cùng đoạn đường. Trong 116 khung kiểm tra có tới 107 khung E/F. Random Forest phát hiện 105 khung, báo nhầm 3; giữ trạng thái gần nhất phát hiện đủ 107, cũng báo nhầm 3. Tỷ lệ E/F cao cần được tính đến khi diễn giải F1.

**Phạm vi dữ liệu.** Tốc độ và LOS TP.HCM là dữ liệu lịch sử. Mẫu mật độ dùng hộp nhận diện và chiều dài ước tính từ tỷ lệ ảnh drone. Sai số đếm hoặc sai số chiều dài đều ảnh hưởng kết quả xe/km.

## Đối chiếu dữ liệu khi demo

- **Tên đường TP.HCM.** Bộ lọc dùng tên đã chuẩn hóa dấu tiếng Việt và khoảng trắng trên 1.068 lượt. Cả 90.938 lượt quan sát trên 10.027 đoạn đều khớp với nguồn về mã đoạn, tốc độ và thời gian.
- **Tốc độ cao.** Nguồn có 448 lượt bằng 0 km/h và 107 lượt trên 120 km/h. Dashboard ghi chú số lượt trên 120 km/h theo bộ lọc đang chọn. Trung vị toàn bộ dữ liệu là **17 km/h**, kể cả khi loại thử cả hai nhóm.
- **Đơn vị tại Los Angeles.** Chọn một cảm biến và ngày, chuyển giữa mph và km/h rồi mở bảng hoặc tải CSV. Các cột tốc độ đổi theo lựa chọn. Đường biểu diễn ngắt tại mốc 5 phút thiếu mẫu.

## Khi gặp lỗi

| Dấu hiệu | Cách xử lý |
|---|---|
| Windows không nhận `py -3.12` | Kiểm tra bằng `py -0p`. Nếu thiếu, cài Python 3.12 kèm Python Launcher rồi mở lại PowerShell. |
| Không tìm thấy `requirements.txt` hoặc `app.py` | Chạy `dir` và chuyển vào thư mục con đã giải nén chứa hai tệp đó. |
| Cổng 8501 đang được sử dụng | Thêm `--server.port 8502` vào cuối lệnh chạy Streamlit, rồi mở địa chỉ mà PowerShell hiển thị. |
| Thiếu bảng kết quả hoặc nền bản đồ trống | Kiểm tra thư mục `outputs/` đã được giải nén cùng mã nguồn. Nếu chỉ thiếu nền bản đồ, kiểm tra kết nối mạng. |

## Nguồn và tệp bàn giao

- [Bộ dữ liệu giao thông TP.HCM](https://www.kaggle.com/datasets/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam) cung cấp tốc độ, mạng đường và cột LOS.
- [UIT-ADrone](https://uit-together.github.io/datasets/UIT-ADrone/) và [khung ảnh đã phân tích](https://github.com/NickHolden404/vn-drone-traffic/tree/ecaedcc382fedddf2848ec5594886bf400b1117d) là nguồn cho mẫu mật độ.
- [METR-LA / DCRNN](https://github.com/liyaguang/DCRNN) là nguồn cho thực nghiệm Los Angeles.

Điểm vào là [app.py](app.py). Mã giao diện nằm trong [src](src), các bảng để chạy và đối chiếu kết quả nằm trong [outputs](outputs). Repo này phục vụ trình diễn kết quả đã huấn luyện.
