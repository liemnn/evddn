from odoo import api, fields, models
from datetime import datetime
from odoo.exceptions import UserError
from odoo.exceptions import ValidationError
from .ekids_hocphi_thang_abstractmodel import HocPhiThangAbstractModel


import uuid
import calendar

import logging
_logger = logging.getLogger(__name__)
try:
    from odoo.addons.ekids_func import string_util
    from odoo.addons.ekids_func import giaovien_util
    from odoo.addons.ekids_func import hocsinh_util
    from odoo.addons.ekids_func import nghile_util
    from odoo.addons.ekids_func import coso_util
    from odoo.addons.ekids_func import ngay_util
except ImportError as e:
    _logger.warning(f"Không thể import ekids_func.string_util: {e}")


class HocPhi(models.Model,HocPhiThangAbstractModel):
    _name = 'ekids.hocphi'
    _description = 'Học phí của học sinh'
    _order = "hocsinh_id asc,id desc"

    # Khai báo các trường dữ liệu
    coso_id = fields.Many2one("ekids.coso", related="hocsinh_id.coso_id", string="Cơ sở", required=True,
                              ondelete="restrict")
    sequence = fields.Integer(string="TT", compute="_compute_sequence")
    hocsinh_id = fields.Many2one("ekids.hocsinh", string="Học sinh", required=True, ondelete="cascade",index=True)
    ngay_nhaphoc = fields.Date(string="Ngày bắt đầu(đi học, đánh giá..)", compute="_compute_ngay_nhaphoc")
    ngay_nghihoc = fields.Date(string="Ngày nghỉ học",compute="_compute_ngay_nghihoc")
    thoigian_hoc = fields.Char(string="Thời gian theo học", compute="_compute_thoigian_hoc", store=False)

    trangthai_hocsinh = fields.Selection([
        ("1", "Đang theo học"),
        ("2", "Đợi đánh giá"),
        ("3", "Đã nghỉ"),
        ("4", "Đã đannh giá nhưng không học")
    ]
        , string="Trạng thái học sinh theo học",compute="_compute_trangthai_hocsinh")


    thang_id = fields.Many2one('ekids.hocphi_thang', string='Học phí tháng',readonly=True,ondelete="restrict",index=True)
    nam_id = fields.Many2one('ekids.hocphi_nam', related="thang_id.nam_id", string='Năm', required=True,index=True,
                             ondelete="restrict")

    trangthai = fields.Selection([("-1", "Đang tính")
                                  ,("0", "Đã kiểm tra")
                                  ,("01", "Phụ huynh đã đóng(cần kiểm tra)")
                                  ,("10", "Đã đóng[Tiền mặt]")
                                  ,("11", "Đã đóng[Chuyển khoản]")
                                  ,("12", "Đã đóng[Ví học sinh]")
                                  ,("3", "Đã xuất[Hóa đơn]")
                                  ,("2", "Nợ học phí")],default='-1')

    loai = fields.Selection([("10", "Tiền mặt")
                                     , ("11", "Chuyển khoản")
                                     , ("12", "Ví học sinh")
                                     ],string="Loại hình đóng học phí")

    ngay_dong_hocphi = fields.Date(string="Ngày đóng [Học phí]")

    is_show_tinhtoan_lai = fields.Boolean(compute="_compute_is_show_tinhtoan_lai")



    hocphi_bantru_ids =fields.One2many("ekids.hocphi_bantru","hocphi_id"
                                       ,string="Thuộc học phí")
    hocphi_ca_ids = fields.One2many("ekids.hocphi_ca",
                                    "hocphi_id", string="Thuộc học phí ca")

    hocphi_duoctru_ids = fields.One2many("ekids.hocphi_duoctru",
                                         "hocphi_id", string="Các khoảng được trừ từ tháng trước")

    ngay_dihoc = fields.Integer(string="Số ngày đi học", default=0)
    ngay_dihoc_coso = fields.Integer(string="Số ngày đi học", default=0)
    songay_dihoc = fields.Char(string="Đi học", compute="_compute_songay_dihoc")

    tien_bantru = fields.Float(string='(1).Lớp chung'
                            ,digits=(10, 0)
                            ,readonly=True
                            ,store=True
                            ,compute="_compute_tien_bantru")
    tien_ca = fields.Float(string='(2).Can thiệp'
                            , digits=(10, 0)
                            , readonly=True
                            ,store=True
                            ,compute="_compute_tien_ca")
    tien_duoctru = fields.Float(string='(3). Được trừ'
                            , digits=(10, 0)
                            , readonly=True
                            ,store=True
                            , compute="_compute_tien_duoctru")

    hocphi = fields.Float(string='Học phí = (1) + (2) - (3)'
                                ,digits=(10, 0)
                                ,readonly=True,
                                store=True,
                                compute="_compute_hocphi")

    tyle_giamhocphi = fields.Integer(string=" % Giảm",default=0)
    sotien_giamhocphi = fields.Float(string="Số tiền giảm", default=0)

    ten_giamhocphi = fields.Html(string="Thông tin giảm", compute="_compute_ten_giamhocphi")


    dm_chinhsach_giam_ids = fields.Many2many(
        "ekids.hocphi_dm_chinhsach_giam",
        "ekids_hocphi_chinhsach_rel",  # Đổi nhẹ tên bảng để tránh vướng khóa ngoại cũ còn sót
        "hocphi_id",  # Cột 1: trỏ về ekids.hocsinh (id)
        "chinhsach_id",  # Cột 2: trỏ về ekids.hocphi_dm_chinhsach_giam (id)
        string="Các chính sách giảm học phí (nếu có)",
    )



    is_giamhocphi_dacthu = fields.Boolean(string="Giảm học phí theo đặc thù",default=False)

    tyle_giamhocphi_bantru = fields.Integer(string=" % Giảm bán trú", default=0)
    tyle_giamhocphi_ca = fields.Integer(string=" % Giảm bán ca", default=0)

    hocphi_giam = fields.Float(string='(4).Được giảm'
                          , digits=(10, 0)
                          , readonly=True,
                          store=True,
                          compute="_compute_hocphi_giam")

    hocphi_phaidong = fields.Float(string='Thực đóng'
                          , digits=(10, 0)
                          , readonly=True,
                          store=True,compute="_compute_hocphi_phaidong")

    # làm access token  để chia sẻ

    access_token = fields.Char(
        string="Thẻ truy cập nhanh",
        readonly=True,
        copy=False,
        default=lambda self: str(uuid.uuid4())
    )
    share_url = fields.Char("Chi sẻ phiếu thu Học phí(URL)", compute="_compute_share_url",store=True)

    is_dong_hocphi_theoky = fields.Boolean(compute="_compute_is_dong_hocphi_theoky")

    sotien_vi = fields.Float(string='Số tiền trong ví(vnđ)'
                        , digits=(10, 0), compute="_compute_sotien_vi")

    is_show_vi_thanhtoan = fields.Boolean(compute="_compute_is_show_vi_thanhtoan")

    is_dl_locked = fields.Boolean("Khóa dữ liệu không cho sửa", readonly=True, compute="_compute_is_dl_locked")


    is_chot_hocphi = fields.Boolean(compute="_compute_is_chot_hocphi")



    qr_code_image = fields.Binary("QR Code Chuyển Khoản", compute="_compute_qr_code")


    def func_tinhtoan_tyle_giamhocphi(self):
        tyle_giamhocphi =0
        dm_chinhsach_giam_ids = self.dm_chinhsach_giam_ids
        if dm_chinhsach_giam_ids:
            for cs in dm_chinhsach_giam_ids:
                if cs.is_giam_theo_tyle == True:
                    tyle_giamhocphi += cs.tyle_giam
        return tyle_giamhocphi


    def func_tinhtoan_sotien_giamhocphi(self):
        sotien_giamhocphi =0
        dm_chinhsach_giam_ids = self.dm_chinhsach_giam_ids
        if dm_chinhsach_giam_ids:
            for cs in dm_chinhsach_giam_ids:
                if cs.is_giam_theo_tyle == False:
                    sotien_giamhocphi += cs.tien
        return sotien_giamhocphi

    @api.depends(
        'dm_chinhsach_giam_ids',
        'dm_chinhsach_giam_ids.name',
        'dm_chinhsach_giam_ids.is_giam_theo_tyle',
        'dm_chinhsach_giam_ids.tyle_giam',
        'dm_chinhsach_giam_ids.tien'
    )
    def _compute_ten_giamhocphi(self):
        for rec in self:
            if not rec.dm_chinhsach_giam_ids:
                rec.ten_giamhocphi = "<span style='color: #94a3b8; font-style: italic; font-weight: normal;'>Không có chính sách miễn giảm</span>"
                continue

            items = []
            for cs in rec.dm_chinhsach_giam_ids:
                if cs.is_giam_theo_tyle:
                    muc_giam = f"<span style='color: #dc2626; font-weight: normal;'>(-{cs.tyle_giam}%)</span>"
                else:
                    tien_str = f"{int(cs.tien):,}".replace(",", ".")
                    muc_giam = f"<span style='color: #dc2626; font-weight: normal;'>(-{tien_str} vnđ)</span>"

                # Dòng chữ thanh mảnh, giãn cách thoáng nhẹ
                items.append(
                    f"<div style='margin-bottom: 2px; line-height: 1.5; font-weight: normal; color: #475569;'>"
                    f"• {cs.name} {muc_giam}"
                    f"</div>"
                )

            rec.ten_giamhocphi = "".join(items)
    def _compute_ngay_nhaphoc(self):
        for rec in self:
            rec.ngay_nhaphoc = rec.hocsinh_id.ngay_nhaphoc

    def _compute_ngay_nghihoc(self):
        for rec in self:
            rec.ngay_nghihoc = rec.hocsinh_id.ngay_nghihoc

    def _compute_thoigian_hoc(self):
        for rec in self:
            rec.thoigian_hoc = rec.hocsinh_id.thoigian_hoc


    def _compute_trangthai_hocsinh(self):
        for rec in self:
            rec.trangthai_hocsinh = rec.hocsinh_id.trangthai


    def _compute_qr_code(self):
        for rec in self:
            rec.qr_code_image = hocsinh_util.func_build_qr_code(rec)





    def _compute_is_chot_hocphi(self):
        for record in self:

            if  record.trangthai =='-1':
                record.is_chot_hocphi = False

                # 2. Chốt chặn an toàn: Tránh lỗi sập hệ thống (Crash) nếu dữ liệu bị trống
                if not record.hocsinh_id or not record.nam_id or not record.thang_id:
                    continue

                ngay_nghihoc = record.hocsinh_id.ngay_nghihoc
                if not ngay_nghihoc:
                    continue

                try:
                    # Gọi hàm lấy danh sách ngày (ép kiểu int an toàn)
                    days = ngay_util.func_get_cacngay_trong_thang(int(record.nam_id.name), int(record.thang_id.name))
                    if not days:
                        continue

                    ngay_dauthang = days[0]
                    ngay_cuoithang = days[-1]  # Tối ưu: Dùng chỉ số -1 để lấy ngày cuối tháng nhanh gọn

                    # 3. Sử dụng cú pháp so sánh chuỗi liên tiếp (Chỉ có ở Python cực kỳ trực quan)
                    if ngay_dauthang <= ngay_nghihoc <= ngay_cuoithang:
                        record.is_chot_hocphi = True

                except (ValueError, TypeError, IndexError):
                    # Bỏ qua nếu có lỗi tính toán hoặc ép kiểu sai định dạng ngày tháng
                    continue
            else:
                record.is_chot_hocphi = False

    def action_chot_hocphi_khi_hocsinh_nghi(self):
        self.action_xacthuc_tinhlai_hocphi_hocsinh()
        days = ngay_util.func_get_cacngay_trong_thang(int(self.nam_id.name), int(self.thang_id.name))
        ngay_dauthang = days[0]
        ngay_cuoithang = days[-1]  # Tối ưu: Dùng chỉ số -1 để lấy ngày cuối tháng nhanh gọn
        hocsinh = self.hocsinh_id
        if ngay_cuoithang > hocsinh.ngay_nghihoc:
            ngay_cuoithang = hocsinh.ngay_nghihoc

        coso = self.coso_id
        hocsinh = self.hocsinh_id
        nghiles_thangtruoc = nghile_util.func_get_nghiles_trong_khoang_thoigian(self, coso, ['0'],
                                                                                        ngay_dauthang,
                                                                                        ngay_cuoithang)

        thu_bantrus = hocsinh.thu_bantru_ids
        ca_canthieps = hocsinh_util.func_get_hocsinh_ca_canthieps(self,hocsinh,ngay_dauthang,ngay_cuoithang)

        ngay_dihoc_cosos = (hocsinh_util
                            .func_get_ngay_dihoc_cua_coso(coso, nghiles_thangtruoc, ngay_dauthang, ngay_cuoithang))
        nhatruong_nghi_bu_thangtruoc = nghile_util.func_get_nghiles_trong_khoang_thoigian(self, coso, ['2'],
                                                                                          ngay_dauthang,
                                                                                          ngay_cuoithang)

        nhatruong_nghi_thangtruoc = nghile_util.func_get_nghiles_trong_khoang_thoigian(self, coso, ['1'],
                                                                                       ngay_dauthang,
                                                                                       ngay_cuoithang)

        self.func_hoantra_hocphi_thang_truoc(coso
                                             , nghiles_thangtruoc
                                             , self
                                             , hocsinh
                                             , thu_bantrus
                                             , days
                                             , nhatruong_nghi_bu_thangtruoc
                                             , nhatruong_nghi_thangtruoc)




    def _compute_is_dl_locked(self):
        for record in self:
            coso = record.coso_id
            is_dl_locked = coso_util.func_is_dl_hocphi_locked(self, coso, record.trangthai)
            record.is_dl_locked = is_dl_locked

    def _compute_is_show_vi_thanhtoan(self):
        for record in self:
            is_show_vi_thanhtoan = False
            if record.trangthai in ['1','0','2']:
                is_show_vi_thanhtoan =True
            record._compute_is_dong_hocphi_theoky()
            if record.is_dong_hocphi_theoky == False:
                is_show_vi_thanhtoan = False
            record.is_show_vi_thanhtoan =is_show_vi_thanhtoan

    def _compute_sotien_vi(self):
        for record in self:
            record.sotien_vi = record.hocsinh_id.tien

    def _compute_is_dong_hocphi_theoky(self):
        for record in self:
            is_dong_hocphi_theoky = False
            if record.coso_id.is_dong_hocphi_theoky == True:
                is_dong_hocphi_theoky = True
            else:
                is_dong_hocphi_theoky = False

            if record.hocsinh_id.tien <=0:
                #het tien
                is_dong_hocphi_theoky = False
            record.is_dong_hocphi_theoky =is_dong_hocphi_theoky


    def _compute_sequence(self):
        index =1
        for record in self:
            record.sequence = index
            index +=1

    def _compute_songay_dihoc(self):
        for record in self:
            record.songay_dihoc = str(record.ngay_dihoc)+"/"+str(record.ngay_dihoc_coso)

    @api.depends("trangthai","is_chot_hocphi")
    def _compute_is_show_tinhtoan_lai(self):

        for record in self:
            if record.trangthai == "-1":
                if record.is_chot_hocphi == False:
                    record.is_show_tinhtoan_lai = True
                else:
                    record.is_show_tinhtoan_lai = False
            else:
                record.is_show_tinhtoan_lai =False


    @api.depends("hocphi")
    def _compute_share_url(self):
        base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url")
        for rec in self:
            if not rec.access_token:
                rec.sudo().write({'access_token': str(uuid.uuid4())})

            rec.share_url = rec.access_token and f"{base_url}/hocphi/{rec.access_token}" or False



    #bổ sung groupby hiển thị học phí dù trạng thái đó không có
    @api.model
    def read_group(self, domain, fields, groupby, offset=0, limit=None, orderby=False, lazy=True):
        result = super().read_group(domain, fields, groupby, offset=offset, limit=limit, orderby=orderby, lazy=lazy)

        if 'trangthai' in groupby:
            selection_values = dict(self._fields['trangthai'].selection)
            existing_keys = [group['trangthai'] for group in result if group['trangthai'] is not False]

            for key, label in selection_values.items():
                if key not in existing_keys:
                    result.append({
                        'trangthai': key,
                        'trangthai_count': 0,
                        '__domain': domain + [('trangthai', '=', key)],
                    })
        return result

    @api.constrains('coso_id','hocsinh_id','thang_id')
    def _check_unique_hocphi_hocsinh(self):
        for record in self:
            # Tìm các bản ghi khác có cùng 'code'
            count = self.env['ekids.hocphi'].search_count([
                ('id', '!=', record.id),
                ('coso_id', '=', record.coso_id.id),
                ('hocsinh_id', '=', record.hocsinh_id.id),
                ('thang_id', '=', record.thang_id.id)
            ])
            if count >0:
                raise ValidationError("Học sinh đã được tạo học phí tại tháng này. Vui lòng kiểm tra lại["+record.hocsinh_id.name+"]")






    @api.depends("hocphi_bantru_ids")
    def _compute_tien_bantru(self):
        for hp in self:
            if hp.hocphi_bantru_ids:
                tong = 0
                for c in hp.hocphi_bantru_ids:
                    tong += c.tien
                hp.tien_bantru = tong

            else:
                hp.tien_bantru = 0

    @api.depends("hocphi_ca_ids")
    def _compute_tien_ca(self):
        for hp in self:
            if hp.hocphi_ca_ids:
                tong = 0
                for c in hp.hocphi_ca_ids:
                    tong += c.tien
                hp.tien_ca = tong

            else:
                hp.tien_ca = 0

    @api.depends("hocphi_duoctru_ids")
    def _compute_tien_duoctru(self):
        for hp in self:
            if hp.hocphi_duoctru_ids:
                tong = 0
                for c in hp.hocphi_duoctru_ids:
                    tong += c.tien
                hp.tien_duoctru = tong

            else:
                hp.tien_duoctru = 0

    @api.depends("hocphi_bantru_ids","hocphi_ca_ids","hocphi_duoctru_ids")
    def _compute_hocphi(self):
        for hp in self:
            hp.hocphi = (hp.tien_bantru +hp.tien_ca) - hp.tien_duoctru
            hp.hocphi_phaidong = hp.hocphi - hp.hocphi_giam


    @api.depends("hocphi_bantru_ids", "hocphi_ca_ids", "hocphi_duoctru_ids","tyle_giamhocphi","sotien_giamhocphi","is_giamhocphi_dacthu","tyle_giamhocphi_bantru","tyle_giamhocphi_ca")
    def _compute_hocphi_giam(self):
        for hp in self:

            if hp.is_giamhocphi_dacthu == True:
                # Giam theo tong khong chia tung khoan rieng
                # tyle giảm bán trú
                tyle_bantru = hp.tyle_giamhocphi
                tyle_ca = hp.tyle_giamhocphi
                if hp.is_giamhocphi_dacthu == True:
                    tyle_bantru = hp.tyle_giamhocphi_bantru
                    tyle_ca = hp.tyle_giamhocphi_ca

                bantru = hp.func_hocphi_giam_bantru()
                # tong giảm ca can thiệp
                ca = hp.func_hocphi_giam_ca()
                # tổng giảm
                tien_giam = ((bantru/100)* tyle_bantru) +((ca/100)* tyle_ca)
                hp.hocphi_giam = tien_giam
                hp._compute_hocphi()
            else:
                # Giam theo tong khong chia tung khoan rieng

                bantru = hp.func_hocphi_giam_bantru()
                # tong giảm ca can thiệp
                ca = hp.func_hocphi_giam_ca()
                #tien_duoctru = hp.tien_duoctru

                sotien_giam = ((bantru + ca) / 100) * hp.tyle_giamhocphi
                # co giam so tien nua
                sotien_giam = sotien_giam + hp.sotien_giamhocphi
                hp.hocphi_giam = sotien_giam
                hp._compute_hocphi()







    def func_hocphi_giam_bantru(self):
        hocphi_bantru_ids = self.hocphi_bantru_ids
        if hocphi_bantru_ids:
            tong =0
            for hocphi_bantru_id  in hocphi_bantru_ids:
                if hocphi_bantru_id.dm_thu_bantru_id.is_giam_hocphi == True:
                    tong += hocphi_bantru_id.tien

            return tong


        return 0

    def func_hocphi_giam_ca(self):
        hocphi_ca_ids = self.hocphi_ca_ids
        if hocphi_ca_ids:
            tong =0

            for hocphi_ca_id  in hocphi_ca_ids:
                if hocphi_ca_id.dm_ca_id.is_giam_hocphi == True:
                    tong +=hocphi_ca_id.tien

            return tong


        return 0



    @api.depends("hocphi_bantru_ids","hocphi_ca_ids","hocphi_duoctru_ids","hocphi_giam"
        ,"is_giamhocphi_dacthu","tyle_giamhocphi","tyle_giamhocphi_bantru","tyle_giamhocphi_ca")
    def _compute_hocphi_phaidong(self):
        for hp in self:
            hp.hocphi_phaidong = hp.hocphi - hp.hocphi_giam


    def action_xacthuc_tinhlai_hocphi_theo_thang(self):
        context = self.env.context
        coso_id = context.get("default_coso_id")
        thang = context.get("default_thang")
        nam = context.get("default_nam")

        #B1 xóa toàn bộ học phí tháng này của co so
        hocphis = self.env['ekids.hocphi'].search([
                ('coso_id', '=',coso_id),
                ('thang_id', '=',str(thang)),
                ('nam_id', '=', str(nam))
         ])
        if hocphis:
            for hocphi in hocphis:
                if hocphi.trangthai=='-1':
                    # Chỉ xóa và tính lại học phí Đang tính toán
                    hocphi.unlink()

        # B2 Tao lai default
        hocphi_thang= self.env['ekids.hocphi_thang'].search([
            ('coso_id', '=', coso_id),
            ('name', '=', str(thang)),
            ('nam_id', '=', str(nam))
        ])
        if hocphi_thang:
            hocphi_thang.action_view_khoitao_hocphi_hocsinh()

    def action_xacthuc_tinhlai_hocphi_hocsinh(self):
        self.func_tinhtoan_lai_hocphi_cho_mot_hocsinh()

    def action_in_hocphi(self):
        """Gọi report đã khai báo"""
        return (self.env.ref("ekids_hocsinh.action_phieuthus")
                .report_action(self))

    def action_in_ban_xacnhan(self):
        """Gọi report đã khai báo"""
        context = self.env.context
        coso_id = context.get("default_coso_id")
        thang = context.get("default_thang")
        nam = context.get("default_nam")
        return {
            'type': 'ir.actions.act_window',
            'name': 'In bản xác nhận',
            'res_model': 'ekids.hocphi_banin',
            'view_mode': 'form',
            'target': 'new',
            'domain': [('coso_id', '=', self.id)],
            'context': {
                'default_coso_id': coso_id,
                'default_thang': thang,
                'default_nam': nam

            }
        }

    def action_in_chi_tiet_hocphi(self):

        context = self.env.context
        coso_id = context.get("default_coso_id")
        thang = context.get("default_thang")
        nam = context.get("default_nam")
        if (coso_id and thang and nam):
            hocphi2thang = self.env['ekids.hocphi_thang'].search(
                [('coso_id', '=', coso_id)
                    , ('nam_id.name', '=', str(nam))
                    , ('name', '=', str(thang))

                 ],limit=1)
            if hocphi2thang:
                return self.env.ref('ekids_hocsinh.action_hocphi_thang_baocao').report_action(hocphi2thang)


    def action_chuyen_trangthai(self, trangthai):
        for record in self:
            record.write({'trangthai': trangthai})


    def action_nop_hocphi_qua_vi(self):
        #B1: lấy ve danh sach lich su giao dich thang nay
        giaodich_cuoi = self.env['ekids.taichinh_lichsu_giaodich'].search([
            ('hocsinh_id', '=', self.hocsinh_id.id),
            ('hocphi_nam', '=', str(self.nam_id.id)),
            ('hocphi_thang', '=', str(self.thang_id.id))
        ],order='id desc',limit=1)

        if self.hocphi_phaidong > self.hocsinh_id.tien:
            raise UserError("Số tiền trong ví không đủ đống học phí tháng này !")


        if giaodich_cuoi:
            if giaodich_cuoi.hanhdong =='1':
                # đã có giao dịch đóng tiền ở tháng này. cần rút lại trước khi thanh toán
                name = "Hoàn lại học phí đã đóng."
                desc = "Thuộc tháng "+ self.thang_id.name +"/"+self.nam_id.name
                data ={
                    "hocsinh_id":self.hocsinh_id.id,
                    "name": name,
                    "desc": desc,
                    "ngay": datetime.today(),
                    "hanhdong":"0",
                    "tien": giaodich_cuoi.tien,
                    "hocphi_thang":str(self.thang_id.id),
                    "hocphi_nam": str(self.nam_id.id)
                }
                # B1: Công tác tính toán đảm bảo hiệu năng
                lichsu = self.env['ekids.taichinh_lichsu_giaodich'].create(data)

        #B2 thực hiện giao dịch đóng mới
        name = "Đóng học phí"
        desc = "Thuộc tháng "+ self.thang_id.name +"/"+self.nam_id.name
        data = {
            "hocsinh_id": self.hocsinh_id.id,
            "name": name,
            "desc": desc,
            "ngay": datetime.today(),
            "hanhdong": "1",
            "tien": self.hocphi_phaidong,
            "hocphi_thang": str(self.thang_id.id),
            "hocphi_nam": str(self.nam_id.id)
        }
        # B1: Công tác tính toán đảm bảo hiệu năng
        lichsu = self.env['ekids.taichinh_lichsu_giaodich'].create(data)
        setattr(self,"trangthai",'12')


    def action_xem_lichsu_giaodich(self):
        self.ensure_one()  # Đảm bảo đang đứng ở 1 bản ghi học sinh cụ thể
        return {
            'type': 'ir.actions.act_window',
            'name': 'Lịch sử giao dịch tài khoản tại ví học sinh',
            'res_model': 'ekids.taichinh_lichsu_giaodich',
            'view_mode': 'list',
            'target': 'new',
            'domain': [('hocsinh_id', '=', self.hocsinh_id.id)],  # BỘ LỌC: Chỉ lấy giao dịch của học sinh này
            'context': {
                'default_hocsinh_id': self.hocsinh_id.id,  # Truyền ID học sinh hiện tại
            }
        }

    #kiểm tra các trạng thái chuyển qua
    def write(self, vals):
        # 1. Kiểm tra xem người dùng có đang cố gắng thay đổi trường 'state' hay không
        coso = self.coso_id
        if 'trangthai' in vals:
            #Step1 Kiểm tra quyền chuyển trạng thái có hợp lệ
            coso_util.func_is_chuyen_trangthai(self,coso,self.trangthai,vals['trangthai'])
            #Step2: tinh toán cảnh báo
            new_state = vals.get('trangthai')
            # Quét qua từng bản ghi đang được cập nhật
            for rec in self:
                # 2. Nếu trạng thái ĐÍCH ĐẾN là "Đã xuất hóa đơn"
                if new_state == '3':
                    # 3. Kiểm tra trạng thái HIỆN TẠI (trước khi lưu)
                    if rec.trangthai not in ['10', '11','12']:
                        raise UserError("CẢNH BÁO: Học sinh chưa đóng tiền, không thể xuất hóa đơn!")
                if new_state in ['10', '11','12']:
                    # cập nhật đã đóng tiền:
                    vals['ngay_dong_hocphi'] = datetime.today()
                    vals['loai'] = new_state
                elif new_state in ['-1','0','2']:
                    vals['ngay_dong_hocphi'] = False



        # 4. Nếu vượt qua mọi bài kiểm tra, gọi hàm super() để Odoo thực hiện lưu vào Database
        return super().write(vals)



    def unlink(self):
        # Duyệt qua từng bản ghi học phí được chọn để xóa
        for rec in self:
            # Thay self bằng rec để kiểm tra trạng thái của từng dòng riêng biệt
            is_dl_locked = coso_util.func_is_dl_hocphi_locked(rec, rec.coso_id, rec.trangthai)

            if is_dl_locked == True:
                raise UserError(
                    " Bảng [Học phí] ở trạng thái này không cho phép xóa. Nếu thật sự cần sửa vui lòng liên hệ Quản trị phần mềm !.")

        # Vượt qua hết các kiểm tra thì mới cho phép xóa
        return super().unlink()









