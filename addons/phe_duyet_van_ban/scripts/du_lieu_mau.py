"""Đặt lại và nạp dữ liệu mẫu VB17. Chạy bằng odoo shell (CHỈ trên cơ sở dữ liệu demo):

    MAT_KHAU='mật-khẩu-demo' ./odoo-bin.py shell -c odoo-wsl.conf < addons/phe_duyet_van_ban/scripts/du_lieu_mau.py

Thứ tự nạp: tài khoản -> nhân viên -> đơn vị -> văn bản VB17 -> bản 1 (chờ duyệt).
Chạy lại lệnh này trước mỗi ca. MAT_KHAU chỉ bắt buộc khi tài khoản chưa có.
"""
import os
from datetime import date

GOC = "phe_duyet_van_ban."
mat_khau = os.environ.get("MAT_KHAU")


def tai_khoan(login, ten, nhom):
    user = env["res.users"].search([("login", "=", login)])
    if not user:
        if not mat_khau:
            raise SystemExit("Đặt biến MAT_KHAU để tạo tài khoản demo.")
        user = env["res.users"].create({"name": ten, "login": login, "password": mat_khau})
    elif mat_khau:
        user.password = mat_khau
    user.write({"group_ids": [(4, env.ref(GOC + nhom).id)], "tz": "Asia/Ho_Chi_Minh"})
    return user


van_thu = tai_khoan("vanthu", "Văn thư", "group_van_thu")
nguoi_duyet = tai_khoan("nguoiduyet", "Người duyệt", "group_nguoi_duyet")
tai_khoan("nhansu", "Quản lý nhân sự", "group_quan_ly_nhan_su")
truong = tai_khoan("truongkehoach", "Trưởng Kế hoạch", "group_truong_don_vi")

nhan_vien = env["nhan_vien"].search([("user_id", "=", truong.id)]) or env["nhan_vien"].create({
    "ma_dinh_danh": "truongkh", "ho_ten_dem": "Trưởng Phòng", "ten": "Kế Hoạch",
    "ngay_sinh": date(1985, 1, 1), "user_id": truong.id})
env.ref(GOC + "don_vi_ke_hoach").truong_don_vi_id = nhan_vien
if not env["nhan_vien"].search([("user_id", "=", nguoi_duyet.id)]):
    env["nhan_vien"].create({"ma_dinh_danh": "nguoiduyet", "ho_ten_dem": "Người", "ten": "Duyệt",
                             "ngay_sinh": date(1980, 1, 1), "user_id": nguoi_duyet.id})
if not env["don_vi"].search([("ma_don_vi", "=", "CT")]):
    env["don_vi"].create({"ma_don_vi": "CT", "ten_don_vi": "Phòng Chưa Có Trưởng"})

# Đặt lại VB17: nhiệm vụ -> quyết định -> lịch sử -> phiên bản (nhật ký AI xóa theo) -> văn bản.
cu = env["van_ban_den"].search([("so_hieu_van_ban", "=", "VB17")])
ban = cu.phien_ban_ids
quyet_dinh = ban.quyet_dinh_ids
env["project.task"].search([("quyet_dinh_id", "in", quyet_dinh.ids)]).unlink()
quyet_dinh.unlink()
env["phe_duyet.lich_su"].search([("van_ban_id", "in", cu.ids)]).unlink()
ban.unlink()
cu.unlink()
for co in ("mo_phong_mat_phan_hoi", "mo_phong_loi_tao_viec"):
    env["ir.config_parameter"].sudo().set_bool("phe_duyet." + co, False)

van_ban = env["van_ban_den"].with_user(van_thu).create({
    "so_van_ban_den": "17", "ten_van_ban": "Yêu cầu nộp báo cáo", "so_hieu_van_ban": "VB17",
    "noi_gui_den": "Ban Giám hiệu", "nam": 2026, "ngay_ky": date(2026, 3, 5),
    "ngay_nhan": date(2026, 3, 6)})
ban_1 = env["phe_duyet.phien_ban"].with_user(van_thu).create({
    "van_ban_id": van_ban.id,
    "noi_dung": "Ký ngày 05/03/2026. Phòng Kế hoạch nộp báo cáo chậm nhất ngày 15/03/2026. "
                "Họp ngày 20/03/2026."})
ban_1.with_user(van_thu).action_trinh_duyet()
env.cr.commit()
print(f"Đã nạp VB17, bản 1 chờ duyệt (id {ban_1.id}).")
