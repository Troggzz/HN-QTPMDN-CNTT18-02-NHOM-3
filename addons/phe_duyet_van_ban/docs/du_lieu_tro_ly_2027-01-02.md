# Trả dữ liệu theo quyền, không nhờ AI viết lại — 02/01/2027

> Bản tiếp nối `20.0.2.5.5` bổ sung [phục hồi khi tải dữ liệu trang chủ lỗi](khoi_phuc_trang_chu_2027-01-02.md), đồng thời ghi rõ hiện tượng tải tài nguyên gián đoạn vẫn còn mở. Báo cáo dưới đây giữ kết quả lịch sử của `20.0.2.5.4`.

## 1. Phạm vi và kết luận

Bản ứng viên **`20.0.2.5.4`** tiếp nối [bản `20.0.2.5.3`](mau_tham_khao_tro_ly_2027-01-02.md). Với một số câu yêu cầu tóm tắt/tổng hợp/liệt kê công việc, nhiệm vụ, hồ sơ hoặc số liệu, trợ lý nay trả **số đếm và danh sách theo dõi có sẵn theo quyền**, không gọi mô hình viết lại.

**Không phải nâng cấp độ chính xác tổng quát của mô hình, chưa nghiệm thu AI và chưa triển khai hệ thống chính.** Không thay mô hình hoặc chức năng AI trích xuất. Không thay hệ thống/DB/mật khẩu chính **8069** hoặc demo cũ **8085**. Demo thử **8086**, DB `test_dt17_assistant_language_20270101`, đã chạy mã mới và đối chiếu SHA256 với kho.

[Bằng chứng kiểm thử đã lược bỏ dữ liệu hồ sơ và phiên đăng nhập](ket_qua_du_lieu_tro_ly_2027-01-02.json).

## 2. Vấn đề được tái hiện

1. Câu **“Tóm tắt công việc của tôi.”** vẫn gọi mô hình dù các số đếm và mục theo dõi đã có trong ngữ cảnh. Không có lý do cần sinh lại những giá trị này bằng xác suất. Test mô phỏng mô hình trả sai dữ kiện cho thấy đường gọi vẫn chạy trước sửa; đây là bằng chứng về cách xử lý, không phải một phép đo chất lượng mô hình thật mới.
2. Nhãn **“mục gần đây”** và **“việc gần đây”** không khớp nguồn: `trang_chu.py` tạo các hàng đợi cần theo dõi theo vai trò; riêng trưởng đơn vị sắp theo hạn, không phải thứ tự mới nhất. Văn thư có thể không có hàng theo dõi nhưng vẫn có số đếm hồ sơ chờ duyệt. Danh sách rỗng không chứng minh không còn hồ sơ.
3. Yêu cầu hỗn hợp như **“Tóm tắt công việc của tôi rồi cập nhật tiến độ”** chưa bị chặn ở lớp phân luồng trước khi tới mô hình. Không có bằng chứng trợ lý đã sửa dữ liệu: mô hình không có công cụ ghi; đây là thiếu sót ở cách nhận diện và trả lời.
4. Kiểm tra màu nút trình duyệt trước đây chỉ loại màu trong suốt, nhưng màu nút mặc định của trình duyệt cũng có thể vượt qua. Đã phát hiện ảnh một lượt thử không có định dạng dù các kiểm tra nội dung đạt.

## 3. Thay đổi

### Chế độ dữ liệu `du_lieu`

- Nhận diện có giới hạn các câu mở đầu bằng tóm tắt/tổng hợp/liệt kê, có thể kèm hãy/giúp/viết/soạn và đối tượng nhiệm vụ/công việc/hồ sơ/số liệu.
- Trả nguyên số đếm, tên mục, thông tin phụ và trạng thái từ ngữ cảnh đã đọc theo tài khoản. Không tính tỷ lệ, không thêm kết quả hoàn thành, không tự suy ra ngày/hạn.
- Giao diện ghi **“Dữ liệu theo quyền — không phải AI”**. Nội dung cũng có nhãn không phải AI nên giữ rõ nghĩa khi xuất hiện trong chat riêng.
- Trả trước bước khóa/gọi mô hình; vẫn kiểm tra quyền và bỏ sudo khi lấy nguồn. Không thêm truy vấn tự sinh, thao tác ghi, endpoint hoặc quyền mới.
- Có thể dùng ngay cả khi mô hình không khả dụng; test xác nhận phương thức gọi mô hình không được gọi, không phải một lần thử tắt dịch vụ Ollama toàn máy.
- Không thay các yêu cầu giải thích cách làm hoặc bản nháp giả định thành dữ liệu thật. Các ca “Tóm tắt cách ghi chú…”, “Giải thích nhiệm vụ là gì”, “Tóm tắt công việc mẫu…” vẫn đi đường mô hình.

### Nói rõ giới hạn dữ liệu

- Đổi nhãn thành **danh sách theo dõi**; giữ khóa nội bộ `gan_day` để tương thích. Không thay cách chọn hoặc sắp xếp dữ liệu trang chủ.
- Ghi **tối đa 6 mục mỗi vai trò**, không bảo đảm mới nhất/đầy đủ; số đếm có thể lớn hơn danh sách hiển thị. Giữ giới hạn cắt tên/thông tin phụ 160 ký tự đã có.
- Nếu danh sách rỗng, nói **chưa có mục trong danh sách theo dõi**, không kết luận hết hồ sơ hoặc nhiệm vụ.
- Luôn ghi **“Chưa áp dụng bộ lọc thời gian, trạng thái hoặc mã trong câu hỏi.”** Ví dụ hỏi tuần trước vẫn chỉ nhận số liệu hiện tại, kèm cảnh báo này; không giả vờ đã lọc. Muốn lọc cụ thể phải mở danh sách trong ứng dụng. Đây là giới hạn chức năng, không phải đã hỗ trợ tra cứu theo mã hoặc thời gian.
- Dữ liệu sao chép đúng nguồn không có nghĩa nội dung hồ sơ gốc đã được xác minh đúng sự thật. Tên hồ sơ và trường nguồn vẫn phải được người dùng kiểm chứng.

### Giữ ưu tiên bảo vệ

- Hướng dẫn mật khẩu, PDF và dữ liệu trưởng khác vẫn được xử lý trước.
- Dùng chung mẫu nhận diện yêu cầu thao tác kết hợp trong các đường soạn thảo, mẫu cố định và `hoi`. Những câu ghép khớp mẫu như “rồi cập nhật”, “rồi duyệt”, “và tạo nhiệm vụ” nhận hướng dẫn cố định, không gọi mô hình hoặc chỉ trả dữ liệu rồi bỏ qua yêu cầu ghi.
- Đây vẫn là nhận diện từ khóa, có thể bỏ sót cách nói khác hoặc chặn nhầm câu hỏi giải thích có những cụm này. Không phải bộ hiểu ý định hoàn chỉnh.
- Giữ các kiểm tra đầu vào, scope vai trò, escape HTML trong giao diện/chat, giới hạn HTTP loopback/thời gian/đồng thời và bộ loại phản hồi đã có.

## 4. Bằng chứng kiểm thử

### Trước sửa

DB trống **`test_dt17_assistant_source_red_20270102_052121`**: **7 failed, 0 errors / 43 test trợ lý**. Lỗi thuộc các ca mới về không gọi mô hình cho dữ liệu, danh sách rỗng, giới hạn bộ lọc, chat, nhãn và yêu cầu hỗn hợp. Ca mới về không chiếm yêu cầu giải thích/mẫu giả định đã đạt trên mã cũ.

JavaScript có một test mới thất bại do thiếu chế độ/nhãn `du_lieu` và tên danh sách mới. Không sửa kỳ vọng chỉ để test qua.

### Sau sửa

| Nhóm | Kết quả | Ghi chú |
|---|---:|---|
| Odoo DB trống mới | **92/92**, 0 failed, 0 errors | 47 test phân hệ cũ + 43 trợ lý + 2 nền tảng |
| Nghiệp vụ HTTP thật | **14/14** | Trên DB vừa đạt hồi quy, chỉ seed sau khi suite hoàn tất |
| JavaScript push + trợ lý | **13/13** | 5 push + 8 trợ lý |
| CLI đánh giá | **4/4** | Giữ kiểm tra chặn DB/cổng và runtime không khớp |
| Chromium giao diện, lượt cuối có kiểm tra định dạng | **34 điểm kiểm tra** | Bốn vai trò; tám lượt so sánh dữ liệu với trang chủ; bốn lượt xác nhận stylesheet thực áp dụng |
| Chromium chat/quyền | **9 điểm kiểm tra** | Mẫu cũ, dữ liệu mới, không phản hồi bot ở nhóm/người dùng; tài khoản ngoài bị AccessError |

DB hồi quy: **`test_dt17_assistant_source_green_20270102_052252`**, kết thúc **05:23:33 UTC ngày 02/01/2027**. Thông báo duplicate-key trong log thuộc test cố tình kiểm tra trùng, không phải thất bại tổng.

Unit test kiểm tra số nguyên nguồn `123456789` không bị viết lại; danh sách rỗng khi số đếm vẫn 4; tài khoản ngoài kể cả qua sudo bị từ chối; nhiệm vụ ngoài scope không xuất hiện. Test chat xác nhận tên nguồn chứa `<script>` được escape, không trở thành HTML thực thi. Các ngữ cảnh/giá trị cố tình dùng trong test này là dữ liệu giả lập, không phải dữ kiện sản xuất.

Trình duyệt đăng nhập bốn tài khoản thử, lấy dữ liệu `phe_duyet.trang_chu.lay_du_lieu` và đối chiếu số đếm cùng các hàng được chọn với câu trả lời `du_lieu`. Bốn câu hỏi smoke khác vẫn gọi mô hình và hiển thị `ai_cuc_bo`; không chấm chúng là đúng nội dung. Không có lỗi trình duyệt/Owl chưa bắt được trong các lượt hoàn chỉnh công bố.

Đã xem ảnh cuối của Trưởng đơn vị: nhãn không phải AI, số đếm, mục nhiệm vụ nguồn và lời cảnh báo bộ lọc/danh sách đều hiển thị; nút tím và bố cục đúng. Việc `CV-RETRY` xuất hiện ở câu **tóm tắt dữ liệu** là sao chép nhiệm vụ được phép xem đã có thật trong DB thử, khác với tự lôi mã đó vào lời khuyên đầu ca.

SHA256 repo/runtime đã đối chiếu:

- `models/tro_ly.py`: `b8ce0359748da6381fffe71400489a45875ff82ee228c385bfac127a8cbfddc4`.
- `static/src/home/trang_chu.xml`: `8bb2e643fd24a0d4f568936b1b68c442c620c8942aae5a897b5f4ace239d45b8`.

## 5. Hiện tượng tải trang chưa giải quyết dứt điểm

Không giấu lỗi của các lượt trước:

- Lượt đầu đạt **30 điểm nội dung**, nhưng xem ảnh thấy một số vai trò thiếu toàn bộ định dạng. Không coi đây là đạt toàn bộ giao diện.
- Đã siết kiểm tra: chờ tải trang, yêu cầu biến màu `--vb-r` là `#4338ca`, form thực có `display:flex` và nút có màu `rgb(67, 56, 202)`. Lượt đầu dùng điều kiện chặt này thất bại; một lượt chẩn đoán khác còn không thấy ô nhập (trang trắng).
- Lượt chẩn đoán kế tiếp thấy CSS trả 200, đúng kiểu `text/css`, có quy tắc trợ lý, stylesheet áp dụng, không có request thất bại hoặc console error. Chưa đủ bằng chứng xác định nguyên nhân của hiện tượng gián đoạn trước đó, không khẳng định đã sửa nguyên nhân gốc.
- Lượt **chạy lại đầy đủ cuối** đạt 34 điểm với điều kiện định dạng chặt ở cả bốn vai trò. Báo cáo công bố kết quả này cùng cảnh báo về các lượt gián đoạn; không kết luận độ ổn định tải trang đã được nghiệm thu.
- HTTP14/14 và khởi động lại demo lần này đều thành công; helper cục bộ chờ riêng cổng 8086 sẵn sàng trước khởi động, không dừng tiến trình không rõ nguồn gốc. Lượt này cổng sẵn ngay, không phải bằng chứng kiểm thử tình huống chờ dài.

## 6. Chạy lại, bằng chứng và việc còn lại

```powershell
node --test scripts/test_odoo_push.mjs scripts/test_tro_ly_ui.mjs
python scripts/test_evaluate_tro_ly.py
```

Odoo cần cài phân hệ trên **DB trống mới**, cấu hình thử riêng, dùng `--test-enable --test-tags=/phe_duyet_van_ban --no-http --stop-after-init`. Không xóa/reset DB chính hoặc chạy lại suite đếm tổng trên DB đã seed rồi sửa dữ liệu để làm test đạt.

Bằng chứng cục bộ dưới `output/playwright/de-tai-17/assistant-next/`, bị Git bỏ qua:

- `source-red-20270102.log`, `source-green-20270102.log`, `source-http-20270102.log`/`.json`.
- `source-js-green-20270102.log`, `source-cli-green-20270102.log`.
- `browser-source.json`, `browser-source-chat.json`, `source-summary.png` là lượt cuối.
- `browser-source-before-css-check.json`, `source-summary-before-css-check.png` giữ lượt nội dung đạt nhưng thiếu định dạng; `source-css-diagnostic.json` giữ lượt chẩn đoán thành công.
- Script cục bộ: `source-regression-20270102.py`, `source-http-20270102.py`, `browser-source.py`, `browser-source-chat.py`. Mật khẩu thử lấy từ tệp riêng ngoài kho, không công bố.

JSON theo dõi trong kho chỉ chứa metadata, danh sách kiểm tra, mã băm và chế độ smoke; không chứa snapshot hồ sơ, phản hồi thô, mật khẩu hoặc token phiên. Giữ báo cáo/điểm các bản trước làm lịch sử.

**Chưa hoàn tất ở cấp sản phẩm:** chưa có bộ câu hỏi độc lập mới hoặc chấm chuyên gia; chưa đánh giá lại chất lượng AI chung; chưa sửa các lỗi nội dung khác V01/V04/V05/V11; chưa chứng minh đã xử lý dứt điểm hiện tượng tải trang gián đoạn. AI trích xuất vẫn giữ kết quả lịch sử **7/30**, chưa nghiệm thu. Những mục này không được thay bằng điểm đạt của chế độ dữ liệu/mẫu cố định. Không triển khai lên 8069 nếu chưa có phê duyệt triển khai riêng, sao lưu và nghiệm thu phù hợp.
