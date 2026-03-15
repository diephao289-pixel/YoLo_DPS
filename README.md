# DSP AutoGrader - Hệ thống chấm bài tự động môn DSP

Hệ thống sử dụng AI (YOLO Classification) để so sánh ảnh bài thi sinh viên với ảnh chuẩn của giáo viên, từ đó tự động chấm điểm tương đồng.

## 🚀 Tính năng chính

- **YOLO Classification**: Nhận diện loại biểu đồ DSP (10 loại: fft_magnitude, fourier_series, discrete_signal, ...).
- **2-Image Comparison**: So sánh ảnh bài thi sinh viên vs ảnh chuẩn của thầy.
- **Scoring 2 tiêu chí**: Loại biểu đồ (50đ) + Tương đồng histogram (50đ).
- **Web Dashboard**: Giao diện React/Tailwind, 2 panel upload, hiển thị điểm trực quan.
- **Admin Dashboard**: Xem toàn bộ lịch sử bài nộp từ Firebase.
- **PDF Report**: Xuất báo cáo chi tiết.
- **Firebase/Firestore**: Lưu trữ kết quả chấm điểm trên cloud.

## 📂 Cấu trúc dự án

```
main.py              ← Entry point FastAPI (chạy từ đây)
backend/
  processor.py       ← YOLO inference + scoring logic
  utils.py           ← PDF report generator
  firebase_config.py ← Firebase/Firestore service
frontend/
  index.html         ← Dashboard sinh viên (2 upload panels)
  admin.html         ← Admin dashboard
  style.css          ← Dark theme CSS
models/
  best.pt            ← YOLO Classification model (10 classes)
mobile_app/
  main.dart          ← Flutter mobile app (2 ảnh)
database/
  schema.json        ← Ví dụ cấu trúc dữ liệu
```

## 🛠️ Hướng dẫn khởi chạy nhanh

1. Đảm bảo đã cài đặt **Python 3.8+**.
2. Click đúp vào file **`run_app.bat`** ở thư mục gốc.
3. Hệ thống tự cài thư viện, khởi động backend và mở `http://localhost:8000`.

Hoặc chạy thủ công:
```bash
pip install -r requirements.txt
python main.py
```

## 📝 API Endpoints

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `POST` | `/grade` | Nhận `student_file` + `reference_file` → chấm điểm |
| `GET`  | `/` | Dashboard sinh viên |
| `GET`  | `/admin` | Admin dashboard |
| `GET`  | `/uploads/{filename}` | Xem ảnh đã upload |
| `POST` | `/generate-report` | Tạo báo cáo PDF |
| `GET`  | `/admin/submissions` | Lấy tất cả bài nộp |

## 🏷️ Model Classes (10 loại biểu đồ DSP)

`crosscorrelation` · `discrete_signal` · `fft_magnitude` · `fourier_series` · `freq_spectrum` · `impulse_response` · `pole_zero` · `step_response` · `window_freq_response` · `window_function`

---
**DSP AutoGrader Premium** — YOLO Classification + Histogram Comparison

TK admin:  admin / admin123