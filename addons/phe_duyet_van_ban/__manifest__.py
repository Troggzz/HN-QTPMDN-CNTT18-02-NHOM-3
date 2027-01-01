{
    "name": "Phê duyệt văn bản đến",
    "version": "20.0.2.0.0",
    "summary": "Đề tài 17: AI trích việc, phê duyệt và giao đúng một nhiệm vụ",
    "author": "Nhóm 3 - CNTT18-02",
    "license": "LGPL-3",
    "depends": ["web", "nhan_su", "quan_ly_van_ban", "project", "mail"],
    "external_dependencies": {"python": ["pypdf"]},
    "data": [
        "security/nhom_quyen.xml",
        "security/ir.access.csv",
        "security/quyen_phan_he_goc.xml",
        "data/du_lieu_khoi_tao.xml",
        "views/van_ban_den.xml",
        "views/phien_ban.xml",
        "views/quyet_dinh.xml",
        "views/nhan_su.xml",
        "views/nhiem_vu.xml",
        "views/menu.xml",
        "views/login_template.xml",
    ],
    "assets": {
        "web.assets_backend": [
            "phe_duyet_van_ban/static/src/css/phe_duyet.css",
            "phe_duyet_van_ban/static/src/dashboard/*",
        ],
        "web.assets_frontend": [
            "phe_duyet_van_ban/static/src/css/login.css",
            "phe_duyet_van_ban/static/src/js/login.js",
        ],
    },
    "application": True,
    "installable": True,
}
