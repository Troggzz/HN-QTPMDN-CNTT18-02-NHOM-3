import base64
from datetime import date

from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestVbDen(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.van_thu = cls._tao_user("vb_van_thu_test", "vb_den.group_vb_van_thu")
        cls.nguoi_duyet = cls._tao_user("vb_nguoi_duyet_test", "vb_den.group_vb_nguoi_duyet")
        cls.truong = cls._tao_user("vb_truong_test", "vb_den.group_vb_truong_don_vi")
        cls.ngoai = cls._tao_user("vb_ngoai_test", "base.group_user")

        cls.department = cls.env["hr.department"].create({"name": "Phòng Kế hoạch Test"})
        cls.manager_employee = cls.env["hr.employee"].create(
            {
                "name": "Trưởng Phòng Kế hoạch Test",
                "user_id": cls.truong.id,
                "department_id": cls.department.id,
            }
        )
        cls.department.manager_id = cls.manager_employee

    @classmethod
    def _tao_user(cls, login, group_xmlid):
        group = cls.env.ref(group_xmlid)
        return cls.env["res.users"].create(
            {
                "name": login,
                "login": login,
                "group_ids": [(6, 0, [group.id])],
            }
        )

    def _tao_ban_cho_duyet(self, so_hieu="VB17", noi_dung=None, han=date(2026, 3, 15)):
        document = self.env["vb.den"].with_user(self.van_thu).create(
            {
                "so_hieu": so_hieu,
                "co_quan": "UBND Test",
                "nam": 2026,
                "ngay_ky": date(2026, 3, 5),
                "ngay_nhan": date(2026, 3, 6),
            }
        )
        version = self.env["vb.den.version"].with_user(self.van_thu).create(
            {
                "van_ban_id": document.id,
                "tep": base64.b64encode(b"%PDF-1.4 test").decode(),
                "tep_ten": f"{so_hieu}.pdf",
                "noi_dung": noi_dung
                or "Ký ngày 05/03/2026. Phòng Kế hoạch nộp báo cáo chậm nhất ngày 15/03/2026. Họp ngày 20/03/2026.",
            }
        )
        version.with_user(self.van_thu).action_trinh_duyet()
        version.with_user(self.nguoi_duyet).write(
            {
                "viec": "nộp báo cáo",
                "don_vi_id": self.department.id,
                "han": han,
            }
        )
        return document, version

    def test_tra_lai_gui_ban_moi_duyet_dung_mot_task(self):
        document, version1 = self._tao_ban_cho_duyet("VB17")
        version1.with_user(self.nguoi_duyet).write({"ly_do_tra": "Thiếu căn cứ hạn"})
        version1.with_user(self.nguoi_duyet).action_tra_lai()
        self.assertEqual(version1.state, "tra_lai")
        self.assertFalse(self.env["project.task"].search([("vb_version_id", "=", version1.id)]))

        action = document.with_user(self.van_thu).action_tao_phien_ban_moi()
        version2 = self.env["vb.den.version"].browse(action["res_id"])
        self.assertEqual(version2.so_ban, 2)
        version2.with_user(self.van_thu).write(
            {
                "tep": base64.b64encode(b"%PDF-1.4 ban 2").decode(),
                "tep_ten": "VB17-ban2.pdf",
                "noi_dung": "Phòng Kế hoạch nộp báo cáo chậm nhất ngày 15/03/2026.",
            }
        )
        version2.with_user(self.van_thu).action_trinh_duyet()
        version2.with_user(self.nguoi_duyet).write(
            {"viec": "nộp báo cáo", "don_vi_id": self.department.id, "han": date(2026, 3, 15)}
        )
        result = version2.with_user(self.nguoi_duyet).action_duyet("QD17A")
        self.assertEqual(result["ma_cong_viec"], "CV17A")
        self.assertEqual(result["trang_thai"], "da_giao")

        task = self.env["project.task"].browse(result["task_id"])
        self.assertEqual(task.vb_version_id, version2)
        han_task = task.date_deadline.date() if hasattr(task.date_deadline, 'date') else task.date_deadline
        self.assertEqual(han_task, date(2026, 3, 15))
        self.assertEqual(task.user_ids, self.truong)

        # Gửi lại cùng mã trả đúng task cũ, không tạo task thứ hai.
        result2 = version2.with_user(self.nguoi_duyet).action_gui_lai_quyet_dinh("QD17A")
        self.assertEqual(result2["task_id"], task.id)
        self.assertEqual(
            self.env["project.task"].search_count([("vb_ma_quyet_dinh", "=", "QD17A")]), 1
        )

    def test_thieu_truong_don_vi_thi_chan_duyet(self):
        department_no_manager = self.env["hr.department"].create({"name": "Phòng Chưa Có Trưởng"})
        _document, version = self._tao_ban_cho_duyet("VB18")
        version.with_user(self.nguoi_duyet).write({"don_vi_id": department_no_manager.id})
        with self.assertRaises(UserError):
            version.with_user(self.nguoi_duyet).action_duyet("QD18A")
        self.assertEqual(version.state, "cho_duyet")

    def test_khong_co_han_thi_de_trong(self):
        _document, version = self._tao_ban_cho_duyet(
            "VB19",
            noi_dung="Ký ngày 05/03/2026. Phòng Kế hoạch nộp báo cáo. Họp ngày 20/03/2026.",
            han=False,
        )
        self.assertEqual(version.han_hien_thi, "chưa có hạn")
        result = version.with_user(self.nguoi_duyet).action_duyet("QD19A")
        task = self.env["project.task"].browse(result["task_id"])
        self.assertFalse(task.date_deadline)

    def test_nguoi_khong_quyen_khong_doc_duoc_tep(self):
        _document, version = self._tao_ban_cho_duyet("VB20")
        with self.assertRaises(AccessError):
            version.with_user(self.ngoai).read(["tep"])
        attachment = self.env["ir.attachment"].sudo().search(
            [
                ("res_model", "=", "vb.den.version"),
                ("res_id", "=", version.id),
                ("res_field", "=", "tep"),
            ],
            limit=1,
        )
        if attachment:
            with self.assertRaises(AccessError):
                attachment.with_user(self.ngoai).read(["name"])

    def test_loi_tao_task_thi_cho_chuyen_va_chuyen_lai_mot_task(self):
        params = self.env["ir.config_parameter"].sudo()
        params.set_bool("vb_den.simulate_task_error", True)
        _document, version = self._tao_ban_cho_duyet("VB21")
        result = version.with_user(self.nguoi_duyet).action_duyet("QD21A")
        self.assertEqual(result["trang_thai"], "cho_chuyen")
        self.assertFalse(result["task_id"])

        decision = self.env["vb.quyet.dinh"].search([("ma", "=", "QD21A")], limit=1)
        decision.with_user(self.nguoi_duyet).action_chuyen_lai()
        decision.invalidate_recordset()
        self.assertEqual(decision.state, "da_giao")
        self.assertEqual(decision.ma_cong_viec, "CV21A")
        self.assertEqual(
            self.env["project.task"].search_count([("vb_ma_quyet_dinh", "=", "QD21A")]), 1
        )

    def test_mat_phan_hoi_tra_ma_va_quyet_dinh_cu_khong_ap_ban_2(self):
        params = self.env["ir.config_parameter"].sudo()
        params.set_bool("vb_den.simulate_lost_response", True)
        document, version1 = self._tao_ban_cho_duyet("VB22")
        lost = version1.with_user(self.nguoi_duyet).action_duyet("QD22A")
        self.assertEqual(lost["trang_thai"], "mat_phan_hoi_mo_phong")
        self.assertFalse(lost["ma_cong_viec"])

        lookup = version1.with_user(self.nguoi_duyet).action_tra_cuu_ma("QD22A")
        self.assertEqual(lookup["ma_cong_viec"], "CV22A")
        retry = version1.with_user(self.nguoi_duyet).action_gui_lai_quyet_dinh("QD22A")
        self.assertEqual(retry["task_id"], lookup["task_id"])

        action = document.with_user(self.van_thu).action_tao_phien_ban_moi()
        version2 = self.env["vb.den.version"].browse(action["res_id"])
        with self.assertRaises(UserError):
            version2.with_user(self.nguoi_duyet).action_ap_quyet_dinh_cu("QD22A")

    def test_kiem_tra_ket_qua_ai_khong_lay_ngay_hop_lam_han(self):
        _document, version = self._tao_ban_cho_duyet("VB23", han=False)
        text = "Ký ngày 05/03/2026. Phòng Kế hoạch nộp báo cáo. Họp ngày 20/03/2026."
        result = {
            "viec": "nộp báo cáo",
            "don_vi": "Phòng Kế hoạch Test",
            "han": None,
            "cau_nguon": "Phòng Kế hoạch nộp báo cáo.",
        }
        viec, _don_vi_text, department, han, _cau = version._kiem_tra_ket_qua_ai(
            text, result, self.department
        )
        self.assertEqual(viec, "nộp báo cáo")
        self.assertEqual(department, self.department)
        self.assertFalse(han)

        bad_result = dict(result, han="2026-03-20")
        with self.assertRaises(UserError):
            version._kiem_tra_ket_qua_ai(text, bad_result, self.department)

    def test_bang_dieu_khien_va_qua_han(self):
        _document, version = self._tao_ban_cho_duyet("VB24", han=date(2020, 1, 1))
        version.with_user(self.nguoi_duyet).action_duyet("QD24A")
        for user in (self.van_thu, self.nguoi_duyet, self.truong):
            data = self.env["vb.dashboard"].with_user(user).lay_du_lieu()
            self.assertEqual(data["so_lieu"]["da_giao"], 1)
            self.assertEqual(data["so_lieu"]["qua_han"], 1)
