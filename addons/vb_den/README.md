# Đề tài 17 — Phê duyệt văn bản đến (`vb_den`)

Module Odoo 20.0 Community cho luồng:

**Văn thư đăng ký công văn PDF → đọc lớp chữ → AI trích việc/đơn vị/hạn/câu nguồn → người duyệt chấp nhận/sửa/bỏ qua → trả lại hoặc duyệt → tạo đúng 1 `project.task` cho trưởng đơn vị.**

> Trạng thái kiểm chứng của gói này: đã kiểm tra cú pháp Python/XML/JSON và chạy đối chứng AI trên 30 mẫu. **Chưa cài/chạy trên một máy chủ Odoo 20 thật trong môi trường soạn gói**, nên kết quả cài đặt, giao diện và test Odoo vẫn là `UNKNOWN` cho tới khi nhóm chạy các lệnh ở mục 2.

## 1. Phạm vi đã làm

- 1 cấp duyệt; dữ liệu mẫu có **Phòng Kế hoạch** (code vẫn chọn được phòng khác nếu Odoo có sẵn).
- Mỗi lần sửa/bổ sung là một `vb.den.version` mới; bản bị trả lại và bản đã duyệt bị khóa.
- Không ký số, không dùng Approvals/Documents của Enterprise, không gọi dịch vụ ngoài để tạo việc.
- AI mặc định chạy cục bộ bằng Ollama; AI chỉ ghi trường `ai_*`. Task chỉ lấy từ `viec`, `don_vi_id`, `han` đã được người duyệt xác nhận.
- Không nêu hạn thì `han` để trống và màn hình hiện **“chưa có hạn”**; không lấy ngày ký/ngày họp.
- Mã quyết định là khóa chống trùng. Gửi lại cùng mã trả đúng task cũ. Quyết định của bản 1 không áp được cho bản 2.
- Ba vai trò: Văn thư, Người duyệt, Trưởng đơn vị. Quyền kiểm tra ở máy chủ, không chỉ ẩn nút.
- Lịch sử lưu người, thời điểm, hành động, lý do, giá trị cũ/mới.
- Bảng điều khiển đếm chờ chuyển/đã giao/bị trả lại, lọc kỳ + người phụ trách, mở danh sách nguồn; không có quyết định trong kỳ thì hiện **“Chưa đủ dữ liệu”**.

## 2. Cài đặt

### 2.1. Chuẩn bị PDF và AI

Trong đúng môi trường Python chạy Odoo:

```bash
python -m pip install pypdf
```

Cài Ollama trên máy chạy Odoo hoặc máy nội bộ, rồi tải mô hình mặc định:

```bash
ollama pull qwen2.5:3b-instruct
ollama serve
```

Mô hình/phiên bản mặc định: **`qwen2.5:3b-instruct`** qua Ollama tại `http://127.0.0.1:11434`. Đây là mô hình ngôn ngữ thật, không phải dò từ khóa. Nếu máy yếu, nhóm có thể đổi tham số `vb_den.ai_model` sang mô hình Ollama khác và phải ghi lại tên/phiên bản đã dùng khi báo cáo.

Dữ liệu gửi cho AI gồm: số văn bản, ngày ký, ngày nhận, danh sách tên phòng trong Odoo và tối đa 12.000 ký tự đầu của nội dung công văn. Với URL mặc định, dữ liệu chỉ đi tới Ollama trên cùng máy. Nếu đổi `vb_den.ai_url` sang máy/dịch vụ khác thì dữ liệu trên sẽ rời máy chủ Odoo; chỉ dùng dữ liệu giả lập cho bài tập.

### 2.2. Cài module

Đặt thư mục `vb_den` vào thư mục addons tùy chỉnh của Odoo, thêm thư mục đó vào `addons_path`, khởi động lại Odoo rồi cài **Phê duyệt văn bản đến (Đề tài 17)** trong Apps.

Ví dụ dòng lệnh (thay đường dẫn/cấu hình/database cho đúng máy nhóm):

```bash
./odoo-bin -c odoo.conf -d ten_database -i vb_den --stop-after-init
./odoo-bin -c odoo.conf -d ten_database -u vb_den --test-tags=/vb_den --stop-after-init
```

Khi chạy test, kiểm tra log có test của `vb_den` thật sự chạy và không có lỗi; “0 test” không phải là đạt.

## 3. Tạo 3 tài khoản và dữ liệu nhân sự

Module không tạo sẵn mật khẩu. Quản trị viên tạo ít nhất 3 tài khoản nội bộ:

| Tài khoản gợi ý | Nhóm trong Văn bản đến | Việc làm |
|---|---|---|
| `vanthu` | Văn thư | Đăng ký sổ, tải PDF, đọc PDF, trình duyệt, tạo bản bổ sung |
| `nguoiduyet` | Người duyệt | Chạy/chấp nhận/sửa/bỏ qua AI, trả lại, duyệt, chuyển lại |
| `truongkehoach` | Trưởng đơn vị | Nhận task, xem công văn/quyết định của đơn vị mình |

Sau đó vào **Employees**:

1. Tạo nhân viên trưởng Phòng Kế hoạch.
2. Liên kết nhân viên đó với tài khoản `truongkehoach`.
3. Mở **Phòng Kế hoạch**, đặt nhân viên đó làm **Manager/Trưởng phòng**.

Thiếu trưởng phòng hoặc trưởng phòng chưa liên kết tài khoản thì nút Duyệt bị chặn.

## 4. Chạy ca VB17

Nội dung mẫu:

```text
Ký ngày 05/03/2026. Phòng Kế hoạch nộp báo cáo chậm nhất ngày 15/03/2026. Họp ngày 20/03/2026.
```

1. Đăng nhập `vanthu`, vào **Văn bản đến → Sổ văn bản**, tạo `VB17`, cơ quan gửi tùy ý, năm 2026, ngày ký 05/03/2026.
2. Bấm **Tạo phiên bản bổ sung** để có bản 1, tải PDF có lớp chữ, bấm **Đọc PDF**, kiểm tra ô nội dung, bấm **Trình duyệt**.
3. Đăng nhập `nguoiduyet`, mở bản 1, bấm **Chạy AI**. Kiểm tra `ai_viec`, `ai_don_vi`, `ai_han = 15/03/2026`, `ai_cau_nguon`.
4. Bấm **Chấp nhận AI** hoặc sửa tay ba trường đã xác nhận.
5. Nhập lý do trả lại, bấm **Trả lại**. Kiểm tra chưa có task.
6. Đăng nhập `vanthu`, tạo bản 2, tải bản bổ sung, trình duyệt lại.
7. Đăng nhập `nguoiduyet`, xác nhận việc/đơn vị/hạn, nhập mã quyết định dự kiến `QD17A`, bấm **Duyệt và giao việc**.
8. Kết quả đúng: đúng 1 task, mã công việc `CV17A`, hạn 15/03/2026, người nhận là trưởng Phòng Kế hoạch, task liên kết đúng bản 2. Từ quyết định bấm **Mở công văn đã duyệt** để mở lại đúng bản.

Ca không hạn: bỏ câu “chậm nhất ngày 15/03/2026”, giữ ngày ký và ngày họp. AI phải trả `han = null`; sau khi chấp nhận, ô hạn trống và hiện “chưa có hạn”.

## 5. Cờ mô phỏng và cách tra mã

Bật/tắt trong **Settings → Technical → Parameters → System Parameters** (cần quyền quản trị/kỹ thuật), hoặc bằng Odoo shell:

```python
params = env["ir.config_parameter"].sudo()
params.set_bool("vb_den.simulate_lost_response", True)  # mô phỏng mất phản hồi
params.set_bool("vb_den.simulate_task_error", True)     # mô phỏng lỗi tạo task
params.set_bool("vb_den.simulate_lost_response", False) # tắt thủ công
params.set_bool("vb_den.simulate_task_error", False)
env.cr.commit()
```

Odoo 20 dùng `get_bool/set_bool`, `get_str/set_str`; không dùng `get_param/set_param` của bản cũ.

- Mỗi cờ chỉ tự kích hoạt **một lần** rồi tự tắt, để lần gửi lại nhận được kết quả.
- Mất phản hồi: duyệt `QD17A` khi cờ bật → màn hình không hiện mã task. Nhập `QD17A` vào **Mã quyết định cần tra/áp dụng**, bấm **Tra mã quyết định** trước; sau đó bấm **Gửi lại quyết định**. Kết quả phải là task cũ `CV17A`, tổng số task của `QD17A` vẫn là 1.
- Lỗi tạo task: bật `simulate_task_error`, duyệt → quyết định ở **Chờ chuyển**, chưa có task. Tắt cờ nếu cần, mở quyết định, bấm **Chuyển lại / gửi lại** → đúng 1 task.
- Hai phiên đồng thời: đặt lại dữ liệu, mở hai phiên trình duyệt bằng tài khoản người duyệt, cùng mở một bản chờ duyệt, cùng nhập `QD17A`, bấm duyệt gần như đồng thời. Khóa theo mã + ràng buộc duy nhất trong PostgreSQL làm phiên sau nhận cùng `CV17A`; không tạo task thứ hai.
- Áp quyết định cũ cho bản mới: tạo bản 2, nhập `QD17A` vào ô tra/áp dụng, bấm **Áp mã đã nhập** → hệ thống chặn vì mã thuộc bản khác.

## 6. Đo AI và đối chứng

30 đoạn tách riêng kèm đáp án ở `data/ai_samples_30.json`. Script chấm đúng tuyệt đối sau chuẩn hóa cho `viec`, `don_vi`, `han`; đúng cả mẫu khi cả ba trường đúng.

```bash
# Chỉ đối chứng dò tên phòng + ngày cuối
python scripts/evaluate_ai.py --baseline-only

# Đo AI thật qua Ollama và lưu chi tiết
python scripts/evaluate_ai.py --model qwen2.5:3b-instruct --output ket_qua_ai.json
```

Kết quả đối chứng đã chạy trên 30 mẫu đi kèm: đơn vị đúng 25/30, hạn đúng 20/30, việc đúng 0/30 (đối chứng không trích việc), đúng cả mẫu 0/30. **Chưa có số đo AI thật trong gói này** vì môi trường soạn gói không có Ollama; nhóm phải chạy lệnh trên máy của nhóm và báo cáo số thật, không tự điền số đẹp.

## 7. Đặt lại dữ liệu trước mỗi ca

Cách an toàn nhất cho lớp học: dùng database demo riêng và tạo lại database trước buổi kiểm thử.

Nếu phải xóa trong database demo bằng tài khoản quản trị, xóa theo thứ tự: task của ca → quyết định → lịch sử → phiên bản → văn bản; sau đó đặt hai cờ mô phỏng về `False`. Không xóa lịch sử trong dữ liệu thật. Ba vai trò thường không có quyền xóa các bản ghi này.

## 8. Điểm Odoo 20 cần nhớ khi giải thích

- Quyền dùng `security/ir.access.csv` với model `ir.access`, cột `operation` gồm các chữ `c/r/u/d`. Dòng có nhóm là quyền cấp; dòng trống nhóm là giới hạn toàn cục, nên module này không để trống nhóm.
- Nhóm gắn với `res.groups.privilege`; không dùng `category_id` trực tiếp trên `res.groups` như bản cũ.
- Ràng buộc duy nhất dùng `models.Constraint`, không dùng `_sql_constraints`.
- Tham số hệ thống dùng API có kiểu `get_bool/set_bool`, `get_str/set_str`.
- Trường Binary ở Odoo 20 trả `BinaryValue`; code đọc PDF dùng `.content` để lấy bytes.
- Danh sách dùng view `list`, không dùng `tree`.
- Approvals và Documents là ứng dụng Enterprise; module này tự làm luồng duyệt và lưu tệp bằng Binary/attachment của Community.

## 9. Giới hạn còn lại

- Chưa kiểm chứng trên Odoo 20 thật, chưa đo AI thật, chưa thử hai phiên đồng thời thật trong môi trường soạn gói.
- PDF scan ảnh không có lớp chữ sẽ báo lỗi và cần nhập tay; OCR chưa nằm trong phạm vi 3 tiết.
- AI có thể trích sai; vì vậy bắt buộc có câu nguồn, kiểm tra ngày hạn nằm trong câu nguồn và người duyệt xác nhận cuối.
- Module cho phép tạo bản 3 trở đi nếu bản 2 vẫn bị trả lại; phạm vi demo của đề là 2 bản mỗi ca, không khóa cứng ở 2 để tránh bế tắc nghiệp vụ.
