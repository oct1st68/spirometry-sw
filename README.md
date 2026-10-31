# Spirometry QC - ATS/ERS 2019

Dash web app kiểm tra chất lượng phép đo hô hấp ký theo tiêu chuẩn ATS/ERS 2019.

## Cài đặt & chạy

```bas
python -m pip install dash plotly pandas numpy
python app_dash.py
```

App chạy tại **http://127.0.0.1:8050/**

Mở trình duyệt và truy cập địa chỉ trên.

## Cách sử dụng

1. **Dán raw data** — Copy dữ liệu thô (CSV/text) từ máy đo spirometry và paste vào ô textarea.
2. **Bấm "Run QC"** — Hệ thống tự động phân tích từng patient, session và trial.
3. **Xem kết quả**:
   - **Biểu đồ**: Flow-Volume (FV) và Volume-Time (VT) với offset để so sánh các lần đo.
   - **Summary**: Thông tin bệnh nhân, grade, trạng thái session.
   - **Detected issues**: Danh sách lỗi/warning (bấm để zoom đến vùng lỗi trên biểu đồ).
   - **Metrics bảng**: Bảng các chỉ số FEV1, FVC, FEV1/FVC, PEF, v.v. theo từng trial.
4. **Tùy chỉnh hiển thị**:
   - Chọn **Patient** để đổi bệnh nhân.
   - Chọn **Trial** để xem 1 lần đo cụ thể hoặc tất cả.
   - Điều chỉnh **Offset** để dịch chuyển đường cong cho dễ so sánh.

## Cấu trúc thư mục

```
respiratory-sw/
├── app_dash.py                 # Entry point: tạo app Dash và chạy server
├── spirometry_qc/              # Logic QC (không phụ thuộc Dash)
│   ├── __init__.py             # API công khai: run_all_patients, run_quality_control, Config
│   ├── __main__.py             # CLI: python -m spirometry_qc <file>
│   ├── config.py               # Ngưỡng ATS/ERS 2019, dung sai lặp lại theo tuổi
│   ├── parser.py               # Đọc dữ liệu thô (header bệnh nhân + group x@y)
│   ├── signal_processing.py    # Làm sạch, Savitzky-Golay, nội suy
│   ├── metrics.py              # FEV1, FVC, PEF, FET, BEV, plateau
│   ├── checks.py               # Các tiêu chí chấp nhận (Bảng 7)
│   ├── grading.py              # Acceptable/usable + phân độ A–F (Bảng 10)
│   └── pipeline.py             # Chạy QC cho từng phiên / nhiều bệnh nhân
├── dashboard/                  # Giao diện Dash
│   ├── __init__.py             # create_app()
│   ├── theme.py                # Design tokens (màu, font)
│   ├── layout.py               # Bố cục trang
│   ├── figures.py              # Biểu đồ Flow-Volume / Volume-Time
│   ├── components.py           # Summary, danh sách lỗi, chẩn đoán, bảng metrics
│   ├── selection.py            # Helper chọn trial / khoá lỗi
│   └── callbacks.py            # Callbacks Dash
├── sample_data/                # Dữ liệu mẫu tổng hợp + script sinh dữ liệu
├── QUY_TAC_QC_ATS_ERS_2019.md  # Tài liệu quy tắc QC
└── README.md
```

Chạy QC không cần giao diện:

```bash
python -m spirometry_qc sample_data/all_patients.txt
```

## Ghi chú kỹ thuật

- **Framework**: [Dash](https://dash.plotly.com/) (Plotly + Flask)
- **Palette**: Slate/Teal medical palette, font Inter + JetBrains Mono.
- **Tương tác**: Click vào lỗi trong danh sách để highlight vùng lỗi trên biểu đồ.

## License

Dự án phục vụ mục đích luận văn.
