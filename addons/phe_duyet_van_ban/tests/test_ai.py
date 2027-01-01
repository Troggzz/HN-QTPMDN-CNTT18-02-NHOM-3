"""Hồi quy phân tách trên ví dụ tự tạo, không đọc bộ 30 mẫu đánh giá."""
import json
from unittest.mock import patch

from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestAiTachTruong(TransactionCase):
    def setUp(self):
        super().setUp()
        self.ai = self.env["phe_duyet.ai"]
        self.text = "Tổ Lưu trữ số hóa hồ sơ địa chính, chuyển kết quả cho Văn phòng."
        self.data = dict(hanh_dong="số hóa", doi_tuong="hồ sơ địa chính",
                         don_vi="Tổ Lưu trữ", han=None, cau_nguon=self.text)

    def extract(self, **overrides):
        raw = json.dumps(dict(self.data, **overrides), ensure_ascii=False)
        with patch.object(type(self.ai), "_goi_mo_hinh", return_value=raw):
            return self.ai.trich_xuat(self.text, 2028, ["Tổ Lưu trữ", "Văn phòng"])

    def test_tach_hau_to_doi_tuong_va_giu_nguyen_ket_qua_goc(self):
        result = self.extract(hanh_dong="Số   hóa HỒ SƠ địa chính")
        self.assertEqual(result["hanh_dong"], "Số hóa")
        self.assertEqual(result["doi_tuong"], "hồ sơ địa chính")
        self.assertEqual(json.loads(result["goc"])["hanh_dong"], "Số   hóa HỒ SƠ địa chính")

    def test_khong_cat_chuoi_con_ben_trong_tu(self):
        self.assertEqual(self.extract(hanh_dong="kiểm tra thôngbáo", doi_tuong="báo")["hanh_dong"],
                         "kiểm tra thôngbáo")

    def test_khong_xoa_het_hanh_dong_khi_hai_truong_giong_nhau(self):
        self.assertEqual(self.extract(hanh_dong="kiểm định", doi_tuong="kiểm định")["hanh_dong"],
                         "kiểm định")

    def test_khong_tu_doan_lai_doi_tuong_la_don_vi(self):
        result = self.extract(doi_tuong="Tổ Lưu trữ")
        self.assertEqual(result["doi_tuong"], "Tổ Lưu trữ")
        _, warnings = self.ai.kiem_tra_can_cu(self.text, result, 2028)
        self.assertTrue(any("đơn vị" in w for w in warnings))

    def test_canh_bao_ca_noi_nhan_khac_don_vi_duoc_giao(self):
        self.env["don_vi"].create({"ma_don_vi": "QA_AI_NHAN", "ten_don_vi": "Văn phòng"})
        result = self.extract(doi_tuong="Văn phòng")
        _, warnings = self.ai.kiem_tra_can_cu(self.text, result, 2028)
        self.assertTrue(any("nơi nhận" in w for w in warnings))

    def test_khong_co_han_van_giu_hanh_dong_va_doi_tuong(self):
        result = self.extract()
        deadline, warnings = self.ai.kiem_tra_can_cu(self.text, result, 2028)
        self.assertFalse(deadline)
        self.assertFalse(warnings)
        self.assertEqual(result["hanh_dong"], "số hóa")
        self.assertEqual(result["doi_tuong"], "hồ sơ địa chính")

    def test_tu_choi_sai_kieu_thay_vi_bien_thanh_chuoi(self):
        for overrides in ({"doi_tuong": ["hồ sơ"]}, {"hanh_dong": None}, {"han": 20281108}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                self.extract(**overrides)
