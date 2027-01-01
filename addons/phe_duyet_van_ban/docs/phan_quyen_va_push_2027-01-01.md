# Phân quyền và tắt tự đăng ký browser push

## Quyền theo vai trò

| Tài khoản mẫu | Chức năng | Quyền nhân sự |
|---|---|---|
| `vanthu` | Tiếp nhận công văn, nộp phiên bản, trình duyệt, bổ sung sau khi trả | Không đọc/sửa hồ sơ nhân sự |
| `nguoiduyet` | Đối chiếu AI, trả/duyệt đúng bản, theo dõi chuyển việc, dashboard | Không đọc/sửa hồ sơ nhân sự |
| `truongkehoach` | Xem nhiệm vụ được giao và công văn nguồn, cập nhật trạng thái | Không đọc/sửa hồ sơ nhân sự |
| `nhansu` | Quản lý nhân sự và thẩm quyền tiếp nhận | Có quyền HR; không tự có quyền duyệt |

Ẩn menu không thay thế kiểm tra quyền dữ liệu. Module đổi nhóm của các grant rộng
ở phân hệ gốc bằng XML; ACL/rule được kiểm tra khi đọc trực tiếp bản ghi.
Các quyền CRUD chi tiết của danh mục ngoài luồng là lựa chọn thiết kế tối thiểu quyền,
không phải yêu cầu chi tiết nguyên văn của đề.

## Browser push

`static/src/js/disable_push.js` mở rộng `WebClient`, không sửa mã lõi `mail`:

- `_canSendNativeNotification` trả `false`, không đăng ký startup listener cho push.
- `_subscribePush` không thực hiện đăng ký, kể cả khi bị gọi trực tiếp/thử lại.
- Asset được khai báo **sau** `mail/static/src/webclient/web/webclient.js`.
- Không ẩn lỗi chung, không thay `notification.add`, không tắt mail bus.
- Không tự thu hồi subscription đã đăng ký trước đây. Muốn thu hồi trên một
  trình duyệt cụ thể, chặn quyền Notifications của trang trong trình duyệt đó.

Đổi lại, hệ thống không tự đăng ký nhận thông báo đẩy mới ở ngoài cửa sổ Odoo.
Thông báo bên trong ứng dụng vẫn dùng cơ chế gốc.

Kiểm thử bằng mã patch thực tế của Odoo, không cần cài gói Node bổ sung:

```bash
node --test scripts/test_odoo_push.mjs
```

Test gồm tái hiện hai cảnh báo gốc, startup với quyền granted, gọi trực tiếp/thử lại,
đổi quyền, giữ thông báo thông thường và thứ tự asset trong manifest.

## Cập nhật ứng dụng đang chạy

Sao lưu DB + filestore + mã/config trước khi nâng cấp. Dừng đúng máy chủ,
nâng cấp duy nhất `phe_duyet_van_ban` trên đúng DB bằng `-u` và `--stop-after-init`,
rồi khởi động lại. Không chạy seed/reset/test trên DB chính. Không cần đổi mật khẩu.
Sau cập nhật, tải lại bằng Ctrl+F5; đăng xuất/đăng nhập lại nếu menu còn lưu bản cũ.

## Giới hạn nghiệm thu

Phiên bản 20.0.2.4.1 đã qua **5/5 bài Node**, **38 phương thức của mô-đun và
2 bài nền tảng Odoo (40/40 tổng cộng)** trên DB mới `test_dt17_push_20270101`,
cùng **14/14 mục nghiệm thu HTTP** trên DB test này. Test asset xác nhận tệp sửa
thực sự được Odoo nạp sau tệp mail và biên dịch được, không chỉ kiểm tra chuỗi manifest.

Lần chạy đầu trên DB auth cũ có 1 bài đếm dashboard thất bại vì dữ liệu nghiệm thu
đã có sẵn (2 thay vì 1). Không sửa logic dashboard hoặc đổi kỳ vọng để che lỗi;
đã tạo DB test sạch và chạy lại toàn bộ. Khi chạy HTTP trên DB mới phải dùng cấu
hình có cả `db_name` lẫn `dbfilter` trỏ đúng DB này, không dùng bộ lọc của DB auth cũ.

AI không thay đổi trong bản tắt push và vẫn chưa được chấp nhận chất lượng: chỉ 1/30 mẫu đúng cả bốn trường
trong lần đo gần nhất; 0 lỗi gọi mô hình không có nghĩa trích xuất đúng 100%.
Không đưa backup DB, filestore, cấu hình có bí mật hoặc phiên đăng nhập lên Git.
