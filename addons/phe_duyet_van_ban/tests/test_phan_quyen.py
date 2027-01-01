"""Runtime checks for authorization candidate; must run on an isolated Odoo DB."""
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestPhanQuyen(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.roles = {}
        for role in ('van_thu', 'nguoi_duyet', 'truong_don_vi', 'quan_ly_nhan_su'):
            cls.roles[role] = cls.env['res.users'].create({
                'login': 'auth17_' + role, 'name': role,
                'group_ids': [(6, 0, [cls.env.ref('phe_duyet_van_ban.group_' + role).id])],
            })
        cls.roles['ngoai'] = cls.env['res.users'].create({
            'login': 'auth17_ngoai', 'name': 'Không có vai trò đề tài',
            'group_ids': [(6, 0, [cls.env.ref('base.group_user').id])],
        })
        cls.employee = cls.env['nhan_vien'].create({
            'ma_dinh_danh': 'auth17_nv', 'ho_ten_dem': 'Nhân viên', 'ten': 'Riêng tư',
            'ngay_sinh': '1990-01-01', 'email': 'private@example.invalid',
        })
        cls.department = cls.env['don_vi'].create({
            'ma_don_vi': 'AUTH17', 'ten_don_vi': 'Đơn vị kiểm thử quyền',
        })

    def test_hr_models_only_accessible_to_hr(self):
        models = ('nhan_vien', 'chuc_vu', 'lich_su_cong_tac',
                  'chung_chi_bang_cap', 'danh_sach_chung_chi_bang_cap')
        for role, user in self.roles.items():
            for model in models:
                for operation in ('read', 'create', 'write', 'unlink'):
                    with self.subTest(role=role, model=model, operation=operation):
                        expected = role == 'quan_ly_nhan_su' and operation != 'unlink'
                        self.assertEqual(self.env[model].with_user(user).has_access(operation), expected)

    def test_employee_direct_read_and_write_denied(self):
        for role in ('van_thu', 'nguoi_duyet', 'truong_don_vi', 'ngoai'):
            employee = self.employee.with_user(self.roles[role])
            with self.subTest(role=role), self.assertRaises(AccessError):
                employee.read(['email', 'ngay_sinh'])
            with self.subTest(role=role), self.assertRaises(AccessError):
                employee.write({'email': 'unauthorized@example.invalid'})

    def test_hr_and_document_menus_match_roles(self):
        for role, user in self.roles.items():
            visible = self.env['ir.ui.menu'].with_user(user)._visible_menu_ids()
            self.assertEqual(self.env.ref('nhan_su.menu_root').id in visible,
                             role == 'quan_ly_nhan_su', role)
            self.assertEqual(self.env.ref('quan_ly_van_ban.menu_root').id in visible,
                             role == 'van_thu', role)
            for name in ('menu_nhan_vien', 'menu_don_vi', 'menu_chuc_vu',
                         'menu_lich_su_cong_tac', 'menu_danh_sach_chung_chi_bang_cap'):
                self.assertEqual(self.env.ref('nhan_su.' + name).id in visible,
                                 role == 'quan_ly_nhan_su', (role, name))

    def test_document_writes_only_for_clerk(self):
        for role, user in self.roles.items():
            for model in ('van_ban_den', 'van_ban_di', 'loai_van_ban'):
                for operation in ('create', 'write', 'unlink'):
                    with self.subTest(role=role, model=model, operation=operation):
                        expected = role == 'van_thu' and model == 'van_ban_den' and operation != 'unlink'
                        self.assertEqual(self.env[model].with_user(user).has_access(operation), expected)

    def test_department_lookup_does_not_grant_personnel_write(self):
        for role in ('van_thu', 'nguoi_duyet', 'truong_don_vi'):
            department = self.department.with_user(self.roles[role])
            self.assertEqual(department.read(['ten_don_vi'])[0]['ten_don_vi'],
                             'Đơn vị kiểm thử quyền')
            with self.assertRaises(AccessError):
                department.write({'ten_don_vi': 'Không được sửa'})
        with self.assertRaises(AccessError):
            self.department.with_user(self.roles['ngoai']).read(['ten_don_vi'])

    def test_hr_can_manage_personnel_but_cannot_approve(self):
        hr = self.roles['quan_ly_nhan_su']
        employee = self.employee.with_user(hr)
        employee.write({'email': 'authorized@example.invalid'})
        self.assertEqual(employee.email, 'authorized@example.invalid')
        self.assertFalse(self.env['phe_duyet.phien_ban'].with_user(hr).has_access('write'))
        self.assertFalse(self.env['phe_duyet.quyet_dinh'].with_user(hr).has_access('create'))

    def _approved_task(self):
        self.employee.user_id = self.roles['truong_don_vi']
        self.department.truong_don_vi_id = self.employee
        vt, nd = self.roles['van_thu'], self.roles['nguoi_duyet']
        document = self.env['van_ban_den'].with_user(vt).create({
            'so_van_ban_den': 'AUTH17', 'ten_van_ban': 'Kiểm thử nhiệm vụ riêng',
            'so_hieu_van_ban': 'AUTH17', 'noi_gui_den': 'Đơn vị kiểm thử', 'nam': 2027,
        })
        action = document.action_tao_phien_ban()
        version = self.env['phe_duyet.phien_ban'].browse(action['res_id']).with_user(vt)
        version.write({'noi_dung': 'Đơn vị kiểm thử quyền nộp báo cáo.'})
        version.action_trinh_duyet()
        version = version.with_user(nd)
        version.write({'cong_viec': 'nộp báo cáo', 'don_vi_id': self.department.id,
                       'han': '2027-03-15'})
        result = version.action_duyet('QD-AUTH17')
        return self.env['project.task'].browse(result['task_id'])

    def test_other_department_head_cannot_read_task_by_id(self):
        task = self._approved_task()
        other = self.env['res.users'].create({
            'login': 'auth17_other_head', 'name': 'Trưởng đơn vị khác',
            'group_ids': [(6, 0, [self.env.ref('phe_duyet_van_ban.group_truong_don_vi').id])],
        })
        self.assertEqual(task.with_user(self.roles['truong_don_vi']).read(['name'])[0]['name'],
                         'nộp báo cáo')
        for user in (other, self.roles['ngoai'], self.roles['quan_ly_nhan_su']):
            with self.subTest(user=user.login), self.assertRaises(AccessError):
                task.with_user(user).read(['name', 'description'])

    def test_recipient_cannot_reassign_change_deadline_or_delete_approved_task(self):
        task = self._approved_task().with_user(self.roles['truong_don_vi'])
        for values in ({'user_ids': [(5, 0, 0)]}, {'date_deadline': '2028-01-01'},
                       {'name': 'Đổi quyết định'}, {'quyet_dinh_id': False}):
            with self.subTest(values=values), self.assertRaises(AccessError):
                task.write(values)
        with self.assertRaises(AccessError):
            task.unlink()
        task.write({'state': '1_done'})
        self.assertEqual(task.state, '1_done')
