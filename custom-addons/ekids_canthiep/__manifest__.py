# -*- coding: utf-8 -*-
{
    'name': "E-kids Chương trình [Can thiệp]",

    'description': """
Long description of module's purpose
    """,

    'author': "liemnn",
    'website': "https://www.ekids.com",


    'category': 'Uncategorized',
    'version': '0.1',
    'license': 'LGPL-3',  # 🌟 Đặt ở đây
    # any module necessary for this one to work correctly
    'depends': ['base', 'ekids_core','ekids_func','ekids_hocsinh','ekids_giaovien','ekids_diemdanh'],

    # always loaded
    'data': [
        'security/ir.model.access.csv',
        'views/ekids_coso_view.xml',



        'views/chuongtrinh/ekids_ct_chuongtrinh_view.xml',
        'views/chuongtrinh/ekids_ct_tuoi_view.xml',
        'views/chuongtrinh/ekids_ct_linhvuc_view.xml',
        'views/chuongtrinh/ekids_ct_muctieu_view.xml',
        'views/chuongtrinh/ekids_ct_muctieu_kehoach_view.xml',


        'views/danhmuc/ekids_ct_dm_roiloan_view.xml',
        'views/danhmuc/ekids_ct_dm_lieuluong_view.xml',
        'views/danhmuc/ekids_ct_dm_mucdo_view.xml',
        'views/danhmuc/ekids_ct_dm_phuongphap_view.xml',
        'views/danhmuc/ekids_ct_dm_lichhen_view.xml',
        'views/danhmuc/ekids_ct_dm_cg_danhgia_view.xml',


        'views/kehoach/ekids_hocsinh_ketluan_inherit_view.xml',
        'views/kehoach/ekids_hocsinh_phancong_inherit_view.xml',
        'views/kehoach/ekids_kehoach_ketluan2linhvuc_view.xml',

        'views/kehoach/ekids_hocsinh_lap_kehoach_inherit_view.xml',
        'views/kehoach/ekids_hocsinh_duyet_kehoach_inherit_view.xml',
        'views/kehoach/ekids_hocsinh_canthiep_inherit_view.xml',
        'views/kehoach/ekids_hocsinh_danhgia_kehoach_inherit_view.xml',
        'views/kehoach/ekids_hocsinh_theodoi_kehoach_inherit_view.xml',

        'views/kehoach/ekids_kehoach_ketluan_view.xml',
        'views/kehoach/ekids_kehoach_ketluan_phancong_lai_wizard_view.xml',


        'views/kehoach/report/ekids_kehoach_in_giaovien_template.xml',
        'views/kehoach/report/ekids_kehoach_in_giaovien_gon_template.xml',
        'views/kehoach/report/ekids_kehoach_hoso_template.xml',
        'views/kehoach/report/ekids_kehoach_in_giaovien_action.xml',


        'views/kehoach/ekids_kehoach_view.xml',
        'views/kehoach/ekids_kehoach_linhvuc_view.xml',
        'views/kehoach/ekids_kehoach_linhvuc_wizard_view.xml',
        'views/kehoach/ekids_kehoach_muctieu_view.xml',
        'views/kehoach/ekids_kehoach_ketqua2muctieu_view.xml',


        'views/ekids_menu.xml',


    ],
    # only loaded in demonstration mode
    'assets': {
        'web.assets_backend': [
            'ekids_canthiep/static/src/css/ekids_style.css',
            'ekids_canthiep/static/src/css/ekids_canthiep.css',
            'ekids_canthiep/static/src/js/ekids_canthiep_kehoach.js',
            'ekids_canthiep/static/src/js/ekids_canthiep_kehoach_owl.js',
            'ekids_canthiep/static/src/js/ekids_lap_kehoach.js',
            'ekids_canthiep/static/src/js/ekids_canthiep_ketqua.js',
            'ekids_canthiep/static/src/xml/ekids_canthiep_kehoach_template.xml',
            'ekids_canthiep/static/src/xml/ekids_canthiep_kehoach_owl.xml',
            'ekids_canthiep/static/src/xml/ekids_lap_kehoach_template.xml',
            'ekids_canthiep/static/src/xml/ekids_canthiep_ketqua_template.xml',
            'ekids_canthiep/static/src/css/content_protection.css',
            'ekids_canthiep/static/src/js/content_protection.js',
            'ekids_canthiep/static/src/js/ekids_trial_stepper_widget.js',
        ],
        # 2. Áp dụng cho các trang bên ngoài (Portal phụ huynh xem hồ sơ, báo cáo public)
        'web.assets_frontend': [
            'ekids_canthiep/static/src/css/content_protection.css',
            'ekids_canthiep/static/src/js/content_protection.js',
        ],
        'web.report_assets_common': [
                'ekids_canthiep/static/src/css/content_protection.css',
                'ekids_canthiep/static/src/js/content_protection.js',
        ],
    },





}