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

## Đối chiếu GLI Global 2022

Cài bộ tính tham chiếu cho dashboard bằng `python -m pip install pyspiro==1.0.3`.
Dashboard dùng các phương trình Bowerman cho FEV1, FVC và FEV1/FVC theo từng
pha trước và sau thuốc. Tuổi hợp lệ là 3–95. GLI Global 2022 không công bố
giới hạn chiều cao. Khoảng 50–250 cm là giới hạn nhập liệu của ứng dụng.
Độ bất định của giá trị tham chiếu tăng ở hai đầu miền tuổi và chiều cao.

pyspiro dành cho nghiên cứu và chưa được xác thực để hỗ trợ quyết định lâm
sàng. ERS công bố phần mềm và phương trình GLI theo CC BY-NC 2.0 (ghi công,
phi thương mại). Liên hệ ERS về quyền dùng thương mại hoặc đóng gói bảng hệ
số cho ứng dụng lâm sàng.
[pyspiro](https://pypi.org/project/pyspiro/),
[GLI của ERS](https://www.ersnet.org/science-and-research/ongoing-clinical-research-collaborations/the-global-lung-function-initiative/),
[CC BY-NC 2.0](https://creativecommons.org/licenses/by-nc/2.0/).

Bác sĩ có thể xác nhận hoặc thay đổi gợi ý theo từng pha, ghi nhận bất
thường trên đồ thị và in hoặc lưu PDF cho bệnh nhân đang mở. Mỗi lượt nạp
dữ liệu có bộ ghi chú riêng trong phiên trình duyệt.

## Dữ liệu SVC và nhánh hít vào

Sau header bệnh nhân, dữ liệu FVC vẫn gồm sáu nhóm mỗi thì (ba nhóm FV,
rồi ba nhóm VT). Khối FVC đầu là Pre, khối thứ hai là Post. Thêm mỗi
lần SVC trên một dòng riêng thuộc header của bệnh nhân đó. Dòng SVC có
thì đo riêng và không tính vào sáu nhóm FVC.

```text
SVC,Pre,4,0@25,100@100,200@320,300@390
SVC,Post,Rejected,4,0@25,100@95,200@320,300@375
```

Sau `SVC,Pre` hoặc `SVC,Post` có thể ghi `Rejected` để đánh dấu lần đo
bị kỹ thuật viên loại. Tiếp theo là số mẫu và đúng từng ấy cặp
`thời_gian@thể_tích` (giây và lít, đều nhân 100). Thời gian phải tăng
nghiêm ngặt và các giá trị phải hữu hạn. Mỗi thì nhận tối đa tám lần
SVC, gồm cả lần bị loại. Hai mẫu trở lên và khoảng thể tích dương là
điều kiện tối thiểu để tính SVC. Chất lượng thao tác do kỹ thuật viên
đánh giá. Phần mềm lấy thể tích cao nhất trừ thấp nhất của mỗi lần,
báo SVC lớn nhất trong các lần dùng được và kiểm tra chênh lệch giữa
hai lần lớn nhất. Dung sai là 0,15 L, hoặc max(0,10 L, 10% SVC lớn
nhất) nếu tuổi ≤ 6.

Trong nhóm FV, ghi nhánh thở ra trước theo chiều thể tích tăng, sau đó
ghi nhánh hít vào với lưu lượng âm và thể tích giảm trên cùng trục.
Giữ các điểm lưu lượng bằng 0 ở hai đầu nhánh hít vào để tính FIVC
từ chênh lệch thể tích hai đầu. FIF50 là độ lớn lưu lượng hít vào tại
vị trí 50% FVC trên trục thể tích thở ra. FEF25–75 là 50% FVC chia
cho thời gian đi qua khoảng 25–75% FVC trên đường VT. Các lưu lượng
giữa kỳ lấy từ cùng lần đo có tổng FEV1 + FVC cao nhất trong các lần
mà cả hai chỉ số đạt acceptable, hoặc usable khi thiếu lần acceptable.

Tham chiếu SVC dùng GLI 2021 VC cho người gốc Âu, 5–80 tuổi. Tham chiếu
FEF25–75 dùng GLI 2012, 3–90 tuổi. Khi gọi `compare_report` hoặc
`compare_phase`, tham số `ethnicity` nhận mã 1–5 theo GLI 2012, mặc
định 5 (Other/Mixed). PEF, FEV1/SVC và FEF50/FIF50 không có tham chiếu
GLI trong ứng dụng.

Ba tệp sau là dữ liệu mô phỏng, mỗi tệp có SVC và nhánh hít vào ở cả
Pre và Post. Lệnh `python sample_data/generate_samples.py --simulated`
tạo lại ba tệp này.

- `sample_data/simulated_normal.txt` có hô hấp ký trong giới hạn tham chiếu.
- `sample_data/simulated_obstruction.txt` có tắc nghẽn và SVC lớn hơn FVC.
- `sample_data/simulated_low_inspiratory_flow.txt` có lưu lượng hít vào thấp và tỷ số FEF50/FIF50 cao.
