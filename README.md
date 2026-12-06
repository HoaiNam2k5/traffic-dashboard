# TrafficScope · Demo giao thông

Dashboard dùng kết quả đã xử lý bằng HDFS và Spark cho TP.HCM và Los Angeles. Người demo cần Python 3.12 và kết nối mạng khi cài thư viện lần đầu. Dữ liệu để chạy thử có sẵn trong thư mục outputs. Nền bản đồ dùng dịch vụ trực tuyến.

## Mở trên Windows

Clone repo hoặc chọn Code → Download ZIP trên GitHub và giải nén. Mở PowerShell trong thư mục có app.py, chạy lần lượt:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m streamlit run app.py
```

Mở http://localhost:8501. Những lần sau chỉ cần chạy lệnh cuối. Nhấn Ctrl+C trong PowerShell để dừng.

## Trình bày trong 3 phút

1. Mở **TP. Hồ Chí Minh → Quan sát**, chọn tháng 04/2021 và tất cả các đường. Chỉ ra 2.791 lượt cập nhật, 978 đoạn đường và tốc độ trung vị 6,0 km/h. Chọn một tên đường để minh họa bản đồ và biểu đồ theo giờ cùng đổi theo phạm vi.
2. Mở **Dự báo 15 phút**. Chọn một đoạn để so sánh tốc độ thực tế và hai dự báo. Trên 127 mẫu kiểm tra, MAE của giữ tốc độ gần nhất là 4,80 km/h, của Random Forest là 7,14 km/h. Số mẫu kiểm tra nhỏ vì dữ liệu cập nhật không đều.
3. Chọn **Los Angeles** ở thanh bên, chọn cảm biến và ngày. Chỉ đường tốc độ thực tế, dự báo và ngưỡng 30 mph. Ngưỡng này dùng riêng cho thực nghiệm Los Angeles. Số lượt cập nhật ở TP.HCM thể hiện độ phủ dữ liệu, không đo mật độ xe.

## Nguồn

- [Dữ liệu giao thông TP.HCM](https://www.kaggle.com/datasets/thanhnguyen2612/traffic-flow-data-in-ho-chi-minh-city-viet-nam)
- [Dữ liệu cảm biến METR-LA](https://github.com/liyaguang/DCRNN)
