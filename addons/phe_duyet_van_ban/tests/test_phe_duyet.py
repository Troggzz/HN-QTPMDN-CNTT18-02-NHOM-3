import json
from datetime import date
from unittest.mock import patch

from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged
from odoo.tools import BinaryBytes, file_open, mute_logger

NOI_DUNG = ("Ký ngày 05/03/2026. Phòng Kế hoạch nộp báo cáo chậm nhất ngày 15/03/2026. "
            "Họp ngày 20/03/2026.")
CAU = "Phòng Kế hoạch nộp báo cáo chậm nhất ngày 15/03/2026."


@tagged("post_install", "-at_install")
class TestPheDuyet(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.van_thu = cls._user("pd_vt", "phe_duyet_van_ban.group_van_thu")
        cls.duyet = cls._user("pd_nd", "phe_duyet_van_ban.group_nguoi_duyet")
        cls.truong = cls._user("pd_tr", "phe_duyet_van_ban.group_truong_don_vi")
        cls.ngoai = cls._user("pd_ngoai", "base.group_user")
        nhan_vien = cls.env["nhan_vien"].create({
            "ma_dinh_danh": "truongtest", "ho_ten_dem": "Trần Văn", "ten": "Trưởng",
            "ngay_sinh": date(1980, 1, 1), "user_id": cls.truong.id})
        cls.don_vi = cls.env["don_vi"].create({
            "ma_don_vi": "KHT", "ten_don_vi": "Phòng Kiểm Thử",
            "truong_don_vi_id": nhan_vien.id})

    @classmethod
    def _user(cls, login, group):
        return cls.env["res.users"].create(
            {"name": login, "login": login, "group_ids": [(6, 0, [cls.env.ref(group).id])]})

    def _van_ban(self, so_hieu):
        return self.env["van_ban_den"].with_user(self.van_thu).create({
            "so_van_ban_den": "1", "ten_van_ban": "Công văn thử", "so_hieu_van_ban": so_hieu,
            "noi_gui_den": "UBND Test", "nam": 2026, "ngay_ky": date(2026, 3, 5)})

    def _nop(self, van_ban, noi_dung=NOI_DUNG):
        action = van_ban.with_user(self.van_thu).action_tao_phien_ban()
        ban = self.env["phe_duyet.phien_ban"].browse(action["res_id"])
        ban.with_user(self.van_thu).write({"noi_dung": noi_dung})
        ban.with_user(self.van_thu).action_trinh_duyet()
        return ban.with_user(self.duyet)

    def _san_sang(self, so_hieu, han=date(2026, 3, 15)):
        ban = self._nop(self._van_ban(so_hieu))
        ban.write({"cong_viec": "nộp báo cáo", "don_vi_id": self.don_vi.id, "han": han})
        return ban

    def _so_viec(self, ma_qd):
        return self.env["project.task"].search_count([("quyet_dinh_id.ma_qd", "=", ma_qd)])

    def test_tra_lai_roi_duyet_ban_2(self):
        van_ban = self._van_ban("VB17")
        ban1 = self._nop(van_ban)
        ban1.write({"ly_do_tra": "Thiếu phụ lục"})
        ban1.action_tra_lai()
        self.assertFalse(self.env["project.task"].search([("quyet_dinh_id.phien_ban_id", "=", ban1.id)]))
        ban2 = self._nop(van_ban)
        self.assertEqual(ban2.so_ban, 2)
        ban2.write({"cong_viec": "nộp báo cáo", "don_vi_id": self.don_vi.id, "han": date(2026, 3, 15)})
        result = ban2.action_duyet("QD17")
        self.assertEqual((result["ma_viec"], result["trang_thai"]), ("CV17", "da_giao"))
        task = self.env["project.task"].browse(result["task_id"])
        self.assertEqual(task.user_ids, self.truong)
        self.assertEqual(task.date_deadline.date(), date(2026, 3, 15))
        self.assertEqual(task.phien_ban_id, ban2)
        self.assertEqual(ban2.action_gui_lai("QD17")["task_id"], task.id)
        self.assertEqual(self._so_viec("QD17"), 1)
        # Trưởng đơn vị mở được đúng bản đã duyệt, không thấy bản bị trả.
        self.assertTrue(ban2.with_user(self.truong).read(["noi_dung"]))
        with self.assertRaises(AccessError):
            ban1.with_user(self.truong).read(["noi_dung"])

    def test_chan_trung_van_ban(self):
        self._van_ban("VB18")
        with self.assertRaises(Exception), mute_logger("odoo.sql_db"):
            self._van_ban("  vb18 ")

    def test_nguoi_thuong_chi_doc(self):
        van_ban = self._van_ban("VB19")
        with self.assertRaises(AccessError):
            van_ban.with_user(self.ngoai).write({"ten_van_ban": "x"})
        with self.assertRaises(AccessError):
            self.don_vi.with_user(self.ngoai).write({"ten_don_vi": "x"})

    def test_khong_quyen_khong_mo_duoc_tep(self):
        action = self._van_ban("VB20").with_user(self.van_thu).action_tao_phien_ban()
        ban = self.env["phe_duyet.phien_ban"].browse(action["res_id"])
        ban.with_user(self.van_thu).write({"tep": "JVBERi0xLjQ=", "tep_ten": "a.pdf"})
        with self.assertRaises(AccessError):
            ban.with_user(self.ngoai).read(["tep"])
        tep = self.env["ir.attachment"].sudo().search(
            [("res_model", "=", ban._name), ("res_id", "=", ban.id), ("res_field", "=", "tep")])
        with self.assertRaises(AccessError):
            tep.with_user(self.ngoai).read(["name"])

    def test_khong_tu_doi_trang_thai(self):
        ban = self._san_sang("VB21")
        with self.assertRaises(AccessError):
            ban.write({"trang_thai": "da_duyet"})
        with self.assertRaises(AccessError):
            ban.with_context(vb_internal=True).write({"trang_thai": "da_duyet"})

    def test_thieu_truong_thi_chan(self):
        ban = self._san_sang("VB22")
        trong = self.env["don_vi"].create({"ma_don_vi": "X", "ten_don_vi": "Phòng Trống"})
        self.assertEqual(trong.tinh_trang_nhan, "thieu_truong")
        ban.write({"don_vi_id": trong.id})
        with self.assertRaises(UserError):
            ban.action_duyet("QD22")
        self.assertEqual(ban.trang_thai, "cho_duyet")

    def test_khong_han(self):
        ban = self._san_sang("VB23", han=False)
        task = self.env["project.task"].browse(ban.action_duyet("QD23")["task_id"])
        self.assertFalse(task.date_deadline)
        self.assertEqual(ban.han_hien_thi, "chưa có hạn")

    def test_loi_tao_viec_roi_chuyen_lai(self):
        self.env["ir.config_parameter"].sudo().set_bool("phe_duyet.mo_phong_loi_tao_viec", True)
        result = self._san_sang("VB24").action_duyet("QD24")
        self.assertEqual(result["trang_thai"], "cho_chuyen")
        self.assertEqual(self._so_viec("QD24"), 0)
        quyet_dinh = self.env["phe_duyet.quyet_dinh"].search([("ma_qd", "=", "QD24")])
        quyet_dinh.with_user(self.duyet).action_chuyen_lai()
        quyet_dinh.with_user(self.duyet).action_chuyen_lai()
        self.assertEqual(quyet_dinh.ma_viec, "CV24")
        self.assertEqual(self._so_viec("QD24"), 1)

    def test_mat_phan_hoi_va_quyet_dinh_cu(self):
        self.env["ir.config_parameter"].sudo().set_bool("phe_duyet.mo_phong_mat_phan_hoi", True)
        ban1 = self._san_sang("VB25")
        self.assertEqual(ban1.action_duyet("QD17A")["trang_thai"], "mat_phan_hoi")
        cu = ban1.action_tra_cuu_ma("QD17A")
        self.assertEqual(cu["ma_viec"], "CV17A")
        self.assertEqual(ban1.action_gui_lai("QD17A")["task_id"], cu["task_id"])
        ban2 = self._nop(ban1.sudo().van_ban_id)
        with self.assertRaises(UserError):
            ban2.action_gui_lai("QD17A")
        with self.assertRaises(UserError):
            ban2.action_duyet("QD17A")

    def _chay_ai(self, ban, **thay):
        tra_loi = dict({"hanh_dong": "nộp", "doi_tuong": "báo cáo", "don_vi": "Phòng Kiểm Thử",
                        "han": "2026-03-15", "cau_nguon": CAU}, **thay)
        Ai = type(self.env["phe_duyet.ai"])
        with patch.object(Ai, "_goi_mo_hinh", lambda self, prompt: json.dumps(tra_loi)):
            ban.action_chay_ai()

    def test_ai_chap_nhan_sua_va_nhat_ky(self):
        ban = self._nop(self._van_ban("VB26"))
        self._chay_ai(ban)
        self.assertEqual(ban.ai_trang_thai, "goi_y")
        self.assertFalse(ban.cong_viec)
        ban.action_chap_nhan_ai()
        self.assertEqual((ban.cong_viec, ban.don_vi_id, ban.han),
                         ("nộp báo cáo", self.don_vi, date(2026, 3, 15)))
        ban.write({"cong_viec": "nộp báo cáo quý"})
        ban.action_duyet("QD26")
        log = ban.ai_log_ids[0]
        self.assertEqual(log.trang_thai, "sua")
        self.assertIn("nộp báo cáo quý", log.quyet_dinh_cuoi)
        self.assertEqual(log.nguoi_xac_nhan_id, self.duyet)
        self.assertTrue(log.dau_vao and log.ket_qua_goc)

    def test_ai_lay_ngay_hop_thi_de_trong_han(self):
        ban = self._nop(self._van_ban("VB27"))
        self._chay_ai(ban, han="2026-03-20")
        self.assertEqual(ban.ai_trang_thai, "can_kiem_tra")
        self.assertFalse(ban.ai_han)

    def test_ai_loi_thi_nhap_tay(self):
        ban = self._nop(self._van_ban("VB28"))
        Ai = type(self.env["phe_duyet.ai"])
        with patch.object(Ai, "_goi_mo_hinh", side_effect=OSError("tắt máy chủ AI")):
            ban.action_chay_ai()
        self.assertEqual(ban.ai_trang_thai, "loi")
        self.assertEqual(ban.noi_dung, NOI_DUNG)
        ban.write({"cong_viec": "nộp báo cáo", "don_vi_id": self.don_vi.id})
        self.assertEqual(ban.action_duyet("QD28")["trang_thai"], "da_giao")

    def test_quan_ly_nhan_su_gan_tham_quyen(self):
        nhan_su = self._user("pd_ns", "phe_duyet_van_ban.group_quan_ly_nhan_su")
        user = self._user("pd_moi", "base.group_user")
        nhan_vien = self.env["nhan_vien"].with_user(nhan_su).create({
            "ma_dinh_danh": "moi01", "ho_ten_dem": "Lê Văn", "ten": "Mới",
            "ngay_sinh": date(1990, 1, 1), "user_id": user.id})
        don_vi = self.env["don_vi"].with_user(nhan_su).create({"ma_don_vi": "M", "ten_don_vi": "Phòng Mới"})
        don_vi.truong_don_vi_id = nhan_vien
        self.assertTrue(user.has_group("phe_duyet_van_ban.group_truong_don_vi"))
        nhan_vien.la_nguoi_duyet = True
        self.assertTrue(user.has_group("phe_duyet_van_ban.group_nguoi_duyet"))
        nhan_vien.la_nguoi_duyet = False
        self.assertFalse(user.has_group("phe_duyet_van_ban.group_nguoi_duyet"))
        with self.assertRaises(UserError):
            self.env["nhan_vien"].with_user(nhan_su).create({
                "ma_dinh_danh": "vt01", "ho_ten_dem": "Văn", "ten": "Thư", "ngay_sinh": date(1990, 1, 1),
                "user_id": self.van_thu.id}).la_nguoi_duyet = True
        with self.assertRaises(AccessError):
            nhan_vien.with_user(self.van_thu).write({"ten": "x"})

    def test_trang_chu_theo_vai_tro(self):
        self._san_sang("VB-TC").action_duyet("QD-TC")
        nhan_su = self._user("pd_ns2", "phe_duyet_van_ban.group_quan_ly_nhan_su")
        for user, ma in ((self.van_thu, "van_thu"), (self.duyet, "nguoi_duyet"),
                         (self.truong, "truong_don_vi"), (nhan_su, "nhan_su")):
            data = self.env["phe_duyet.trang_chu"].with_user(user).lay_du_lieu()
            self.assertEqual([v["ma"] for v in data["vai_tro"]], [ma])
        self.assertFalse(self.env["phe_duyet.trang_chu"].with_user(self.ngoai).lay_du_lieu()["vai_tro"])

    def test_pdf_mau_co_lop_chu(self):
        van_ban = self._van_ban("VB-PDF")
        action = van_ban.with_user(self.van_thu).action_tao_phien_ban()
        ban = self.env["phe_duyet.phien_ban"].browse(action["res_id"]).with_user(self.van_thu)
        with file_open("phe_duyet_van_ban/data/mau_pdf/VB17_ban_1.pdf", "rb") as tep:
            ban.write({"tep": BinaryBytes(tep.read()), "tep_ten": "VB17.pdf"})
        ban.action_doc_pdf()
        self.assertIn("Phòng Kế hoạch", ban.noi_dung)
        self.assertIn("15/03/2026", ban.noi_dung)

    def test_bang_dieu_khien(self):
        self._san_sang("VB29", han=date(2020, 1, 1)).action_duyet("QD29")
        for user in (self.van_thu, self.duyet, self.truong):
            data = self.env["phe_duyet.bang_dieu_khien"].with_user(user).lay_du_lieu()
            self.assertEqual(data["so_lieu"]["da_giao"], 1)
            self.assertEqual(data["so_lieu"]["qua_han"], 1)

    def test_ai_khong_tin_cau_nguon_bia(self):
        ai = self.env["phe_duyet.ai"]
        text = "Phòng Kho vận đóng gói hàng trước ngày 19/08/2028."
        result = {"hanh_dong": "đóng gói", "doi_tuong": "hàng", "don_vi": "Phòng Kho vận",
                  "han": "2028-08-20", "cau_nguon": "Phòng Kho vận đóng gói hàng trước ngày 20/08/2028."}
        han, warnings = ai.kiem_tra_can_cu(text, result, 2028)
        self.assertFalse(han)
        self.assertTrue(warnings)

    def test_ai_ngay_su_kien_khong_phai_han(self):
        ai = self.env["phe_duyet.ai"]
        for text in ("Phòng Kho vận chuẩn bị hồ sơ cho cuộc họp ngày 19/08/2028.",
                     "Phòng Kho vận kiểm kê hàng. Ngày nhận 19/08/2028."):
            result = {"hanh_dong": "chuẩn bị", "doi_tuong": "hồ sơ", "don_vi": "Phòng Kho vận",
                      "han": "2028-08-19", "cau_nguon": text}
            with self.subTest(text=text):
                han, warnings = ai.kiem_tra_can_cu(text, result, 2028)
                self.assertFalse(han)
                self.assertTrue(warnings)

    def test_ai_khong_nhan_nam_khac_trong_cau(self):
        text = "Phòng Kho vận bàn giao thiết bị trước ngày 19/08/2028."
        result = {"hanh_dong": "bàn giao", "doi_tuong": "thiết bị", "don_vi": "Phòng Kho vận",
                  "han": "2029-08-19", "cau_nguon": text}
        han, warnings = self.env["phe_duyet.ai"].kiem_tra_can_cu(text, result, 2028)
        self.assertFalse(han)
        self.assertTrue(warnings)

    def test_ai_chi_mot_cau_va_khong_giu_goi_y_cu_khi_loi(self):
        ban = self._nop(self._van_ban("VB-AI-CU"))
        self._chay_ai(ban, cau_nguon=NOI_DUNG)
        self.assertNotEqual(ban.ai_trang_thai, "goi_y")
        Ai = type(self.env["phe_duyet.ai"])
        with patch.object(Ai, "_goi_mo_hinh", side_effect=OSError("offline")):
            ban.action_chay_ai()
        self.assertFalse(ban.ai_han)
        self.assertFalse(ban.ai_cong_viec)
        self.assertFalse(ban.ai_cau_nguon)

    def test_chan_truong_da_khoa_tai_khoan(self):
        ban = self._san_sang("VB-LOCKED")
        self.truong.active = False
        self.assertNotEqual(self.don_vi.tinh_trang_nhan, "san_sang")
        with self.assertRaises(UserError):
            ban.action_duyet("QD-LOCKED")
        self.assertEqual(self._so_viec("QD-LOCKED"), 0)

    def test_nguoi_lap_khong_duoc_tu_duyet_khi_trung_vai_tro(self):
        ban = self._san_sang("VB-SELF")
        self.van_thu.write({"group_ids": [(4, self.env.ref("phe_duyet_van_ban.group_nguoi_duyet").id)]})
        with self.assertRaises(AccessError):
            ban.with_user(self.van_thu).action_duyet("QD-SELF")

    def test_nguoi_nhan_cu_van_mo_duoc_ban_da_giao(self):
        ban = self._san_sang("VB-SNAPSHOT")
        ban.action_duyet("QD-SNAPSHOT")
        self.don_vi.truong_don_vi_id = False
        self.assertTrue(ban.with_user(self.truong).read(["noi_dung"]))

    def test_bang_dieu_khien_cho_chuyen_va_drilldown(self):
        ban = self._san_sang("VB-DASH")
        params = self.env["ir.config_parameter"].sudo()
        params.set_bool("phe_duyet.mo_phong_loi_tao_viec", True)
        ban.action_duyet("QD-DASH")
        dash = self.env["phe_duyet.bang_dieu_khien"].with_user(self.duyet)
        for expected in (1, 0):
            data = dash.lay_du_lieu(nguoi_phu_trach_id=self.truong.id)
            self.assertEqual(data["so_lieu"]["cho_chuyen"], expected)
            ids = self.env["phe_duyet.quyet_dinh"].with_user(self.duyet).search(data["domains"]["cho_chuyen"])
            self.assertEqual(len(ids), expected)
            if expected:
                ban.action_gui_lai("QD-DASH")

    def test_ai_khong_ghep_lap_doi_tuong_vao_ten_viec(self):
        ban = self._nop(self._van_ban("VB-AI-TRUNG"))
        self._chay_ai(ban, hanh_dong="nộp báo cáo", doi_tuong="báo cáo")
        self.assertEqual(ban.ai_cong_viec, "nộp báo cáo")

    def test_ai_doi_tuong_trung_don_vi_phai_canh_bao(self):
        ban = self._nop(self._van_ban("VB-AI-DV"))
        self._chay_ai(ban, doi_tuong="Phòng Kiểm Thử")
        self.assertEqual(ban.ai_trang_thai, "can_kiem_tra")

    def test_ai_ten_viec_khong_lap_khi_khac_hoa_va_khoang_trang(self):
        ban = self._nop(self._van_ban("VB-AI-SPACE"))
        self._chay_ai(ban, hanh_dong="Nộp  Báo Cáo", doi_tuong="báo   cáo")
        self.assertEqual(ban.ai_cong_viec, "Nộp Báo Cáo")
        self.assertEqual(ban.ai_trang_thai, "goi_y")

    def test_ai_doi_tuong_lan_don_vi_phai_ghi_canh_bao_va_nhat_ky(self):
        ban = self._nop(self._van_ban("VB-AI-LAN-DV"))
        self._chay_ai(ban, doi_tuong="báo cáo của PHÒNG  KIỂM THỬ")
        self.assertEqual(ban.ai_trang_thai, "can_kiem_tra")
        self.assertIn("đơn vị", ban.ai_canh_bao)
        self.assertEqual(ban.ai_log_ids[:1].trang_thai, "can_kiem_tra")
        self.assertFalse(ban.cong_viec)  # Vẫn phải do người duyệt xác nhận.

    def test_ai_khong_xoa_doi_tuong_chi_trung_mot_phan_tu(self):
        ban = self._nop(self._van_ban("VB-AI-RANH-GIOI"))
        self._chay_ai(ban, hanh_dong="kiểm tra siêu báo", doi_tuong="báo")
        self.assertEqual(ban.ai_cong_viec, "kiểm tra siêu báo")
        self._chay_ai(ban, hanh_dong="kiểm tra thôngbáo", doi_tuong="báo")
        self.assertEqual(ban.ai_cong_viec, "kiểm tra thôngbáo báo")
