# Trợ lý tiếng Việt và OdooBot — ngày 01/01/2027

> Bàn giao này là lịch sử bản `20.0.2.5.1` (đã commit/push trong `cbde900a1`). Đợt tiếp theo ngày **02/01/2027**, bản `20.0.2.5.2`, có [báo cáo kiểm thử và chất lượng riêng](chat_luong_tro_ly_2027-01-02.md). Chất lượng nội dung AI vẫn chưa đạt nghiệm thu; không dùng các số kiểm thử chức năng dưới đây làm điểm chất lượng AI.

## 1. Phạm vi đã viết

Ứng viên `20.0.2.5.1`, chưa nâng cấp ứng dụng chính cổng 8069.

**Cập nhật kiểm chứng ngày 01/01/2027:** bản sửa ngôn ngữ đã chạy lại trên DB trống: **72/72**, HTTP **14/14**, JavaScript push **5/5**, JavaScript trợ lý **6/6**. Đã kiểm tra trình duyệt bốn vai trò và ba loại chat, gọi lại mô hình thật; chi tiết ở mục 4. Đã sửa thêm màu nút Hỏi trợ lý phát hiện qua ảnh giao diện. Chặn chữ cái ngoài hệ Latin không phải bộ nhận diện ngôn ngữ hoàn chỉnh: tiếng Anh dùng chữ Latin vẫn có thể lọt, và không bảo đảm câu trả lời đúng nội dung. **Chưa nghiệm thu chất lượng AI, chưa triển khai lên 8069.**

- Tắt tour emoji mặc định của OdooBot cho bốn nhóm đề tài: văn thư, người duyệt, trưởng đơn vị, quản lý nhân sự. Áp dụng ở lần tải ứng dụng tiếp theo; không đổi hành vi người dùng ngoài đề tài.
- Bỏ ghim cuộc chat riêng với bot một lần khi chuyển trạng thái tour sang `disabled`. Không xóa lịch sử, không bỏ thành viên, không đụng các cuộc chat người với người hoặc thông báo công việc.
- Thêm khung **Trợ lý tiếng Việt** trên trang chủ. Cuộc chat riêng hai thành viên với OdooBot cũng dùng cùng trợ lý; không trả dữ liệu trợ lý vào chat nhóm, chat với người khác hay khi giả tác giả.
- Hướng dẫn từng vai trò theo chức năng có thật. Các câu hỏi quan trọng về hạn, phiên bản bổ sung, báo hoàn thành và thẩm quyền tiếp nhận được trả từ hướng dẫn cố định, ghi nhãn rõ, không gọi mô hình để đoán quy trình.
- Câu hỏi giải thích khác có thể dùng Ollama cục bộ; trả lời thuần văn bản, luôn ghi nhãn **Gợi ý AI (không thực hiện thao tác)**. Nếu lỗi/kết nối chậm, hiển thị hướng dẫn dự phòng và nói rõ không phải câu trả lời AI.

## 2. Giới hạn dữ liệu và quyền

- Kiểm tra vai trò phía máy chủ; người ngoài đề tài hoặc bị thu hồi vai trò không dùng được trợ lý.
- Luôn bỏ `sudo` khi lấy ngữ cảnh, kể cả hook chat được gọi trong môi trường có quyền cao hơn. Không nhận mã người dùng, vai trò, model, miền tìm kiếm hay lệnh thao tác từ mô hình.
- Ngữ cảnh gồm mô tả chức năng, bộ đếm và tối đa 6 mục gần đây mỗi vai trò, lấy từ trang chủ bằng quyền người đăng nhập. Không cung cấp nội dung PDF, mật khẩu, chi tiết hồ sơ nhân viên hay lịch sử chat cho mô hình.
- Số liệu thật được hiển thị riêng, không phải mô hình tự tính. Không phải công cụ tìm kiếm tất cả hồ sơ theo câu hỏi tự do.
- Không có công cụ cho mô hình duyệt, sửa, xóa, chuyển việc, cập nhật trạng thái hoặc cấp quyền. Yêu cầu hành động thông dụng bị chuyển sang hướng dẫn; dù nhận diện câu chữ không bao quát hết, mô hình vẫn không có đường thực thi hành động.
- Chỉ chấp nhận địa chỉ Ollama HTTP loopback; không theo redirect và không dùng proxy môi trường. Câu hỏi tối đa 1.500 ký tự; timeout tối đa 30 giây; phản hồi mạng tối đa 32 KiB; giới hạn một yêu cầu mô hình đồng thời mỗi tài khoản bằng khóa giao dịch.
- Chỉ dùng quyền cao hơn để đọc các khóa cấu hình đã định sẵn và cập nhật trạng thái tour của chính người dùng. Không dùng quyền đó để truy xuất hồ sơ cho trợ lý.
- Văn bản mô hình và tên hồ sơ đều được escape khi hiển thị; không cho chạy HTML/mã do mô hình trả về.

## 3. Phân biệt các chế độ

| Giá trị trả về | Hiển thị | Nguồn |
|---|---|---|
| `huong_dan` | Hướng dẫn chức năng đã được cấu hình | Quy trình cố định được bảo trì trong mã |
| `ai_cuc_bo` | Gợi ý từ AI cục bộ, cần đối chiếu | Ollama thật, không gọi công cụ |
| `du_phong` | Chế độ dự phòng, không phải AI | Mô hình lỗi/chậm, phản hồi sai định dạng/lẫn hệ chữ hoặc đang có yêu cầu khác |

Không coi hướng dẫn cố định là câu trả lời từ LLM. Trợ lý không thay thế AI trích xuất trên phiên bản công văn; mã và bộ đo 30 mẫu của AI trích xuất không thay đổi trong đợt này. Điểm trích xuất gần nhất vẫn là cả 4 trường **7/30**, chưa đạt nghiệm thu.

## 4. Bằng chứng đã có

### Lần sửa ngôn ngữ và giao diện mới nhất — đã kiểm chứng chức năng

- Thêm 2 phương thức test: câu hỏi ghi chú bàn giao vẫn gọi mô hình; phản hồi lẫn hệ chữ phải chuyển dự phòng thay vì ghi nhận AI thành công. Tổng số test trợ lý trong mã hiện là 23.
- Đã chạy đỏ trên DB riêng mới `test_dt17_assistant_language_20270101`: **1 failed, 0 errors of 23 tests**, đúng test `test_foreign_script_response_is_explicit_fallback_not_ai_success`; mã cũ trả `ai_cuc_bo` thay vì `du_phong`. Log: `red-language.log`.
- Odoo trên DB thử ngôn ngữ: **0 failed, 0 errors of 70 tests**; đã xác nhận cả hai test mới thực sự chạy. Chạy lại lần cuối trên **DB trống** `test_dt17_assistant_verified_20270101_124450`: **0 failed, 0 errors of 72 tests**, gồm 47 test nghiệp vụ cũ, 23 test trợ lý và 2 test nền tảng. Nhật ký `final-clean-language.log`, kết thúc lúc 12:45:28 UTC ngày 01/01/2027.
- HTTP quy trình chạy lại sau sửa trên DB riêng `test_dt17_assistant_language_20270101`, cổng 8086: **14/14**. Không chạy script reset trên DB chính.
- Lưu ý cách chạy hồi quy: sau khi chạy HTTP, DB mẫu còn quyết định/nhiệm vụ. Chạy unit test lại trên DB đó làm test cũ `test_bang_dieu_khien` thất bại **2 != 1** vì đếm tổng dữ liệu thay vì dữ liệu riêng của test. Không sửa nghiệp vụ để làm xanh; đã tạo DB trống mới (không xóa DB nào) và chạy đủ **72/72**. `green-language.log` hiện lưu lần lỗi do dữ liệu này; kết quả cuối dùng `final-clean-language.log`, không che giấu lần lỗi.
- Phân tích cú pháp Python toàn mô-đun và smoke test hàm `hoi` thực tế với môi trường giả **8/8**; không đánh đồng với kiểm thử Odoo hoặc mô hình thật.
- JavaScript: push **5/5**, trợ lý **6/6**. Chạy từ gốc repo: `node --test scripts/test_odoo_push.mjs scripts/test_tro_ly_ui.mjs`. Bộ mới kiểm tra bỏ qua câu trắng, khóa gửi lặp, mở khóa/thử lại sau lỗi, bảo toàn nhãn dự phòng, escape trong template và màu nút.
- Phát hiện nút Hỏi trợ lý dùng `var(--vb-r)` ngoài khối vai trò nên nền trong suốt. Đã tái hiện đỏ bằng computed style trong trình duyệt và unit test, sửa bằng màu riêng của `.vb-assistant`; chạy lại xanh. Log đỏ: `browser-color-red.log`, `ui-color-unit-red.log`.
- Chromium thật trên 8086: **14 điểm kiểm tra trang chủ** qua bốn tài khoản. Nhập/gửi được, hướng dẫn đúng vai trò, tour `disabled`, không có lỗi Owl/JavaScript chưa bắt; mỗi vai trò có phản hồi mô hình thật được hiển thị. Riêng văn thư kiểm tra khóa ô/nút lúc chờ, lỗi mạng và nhãn dự phòng bằng phản hồi mô phỏng có ghi rõ; không gọi các phản hồi mô phỏng này là AI thật. Kiểm tra màu nút không trong suốt ở cả bốn vai trò. Ảnh: `ui-vanthu.png`, `ui-nguoiduyet.png`, `ui-truongkehoach.png`, `ui-nhansu.png`.
- Mô hình thật: bốn câu hỏi giải thích/kỹ năng ở bốn vai trò đều trả `ai_cuc_bo`, khoảng **1,92–3,41 giây** ở lượt cuối; không gặp lỗi kết nối hay lẫn hệ chữ ngoài Latin. Câu ghi chú bàn giao đã được gợi ý thay vì từ chối. Đây là bộ câu hỏi phát triển, **không phải điểm đúng 4/4** hay đánh giá độc lập. Nội dung còn chung chung; ví dụ “sổ công văn/nơi lưu ghi chú” chỉ là gợi ý tổ chức thông tin, không chứng minh có chức năng ghi chú tương ứng trong ứng dụng. Cần đối chiếu trước khi sử dụng.
- Chat bằng trình duyệt: chat riêng OdooBot có phản hồi tiếng Việt; `start the tour` không bật lại tour; chat nhóm và chat người với người không tăng số tin từ bot. Không có lỗi Owl/JavaScript chưa bắt. Người ngoài gọi HTTP trợ lý bị `AccessError`. Tổng cộng **6 điểm kiểm tra**, log và kết quả `browser-chat.log/json`; ảnh `chat-private.png`, `chat-group.png`, `chat-human.png`. Lượt đầu công cụ thử gửi phím quá sớm/chọn class nút không khớp bản runtime; đã chuyển sang nút có nhãn **Send**, chạy lại hoàn tất, không sửa mail lõi.
- Mã băm SHA-256 của hai model, JS, XML và CSS được ghi trong `browser-language.json`; đối chiếu với bản nguồn chạy trên Linux trước khi commit. Không đưa mật khẩu thử vào Git.
- Bản mới chạy trên **8086**. Giữ nguyên tiến trình 8085 cũ và ứng dụng chính 8069; không dùng kết quả giao diện 8086 để khẳng định 8085/8069 đã được nâng cấp.

### Bản trước lần sửa ngôn ngữ — bằng chứng lịch sử, không đại diện HEAD hiện tại

- Cơ sở dữ liệu trống riêng `test_dt17_assistant_final_20270101`: **0 failed, 0 errors of 70 tests** = 47 phương thức test đã có + 21 phương thức trợ lý + 2 test nền tảng.
- Nghiệm thu HTTP quy trình cũ trên chính DB thử đó: **14/14**; gồm PDF theo quyền, mất phản hồi, retry hai phiên không nhân đôi việc và luồng chờ chuyển.
- Kiểm thử browser-push JavaScript: **5/5**; phần tắt cảnh báo push trước đây không bị thay thế.
- Có kiểm thử mới cho dữ liệu nhiệm vụ đã duyệt của hai trưởng khác nhau, kể cả gọi trợ lý từ `sudo`; chặn người ngoài và người bị thu hồi vai trò; không tiết lộ trong chat nhóm; escape HTML; không thay chat thường; bảo toàn lịch sử bot; không restart tour.
- Đã chạy kiểm thử đỏ trước khi thêm trợ lý. Sau đó đã tái hiện riêng lỗi nhập liệu UI và hướng dẫn nghiệp vụ thiếu chi tiết bằng kiểm thử đỏ, rồi bản sửa đạt toàn bộ 70 test.
- Ngày 01/01/2027 lúc 12:18 UTC, đã mở lại demo riêng 8085 và hoàn thành 17 ca kiểm tra HTTP: 4 tài khoản có hướng dẫn đúng vai trò và `odoobot_state=disabled` sau bootstrap, 1 tài khoản ngoài bị chặn, 8 câu phát triển được chuyển sang hướng dẫn cố định, 4 câu giải thích mới gọi Ollama thật. Bốn lần gọi AI không lỗi kết nối, mất khoảng 1,57–8,05 giây. **Không coi đây là chất lượng đúng 17/17 hoặc 4/4**.
- Đã đối chiếu SHA-256 của hai tệp triển khai trợ lý và mẫu XML với bản đo thật cuối; khớp nguồn hiện tại. Chạy lại JavaScript push đạt 5/5; kiểm tra khoảng trắng bằng `git diff --check` không báo lỗi trước cập nhật tài liệu này.

Nhật ký tại thư mục làm việc bị bỏ qua bởi Git: `output/playwright/de-tai-17/assistant-next/`. Các tệp chính: `red-initial.log`, `red-ui.log`, `red.log`, `final.log`, `http-final.json`, `http-final.log`, `real-checks-final.json` (câu hỏi, câu trả lời, thời điểm và mã băm nguồn).

## 5. Giới hạn còn lại

1. **Chất lượng AI chưa đạt nghiệm thu.** Bộ bốn câu hỏi thật là smoke test đã dùng trong phát triển, không phải held-out độc lập. Phản hồi còn chung chung, có thể gợi ý cách tổ chức thông tin ngoài ứng dụng hoặc ví dụ không nằm trong dữ liệu thật. Không bảo đảm đúng tiếng Việt hoặc đúng nghiệp vụ ở mọi câu hỏi. Cần một bộ câu hỏi độc lập, tiêu chí chấm rõ và người hiểu nghiệp vụ đánh giá.
2. AI trích xuất là chức năng khác, không được cải thiện trong đợt trợ lý: cả bốn trường vẫn **7/30** trong bộ đo gần nhất. Không triển khai hoặc gắn nhãn nghiệm thu chỉ vì kiểm thử chức năng trợ lý xanh.
3. Chưa nâng cấp/restart demo cũ 8085 và chưa triển khai bản ứng viên lên 8069. Không thay mật khẩu hoặc đặt lại dữ liệu DB chính. Mật khẩu thử chỉ nằm trong file riêng ngoài repo.
4. Kiểm tra khóa nút/lỗi mạng/dự phòng của giao diện có dùng giả lập có gắn nhãn; kiểm tra AI thật tách riêng. Không suy rộng bộ nhỏ này thành bảo đảm mọi tình huống đồng thời hoặc mọi trình duyệt đều đúng.
5. Nhật ký/ảnh cục bộ ở `output/playwright/de-tai-17/assistant-next/` bị Git bỏ qua. Tài liệu và kiểm thử JavaScript được theo dõi trong repo; không cam kết các ảnh/log cục bộ sẽ có trên GitHub.

## 6. Bàn giao và bước tiếp theo

- Kiểm thử chức năng bản sửa ngôn ngữ và UI đã hoàn tất trong phạm vi mục 4. Demo xem bản mới: cổng **8086**, DB `test_dt17_assistant_language_20270101`; không nhầm với 8085 hoặc 8069.
- Commit/push bản trợ lý và báo cáo bằng cách thông thường, không force-push. Trước push đã fetch: `origin/main` không có commit mới, nhánh cục bộ đi trước hai commit `97ff3b0e6`, `588d4d828`; push sẽ bao gồm hai commit đó và commit trợ lý. Kết quả push/đối chiếu HEAD từ xa được xác nhận riêng trong phản hồi bàn giao, không suy đoán trước khi chạy.
- Lần chạy hồi quy tiếp theo nên dùng DB trống riêng, không dùng DB đã seed cho HTTP/demo vì test bảng điều khiển cũ đếm tổng dữ liệu. Không chạy script reset trên DB chính.
- Đánh giá chất lượng trợ lý bằng bộ câu hỏi độc lập; phân biệt hướng dẫn cố định, AI thật và dự phòng. Không đổi sang hướng dẫn cố định rồi gọi đó là cải thiện mô hình.
- Chỉ nâng cấp 8069 sau khi thống nhất phạm vi và sao lưu; ứng viên còn AI trích xuất chưa đạt nghiệm thu cùng các khoảng trống trong báo cáo vai trò.
