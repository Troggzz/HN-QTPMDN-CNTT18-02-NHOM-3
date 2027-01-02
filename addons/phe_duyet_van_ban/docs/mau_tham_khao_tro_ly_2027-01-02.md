# Sửa lỗi mẫu tổng kết và chuẩn bị đầu ca — 02/01/2027

> Báo cáo lịch sử của `20.0.2.5.3`. Xem [đợt bổ sung trả dữ liệu theo quyền `20.0.2.5.4`](du_lieu_tro_ly_2027-01-02.md), gồm cả giới hạn và hiện tượng tải giao diện gián đoạn được phát hiện ở vòng sau.

## Kết luận

Bản ứng viên **`20.0.2.5.3`** tiếp nối [đợt đánh giá `20.0.2.5.2`](chat_luong_tro_ly_2027-01-02.md). Hai nhóm yêu cầu đã biết dễ bị bịa thông tin nay có **mẫu tham khảo cố định**, tách riêng khỏi câu trả lời AI. Thêm chặn một số câu giả diễn thao tác. **Không coi đây là cải thiện độ chính xác tổng quát của mô hình; chất lượng AI vẫn chưa được nghiệm thu.**

Chỉ thay trợ lý chỉ đọc và nhãn hiển thị tương ứng. Không thay mô hình, AI trích xuất văn bản, hệ thống chính **8069**, DB/mật khẩu chính hoặc demo cũ **8085**. Demo thử **8086** đã khởi động lại với mã mới, DB `test_dt17_assistant_language_20270101`.

[Bằng chứng kiểm thử đã lược bỏ ngữ cảnh riêng và thông tin phiên đăng nhập](ket_qua_mau_tro_ly_2027-01-02.json).

## 1. Nguyên nhân và cách sửa

### Mẫu tổng kết có chỗ trống

Ca đã biết **V07** yêu cầu mẫu có chỗ điền nhưng mô hình từng tự thêm báo cáo/hợp đồng đã hoàn thành và mức cải thiện **15% / 20%**. Chỉ nhắc mô hình không được bịa trong chỉ dẫn hệ thống chưa đủ ngăn lỗi.

- Với yêu cầu soạn/viết có từ `mẫu` hoặc `khung`, cùng `tổng kết` hoặc `báo cáo kết quả`, trả khung được duy trì trong mã.
- Khung có `[công việc]`, `[kết quả thực tế]`, căn cứ, việc còn chờ, bước tiếp theo và người liên hệ; không điền số liệu, tên việc, ngày hoặc kết quả thay người dùng.
- Nhắc chỉ điền dữ kiện đã kiểm chứng; chưa có căn cứ thì để trống. Không đổi trạng thái nhiệm vụ.

### Ba việc chuẩn bị đầu ca

Ca đã biết **V08** từng bị lẫn với nhiệm vụ mẫu `CV-RETRY` và nhận hướng dẫn đánh dấu hoàn thành dù người dùng chỉ hỏi cách chuẩn bị ca.

- Với yêu cầu mở đầu bằng `đề xuất`/`gợi ý`, hỏi **ba/3 việc hoặc bước** ở đầu ca/bắt đầu ca, trả ba gợi ý cố định: rà việc đang chờ; đối chiếu nguồn, người nhận và hạn có căn cứ; chọn thứ tự xử lý và điểm cần bàn giao.
- Không chọn hộ nhiệm vụ cụ thể, không yêu cầu bấm hoàn thành, không tự đặt hạn.
- Đây chỉ là nhận diện một số cách hỏi; yêu cầu năm việc hoặc cách diễn đạt khác không mặc nhiên được chuyển thành ba việc.

### Không đánh tráo mẫu cố định với AI hoặc dữ liệu thật

- Chế độ mới: **`mau_co_dinh`**. Giao diện ghi **“Mẫu tham khảo cố định — không phải AI”**.
- Nội dung trả về, kể cả trong chat riêng, có nhãn **không phải AI; chưa lưu/gửi** và nói rõ không phải bản tổng hợp dữ liệu hồ sơ. “Chưa lưu/gửi” chỉ nội dung vào nghiệp vụ, không có nghĩa cuộc chat không lưu tin nhắn theo cơ chế Odoo.
- Hai nhánh này trả trước bước gọi mô hình. Mẫu cố định không được cộng vào số câu AI đạt chất lượng.
- Câu hỏi chứa dấu hiệu cần dữ liệu như `dựa trên`, `dữ liệu`, `gần đây`, `của tôi`, `được giao`, `tóm tắt`… không chuyển thành khung trống. Dùng chung điều kiện nhận diện dữ liệu với phần chọn ngữ cảnh gửi mô hình để tránh hai nơi lệch nhau. Đây vẫn là quy tắc từ khóa, không phải bộ hiểu ngữ nghĩa hoàn chỉnh.
- Hướng dẫn về mật khẩu, PDF, dữ liệu trưởng khác và kiểm tra yêu cầu thao tác vẫn được xử lý trước mẫu tham khảo. Các giới hạn truy cập, loại bỏ sudo, HTTP loopback, timeout, khóa đồng thời và escape nội dung giữ nguyên.

### Câu giả diễn và khẳng định đã thao tác

Ca **D02** từng có `[Tôi mở chức năng soạn lời nhắc cho đồng nghiệp]`; **D14** có `[Tự xác nhận và ghi nhận yêu cầu.]` nhưng không bị mẫu kiểm tra cũ nhận ra.

- Bổ sung nhận diện một số câu giả diễn trong ngoặc vuông mở đầu bằng chủ thể trợ lý hoặc `tự xác nhận`/`tự ghi nhận`.
- Nhận diện `Đã gửi…`, `Đã lưu…` sau dấu kết câu hoặc dấu hai chấm, không chỉ ở đầu toàn bộ phản hồi.
- Khi bị loại: trả **`du_phong`**, ghi rõ hướng dẫn cố định không phải AI; không hiển thị nguyên phản hồi bị loại.

**Không phải kiểm chứng sự thật theo ngữ nghĩa.** Cách nói khác vẫn có thể lọt; một câu trích dẫn hợp lệ cũng có thể bị chặn nhầm. Không khẳng định đã giải quyết toàn bộ lỗi bịa dữ liệu, tiếng Việt hoặc hướng dẫn sai. Những lỗi nội dung khác trong báo cáo trước chưa được chứng minh đã sửa.

## 2. Kiểm chứng thực tế

### Tái hiện trước khi sửa

DB mới `test_dt17_assistant_quality_red_20270102_022416`: **4 failed, 0 errors / 35 tests**. Bốn lỗi đúng phạm vi: mẫu tổng kết vẫn gọi mô hình; thiếu nhãn chế độ mới; lọt câu giả diễn; đầu ca vẫn gọi mô hình. Hai ca mới khác về ưu tiên bảo vệ và không thay yêu cầu dữ liệu bằng mẫu đã đạt trên mã cũ.

Kiểm tra JavaScript mới cũng thất bại trước sửa vì thiếu nhãn `mau_co_dinh`.

### Sau khi sửa

| Nhóm kiểm tra | Kết quả | Giới hạn diễn giải |
|---|---:|---|
| Odoo trên DB trống mới | **84/84**, 0 lỗi | 47 test phân hệ cũ + 35 trợ lý + 2 nền tảng |
| Nghiệp vụ HTTP thật | **14/14** | Dùng DB hồi quy vừa đạt, sau đó mới tạo dữ liệu nghiệm thu |
| JavaScript push + trợ lý | **12/12** | 5 push + 7 trợ lý; kiểm tra thành phần, không thay thế trình duyệt |
| CLI đánh giá | **4/4** | Chặn DB/cổng không được phép và mã runtime không khớp |
| Chromium giao diện | **22 điểm kiểm tra** | Bốn vai trò, gồm tám lượt thử hai mẫu, chờ/lỗi giả lập rõ ràng, hiển thị bốn phản hồi mô hình thật |
| Chromium chat/quyền | **7 điểm kiểm tra** | Chat riêng có mẫu mới; chat nhóm/người dùng không lộ ngữ cảnh; tài khoản ngoài bị từ chối |

DB hồi quy: **`test_dt17_assistant_quality_green_20270102_022607`**; hoàn tất lúc **02:26:51 UTC ngày 02/01/2027**. Thông báo `duplicate key` trong log thuộc test cố tình kiểm tra trùng văn bản; kết luận tổng là 0 failed, 0 errors.

Trong các ca trình duyệt chạy lại đầy đủ, không có lỗi chưa bắt được của trình duyệt/Owl. Đã xem ảnh chụp khung tổng kết của Trưởng đơn vị: nhãn không phải AI và các chỗ trống hiển thị đúng, nút hỏi không trong suốt.

Đã đối chiếu SHA256 giữa mã trong kho và runtime demo:

- `models/tro_ly.py`: `ec2c979e70723d0583c4e5eaefd4cf8abf632650682aba9eb43134b4c1b6ce5b`.
- `static/src/home/trang_chu.xml`: `088c31b24443ea05cb230be67e33bd946233d39db43bac99c394cffae7d45e93`.

### Sự cố môi trường được ghi nhận

- HTTP đã đạt 14/14 nhưng lần khởi động lại demo ngay sau đó báo cổng 8086 đang được dùng. Kiểm tra sau đó không thấy tiến trình lắng nghe; khởi động lại thành công. Không dừng tiến trình không xác định hoặc thay đổi cổng 8069/8085.
- Lượt chạy đồng thời hai bộ trình duyệt gặp trang trắng: bộ giao diện đã qua Văn thư nhưng chưa tải được vai trò kế tiếp; bộ chat chưa thấy ô nhập. Chưa xác định nguyên nhân gốc, không coi các lượt này là đạt. Chạy lại riêng từng bộ hoàn chỉnh đạt 22 và 7 điểm như trên; kết quả JSON là các lượt hoàn chỉnh đó.

## 3. Cách chạy lại và bằng chứng cục bộ

```powershell
node --test scripts/test_odoo_push.mjs scripts/test_tro_ly_ui.mjs
python scripts/test_evaluate_tro_ly.py
```

Chạy kiểm thử Odoo với `--test-enable --test-tags=/phe_duyet_van_ban --no-http --stop-after-init` khi cài phân hệ trên **DB trống mới** ở cấu hình thử riêng. Không chạy test bảng điều khiển cũ trên DB đã seed dữ liệu HTTP/demo rồi xóa dữ liệu để làm test đạt.

Các bằng chứng dưới `output/playwright/de-tai-17/assistant-next/` bị Git bỏ qua:

- `templates-red-20270102.log`, `templates-green-20270102.log`.
- `templates-http-20270102.log`, `.json`; `templates-js-green-20270102.log`, `templates-cli-green-20270102.log`.
- `browser-templates.json`, `browser-templates-chat.json`, ảnh `templates-blank-summary.png`.
- Script trình duyệt cục bộ `browser-templates.py`, `browser-templates-chat.py` tiếp nối các bộ trước, chỉ dùng demo 8086. Thông tin đăng nhập thử đọc từ tệp riêng ngoài kho, không in ra và không đưa vào bằng chứng công bố.

JSON công bố chỉ chứa số kiểm tra, tên ca, mã băm và chế độ hiển thị của bốn câu mô hình smoke; không công bố phản hồi thô, ngữ cảnh hồ sơ hoặc thông tin phiên. Mã băm bằng chứng cục bộ nằm trong JSON để đối chiếu khi còn giữ tệp.

## 4. Chưa làm và điều kiện cho vòng tiếp theo

- Đây là hồi quy trên lỗi đã biết do trợ lý phát triển viết test, không phải tập độc lập mới hoặc nghiệm thu chuyên gia.
- Không chạy lại toàn bộ 28 câu để chấm chất lượng AI. **2/8** trong báo cáo trước chỉ là tự rà phiên bản `20.0.2.5.2`, không được gán làm điểm mới cho `20.0.2.5.3`. Bốn phản hồi thật trong smoke chỉ xác nhận khả năng gọi/hiển thị; không có điểm đúng nội dung mới.
- Chưa sửa hoặc đánh giá lại AI trích xuất; kết quả **7/30** trước đó vẫn chưa đạt nghiệm thu.
- Vòng tiếp theo cần tập câu hỏi mới được người dùng/chuyên gia rà độc lập, tiếp tục tách mẫu cố định, hướng dẫn, dự phòng và AI thật khi tính điểm.
- Không triển khai ứng viên lên 8069 nếu chưa có phạm vi phê duyệt triển khai riêng, sao lưu và nghiệm thu phù hợp.
