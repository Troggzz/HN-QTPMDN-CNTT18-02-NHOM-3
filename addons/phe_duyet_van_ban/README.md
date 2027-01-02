# Đề tài 17 – Phê duyệt văn bản đến (`phe_duyet_van_ban`)

Odoo 20.0 Community · Nhóm 3 · CNTT18-02

> **Mới nhất 02/01/2027 — bản ứng viên `20.0.2.5.5`, chưa nghiệm thu AI.** Trang chủ nay hiện trạng thái tải, báo lỗi và nút **Thử tải lại** khi yêu cầu lấy dữ liệu lỗi, thay vì để trắng nội dung. Không tự gửi lặp, không giữ số liệu cũ khi tải lại thất bại. Odoo DB trống **92/92**, HTTP **14/14**, JavaScript **20/20**, CLI **4/4**; Chromium đạt 20 điểm phục hồi/tải trang và 34 điểm trợ lý, chat lượt cuối đạt 9 điểm. **Một lượt chuyển chat nhóm trước đó vẫn không hiện ô soạn**; chưa kết luận hoặc sửa xong lỗi tải tài nguyên/khởi tạo gián đoạn nói chung. Không thay 8069/8085 hoặc mô hình AI. Xem [báo cáo phục hồi và lỗi còn mở](docs/khoi_phuc_trang_chu_2027-01-02.md), [bằng chứng](docs/ket_qua_khoi_phuc_trang_chu_2027-01-02.json). Các mục bên dưới là lịch sử.

> **Lịch sử 02/01/2027 — bản ứng viên `20.0.2.5.4`, chưa nghiệm thu AI.** Thêm câu trả lời dữ liệu trực tiếp cho một số yêu cầu tóm tắt/tổng hợp/liệt kê, ghi rõ **dữ liệu theo quyền, không phải AI**; không nhờ mô hình viết lại số đếm và không giả vờ đã lọc theo ngày/mã. Sửa nhãn “gần đây” thành “danh sách theo dõi”, giải thích danh sách rỗng và giới hạn tối đa 6 mục. Odoo **92/92**, HTTP **14/14**, JavaScript **13/13**, CLI **4/4**; Chromium lượt cuối đạt 34 điểm giao diện có kiểm tra định dạng và 9 điểm chat/quyền. Các lượt trước có thiếu định dạng/trang trắng, nguyên nhân chưa kết luận; chưa nghiệm thu độ ổn định tải trang. Không thay 8069/8085. Xem [báo cáo dữ liệu và giới hạn](docs/du_lieu_tro_ly_2027-01-02.md), [bằng chứng](docs/ket_qua_du_lieu_tro_ly_2027-01-02.json). Các mục bên dưới là lịch sử.

> **Mới nhất 02/01/2027 — bản ứng viên `20.0.2.5.3`, chưa nghiệm thu AI.** Bổ sung mẫu tổng kết có chỗ trống và ba bước chuẩn bị đầu ca, ghi rõ **mẫu cố định, không phải AI**; chặn thêm một số câu giả diễn và khẳng định đã thao tác. Không thay yêu cầu tóm tắt dữ liệu thật bằng mẫu trống. Odoo DB mới **84/84**, HTTP **14/14**, JavaScript **12/12**, CLI **4/4**; Chromium đạt 22 điểm giao diện và 7 điểm chat/quyền trong các lượt chạy lại riêng hoàn chỉnh. Không có điểm chất lượng AI mới; không triển khai 8069. Xem [báo cáo sửa mẫu và giới hạn](docs/mau_tham_khao_tro_ly_2027-01-02.md), [bằng chứng kiểm thử](docs/ket_qua_mau_tro_ly_2027-01-02.json). Các mục bên dưới là lịch sử các phiên bản trước.

> **Cập nhật 02/01/2027 — bản ứng viên `20.0.2.5.2`, chưa nghiệm thu chất lượng AI.** Sửa nhầm yêu cầu soạn nháp với thao tác thật, giảm ngữ cảnh không liên quan nhưng giữ nguồn cho yêu cầu tóm tắt dữ liệu, chặn một số kiểu khẳng định đã thao tác. Odoo DB mới **78/78**, HTTP **14/14**, JavaScript **11/11**, CLI đánh giá **4/4**; Chromium đạt 14 điểm kiểm tra giao diện và 6 điểm kiểm tra chat/quyền. Phân luồng development từ **10/16** lên **15/16**, validation xác nhận lại **12/12**; **không phải độ chính xác nội dung hoặc held-out mới**. Tự rà AI thật ở validation chỉ **2/8** đạt đủ bốn tiêu chí, còn bịa kết quả và hướng dẫn không phù hợp. Không triển khai 8069. Xem [báo cáo chất lượng và giới hạn](docs/chat_luong_tro_ly_2027-01-02.md), [câu trả lời thật và điểm tự rà](docs/ket_qua_tro_ly_2027-01-02.json). Các số liệu dưới đây là lịch sử ngày 01/01/2027.

> **Bản ứng viên 20.0.2.5.1: thêm trợ lý tiếng Việt chỉ đọc và tắt tour emoji OdooBot theo vai trò.**
> Kiểm chứng sau sửa ngôn ngữ và giao diện ngày 01/01/2027: Odoo trên DB trống **72/72** (47 test cũ + 23 test trợ lý + 2 test nền tảng), HTTP **14/14**, JavaScript push **5/5**, JavaScript trợ lý **6/6**. Chromium đã thử bốn vai trò, trạng thái chờ/lỗi/dự phòng và ba loại chat; không còn lỗi Owl trong các ca đã thử. Đã sửa màu nút Hỏi trợ lý bị trong suốt. Bốn câu hỏi thật đều có phản hồi AI tiếng Việt, nhưng **không phải điểm chất lượng đúng 4/4**, chưa nghiệm thu chất lượng AI.
> AI mới sau kiểm tra căn cứ: hành động **16/30**, đối tượng **20/30**, đơn vị **30/30**, hạn **14/30**, cả 4 trường **7/30**, câu nguồn **13/30**; **0 lỗi gọi**. Hạn và câu nguồn giảm so với lần auth trước; **AI chưa đạt nghiệm thu**. Đây là bộ đo đã sử dụng trước, không phải held-out độc lập.
> Không thay đổi ứng dụng chính **8069** hoặc demo cũ **8085**. Bản trợ lý mới kiểm chứng trên DB thử riêng/cổng **8086**. Hạn chế ngôn ngữ và nội dung vẫn còn; xem [bằng chứng kiểm thử và bàn giao trợ lý](docs/tro_ly_tieng_viet_2027-01-01.md) và [đối chiếu từng vai trò](docs/doi_chieu_vai_tro_va_ai_2027-01-01.md). Lưu ý: hồi quy phải chạy trên DB trống riêng; test bảng điều khiển cũ đếm tổng nên bị ảnh hưởng bởi dữ liệu HTTP/demo đã seed.
> Bản này không tự đăng ký thông báo đẩy ra trình duyệt/hệ điều hành, tránh hai cảnh báo đăng ký push trên Brave. Thông báo trong Odoo và mail bus không bị thay thế. Không tự xóa subscription đã được đăng ký trước đó. Chi tiết: [Phân quyền và browser push](docs/phan_quyen_va_push_2027-01-01.md).

Văn thư đăng ký công văn → trình duyệt → AI đề xuất việc, đơn vị, hạn, câu nguồn → người duyệt chấp nhận/sửa/bỏ qua → trả lại hoặc duyệt → tạo đúng một nhiệm vụ cho trưởng đơn vị.

## 1. Phần dùng lại và phần tự viết

| Phân hệ | Dùng lại | Tự viết thêm |
|---|---|---|
| Văn bản (`quan_ly_van_ban`) | model, form, danh sách `van_ban_den` | ngày ký, ngày nhận, năm, chống trùng, phiên bản |
| Nhân sự (`nhan_su`) | `nhan_vien`, `don_vi` | trưởng đơn vị, tài khoản, tình trạng tiếp nhận |
| Công việc (`project`) | `project.task` | quyết định nguồn, mã công việc, màn hình nhiệm vụ được giao |
| Phê duyệt | — | phiên bản, quyết định, nhật ký AI, lịch sử, bảng điều khiển |

Không sửa mã của hai phân hệ gốc. Bản ứng viên thu hẹp grant và menu bằng `security/quyen_phan_he_goc.xml`: hồ sơ nhân sự chỉ HR/quản trị; sổ đến theo vai trò; đơn vị là danh mục tra cứu cho nghiệp vụ. Không được bỏ tệp quyền để né lỗi: làm vậy có thể giữ lại grant quá rộng của mô-đun gốc. Đã nhận đề chính thức: `Mô tả 30 đề tài FIT4017.pdf`, trang 54–56; bảng vai trò ở trang 56. Giới hạn CRUD các danh mục ngoài luồng là lựa chọn thiết kế tối thiểu quyền, không phải yêu cầu chi tiết nguyên văn của đề.

## 2. Cài đặt (Ubuntu/WSL, tại thư mục gốc của repo)

**Thử trên DB test trước.** Khi nâng cấp hệ thống đang dùng: sao lưu DB, filestore và mã nguồn; dừng đúng máy chủ; nâng cấp duy nhất mô-đun rồi kiểm tra quyền và khởi động lại. Không reset dữ liệu hoặc gỡ mô-đun để né xung đột. Nếu gặp xung đột với `vb_den`, kiểm tra trên bản sao riêng trước.

```bash
./start.sh                      # lần đầu, để tạo venv và cơ sở dữ liệu; Ctrl+C sau khi chạy xong
uv pip install --python venv/bin/python pypdf    # hoặc: ~/.local/bin/uv pip install ...
venv/bin/python odoo-bin.py -c odoo-wsl.conf -i phe_duyet_van_ban --stop-after-init
./start.sh
```

Kiểm thử (dùng cơ sở dữ liệu riêng):

```bash
venv/bin/python odoo-bin.py -c odoo-wsl.conf -d test_pd -i phe_duyet_van_ban --without-demo --test-enable --test-tags=/phe_duyet_van_ban --stop-after-init
```

## 3. Dữ liệu mẫu và đặt lại

**Cảnh báo: script bên dưới xóa/nạp lại VB17 và có thể đổi mật khẩu tài khoản demo. Chỉ chạy trên DB test dành riêng, tuyệt đối không chạy trên DB chính.**

```bash
MAT_KHAU='mật-khẩu-demo' venv/bin/python odoo-bin.py shell -c odoo-wsl.conf -d test_pd --no-http < addons/phe_duyet_van_ban/scripts/du_lieu_mau.py
```

Tạo (hoặc cập nhật) `vanthu`, `nguoiduyet`, `truongkehoach`, `nhansu`; gắn trưởng Phòng Kế hoạch; tạo "Phòng Chưa Có Trưởng"; xóa mọi dữ liệu của VB17 rồi nạp lại bản 1 ở trạng thái chờ duyệt. **Chạy lại trước mỗi ca.** `MAT_KHAU` đặt lại mật khẩu bốn tài khoản; bỏ trống nếu muốn giữ mật khẩu đang có.

| Mã liên kết | Ca trả sửa | Ca mất phản hồi |
|---|---|---|
| Văn bản | VB17 | VB17 |
| Quyết định → mã việc | QD17 → CV17 (bản 2) | QD17A → CV17A (bản 1) |

## 4. Kịch bản demo

**Ca A – trả lại rồi duyệt bản 2**

1. `nguoiduyet`: Hồ sơ chờ duyệt → VB17 bản 1 → Chạy AI → xem câu nguồn → nhập lý do → **Trả lại**. Chưa có nhiệm vụ.
2. `vanthu`: Sổ văn bản đến → VB17 → **Nộp phiên bản** → nhập nội dung hoặc tải PDF → **Trình duyệt**.
3. `nguoiduyet`: bản 2 → Chạy AI → Chấp nhận → mã `QD17` → **Duyệt và giao việc**.
4. `truongkehoach`: Nhiệm vụ được giao → thấy `CV17`, hạn 15/03 → **Mở công văn**.

**Ca B – mất phản hồi (đặt lại dữ liệu trước)**

1. Bật cờ: Settings → Technical → System Parameters → `phe_duyet.mo_phong_mat_phan_hoi` = `True` (tự tắt sau một lần).
2. `nguoiduyet`: duyệt bản 1 với mã `QD17A`. Màn hình báo mất phản hồi, không hiện mã việc.
3. Tab **Tra cứu mã** → nhập `QD17A` → **Tra mã quyết định** → **Gửi lại quyết định**: vẫn là `CV17A`.
4. `vanthu` nộp bản 2; `nguoiduyet` mở bản 2, nhập `QD17A`, **Áp mã đã nhập** → bị chặn.

**Ca khác:** `phe_duyet.mo_phong_loi_tao_viec` = `True` → duyệt → "Chờ chuyển" → **Chuyển lại**. Chọn "Phòng Chưa Có Trưởng" → bị chặn duyệt.

**Hai phiên cùng gửi** (đặt lại dữ liệu, Odoo đang chạy):

```bash
MAT_KHAU='mật-khẩu-demo' python3 addons/phe_duyet_van_ban/scripts/thu_dong_thoi.py --db test_pd
```

Log có thể hiện một dòng `could not serialize access`: đó là phiên thứ hai bị chặn rồi Odoo tự chạy lại.

### Màn hình theo vai trò (mục 6 của đề)

| Tài khoản | Vai trò | Menu trong "Phê duyệt văn bản" |
|---|---|---|
| `vanthu` | Văn thư | Trang chủ, Sổ văn bản đến, Hồ sơ trình duyệt |
| `nguoiduyet` | Người duyệt | Trang chủ, Hồ sơ chờ duyệt, Theo dõi chuyển việc, Bảng điều khiển, Nhật ký AI, Lịch sử |
| `truongkehoach` | Trưởng đơn vị | Trang chủ, Nhiệm vụ được giao |
| `nhansu` | Quản lý nhân sự | Trang chủ, Thẩm quyền tiếp nhận, Người duyệt và tài khoản |

## 5. AI

- Mô hình mặc định `qwen2.5:3b-instruct` qua Ollama cục bộ (`ollama pull qwen2.5:3b-instruct`). Đổi bằng tham số `phe_duyet.ai_url`, `phe_duyet.ai_model`, `phe_duyet.ai_timeout`.
- Dữ liệu gửi đi: tối đa 12.000 ký tự nội dung công văn, năm ký, danh sách tên đơn vị. Chỉ dùng dữ liệu giả lập.
- Máy chủ kiểm tra câu nguồn có trong công văn và hạn có trong câu nguồn; không đạt thì đánh dấu **Cần kiểm tra**.
- Tắt mô hình: mất bước đề xuất việc/đơn vị/hạn/câu nguồn; người duyệt nhập tay, các bước khác giữ nguyên.
- Đo trên 30 mẫu (`data/mau_ai_30.json`, cách diễn đạt tương đương ở `data/dien_dat_tuong_duong.json`). Không dùng các mẫu này để chỉnh prompt.

```bash
venv/bin/python odoo-bin.py shell -c odoo-wsl.conf < addons/phe_duyet_van_ban/scripts/danh_gia_ai.py
```

| | Hành động | Đối tượng | Đơn vị | Hạn | Đúng cả 4 |
|---|---|---|---|---|---|
| Đối chứng (dò tên phòng + ngày cuối) | 0/30 | 0/30 | 30/30 | 15/30 | 0/30 |
| AI lịch sử (bản trước auth, 01/01/2027) | 13/30 | 23/30 | 30/30 | 26/30 | 11/30 |
| AI auth (trước lần sửa hiện tại) | 2/30 | 15/30 | 30/30 | 20/30 | 1/30 |
| AI ứng viên 20.0.2.5.0, đầu ra thô | 14/30 | 20/30 | 30/30 | 25/30 | 10/30 |
| AI ứng viên 20.0.2.5.0, sau hậu xử lý/căn cứ | 16/30 | 20/30 | 30/30 | 14/30 | 7/30 |

Lần mới đã gọi AI thật đủ 30 mẫu, không lỗi gọi. Điểm hành động sau xử lý có bước bỏ hậu tố trùng nguyên cụm đối tượng; điểm hạn sau xử lý chỉ giữ ngày có căn cứ hợp lệ. Công bố cả đầu ra thô và sau xử lý để không đánh đồng cải thiện của mô hình với hậu xử lý. **Chưa đủ độ tin cậy để nghiệm thu AI**; người duyệt phải đối chiếu và nhập/sửa tay. [Báo cáo hiện tại](docs/doi_chieu_vai_tro_va_ai_2027-01-01.md), [kết quả mới đầy đủ](docs/ket_qua_ai_cai_tien_2027-01-01.json). [Báo cáo cũ](docs/kiem_thu_2027-01-01.md) và [kết quả cũ](docs/ket_qua_ai_2027-01-01.json) được giữ làm lịch sử.

## 6. Bảng điều khiển

Đơn vị đếm: hồ sơ (phiên bản) hoặc quyết định. Kỳ lọc mặc định 30 ngày.
**Chờ chuyển** = số quyết định có trạng thái chờ chuyển (đã duyệt, chưa có mã việc), lọc theo ngày duyệt và người nhận. **Chờ duyệt** là tồn đọng hiện tại, không lọc theo ngày. Không có quyết định trong kỳ thì hiện "Chưa đủ dữ liệu".

## 7. Phân công (khớp kế hoạch)

| Người | File chính |
|---|---|
| 1 | `models/nhan_su.py`, `van_ban_den.py`, `phien_ban.py`, `lich_su.py`, `security/`, `scripts/du_lieu_mau.py` |
| 2 | `models/quyet_dinh.py`, `project_task.py`, `views/quyet_dinh.xml`, `nhiem_vu.xml`, `scripts/thu_dong_thoi.py` |
| 3 | `models/ai.py`, `bang_dieu_khien.py`, `static/src/dashboard/`, `data/mau_ai_30.json`, `scripts/danh_gia_ai.py` |

30 mẫu công văn lấy từ phần AI của Phan Văn Thành Vinh (nhánh `c/phan-cong-chia-viec`).

## Kiểm tra giao diện đăng nhập

Đã sửa lỗi khung đăng nhập co thành cột chữ trên màn hình rộng, đồng thời giữ
form thường và danh sách tài khoản đã lưu vừa màn hình điện thoại.
Kiểm tra bằng trình duyệt thật: 18 bố cục (9 kích thước × 2 trạng thái), chọn
tài khoản/quay lại danh sách và bật/tắt đèn.

```bash
python addons/phe_duyet_van_ban/scripts/kiem_tra_giao_dien.py --url http://127.0.0.1:8069/web/login
```

Cần có `agent-browser` và trình duyệt cài sẵn. Script không đăng nhập, không đổi
dữ liệu trong cơ sở dữ liệu. [Nguyên nhân, kết quả và cách chạy lại](docs/sua_loi_dang_nhap_2027-01-01.md).
Sau khi cập nhật CSS, khởi động lại Odoo; nếu tab cũ còn giao diện lỗi, nhấn **Ctrl+F5**.
