# Sửa lỗi đăng nhập bị co thành cột chữ — 01/01/2027

## Nguyên nhân đã tái hiện

CSS cũ đặt `margin-left:58vw` lên `.o_database_list`, trong khi khối cha
`.container` của Bootstrap bị giới hạn chiều rộng. Lề tính theo màn hình càng
lớn thì phần còn lại dành cho biểu mẫu càng nhỏ. Đây là lỗi bố cục, không phải
lỗi tài khoản hoặc dữ liệu công văn.

Đo trên trang thật trước khi sửa, kích thước màn hình 2560×1440:

- Khung đăng nhập chỉ còn **54 px**, vùng nội dung 52 px.
- Nội dung bên trong cần 146 px, vượt khỏi khung.
- Lỗi xuất hiện ở cả biểu mẫu thường và danh sách tài khoản đã lưu của Odoo.

## Thay đổi

- Bỏ lề theo `vw` và bỏ selector quá rộng `main .card`.
- Chia hai cột trong cùng một vùng bố cục ở màn hình từ 1100 px.
- Khung ngoài rộng tối đa 420 px, tự thu vừa màn hình nhỏ; biểu mẫu dùng toàn
  bộ chiều rộng còn lại sau phần đệm.
- Giữ ảnh đại diện không bị ép nhỏ và cho phép tên dài xuống dòng.
- Vùng sáng trang trí tự thu theo màn hình, không gây cuộn ngang ở 320 px.
- Sửa độ ưu tiên màu chữ để dòng phân cách `- or -` đọc được trên nền tối.
- Không sửa cấu trúc đăng nhập, mật khẩu, dữ liệu demo hay cấu hình AI.

## Kiểm chứng trên trang dùng thường

Odoo chạy tại `http://127.0.0.1:8069/web/login`, không dùng `debug=assets`.

| Màn hình | Form thường | Tài khoản đã lưu | Chiều rộng biểu mẫu |
|---|---|---|---:|
| 2560×1440 | Đạt | Đạt | 388 px |
| 1920×1080 | Đạt | Đạt | 388 px |
| 1775×840 | Đạt | Đạt | 388 px |
| 1366×768 | Đạt | Đạt | 388 px |
| 1100×768 | Đạt | Đạt | 388 px |
| 1024×768 | Đạt | Đạt | 388 px |
| 768×1024 | Đạt | Đạt | 388 px |
| 390×844 | Đạt | Đạt | 334 px |
| 320×640 | Đạt | Đạt | 264 px |

**18/18 bố cục đạt**: khung đủ rộng, không vượt màn hình, không cuộn ngang,
phần giới thiệu không chồng lên biểu mẫu. Kiểm tra thêm chọn tài khoản tự
điền tên đăng nhập, quay lại danh sách, tắt và bật đèn đều đạt.

Script dùng một phiên trình duyệt riêng và tài khoản giả chỉ trong localStorage;
không đăng nhập hay thay đổi tài khoản trong cơ sở dữ liệu, tự đóng phiên khi
kết thúc. Đây là kiểm thử giao diện đăng nhập, không thay thế nghiệm thu AI hoặc
kiểm thử quyền/nghiệp vụ công văn.

## Chạy lại

Cần `agent-browser` và trình duyệt đã được cài, Odoo đang chạy:

```bash
python addons/phe_duyet_van_ban/scripts/kiem_tra_giao_dien.py \
  --url http://127.0.0.1:8069/web/login --screenshots /tmp/login-layout
```

Trên Windows có thể chạy cùng script bằng Python và thay đường dẫn thư mục ảnh.
Sau khi thay CSS, khởi động lại đúng tiến trình Odoo để nạp lại gói giao diện.
Nếu tab cũ vẫn dùng giao diện trước đó, tải lại bằng **Ctrl+F5**.
