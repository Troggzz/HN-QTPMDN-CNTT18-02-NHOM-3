# Phục hồi trang chủ khi tải dữ liệu lỗi — 02/01/2027

## 1. Phạm vi và kết luận

Bản ứng viên **`20.0.2.5.5`**, tiếp nối [bản dữ liệu theo quyền `20.0.2.5.4`](du_lieu_tro_ly_2027-01-02.md), sửa **một cơ chế gây trang trắng đã tái hiện**: yêu cầu lấy dữ liệu trang chủ lỗi nhưng không có màn hình báo lỗi/thử lại. Không thay mô hình, prompt, cách phân luồng trợ lý, quyền truy cập hay thao tác nghiệp vụ.

**Không đồng nghĩa đã tìm ra nguyên nhân của mọi lượt thiếu CSS/trang trắng trước đây.** Trong chính đợt này, một lượt chuyển sang chat nhóm chưa hiện ô soạn tin; lượt chạy lại đầy đủ đạt. Hiện tượng tải tài nguyên/khởi tạo gián đoạn vẫn mở, xem mục 5.

Không thay hệ thống, DB, mật khẩu hoặc cấu hình chính **8069**, không thay demo cũ **8085**. Chỉ đồng bộ mã vào runtime thử riêng, kiểm thử DB trống mới và phục hồi demo **8086** (`test_dt17_assistant_language_20270101`). Không triển khai sản xuất hoặc nghiệm thu chất lượng AI.

[Bằng chứng đã lược bỏ dữ liệu hồ sơ, câu trả lời và thông tin đăng nhập](ket_qua_khoi_phuc_trang_chu_2027-01-02.json).

## 2. Nguyên nhân đã kiểm chứng

Trước sửa, `onWillStart` chờ trực tiếp `phe_duyet.trang_chu.lay_du_lieu`, không bắt lỗi. Khi yêu cầu chưa trả về, Owl chưa hiển thị nội dung trang chủ. Khi mô phỏng lỗi mạng chỉ cho yêu cầu này, thanh điều hướng vẫn còn nhưng `.vb-dash`, ô trợ lý và nút thử lại đều không có.

- **8/8 lượt tải thông thường trước sửa** đạt với bốn tài khoản. Không tái hiện thiếu CSS trong tám lượt này.
- **Mô phỏng có chủ đích** chặn yêu cầu lấy dữ liệu: tái hiện phần nội dung trắng; đây không phải một sự cố mạng thật được quan sát ngoài môi trường thử.
- Bài thử trình duyệt mới thất bại trước sửa ngay tại điều kiện phải hiện trạng thái chờ trong lúc giữ yêu cầu mạng.
- **7/7 test JavaScript mới thất bại** trên mã trước sửa: startup vẫn trả Promise chờ mạng và chưa có phương thức tải lại.

Không đủ căn cứ quy tất cả trang trắng ngẫu nhiên cũ về nguyên nhân này. Nếu JavaScript ứng dụng chưa tải/khởi tạo được thì thành phần trang chủ cũng chưa thể hiển thị thông báo mới.

## 3. Thay đổi

- Cho trang chủ hiển thị khung **“Đang tải dữ liệu trang chủ…”** ngay, không chờ dữ liệu mới dựng giao diện.
- Khi yêu cầu lỗi, hiển thị thông báo kiểm tra kết nối/quyền và nút **“Thử tải lại”**. Không hiển thị chi tiết lỗi máy chủ.
- Chỉ thử lại khi người dùng yêu cầu; không tự gửi lặp, không tự tải lại cả trang. Khóa nút và chặn yêu cầu song song trong lúc đang tải.
- Không hiển thị vai trò, số liệu hoặc trợ lý khi chưa tải thành công. Xóa dữ liệu trang chủ cũ trước một lượt tải mới, không giữ số liệu cũ dưới trạng thái lỗi.
- Khi tải lại thành công, phục hồi dữ liệu theo quyền từ chính API đang dùng; không thay bằng dữ liệu giả hoặc nâng quyền.
- Kiểm tra tối thiểu phản hồi tồn tại và `vai_tro` là mảng; đây **không phải** kiểm tra toàn bộ cấu trúc lồng nhau. Mảng vai trò rỗng hợp lệ vẫn hiện “chưa được gắn vai trò”, khác lỗi mạng/quyền.
- Có trạng thái `aria-busy`, thông báo `status`/`alert`, nút HTML thông thường; đã thử bố cục rộng và 390 px. Chưa kiểm toán đầy đủ khả năng tiếp cận hoặc mọi thiết bị.
- Không thêm thời hạn chờ riêng. Nếu yêu cầu mạng không bao giờ kết thúc, giao diện vẫn chờ cho tới khi lớp kết nối sẵn có xử lý; nút thử lại không hủy yêu cầu đang chạy.

## 4. Kiểm thử thực chạy

| Nhóm | Kết quả | Ý nghĩa |
|---|---:|---|
| JavaScript trước sửa | 0/7 test mới đạt | Chứng minh bài thử bắt được thiếu sót trước sửa |
| JavaScript sau sửa | **20/20** | 5 push + 8 trợ lý có sẵn + 7 tải trang mới; chạy logic component thật trong VM, không thay cho Owl/trình duyệt |
| Odoo DB trống mới | **92/92** | 47 test phân hệ có sẵn + 43 trợ lý + 2 nền tảng |
| Quy trình HTTP | **14/14** | Chạy sau hồi quy trên DB thử mới, rồi khởi động lại demo 8086 |
| Bộ bảo vệ CLI đánh giá | **4/4** | Từ chối DB/cổng không phù hợp và mã runtime không khớp |
| Chromium phục hồi/tải trang | **20 điểm** | Tải chậm, lỗi mạng, phản hồi không hợp lệ/từ chối quyền giả lập, thử lại bằng dữ liệu thật; 8 lượt tải thực bốn vai trò; tài khoản không vai trò; CSS thật và màn hình 390 px |
| Chromium trợ lý bốn vai trò | **34 điểm** | Hướng dẫn, mẫu cố định, snapshot nguồn, nhãn không phải AI, chờ/lỗi, bốn lượt mô hình thật và CSS thật |
| Chromium chat/quyền | **9 điểm ở lượt chạy lại cuối** | Chat riêng/nhóm/người dùng; nguồn, mẫu, tour và tài khoản ngoài; không xóa lần thất bại trước đó khỏi đánh giá |

DB hồi quy mới: **`test_dt17_assistant_home_green_20270102_055900`**, kết thúc **02/01/2027 05:59:38 UTC** (12:59:38 giờ Việt Nam). Dòng lỗi duplicate-key trong log là ca âm kiểm tra văn bản trùng; tổng kết suite là `0 failed, 0 error(s) of 92 tests`.

Đã kiểm tra cú pháp 28 tệp Python (26 phân hệ + 2 script đánh giá), XML trang chủ và JSON bằng chứng. Đã xem ảnh lỗi/thử lại trên màn hình rộng và điện thoại. SHA256 đã đối chiếu repo/runtime cho manifest, hai model và ba tệp giao diện; tiến trình/cấu hình demo được xác nhận chỉ tới DB thử/cổng 8086. JSON bằng chứng chứa các mã băm cụ thể.

Các lỗi mạng, phản hồi không hợp lệ và từ chối quyền trong bài phục hồi được **giả lập rõ ràng**; không phải thử thay đổi quyền thật rồi bị từ chối. Sau khi bỏ giả lập, lần thử lại dùng API thật bằng tài khoản thử. Không gọi mô hình để kiểm tra phục hồi trang chủ. Bốn lượt mô hình trong suite trợ lý chỉ xác nhận có hiển thị `ai_cuc_bo`, **không chấm nội dung là đúng**.

## 5. Lỗi gián đoạn còn mở — không che bằng lượt đạt

Suite trợ lý hoàn tất 34 điểm. Suite chat chạy tiếp cùng đợt đã thực hiện luồng chat riêng nhưng đến chat nhóm thì không tìm thấy ô soạn trong 30 giây, nên **không có kết quả chat đạt đầy đủ ở lượt đó**.

Log máy chủ tại lượt chuyển này có các phản hồi CSS **HTTP 206**. Chưa ghi được request `Range`/response `Content-Range` lúc lỗi; 206 tự nó không chứng minh tệp hỏng hoặc lỗi máy chủ. Chưa xác định nguyên nhân, không sửa lõi Odoo hoặc vô hiệu hóa cache chỉ từ tương quan này.

Đã bổ sung ghi nhận metadata tải tài nguyên cho bài chat cục bộ và chạy lại **đủ cả suite**, không bỏ kiểm tra thất bại hoặc chỉ thử riêng chat nhóm. Lượt cuối đạt **9 điểm**, tài nguyên giao diện ghi nhận HTTP 200. Có **2 request worker websocket bị hủy khi chuyển trang** trong lượt này; vì vậy không tuyên bố mọi request đều thành công. Các ca chat hoàn tất không có lỗi trình duyệt/Owl chưa bắt được.

Kết luận giới hạn: **đã sửa và hồi quy được việc phục hồi khi yêu cầu dữ liệu trang chủ lỗi**; chưa chứng minh độ ổn định tải CSS/khởi tạo ứng dụng nói chung. Nên tiếp tục thu thập request/response và lỗi khởi tạo tại đúng thời điểm tái hiện, thay vì thêm tự reload để che lỗi.

## 6. Chạy lại và bàn giao

Tại gốc kho:

```powershell
node --test scripts/test_odoo_push.mjs scripts/test_tro_ly_ui.mjs scripts/test_trang_chu_ui.mjs
python scripts/test_evaluate_tro_ly.py
```

Odoo: dùng DB trống mới và cấu hình thử riêng; `--test-enable --test-tags=/phe_duyet_van_ban --no-http --stop-after-init`. Không dùng lại DB đã seed cho suite đếm tổng, không xóa/reset DB chính để làm test đạt.

Các artifact và helper cục bộ dưới `output/playwright/de-tai-17/assistant-next/` bị Git bỏ qua:

- `home-js-red-20270102.log`, `home-js-green-20270102.log`, `home-cli-green-20270102.log`.
- `home-green-20270102.log`, `home-http-20270102.log`/`.json`, `home-runtime-20270102.json`.
- `home-load-diagnostic-20270102.json`, `home-network-before.png`, `home-network-retry.png`, `home-network-retry-mobile.png`.
- `home-browser-red-20270102.json`, `home-browser-green-20270102.json`, `browser-home-assistant.json`, `browser-home-chat.json`, `home-chat-transport.json`.
- Helper: `home-regression-20270102.py`, `home-http-20270102.py`, `browser-home-recovery.py green`, `browser-home-assistant.py`, `browser-home-chat.py`, `verify-home-runtime.py`.

Không tự công bố log thô, snapshot hồ sơ, câu trả lời mô hình hoặc phiên đăng nhập. Báo cáo/điểm phiên bản cũ được giữ làm lịch sử. Chất lượng nội dung AI chung và AI trích xuất **chưa được đánh giá độc lập lại**; kết quả trích xuất lịch sử **7/30** không thay đổi. Chưa có phê duyệt triển khai lên 8069.
