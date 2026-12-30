from datetime import datetime, timedelta,date
from odoo import models, fields, api  # 🌟 Bổ sung 'fields' vào đây
from odoo.osv import expression
from datetime import date, timedelta
import calendar

from . import  giaovien_util,coso_util,hocsinh_util

EMPTY_HTML = [False, '', '<p><br></p>', '<p></p>', '<p><br/></p>', '<p>&nbsp;</p>']

KETLUAN_CHUA_CO='-2'
KETLUAN_DANG_TAO='0'
KETLUAN_CHOPHEP_LAP_KEHOACH='1'
KETLUAN_HET_HIEULUC='-1'

KEHOACH_DANG_LAP='0'
KEHOACH_DANG_PHEDUYET='2'
KEHOACH_DANG_CANTHIEP='1'
KEHOACH_HET_HIEULUC="-1"

PHEDUYET_DOI_DUYET="0"
PHEDUYET_CAN_DIEUCHINH="-1"
PHEDUYET_DA_DUYET="1"

HOCSINH_CHUA_CO_KEHOACH="-2"
HOCSINH_DANG_LAP_KEHOACH="0"
HOCSINH_DANG_CANTHIEP="1"
HOCSINH_HET_HIEULUC="-1"
HOCSINH_DA_DUYET="3"
HOCSINH_DOI_DUYET="4"
HOCSINH_CAN_DIEUCHINH="-3"



MUCTIEU_SOLUONG_MO="muctieu_soluong_mo"


def func_get_ketluan_hocsinh(self, hocsinh):
    ketluan = self.env['ekids.kehoach_ketluan'].search([
        ('hocsinh_id', '=', hocsinh.id),
    ]
        , order="id desc", limit=1)
    return ketluan


def func_get_ketluan_hocsinh_trangthai(self, hocsinh, trangthais):
    ketluan = self.env['ekids.kehoach_ketluan'].search([
        ('hocsinh_id', '=', hocsinh.id),
        ('trangthai', 'in', trangthais),
    ]
        , order="id desc", limit=1)
    return ketluan

def func_count_ketluan_trangthais(self, coso_id, trangthais):
    count = self.env['ekids.kehoach_ketluan']._read_group([
        ('coso_id', '=', coso_id),
        ('trangthai', 'in', trangthais),
    ]
        ,groupby=['hocsinh_id'])
    return len(count)

def func_count_ketluan_hocsinh_trangthai(self, hocsinh, trangthais):
    count = self.env['ekids.kehoach_ketluan'].search_count ([
        ('hocsinh_id', '=', hocsinh.id),
        ('trangthai', 'in', trangthais),
    ])
    return count



def func_count_kehoach_trangthais(self, coso_id, songay,trangthais, ngay=None):
    domain = [
        ('coso_id', '=', coso_id),
        ('trangthai', 'in', trangthais),
    ]
    if songay>0:
        today =date.today()
        luive = today - timedelta(days=songay)

        domain += [
            ('den_ngay', '>=', luive),
        ]
    if ngay:
        thang = ngay.month
        nam = ngay.year
        dauthang= date(nam,thang,1)
        giua_thang = date(nam,thang,20)
        domain += [
            ('tu_ngay', '<=', dauthang),
            ('den_ngay', '>=', giua_thang),
        ]

    return self.env['ekids.kehoach'].search_count(domain)

def func_get_kehoach_hocsinh(self, hocsinh):
    action = self.env.context.get("default_context_type", False)
    domain =[('hocsinh_id', '=', hocsinh.id)]
    if action =="4":
        # vào chức năng duyệt kế hoạch
        domain = [('hocsinh_id', '=', hocsinh.id),
                  ('trangthai', '=', KEHOACH_DANG_CANTHIEP)
                  ]

    elif action=="1": # lap ke hoach
        giaovien = giaovien_util.func_get_giaovien_tu_user(self)
        domain_user =[("gv_lapkehoach_id","=",giaovien.id)]
        domain = expression.AND([domain, domain_user])

    kehoach = self.env['ekids.kehoach'].search(domain, order="id desc", limit=1)
    return kehoach
def func_get_kehoach_hocsinh_gannhat(self, hocsinh):
    giaovien =giaovien_util.func_get_giaovien_tu_user(self)
    if giaovien:
        domain =[("hocsinh_id","=",hocsinh.id),
                ("gv_lapkehoach_id","=",giaovien.id)]

        kehoach_gan_nhat = (self.env['ekids.kehoach'].search(domain, order='den_ngay desc', limit=1))
        return kehoach_gan_nhat
    else:
        return None

def func_get_kehoach_hocsinh_trangthai(self, hocsinh, trangthais):
    return func_get_kehoach_hocsinh_trangthai_ngay(self, hocsinh, trangthais,None)




def func_get_kehoach_hocsinh_trangthai_ngay(self, hocsinh, trangthais, ngay):
    giaovien = giaovien_util.func_get_giaovien_tu_user(self)
    if giaovien:
        # 1. Điều kiện cơ bản theo học sinh và trạng thái
        domain_base = [
            ('hocsinh_id', '=', hocsinh.id),
            ('trangthai', 'in', trangthais),
        ]

        # Bổ sung điều kiện theo ngày (nếu có)
        if ngay:
            domain_base.extend([
                ('tu_ngay', '<=', ngay),
                ('den_ngay', '>=', ngay),
            ])

        # 2. Điều kiện phân quyền giáo viên (TH1 OR TH2)
        # TH1: Giáo viên trực tiếp là người lập kế hoạch
        domain_th1 = [
            ('gv_lapkehoach_id', '=', giaovien.id)
        ]

        # TH2: Kế hoạch dùng chung và giáo viên nằm trong danh sách phân công của Kết luận
        domain_th2 = [
            ('ketluan_id.is_chung_kehoach', '=', True),
            ('ketluan_id.gv_canthiep_ids', 'in', [giaovien.id]),
        ]

        domain_gv = expression.OR([domain_th1, domain_th2])
        domain = expression.AND([domain_base, domain_gv])

        kehoach = self.env['ekids.kehoach'].search(
            domain,
            order="id desc",
            limit=1
        )
        return kehoach
    else:
        return None

def func_get_kehoach_canthiep_hocsinh_trangthai_ngay(self, hocsinh, trangthais, ngay):
    user = self.env.user
    is_admin = user.has_group('base.group_system')
    giaovien = giaovien_util.func_get_giaovien_tu_user(self)

    if giaovien:
        domain = [
            ('hocsinh_id', '=', hocsinh.id),
            ('trangthai', 'in', trangthais),
        ]

        if not is_admin:
            # TH1: Giáo viên trực tiếp là người lập kế hoạch
            domain_th1 = [
                ('gv_lapkehoach_id', '=', giaovien.id)
            ]

            # TH2: Kế hoạch dùng chung và giáo viên nằm trong danh sách phân công của Kết luận
            domain_th2 = [
                ('ketluan_id.is_chung_kehoach', '=', True),
                ('ketluan_id.gv_canthiep_ids', 'in', [giaovien.id]),
            ]

            domain_gv = expression.OR([domain_th1, domain_th2])
            domain = expression.AND([domain, domain_gv])

        kehoach = self.env['ekids.kehoach'].search(
            domain,
            order="id desc",
            limit=1
        )
        return kehoach
    else:
        return None


def func_get_kehoach_can_kiemduyet_hocsinh_trangthai(self, hocsinh, trangthais):
    user = self.env.user
    is_admin = user.has_group('base.group_system')
    giaoviens = giaovien_util.func_get_giaoviens_tu_user(self)
    if giaoviens:
        domain = [('hocsinh_id', '=', hocsinh.id),
                  ('trangthai', 'in', trangthais)]
        if is_admin == False:
            domain_gv =[('ketluan_id.gv_kiemduyet_id', 'in', giaoviens.ids)]
            domain = expression.AND([domain, domain_gv])


        kehoach = self.env['ekids.kehoach'].search(domain
                                                   , order="id desc", limit=1)
        return kehoach
    else:
        return None





def func_count_kehoach_hocsinh_trangthai(self, hocsinh, trangthais):
    giaovien = giaovien_util.func_get_giaovien_tu_user(self)
    if not giaovien:
        return 0

    domain_base = [
        ('hocsinh_id', '=', hocsinh.id),
        ('trangthai', 'in', trangthais),
    ]

    # TH1: Kế hoạch do chính giáo viên này lập (áp dụng cho cả kế hoạch riêng và chung)
    domain_th1 = [
        ('gv_lapkehoach_id', '=', giaovien.id)
    ]

    # TH2: Kế hoạch dùng chung (is_chung_kehoach == True) và giáo viên nằm trong danh sách phân công của Kết luận
    # (Dù đồng nghiệp khác trong nhóm đã lập thì vẫn đếm để khóa không cho lập trùng)
    domain_th2 = [
        ('ketluan_id.is_chung_kehoach', '=', True),
        ('ketluan_id.gv_canthiep_ids', 'in', [giaovien.id]),
    ]

    domain_gv = expression.OR([domain_th1, domain_th2])
    domain = expression.AND([domain_base, domain_gv])

    return self.env['ekids.kehoach'].search_count(domain)


def func_get_ids_hocsinh_theo_vaitro(self):
    user = self.env.user
    is_admin = user.has_group('base.group_system')
    is_role_ketluan = user.has_group('ekids_core.ketluan')

    if is_admin or is_role_ketluan:
        return None


    giaovien = (self.env['ekids.giaovien']
                .search([('user_id', '=', user.id)], limit=1))
    if giaovien:
        # 1. Khai báo các điều kiện độc lập cho rõ ràng

        domain_duyet = [('gv_kiemduyet_id', '=', giaovien.id)]
        domain_canthiep = [('gv_canthiep_ids', 'in', [giaovien.id])]

        # 2. Gộp chúng lại bằng expression.OR (nhận vào một mảng chứa các domain)
        domain = expression.OR([domain_duyet, domain_canthiep])

        # 3. Tìm kiếm
        kehoachs = self.env['ekids.kehoach_ketluan'].search(domain)
        if kehoachs:
            hocsinh_ids=[]
            for kh in kehoachs:
                hocsinh_ids.append(kh.hocsinh_id.id)
            return hocsinh_ids
    return None


def func_get_ids_hocsinh_theo_vaitro_lap_kehoach(self):
    user = self.env.user
    giaovien = giaovien_util.func_get_giaovien_tu_user(self)
    if giaovien:
        # 1. Khai báo các điều kiện độc lập cho rõ ràng
        domain = [('gv_canthiep_ids', 'in', [giaovien.id])
            ,('trangthai', 'in', ['1','-1'])]


        # 3. Tìm kiếm
        ketluans = self.env['ekids.kehoach_ketluan'].search(domain)
        if ketluans:
            hocsinh_ids=[]
            for kl in ketluans:
                hocsinh_ids.append(kl.hocsinh_id.id)
            return hocsinh_ids
    return None

def func_get_ids_hocsinh_theo_vaitro_duyet_kehoach(self):
    giaoviens = giaovien_util.func_get_giaoviens_tu_user(self)
    if not giaoviens:
        return []

    domain = [
        ("ketluan_id.gv_kiemduyet_id", "in", giaoviens.ids),

    ]

    kehoachs = self.env["ekids.kehoach"].search(domain)
    return kehoachs.mapped("hocsinh_id").ids


def func_get_ids_hocsinh_theo_vaitro_danhgia_kehoach(self):
    giaoviens = giaovien_util.func_get_giaoviens_tu_user(self)
    if not giaoviens:
        return []

    domain = [("ketluan_id.gv_kiemduyet_id", "in", giaoviens.ids)

    ]

    kehoachs = self.env["ekids.kehoach"].search(domain)
    return kehoachs.mapped("hocsinh_id").ids

def func_get_ids_hocsinh_theo_vaitro_canthiep_kehoach(self):
    giaovien = giaovien_util.func_get_giaovien_tu_user(self)
    if giaovien:
        # dang can thiep
        domain_chung = [
            ("trangthai", "=", "1"),
        ]
        # TH1: Giáo viên trực tiếp là người lập kế hoạch
        domain_th1 = [
            ('gv_lapkehoach_id', '=', giaovien.id)
        ]

        # TH2: Kế hoạch dùng chung và giáo viên nằm trong danh sách phân công của Kết luận
        domain_th2 = [
            ('ketluan_id.is_chung_kehoach', '=', True),
            ('ketluan_id.gv_canthiep_ids', 'in', [giaovien.id]),
        ]

        # Ghép TH1 OR TH2 bằng expression.OR
        domain = expression.OR([domain_th1, domain_th2])
        domain = expression.AND([domain_chung, domain])

        kehoachs = self.env['ekids.kehoach'].search(domain)
        if kehoachs:
            return kehoachs.mapped('hocsinh_id').ids
    return None


def func_kehoach_ketqua2muctieu(self, hocsinh, ngay):
    if not ngay or not hocsinh:
        return "-1"

    # 1. Đảm bảo ép kiểu an toàn date
    d_ngay = fields.Date.to_date(ngay)
    today = fields.Date.today()

    # 2. Ngày tương lai: Chốt '0' ngay lập tức
    if d_ngay > today:
        return "0"

    # 3. Kiểm tra ngày học & đăng ký học (Thoát sớm nếu không thỏa mãn)
    is_hoc = hocsinh_util.func_is_hocsinh_dihoc(hocsinh, d_ngay)
    if is_hoc == False:
        return "-1"

    # 4. Lấy dữ liệu điểm danh thực tế
    hoc = hocsinh_util.func_get_dihoc_diemdanh(self, hocsinh, d_ngay)
    if not hoc:
        return "1"  # Mặc định coi như đi học nếu chưa ghi nhận điểm danh vắng

    if hoc in ["-1","10","2","3","4"]:
        return "-1"

    #options = [("-1", "Nghỉ không phép"),
              # ("0", "Học nửa buổi"),
               #('1', "Đi học"),
              # ('11', "Đi học - Có ca [Học bù /Tăng cường]"),
              # ('10', "Không đăng ký học -Nghỉ"),
               #('2', "Nghỉ lễ"),
               #('3', "Nhà trường cho nghỉ"),
               #('4', "Học sinh nghỉ có phép")]


    # Quy ước: Nửa buổi ('0') được tính là đi học ('1') để tránh trùng mã '0' (ngày tương lai)
    return "1" if str(hoc) == "0" else str(hoc)





