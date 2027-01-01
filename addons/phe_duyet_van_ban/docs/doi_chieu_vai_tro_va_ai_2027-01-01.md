# Đối chiếu đề tài 17, vai trò và AI — 01/01/2027

## 1. Kết luận và phạm vi

Nguồn đối chiếu: tài liệu người dùng cung cấp `Mô tả 30 đề tài FIT4017.pdf`, đề tài 17, trang in 54–56, đặc biệt mục 3–6. Đề yêu cầu một phòng, một cấp duyệt, hai phiên bản mỗi ca; không yêu cầu chatbot hội thoại, ký số hoặc dịch vụ giao việc bên ngoài.

**Nghiệp vụ và cách ly vai trò đã qua các ca tự động nêu dưới; chưa thể kết luận toàn bộ đề tài đạt nghiệm thu vì AI còn sai đáng kể.** Không thay kết luận chất lượng AI bằng số lời gọi thành công hay số test nghiệp vụ.

- Ứng viên: `20.0.2.5.0`, kiểm thử/demo trên DB riêng.
- Bản chính `ttdn_odoo20`, cổng 8069: vẫn `20.0.2.4.1`. Chỉ đọc nhóm, menu và ACL của bốn tài khoản thật để đối chiếu; không đổi mật khẩu, seed/reset hoặc nâng cấp bản chính trong lần này.
- `git fetch origin` và `git merge --ff-only origin/main`: main đã mới nhất. Nội dung module trên `origin/feature/phe-duyet` tại `f01d01d5d` giống bản baseline; khác cờ thực thi file. Không ghi đè bản sửa push/phân quyền bằng checkout nhánh khác.

## 2. Phân công đúng người, không lẫn quyền

| Tài khoản | Phải làm được theo đề | Không phải quyền của tài khoản này | Bằng chứng |
|---|---|---|---|
| `vanthu` | Đăng ký số/cơ quan/ngày; tải và đọc PDF; trình; xem lý do trả; nộp bản bổ sung, giữ lịch sử | Không duyệt/trả thay người duyệt, sửa việc/đơn vị/hạn của bản chờ, tự tạo quyết định hoặc quản lý hồ sơ nhân sự | UI đăng ký, đọc PDF, trình; bản 1 trả/bản 2 bổ sung; ORM và test giả context RPC |
| `nguoiduyet` | Xem đúng phiên bản; chạy/chấp nhận/sửa/bỏ AI; xác nhận công việc, đơn vị, người phụ trách, hạn; trả có lý do; duyệt; tra mã/gửi lại; dashboard | Không sửa nội dung/tệp bản nháp thay văn thư; không gắn thẩm quyền nhân sự; không đem mã quyết định bản cũ áp sang bản mới | UI trả bản 1, AI thật bản 2, sửa hạn, QD17/CV17; HTTP mất phản hồi/đồng thời/mã cũ; test thiếu người nhận |
| `truongkehoach` | Xem/lọc nhiệm vụ nhận theo hạn; mở đúng quyết định và bản công văn; cập nhật tiến độ | Không trình/duyệt công văn, đọc nhiệm vụ của trưởng khác, đổi người nhận/tiêu đề/hạn/liên kết hoặc xóa nhiệm vụ đã giao | UI CV17 bản 2, mở nguồn và lưu Done; test đọc trực tiếp nhiệm vụ người khác và sửa trường đã chốt |
| `nhansu` | Gắn tài khoản người duyệt, trưởng đơn vị; xem trạng thái khuyết người để bổ sung | Không làm thay văn thư, người duyệt hoặc trưởng đơn vị; không tạo quyết định/giao việc | UI thẩm quyền và trưởng Kế hoạch; test gắn người duyệt/ACL; kiểm tra tài khoản thật chỉ có nhóm nhân sự |

Các tài khoản thật trên 8069 đã kiểm tra: mỗi tài khoản chỉ có đúng một nhóm đề tài tương ứng, không có nhóm quản trị hệ thống. Nhân sự là vai trò được giao cấp/thu quyền người duyệt; nếu quản trị viên chủ động cấp thêm vai trò thì quyền Odoo có thể cộng dồn. Không tuyên bố hệ thống cấm mọi tổ hợp vai trò; trường hợp văn thư kiêm người duyệt được chặn tự duyệt bằng kiểm tra máy chủ.

Đọc danh mục tên đơn vị không phải quyền đọc hồ sơ nhân viên. Văn thư/người duyệt/trưởng cần tra tên phòng nhưng không được đọc ngày sinh/email nhân viên qua truy cập trực tiếp.

## 3. Chỗ lệch chức năng đã tìm thấy và sửa

1. **Văn thư thấy ô quyết định như sửa được ở bản chờ duyệt.** Backend vốn đã chặn lưu, nhưng UI gây nhầm. Thêm cờ giao diện theo người dùng, khóa việc/đơn vị/hạn và ẩn mã quyết định/lý do trả với người không phải người duyệt. Thêm test giả context RPC để xác nhận cờ UI không thể thay quyền máy chủ.
2. **Trưởng đơn vị vào form Project chung thấy tiêu đề, người nhận, hạn và nút New như có thể sửa/tạo tùy ý.** Backend chặn sửa quyết định nhưng trải nghiệm sai vai trò. Thêm form riêng cho action “Nhiệm vụ được giao”, chỉ đọc các trường đã chốt, cho cập nhật trạng thái và trao đổi qua chatter; tắt tạo/xóa ở form đó. Không thay form Project chung cho công việc ngoài đề tài.
3. **Trưởng đơn vị thấy các tab nhật ký AI/lịch sử nội bộ/tra mã không cần thiết.** Bỏ các tab này khỏi hồ sơ nguồn của trưởng; vẫn mở được quyết định từ nhiệm vụ và bản công văn đúng quyền. Không cấp ACL đọc log chỉ để làm đầy tab.
4. **AI trộn hành động và đối tượng, lấy chủ thể/nơi nhận làm đối tượng.** Viết lại hướng dẫn theo chủ thể–động từ–tân ngữ–nơi nhận, ví dụ phát triển riêng; kiểm tra kiểu JSON; bỏ hậu tố trùng nguyên cụm đối tượng, giữ nguyên JSON gốc trong log; cảnh báo khi đối tượng lẫn tên phòng khác. Đây không phải bộ suy diễn nhiệm vụ bằng từ điển.
5. **Hồi quy cách viết hoa tiêu đề khi tách AI.** Lần test đầu bắt được; chỉ giữ cách viết của chuỗi gốc khi nội dung chuẩn hóa hoàn toàn giống tiêu đề đã ghép. Đã test lại toàn bộ, không xóa/sửa kỳ vọng để làm xanh.

## 4. Đối chiếu các yêu cầu liên thông

| Yêu cầu đề | Kết quả và giới hạn |
|---|---|
| Chống trùng cơ quan–số–năm | Constraint khóa chuẩn hóa, test chặn trùng |
| Trả lại chưa tạo việc, bản bổ sung giữ hồ sơ cũ | Odoo + HTTP + demo UI; VB17 bản 1 bị trả, QD17 gắn bản 2 |
| Kiểm tra người phụ trách, thiếu trưởng/tài khoản không hợp lệ chặn duyệt | Test ORM; UI nhân sự hiện phòng thiếu trưởng; không cấp người nhận tạm để né chặn |
| Một quyết định → một việc đúng hạn/người/bản nguồn | Constraint + ORM + HTTP; UI QD17 → CV17 → bản 2, hạn 15/03/2026 |
| Mất phản hồi sau ghi: tra rồi gửi lại | HTTP ca B, QD17A/CV17A; 2 phiên gửi đồng thời trả cùng task |
| Quyết định bản 1 không áp sang bản 2 | HTTP chặn cả action_duyet và action_gui_lai với mã cũ |
| Lỗi trước ghi: chờ chuyển rồi chuyển lại | HTTP ca C; chỉ 1 việc, dashboard chờ chuyển từ 1 về 0 |
| Chặn mở tệp trực tiếp trái quyền | HTTP: người nhận nhận bytes `%PDF`, tài khoản ngoài nhận 403/404 |
| Lưu người/thời điểm duyệt và lịch sử | Model và test quy trình; form quyết định có người duyệt/thời điểm |
| AI không lấy ngày ký/ngày họp khi thiếu hạn | Bộ kiểm tra căn cứ và ca test có; số đo thực tế vẫn còn sai, không nghiệm thu chỉ dựa ca mock |

## 5. Kết quả kiểm thử mới

- Baseline trên `test_dt17_ai_base_20270101`: **40/40** Odoo, **14/14** HTTP (không còn là con số lịch sử 37).
- AI mới lần đầu trên `test_dt17_ai_final_20270101`: phát hiện 1 hồi quy viết hoa; giữ log lỗi. Sau sửa: **45 phương thức test module** qua, **14/14** HTTP.
- Bản cuối có kiểm tra UI/quyền trên DB sạch `test_dt17_role_final_20270101`, cổng kiểm thử 8084: **49/49**, 0 failed, 0 errors = 47 phương thức module + 2 test nền tảng. Odoo có thống kê phụ đếm setUp/subtest khác; không lấy số phụ làm số ca nghiệm thu.
- HTTP bản cuối: **14/14**. JavaScript browser push: **5/5** bằng `node --test scripts/test_odoo_push.mjs`.
- Kiểm tra quyền dùng cả nhóm/ACL/menu và thao tác record thật; UI không phải hàng rào duy nhất.

Các DB test cũ được giữ nguyên; mỗi đợt full clean dùng tên mới. Không drop/restore DB chính. Script HTTP chỉ cho `test_*` cùng `--allow-reset`. Khi chạy lại phải dùng cấu hình có cả `db_name` lẫn `dbfilter` trỏ đúng DB thử và cổng còn trống.

```bash
venv/bin/python odoo-bin.py -c /duong/dan/test.conf -d test_ten_moi \
  -i phe_duyet_van_ban --without-demo --test-enable \
  --test-tags=/phe_duyet_van_ban --no-http --stop-after-init
venv/bin/python addons/phe_duyet_van_ban/scripts/nghiem_thu.py \
  --db test_ten_moi --config /duong/dan/test.conf --port 8084 \
  --allow-reset --output /duong/dan/http.json
```

## 6. AI: số thật và vấn đề còn lại

Mô hình cục bộ: `qwen2.5:3b-instruct`, temperature 0, không gửi tài liệu thật ra ngoài. Tập `mau_ai_30.json` và danh sách tương đương giữ nguyên SHA-256. Có 4 ví dụ phát triển tự tạo trong `mau_ai_phat_trien.json`, không tính vào điểm 30 mẫu; 4 ví dụ này không phải held-out.

Đã xem một số đầu ra lỗi cũ để tìm nguyên nhân. Vì bộ 30 mẫu đã dùng ở nhiều vòng trước, đây là **benchmark hồi quy đã biết, không phải đánh giá mù hay tập kiểm chứng độc lập**. Chốt mã trước lần đo mới, ghi hash code/tập mẫu và thời gian UTC; không sửa prompt sau khi xem điểm vòng mới. Thay đổi UI/quyền về sau không đổi file AI hoặc bộ chấm đã khóa.

| Kết quả /30 | Hành động | Đối tượng | Đơn vị | Hạn | Cả 4 |
|---|---:|---:|---:|---:|---:|
| Dò tên phòng + ngày cuối | 0 | 0 | 30 | 15 | 0 |
| Auth trước sửa | 2 | 15 | 30 | 20 | 1 |
| Ứng viên mới, JSON thô | 14 | 20 | 30 | 25 | 10 |
| Ứng viên mới, sau xử lý như màn hình | **16** | **20** | **30** | **14** | **7** |

- Câu nguồn đúng theo bộ chấm: **13/30** (auth trước: 19/30); lỗi gọi **0/30**.
- Hành động sau xử lý được lợi từ bỏ phần đối tượng bị lặp ở cuối; không báo 16/30 là điểm thuần mô hình.
- Hạn từ 25/30 thô xuống 14/30 sau kiểm tra vì nhiều `cau_nguon` chứa nhiều câu/không đúng một câu căn cứ. Bộ kiểm tra bỏ hạn thay vì chấp nhận ngày chưa đủ căn cứ. **Không nới kiểm tra để nâng điểm.**
- So với auth, hành động/đối tượng/cả bốn tăng nhưng hạn/câu nguồn giảm; so với bản lịch sử từng đạt 11/30 cả bốn, kết quả mới thấp hơn. Không gọi đây là cải thiện toàn diện.
- Chấm đối tượng hiện dựa chứa các từ khóa; đúng 20/30 không chứng minh đối tượng hoàn toàn sạch nghĩa hoặc không thừa từ. Cần thêm bộ kiểm chứng mới độc lập trước khi nghiệm thu.
- Demo UI AI thật vẫn trả cả đoạn làm câu nguồn nên để trống hạn và hiện cảnh báo. Người duyệt đọc văn bản rồi nhập 15/03/2026 trước khi duyệt; không mô tả đó là AI tự trích đúng toàn bộ.

Kết quả đầy đủ và hash: [ket_qua_ai_cai_tien_2027-01-01.json](ket_qua_ai_cai_tien_2027-01-01.json). Không chỉnh mẫu/đáp án hay danh sách tương đương trong lần này.

## 7. Demo 4 tài khoản và ảnh

Demo trình duyệt ở `test_dt17_ai_final_20270101`, cổng 8083, tài khoản/mật khẩu tạm chỉ dùng DB này.

1. Nhân sự xem phòng Kế hoạch có trưởng nhận việc, phòng khác thiếu trưởng.
2. Văn thư mở VB17; người duyệt trả bản 1 có lý do, chưa tạo việc.
3. Văn thư nộp bản 2 và nội dung bổ sung; người duyệt chạy AI thật, nhận gợi ý, sửa hạn theo nguồn, duyệt QD17.
4. Người duyệt gửi lại; trưởng Kế hoạch thấy đúng một CV17, mở bản 2, mở form nhiệm vụ riêng và lưu trạng thái Done.
5. Ca phụ VB-UI18 thử đăng ký/tải/Đọc PDF/Trình trên giao diện, xác nhận văn thư không có ô sửa quyết định. PDF dùng fixture VB17 nên **không coi ca phụ này là xác nhận metadata PDF khớp hồ sơ**; ca này chỉ thử kỹ thuật tải/đọc và quyền UI.

Ảnh chọn lọc trong `anh_vai_tro_2027-01-01/`; log đầy đủ và các lần đỏ/xanh giữ cục bộ tại `output/playwright/de-tai-17/ai-next/`, không commit mật khẩu/config/DB.

Hạn 15/03/2026 là dữ liệu quá khứ tại ngày kiểm thử 01/01/2027. Nhãn quá hạn trước khi hoàn thành là đúng, không phải lỗi đồng hồ.

## 8. Khoảng trống / việc chưa được coi là đạt

1. **Chất lượng AI chưa đạt**, nhất là câu nguồn, hành động ghép và giữ hạn đúng; chưa nâng cấp AI mới lên 8069.
2. Hệ thống hiện cho trình bằng nội dung nhập tay không kèm tệp, và ngày ký là trường chưa bắt buộc ở máy chủ. Đề mô tả công văn có lớp chữ và lưu tệp gốc/ngày ký: nếu nghiệm thu yêu cầu bắt buộc đầy đủ, cần siết kiểm tra khi trình và bổ sung test tương ứng. Không tự coi đường nhập tay là thay thế hoàn toàn yêu cầu lưu tệp.
3. Người duyệt hiện đối chiếu metadata/tệp bằng mắt; chưa có bộ kiểm chứng tự động số hiệu/ngày ký trong PDF khớp sổ.
4. Trạng thái Project dùng nhãn nền tảng như Approved/Done; đó là tiến độ task, **không phải cấp quyền phê duyệt văn bản**. Cần Việt hóa/đặt nhãn rõ hơn nếu demo cho người dùng không quen Odoo.
5. Form Project chung ngoài action đề tài có thể vẫn hiện ô sửa, nhưng backend chặn trường quyết định. Form riêng đề tài đã được tối giản; không tuyên bố mọi màn hình nền tảng đều đã được tùy biến.
6. OdooBot trong ảnh người dùng gửi là tour/chat mặc định của `mail_bot`, không phải mô hình trích công văn. Chưa đổi thành chatbot AI hay tắt tour khi chưa chốt lựa chọn; giữ chat nghiệp vụ bình thường.
7. Chưa thực hiện kiểm toán bảo mật toàn bộ Odoo hoặc mọi tổ hợp nhóm tự do; kết quả áp dụng cho ma trận/ca đã liệt kê, không phải bảo đảm tuyệt đối.
