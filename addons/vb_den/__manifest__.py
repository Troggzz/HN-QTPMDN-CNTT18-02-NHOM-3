{
    "name": "Phê duyệt văn bản đến (Đề tài 17)",
    "version": "20.0.1.0.0",
    "summary": "Đăng ký công văn, AI trích việc, phê duyệt và tạo đúng một nhiệm vụ",
    "author": "Nhóm 3 - FIT4017",
    "license": "LGPL-3",
    "depends": ["base", "hr", "project"],
    "external_dependencies": {"python": ["pypdf"]},
    "data": [
        "security/vb_den_groups.xml",
        "security/ir.access.csv",
        "data/vb_den_data.xml",
        "views/vb_den_views.xml",
        "views/vb_dashboard_views.xml",
    ],
    "assets": {"web.assets_backend": ["vb_den/static/src/css/vb_den.css"]},
    "application": True,
    "installable": True,
}
