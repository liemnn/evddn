from odoo import models, fields, api
from datetime import  timedelta,date
from odoo import Command
import uuid

from odoo.exceptions import UserError, AccessError

from .ekids_kehoach_copy_abstractmodel import KeHoachCopyAbstractModel



import logging
_logger = logging.getLogger(__name__)

try:
    from odoo.addons.ekids_func import string_util
    from odoo.addons.ekids_func import kehoach_util
    from odoo.addons.ekids_func import coso_util
    from odoo.addons.ekids_func import ngay_util
    from odoo.addons.ekids_func import giaovien_util

except ImportError as e:
    _logger.warning(f"Không thể import ekids_func.string_util: {e}")




class KeHoach(models.Model,KeHoachCopyAbstractModel):
    _name = 'ekids.kehoach'
    _description = 'Kết luận Đánh giá & Định hướng Kế hoạch'
    _order = 'tu_ngay desc, id desc'

    coso_id = fields.Many2one("ekids.coso", related="hocsinh_id.coso_id", string="Cơ sở", required=True,
                              ondelete="restrict")
    index = fields.Integer(string="STT", default=1, compute="_compute_index")
    # 1. THÔNG TIN HỌC SINH
    hocsinh_id = fields.Many2one('ekids.hocsinh', string="Họ và tên", required=True)  # [cite: 2]

    name = fields.Char(string="Tên",compute="_compute_name")
    ten = fields.Char(string="Tên")

    kehoach_linhvuc_ids = fields.One2many("ekids.kehoach_linhvuc",
                                          inverse_name="kehoach_id",
                                          string="Lĩnh vực và độ tuổi thuộc kết luận")


    ketluan_id = fields.Many2one('ekids.kehoach_ketluan', string="Kết luận", required=True)  # [cite: 2]

    kehoach_truoc_id = fields.Many2one(
        'ekids.kehoach',
        string='Kế hoạch trước nó',
    )


    trangthai = fields.Selection([
        (kehoach_util.KEHOACH_DANG_LAP, "Đang lập"),
        (kehoach_util.KEHOACH_DANG_PHEDUYET, "Đang kiểm duyệt"),
        (kehoach_util.KEHOACH_DANG_CANTHIEP, "Đang can thiệp"),
        (kehoach_util.KEHOACH_HET_HIEULUC, "Hết hiệu lực"),


    ], string="Trạng thái",default=kehoach_util.KEHOACH_DANG_LAP)



    trangthai_pheduyet = fields.Selection([
        (kehoach_util.PHEDUYET_DOI_DUYET, "Đợi phê duyệt"),
        (kehoach_util.PHEDUYET_CAN_DIEUCHINH, "Cần điều chỉnh"),
        (kehoach_util.PHEDUYET_DA_DUYET, "Đã được duyệt"),


    ], string="Trạng thái phê duyệt", default=kehoach_util.PHEDUYET_DOI_DUYET)


    tu_ngay = fields.Date(
        string="Từ ngày",
        required=True,
    )

    # Default = Hôm nay + 31 ngày (Dùng hàm lambda để tính toán nhanh)

    den_ngay = fields.Date(string="Đến ngày",
        required=True,
    )

    songay = fields.Integer(string="Số ngày", default=31)


    ngay_guiduyet = fields.Datetime(string="Ngày [Gửi duyệt]")
    ngay_duyet = fields.Datetime(string="Ngày [Duyệt]")
    ngay_ketthuc = fields.Datetime(string="Ngày [Kết thúc]")



    gv_kiemduyet_id = fields.Many2one('ekids.giaovien'
                                      , string="Giáo viên [Kiểm duyệt chuyên môn]"
                                      , compute="_compute_gv_kiemduyet_id"
                                      , store=False)

   # Đổi sang Many2many để nhận diện đúng tập hợp nhiều giáo viên
    gv_canthiep_ids = fields.Many2many(
        'ekids.giaovien',
        string="Giáo viên [Can thiệp]",
        compute="_compute_gv_canthiep_ids",
        store=False  # Không lưu trữ dưới DB, tính toán động theo Kết luận
    )

    gv_lapkehoach_id = fields.Many2one('ekids.giaovien'
                                      , string="Giáo viên [Lập kế hoạch/Can thiệp]", required=True)

    desc = fields.Html(string="Ý kiến phê duyệt")

    is_gui_pheduyet = fields.Boolean(compute="_compute_is_gui_pheduyet")
    is_chuyen_canthiep = fields.Boolean(compute="_compute_is_chuyen_canthiep")
    is_pheduyet = fields.Boolean(compute="_compute_is_pheduyet")
    is_kiemduyet = fields.Boolean(compute="_compute_is_kiemduyet")
    is_ketthuc = fields.Boolean(compute="_compute_is_ketthuc")

    is_readonly = fields.Boolean(compute="_compute_is_readonly")
    is_header_open = fields.Boolean(compute="_compute_is_header_open")
    is_show_wiget_canthiep = fields.Boolean(compute="_compute_is_show_wiget_canthiep")
    is_xoa = fields.Boolean(compute="_compute_is_xoa")
    is_chuyen_trangthai = fields.Boolean(compute="_compute_is_chuyen_trangthai")

    ngay_conlai_kehoach = fields.Integer(compute="_compute_ngay_conlai_kehoach", string="Ngày còn lại [Kế hoạch]")



    access_token = fields.Char(
        string="Thẻ truy cập nhanh",
        readonly=True,
        copy=False,
        default=lambda self: str(uuid.uuid4())
    )

    share_full_url = fields.Char("Chia sẻ full", compute="_compute_urls")
    share_short_url = fields.Char("Chia sẻ short", compute="_compute_urls")

    tong_muctieu = fields.Integer(compute="_compute_tong_ketqua_canthiep")
    tong_dat_canthiep = fields.Integer(compute="_compute_tong_ketqua_canthiep")
    tong_dat_kiemduyet = fields.Integer(compute="_compute_tong_ketqua_canthiep")
    tyle_dat_canthiep = fields.Integer(compute="_compute_tong_ketqua_canthiep")
    tyle_dat_kiemduyet = fields.Integer(compute="_compute_tong_ketqua_canthiep")

    nhanxet_gv = fields.Html(string="Nhận xét cuối tháng")
    nhanxet = fields.Html(string="Nhận xét cuối tháng")
    dinhhuong = fields.Html(string="Định hướng tháng tới")

    is_canthiep_ketluan = fields.Boolean( compute="_compute_is_canthiep_ketluan")
    is_nhanxet_gv = fields.Boolean(compute="_compute_is_nhanxet_gv")


    is_chung_kehoach = fields.Boolean(
        related='ketluan_id.is_chung_kehoach',
        string='Là kế hoạch chung',
        readonly=True,
    )

    gv_xacnhan_guiduyet_ids = fields.Many2many(
        'ekids.giaovien',
        'ekids_kehoach_gv_xacnhan_guiduyet_rel',
        'kehoach_id',
        'giaovien_id',
        string='Giáo viên đã xác nhận gửi duyệt',
        copy=False,
    )

    is_xacnhan_guiduyet = fields.Boolean(
        compute='_compute_is_xacnhan_guiduyet',
        string='Được phép xác nhận gửi duyệt',
    )


    is_da_xacnhan_guiduyet = fields.Boolean(
        compute='_compute_trangthai_xacnhan_chung',
        string='Đã xác nhận gửi duyệt',
    )

    thongbao_kehoach_chung = fields.Html(
        compute='_compute_trangthai_xacnhan_chung',
        string='Thông báo kế hoạch chung',
        sanitize=False,
    )

    @api.depends(
        'is_chung_kehoach',
        'ketluan_id.gv_canthiep_ids',
        'ketluan_id.gv_canthiep_ids.name',
        'gv_xacnhan_guiduyet_ids',
        'gv_xacnhan_guiduyet_ids.name',
    )
    @api.depends(
        'trangthai',
        'trangthai_pheduyet',
        'is_chung_kehoach',
        'ketluan_id.gv_canthiep_ids',
        'ketluan_id.gv_canthiep_ids.name',
        'gv_xacnhan_guiduyet_ids',
        'gv_xacnhan_guiduyet_ids.name',
    )


    def _compute_trangthai_xacnhan_chung(self):
        current_gvs = giaovien_util.func_get_giaoviens_tu_user(self)
        current_gv_ids = set(current_gvs.ids)

        for kh in self:
            is_cho_xacnhan = (
                    kh.trangthai == kehoach_util.KEHOACH_DANG_LAP
                    or kh.trangthai_pheduyet == kehoach_util.PHEDUYET_CAN_DIEUCHINH
            )

            if not kh.is_chung_kehoach or not is_cho_xacnhan:
                kh.is_da_xacnhan_guiduyet = False
                kh.thongbao_kehoach_chung = False
                continue

            assigned_gvs = kh.ketluan_id.gv_canthiep_ids
            confirmed_gvs = kh.gv_xacnhan_guiduyet_ids & assigned_gvs
            pending_gvs = assigned_gvs - confirmed_gvs

            kh.is_da_xacnhan_guiduyet = bool(current_gv_ids & set(confirmed_gvs.ids))

            if not assigned_gvs:
                kh.thongbao_kehoach_chung = (
                    '<div style="color:#b45309;font-size:13px;">'
                    'Kế hoạch đang lập là kế hoạch chung nhưng chưa có giáo viên nào được phân công trên Kết luận.'
                    '</div>'
                )
                continue

            total = len(assigned_gvs)
            done_count = len(confirmed_gvs)

            if confirmed_gvs:
                done_pills = "".join(
                    f'<span style="display:inline-flex;align-items:center;gap:4px;'
                    f'background:#dcfce7;color:#166534;border:1px solid #86efac;'
                    f'border-radius:999px;padding:2px 10px;font-size:12px;font-weight:600;">'
                    f'<i class="fa fa-check-circle"></i>{gv.name}</span>'
                    for gv in confirmed_gvs
                )
            else:
                done_pills = (
                    '<span style="font-size:12px;color:#64748b;font-style:italic;">Chưa có giáo viên nào xác nhận</span>'
                )

            if pending_gvs:
                pending_pills = "".join(
                    f'<span style="display:inline-flex;align-items:center;gap:4px;'
                    f'background:#fef3c7;color:#92400e;border:1px solid #fcd34d;'
                    f'border-radius:999px;padding:2px 10px;font-size:12px;font-weight:600;">'
                    f'<i class="fa fa-clock-o"></i>{gv.name}</span>'
                    for gv in pending_gvs
                )
            else:
                pending_pills = (
                    '<span style="display:inline-flex;align-items:center;gap:4px;'
                    f'background:#eff6ff;color:#1d4ed8;border:1px solid #bfdbfe;'
                    f'border-radius:999px;padding:2px 10px;font-size:12px;font-weight:600;">'
                    '<i class="fa fa-check"></i>Không còn (Đã đủ điều kiện gửi duyệt)</span>'
                )

            kh.thongbao_kehoach_chung = (
                f'<div style="display:flex;flex-direction:column;gap:8px;width:100%;">'
                f'  <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:10px;flex-wrap:wrap;">'
                f'    <div style="display:flex;align-items:flex-start;gap:8px;flex:1;min-width:220px;">'
                f'      <i class="fa fa-users" style="color:#d97706;font-size:16px;margin-top:2px;"></i>'
                f'      <div style="font-size:13px;color:#1e293b;line-height:1.45;">'
                f'        <strong>Kế hoạch chung:</strong> Kế hoạch chung cho nhiều giáo viên — cần đủ xác nhận của tất cả giáo viên sẽ tự động gửi duyệt'
                f'      </div>'
                f'    </div>'
                f'    <span style="background:#fff7ed;color:#c2410c;border:1px solid #fdba74;'
                f'    border-radius:999px;padding:2px 10px;font-size:12px;font-weight:700;white-space:nowrap;">'
                f'      Tiến độ: {done_count}/{total} Giáo viên'
                f'    </span>'
                f'  </div>'
                f'  <div style="display:flex;flex-direction:column;gap:6px;padding-left:24px;">'
                f'    <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">'
                f'      <span style="font-size:12.5px;font-weight:700;color:#166534;min-width:210px;">1. Giáo viên đã xác nhận:</span>'
                f'      {done_pills}'
                f'    </div>'
                f'    <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">'
                f'      <span style="font-size:12.5px;font-weight:700;color:#92400e;min-width:210px;">2. Giáo viên đang lập [Kế hoạch] chưa xác nhận xong:</span>'
                f'      {pending_pills}'
                f'    </div>'
                f'  </div>'
                f'</div>'
            )

    @api.depends(
        'trangthai',
        'trangthai_pheduyet',
        'is_chung_kehoach',
        'ketluan_id.gv_canthiep_ids',
        'ketluan_id.gv_kiemduyet_id',
    )
    def _compute_is_xacnhan_guiduyet(self):
        user = self.env.user
        is_admin = user.has_group('base.group_system')
        giaoviens = giaovien_util.func_get_giaoviens_tu_user(self)
        gv_ids = set(giaoviens.ids)
        user_gv_ids = set(giaoviens.filtered(lambda g: g.user_id.id == user.id).ids) or gv_ids

        for kh in self:
            dang_soan_thao = (
                    kh.trangthai == kehoach_util.KEHOACH_DANG_LAP
                    or kh.trangthai_pheduyet == kehoach_util.PHEDUYET_CAN_DIEUCHINH
            )
            if not kh.is_chung_kehoach or not dang_soan_thao:
                kh.is_xacnhan_guiduyet = False
                continue

            ketluan = kh.ketluan_id
            gv_kiemduyet_id = ketluan.gv_kiemduyet_id.id if ketluan and ketluan.gv_kiemduyet_id else False
            if gv_kiemduyet_id and gv_kiemduyet_id in gv_ids and not is_admin:
                kh.is_xacnhan_guiduyet = False
                continue

            assigned_ids = set(ketluan.gv_canthiep_ids.ids) if ketluan else set()
            kh.is_xacnhan_guiduyet = bool(is_admin or (user_gv_ids & assigned_ids))

    def action_xacnhan_gui_duyet(self):
        current_gvs = giaovien_util.func_get_giaoviens_tu_user(self)
        for rec in self:
            if not rec.is_chung_kehoach:
                rec.action_gui_pheduyet()
                continue

            if not (
                    rec.trangthai == kehoach_util.KEHOACH_DANG_LAP
                    or rec.trangthai_pheduyet == kehoach_util.PHEDUYET_CAN_DIEUCHINH
            ):
                continue

            assigned_gvs = rec.ketluan_id.gv_canthiep_ids
            matched_gvs = current_gvs & assigned_gvs
            if not matched_gvs and not self.env.user.has_group('base.group_system'):
                raise UserError("Bạn không nằm trong danh sách giáo viên được phân công của kế hoạch chung này.")

            gvs_to_add = matched_gvs or assigned_gvs[:1]
            rec.write({'gv_xacnhan_guiduyet_ids': [Command.link(gv.id) for gv in gvs_to_add]})

            confirmed_gvs = rec.gv_xacnhan_guiduyet_ids & assigned_gvs
            pending_gvs = assigned_gvs - confirmed_gvs

            if assigned_gvs and not pending_gvs:
                rec.action_gui_pheduyet()

    def action_huy_xacnhan_gui_duyet(self):
        current_gvs = giaovien_util.func_get_giaoviens_tu_user(self)
        for rec in self:
            if not rec.is_chung_kehoach:
                continue
            matched_gvs = current_gvs & rec.gv_xacnhan_guiduyet_ids
            if matched_gvs:
                rec.write({'gv_xacnhan_guiduyet_ids': [Command.unlink(gv.id) for gv in matched_gvs]})

    def _compute_is_nhanxet_gv(self):
        for kh in self:
            is_nhanxet_gv = False
            if kh.trangthai == kehoach_util.KEHOACH_DANG_CANTHIEP:
               is_nhanxet_gv = True
            kh.is_nhanxet_gv =is_nhanxet_gv
    def _compute_is_canthiep_ketluan(self):
        for kh in self:
            is_canthiep_ketluan = True
            if kh.coso_id.is_canthiep_ketluan == False:
                if kh.trangthai == kehoach_util.KEHOACH_DANG_LAP:
                    is_canthiep_ketluan = False
            kh.is_canthiep_ketluan =is_canthiep_ketluan


    @api.depends(
        'kehoach_linhvuc_ids.kehoach_muctieu_ids.trangthai',
        'kehoach_linhvuc_ids.kehoach_muctieu_ids.trangthai_kiemduyet'
    )

    def _compute_tong_ketqua_canthiep(self):
        for kh in self:
            muctieus = kh.kehoach_linhvuc_ids.kehoach_muctieu_ids
            tong_mt = len(muctieus)

            if tong_mt > 0:
                dat_ct = 0
                dat_kd = 0

                # Duyệt 1 vòng duy nhất trên RAM để đếm cả 2 chỉ số
                for m in muctieus:
                    # 1. Đếm đạt can thiệp thực tế
                    is_dat_canthiep = (m.trangthai == '1')
                    if is_dat_canthiep:
                        dat_ct += 1

                    # 2. Đếm đạt kiểm duyệt:
                    # Nếu đã kiểm duyệt (khác '0') -> lấy theo kết quả kiểm duyệt ('1')
                    # Nếu chưa kiểm duyệt ('0')     -> fallback lấy theo kết quả can thiệp

                    if m.trangthai_kiemduyet == '1':
                        dat_kd += 1
                    elif m.trangthai_kiemduyet == '0':
                        if (is_dat_canthiep
                                and kh.trangthai == kehoach_util.KEHOACH_HET_HIEULUC):
                            dat_kd += 1

                kh.tong_muctieu = tong_mt
                kh.tong_dat_canthiep = dat_ct
                kh.tong_dat_kiemduyet = dat_kd
                kh.tyle_dat_canthiep = round((dat_ct / tong_mt) * 100)
                kh.tyle_dat_kiemduyet = round((dat_kd / tong_mt) * 100)
            else:
                kh.tong_muctieu = 0
                kh.tong_dat_canthiep = 0
                kh.tong_dat_kiemduyet = 0
                kh.tyle_dat_canthiep = 0
                kh.tyle_dat_kiemduyet = 0

    def _compute_ngay_conlai_kehoach(self):
        today = date.today()
        for kh in self:
            so_ngay = 0
            if kh.trangthai == kehoach_util.KEHOACH_DANG_CANTHIEP:
                so_ngay = (kh.den_ngay - today).days
                if so_ngay <= 0:
                    so_ngay=0
            kh.ngay_conlai_kehoach = so_ngay

    @api.depends('access_token')
    def _compute_urls(self):
        base_url = self.env["ir.config_parameter"].sudo().get_param("web.base.url")
        for rec in self:
            if rec.access_token:
                token = rec.access_token
            else:
                token = str(uuid.uuid4())  # Fallback an toàn
                rec.access_token = token
            rec.share_short_url = f"{base_url}/kehoach/0/{token}"
            rec.share_full_url = f"{base_url}/kehoach/1/{token}"

    def _compute_is_xoa(self):
        for record in self:
            is_xoa = False
            if self.env.user._is_admin():
                is_xoa = True
            else:
                if (self.trangthai == kehoach_util.KEHOACH_DANG_LAP
                        or self.trangthai_pheduyet == kehoach_util.PHEDUYET_CAN_DIEUCHINH):
                    is_xoa = True

            record.is_xoa = is_xoa
    def _compute_is_show_wiget_canthiep(self):
        for record in self:
            is_show_wiget_canthiep = False
            if (record.trangthai == kehoach_util.KEHOACH_DANG_CANTHIEP
                or record.trangthai == kehoach_util.KEHOACH_HET_HIEULUC):
                is_show_wiget_canthiep =True
            record.is_show_wiget_canthiep = is_show_wiget_canthiep

    def _compute_is_header_open(self):
        for record in self:
            is_header_open = False
            if (record.trangthai == kehoach_util.KEHOACH_DANG_LAP
                    or record.trangthai_pheduyet == kehoach_util.PHEDUYET_CAN_DIEUCHINH):
                is_header_open = True
            record.is_header_open = is_header_open

    def _compute_is_readonly(self):
        user = self.env.user
        is_admin = user.has_group('base.group_system')
        giaoviens = giaovien_util.func_get_giaoviens_tu_user(self)
        for record in self:

            is_readonly= True
            if is_admin:
                is_readonly = False
            else:
                if (record.trangthai == kehoach_util.KEHOACH_DANG_LAP
                    or record.trangthai_pheduyet == kehoach_util.PHEDUYET_CAN_DIEUCHINH):
                    giaoviens = self.ketluan_id.gv_canthiep_ids
                    user_ids = giaoviens.mapped('user_id').ids
                    if user.id in user_ids:
                        is_readonly = False
                else:
                    if (record.trangthai == kehoach_util.KEHOACH_DANG_PHEDUYET
                        and record.trangthai_pheduyet == kehoach_util.PHEDUYET_DOI_DUYET):
                        giaovien = self.ketluan_id.gv_kiemduyet_id
                        if giaovien.id in giaoviens.ids:
                            is_readonly= False


            record.is_readonly = is_readonly

    def _compute_is_chuyen_trangthai(self):
        user = self.env.user
        is_admin = user.has_group('base.group_system')
        giaoviens = giaovien_util.func_get_giaoviens_tu_user(self)
        for record in self:

            is_chuyen_trangthai= False
            if is_admin:
                is_chuyen_trangthai = True
            else:

                giaovien = self.ketluan_id.gv_kiemduyet_id
                if giaovien.id in giaoviens.ids:
                    is_chuyen_trangthai= True

            record.is_chuyen_trangthai = is_chuyen_trangthai

    @api.depends("tu_ngay")
    def _compute_name(self):
        for record in self:
            if string_util._is_char_empty(record.ten) == False:
                record.name = record.ten
                continue
            if not record.tu_ngay:
                record.name = ""
                continue

            tu_ngay = record.tu_ngay
            day = tu_ngay.day
            month_current = tu_ngay.month
            year_current = tu_ngay.year

            # Tính tháng & năm tiếp theo bằng timedelta
            first_day_of_month = tu_ngay.replace(day=1)
            next_month_date = first_day_of_month + timedelta(days=32)
            month_next = next_month_date.month
            year_next = next_month_date.year

            # TRƯỜNG HỢP 1: Trước ngày 15 -> "Kế hoạch tháng X/YYYY"
            if day < 15:
                record.name = f"Tháng {month_current}/{year_current}"

            # TRƯỜNG HỢP 2: Từ 15 đến 25 -> "Kế hoạch tháng X+Y/YYYY"
            elif 15 <= day <= 25:
                # Nếu cùng năm (VD: Tháng 7+8/2026)
                if year_current == year_next:
                    record.name = f"Tháng {month_current}+{month_next}/{year_current}"
                # Nếu giao năm (VD: Tháng 12/2026 + 1/2027)
                else:
                    record.name = f"Tháng {month_current}/{year_current} + {month_next}/{year_next}"

            # TRƯỜNG HỢP 3: Lớn hơn 25 -> "Kế hoạch tháng Y/YYYY" (tháng tiếp theo)
            else:
                record.name = f"Tháng {month_next}/{year_next}"




    @api.depends("ketluan_id")
    def _compute_gv_kiemduyet_id(self):
        for record in self:
            record.gv_kiemduyet_id = record.ketluan_id.gv_kiemduyet_id

    @api.depends(
        'ketluan_id',
        'ketluan_id.is_chung_kehoach',
        'ketluan_id.gv_canthiep_ids',
        'gv_lapkehoach_id',
    )
    def _compute_gv_canthiep_ids(self):
        for rec in self:
            ketluan = rec.ketluan_id
            if ketluan and ketluan.is_chung_kehoach:
                rec.gv_canthiep_ids = ketluan.gv_canthiep_ids
            elif rec.gv_lapkehoach_id:
                rec.gv_canthiep_ids = [Command.set(rec.gv_lapkehoach_id.ids)]
            else:
                rec.gv_canthiep_ids = [Command.clear()]

    def _compute_is_gui_pheduyet(self):
        user = self.env.user
        is_admin = user.has_group('base.group_system')
        for kehoach in self:
            is_gui_pheduyet = False
            ketluan = kehoach.ketluan_id

            is_trangthai = (
                    kehoach.trangthai == kehoach_util.KEHOACH_DANG_LAP
                    or kehoach.trangthai_pheduyet == kehoach_util.PHEDUYET_CAN_DIEUCHINH
            )

            if is_trangthai:
                if ketluan and ketluan.is_chung_kehoach:
                    # Kế hoạch chung: ẩn nút gửi duyệt trực tiếp, chỉ admin mới được thấy (vẫn theo trạng thái)
                    is_gui_pheduyet = bool(is_admin)  # ản đi trừ admin
                elif ketluan and ketluan.is_quytrinh_kiemduyet is False:
                    is_gui_pheduyet = False
                else:
                    giaoviens = ketluan.gv_canthiep_ids
                    if giaoviens:
                        user_ids = giaoviens.mapped('user_id').ids
                        is_gui_pheduyet = bool(is_admin or user.id in user_ids)

            kehoach.is_gui_pheduyet = is_gui_pheduyet

    def _compute_is_chuyen_canthiep(self):
        user = self.env.user
        is_admin = user.has_group('base.group_system')
        for kehoach in self:
            is_chuyen_canthiep = False
            if (kehoach.trangthai== kehoach_util.KEHOACH_DANG_LAP or
                kehoach.trangthai_pheduyet == kehoach_util.PHEDUYET_CAN_DIEUCHINH):
                giaoviens =kehoach.ketluan_id.gv_canthiep_ids
                user_ids = giaoviens.mapped('user_id').ids
                ketluan = kehoach.ketluan_id
                if (ketluan
                        and ketluan.is_quytrinh_kiemduyet == False
                        and user.id in user_ids):
                    is_chuyen_canthiep = True
                elif is_admin:
                    is_chuyen_canthiep = True
                else:
                    is_chuyen_canthiep = False
            else:
                is_chuyen_canthiep= False

            kehoach.is_chuyen_canthiep =is_chuyen_canthiep

    def _compute_is_pheduyet(self):
        user = self.env.user
        is_admin = user.has_group('base.group_system')
        giaoviens = giaovien_util.func_get_giaoviens_tu_user(self)
        for kehoach in self:
            if (kehoach.trangthai == kehoach_util.KEHOACH_DANG_PHEDUYET
                and kehoach.trangthai_pheduyet == kehoach_util.PHEDUYET_DOI_DUYET):
                if (is_admin or  kehoach.ketluan_id.gv_kiemduyet_id.id in giaoviens.ids):
                    kehoach.is_pheduyet = True
                else:
                    kehoach.is_pheduyet = False
            else:
                kehoach.is_pheduyet = False



    def _compute_is_kiemduyet(self):
        user = self.env.user
        is_admin = user.has_group('base.group_system')
        giaoviens=giaovien_util.func_get_giaoviens_tu_user(self)
        for kehoach in self:
            ketluan = kehoach.ketluan_id
            is_kiemduyet = False
            if (kehoach.trangthai == kehoach_util.KEHOACH_DANG_CANTHIEP and ketluan):
                if is_admin:
                    is_kiemduyet = True
                else:
                    if kehoach.is_ketthuc == True:
                        if (ketluan.is_quytrinh_kiemduyet == True
                              and ketluan.is_danhgia_ketqua_canthiep == True):
                            if kehoach.ketluan_id.gv_kiemduyet_id.id in giaoviens.ids:
                                is_kiemduyet = True

            kehoach.is_kiemduyet = is_kiemduyet

    def _compute_is_ketthuc(self):
        user = self.env.user
        is_admin = user.has_group('base.group_system')
        giaoviens=giaovien_util.func_get_giaoviens_tu_user(self)
        for kehoach in self:
            ketluan = kehoach.ketluan_id
            is_ketthuc = False
            if kehoach.trangthai == kehoach_util.KEHOACH_DANG_CANTHIEP:
                if is_admin:
                    is_ketthuc = True
                elif (ketluan
                      and (ketluan.is_quytrinh_kiemduyet == False
                           or ketluan.is_danhgia_ketqua_canthiep == False)):
                      if kehoach.gv_lapkehoach_id.id in giaoviens.ids:
                          is_ketthuc = True

                elif (ketluan
                      and ketluan.is_quytrinh_kiemduyet == True
                      and ketluan.is_danhgia_ketqua_canthiep == True):
                     if kehoach.ketluan_id.gv_kiemduyet_id.id in giaoviens.ids:
                         is_ketthuc = True
            kehoach.is_ketthuc = is_ketthuc


    def _compute_kehoach_linhvuc(self):
        for record in self:
            record.kehoach_linhvuc_ids = record.ketluan_id.kehoach_linhvuc_ids


    def _compute_index(self):
        index = len(self)
        for record in self:
            record.index = index
            index -= 1

    @api.onchange("tu_ngay")
    def _onchage_tu_ngay(self):
        for record in self:
            if record.tu_ngay:
                record.den_ngay = record.tu_ngay + timedelta(days=30)
            else:
                # Nếu người dùng xóa Từ ngày, có thể tự động xóa luôn Đến ngày cho đồng bộ
                record.den_ngay = False


    @api.onchange("den_ngay")
    def _onchage_den_ngay(self):
        for record in self:
            if record.tu_ngay and record.den_ngay:
                # Đóng ngoặc và thêm .days để lấy số nguyên
                record.songay = (record.den_ngay - record.tu_ngay).days + 1
            else:
                # Nếu 1 trong 2 ô ngày bị trống, set số ngày về 0
                record.songay = 0
    def func_kiemtra_kehoach_trung_thoigian(self):

        self.ensure_one()

        # Chốt chặn an toàn: Nếu chưa điền đủ ngày thì không kiểm tra để tránh lỗi
        if not self.tu_ngay or not self.den_ngay:
            return False

        giaovien = self.gv_lapkehoach_id
        if not self.gv_lapkehoach_id:
            giaovien = giaovien_util.func_get_giaovien_tu_user(self)

        # 1. Khởi tạo Domain lọc các kế hoạch có khoảng thời gian giao nhau
        domain = [
            ('tu_ngay', '<=', fields.Date.to_date(self.den_ngay)),
            ('den_ngay', '>=', fields.Date.to_date(self.tu_ngay)),
        ]

        if giaovien:
            domain.append(('gv_lapkehoach_id', '=', giaovien.id))

        # 2. Định hướng nghiệp vụ bổ sung (Tùy chọn gom cụm dữ liệu):
        # Thông thường sẽ chỉ xét trùng lịch trên cùng 1 Học sinh hoặc cùng 1 Cơ sở.
        # Nếu anh muốn xét trùng lịch của riêng học sinh đó, hãy mở comment dòng dưới:
        if self.hocsinh_id:
            domain.append(('hocsinh_id', '=', self.hocsinh_id.id))


        # 3. CHỐT CHẶN CHÍ MẠNG: Nếu là kế hoạch đã có ID (hành động sửa/ghi lại)
        # thì phải loại trừ chính bản ghi hiện tại ra khỏi danh sách tìm kiếm, tránh tự trùng với chính mình.
        if self.id:
            domain.append(('id', '!=', self.id))

        # 4. Sử dụng search_count để đếm số bản ghi trùng lặp (Tối ưu hiệu năng, không tốn RAM load dữ liệu)
        trung_lich_count = self.env['ekids.kehoach'].search_count(domain)

        # Trả về True nếu số lượng > 0 (Có trùng), ngược lại trả về False
        return trung_lich_count > 0




    def func_danhsach_kehoach_muctieu(self, kehoach_id):
        domain = [('kehoach_id', '=', kehoach_id)]
        muctieus = self.env['ekids.kehoach_muctieu'].search(domain)
        return muctieus
    def func_danhsach_muctieu(self,linhvuc_id,tuoi_id):
        domain =[('linhvuc_id','=',linhvuc_id)]
        if tuoi_id:
            domain.append(('tuoi_id', '=', tuoi_id))
        muctieus = self.env['ekids.ct_muctieu'].search(domain)
        return muctieus

    def action_xem_ketluan(self):
        kehoach = self.env['ekids.kehoach'].browse(self.id)
        if kehoach:

            form_view_id = self.env.ref('ekids_canthiep.kehoach_ketluan_form').id
            return {
                'type': 'ir.actions.act_window',
                'name': 'XEM KẾT LUẬN',
                'res_model': 'ekids.kehoach_ketluan',
                'view_mode': 'form',
                'res_id':kehoach.ketluan_id.id,
                'views': [(form_view_id, 'form')],
                'target': 'new',
                'domain': [('coso_id', '=', kehoach.coso_id.id)],
                'context': {
                    'default_coso_id': kehoach.coso_id.id,
                    'default_hocsinh_id': kehoach.hocsinh_id.id,
                    # 🌟 THÊM 3 DÒNG CHỐT CHẶN DƯỚI ĐÂY ĐỂ KHÓA ĐỂN FORM VIEW
                    'edit': False,  # 🚫 Tắt hoàn toàn tính năng và ẩn nút [Sửa]
                    'create': False,  # 🚫 Tắt tính năng và ẩn nút [Tạo mới]
                    'delete': False,  # 🚫 Tắt tính năng và ẩn nút [Xóa]

                },
            }

    def action_gui_pheduyet(self):
        for rec in self:
            if (rec.trangthai == kehoach_util.KEHOACH_DANG_LAP
                    or rec.trangthai_pheduyet == kehoach_util.PHEDUYET_CAN_DIEUCHINH):
                data ={
                    'trangthai': kehoach_util.KEHOACH_DANG_PHEDUYET,
                    'trangthai_pheduyet': kehoach_util.PHEDUYET_DOI_DUYET,
                    'ngay_guiduyet': fields.Date.today(),
                }
                rec.write(data)



    def action_pheduyet_dat(self):
        for rec in self:
            if (rec.trangthai == kehoach_util.KEHOACH_DANG_PHEDUYET
                    or rec.trangthai == kehoach_util.KEHOACH_DANG_LAP):
                data={
                    'trangthai_pheduyet': kehoach_util.PHEDUYET_DA_DUYET,
                    'trangthai': kehoach_util.KEHOACH_DANG_CANTHIEP,
                }
                rec.write(data)

    def action_pheduyet_khongdat(self):
        for rec in self:
            if rec.trangthai == kehoach_util.KEHOACH_DANG_PHEDUYET:
                rec.write({
                    'trangthai_pheduyet': kehoach_util.PHEDUYET_CAN_DIEUCHINH,
                    'gv_xacnhan_guiduyet_ids': [Command.clear()],
                })
    def action_xoa(self):
        coso =self.coso_id
        if self.env.user._is_admin():
            self.unlink()
        else:
            if (self.trangthai == kehoach_util.KEHOACH_DANG_LAP
                or self.trangthai_pheduyet == kehoach_util.PHEDUYET_CAN_DIEUCHINH):
                self.unlink()
            else:
                raise UserError ("Kế hoạch đang ở trạng thái không cho phép xóa")

        if coso:
            url = coso.action_danhsach_hocsinh_lap_kehoach()
            if url:
                return url




    def action_xem_kehoachs(self):

        list_view_id = self.env.ref('ekids_canthiep.kehoach_hocsinh_inherit_list').id
        hocsinh_ids = kehoach_util.func_get_ids_hocsinh_theo_vaitro(self)
        domain =[('coso_id', '=', self.coso_id.id)]
        if hocsinh_ids:
            domain = [('coso_id', '=', self.coso_id.id),('id','in',hocsinh_ids)]
        return {
            'type': 'ir.actions.act_window',
            'name': 'DANH SÁCH',
            'res_model': 'ekids.hocsinh',
            'view_mode': 'list',
            'views': [(list_view_id, 'list')],
            'target': 'current',
            'domain': domain,
            'context': {
                'default_coso_id': self.coso_id.id,
                'search_default_trangthai': '1',
            },
        }

    def action_gui_duyet_ketqua_kehoach(self):
        self.ensure_one()
        if self.trangthai == kehoach_util.KEHOACH_DANG_CANTHIEP:
            kehoach = self.env['ekids.kehoach'].browse(self.id)
            if kehoach:
                kehoach._write({"trangthai":kehoach_util.KEHOACH_HET_HIEULUC})


        list_view_id = self.env.ref('ekids_canthiep.kehoach_hocsinh_inherit_list').id
        hocsinh_ids = kehoach_util.func_get_ids_hocsinh_theo_vaitro(self)
        domain =[('coso_id', '=', self.coso_id.id)]
        if hocsinh_ids:
            domain = [('coso_id', '=', self.coso_id.id),('id','in',hocsinh_ids)]
        return {
            'type': 'ir.actions.act_window',
            'name': 'DANH SÁCH',
            'res_model': 'ekids.hocsinh',
            'view_mode': 'list',
            'views': [(list_view_id, 'list')],
            'target': 'current',
            'domain': domain,
            'context': {
                'default_coso_id': self.coso_id.id,
                'search_default_trangthai': '1',
            },
        }



    def action_xem_kehoach(self):

        return {
            'type': 'ir.actions.act_window',
            'name': 'LẬP KẾ HOẠCH',
            'res_model': 'ekids.kehoach',
            'view_mode': 'form',
            'res_id': self.id,

            'target': 'current',
            'domain': [('coso_id', '=', self.coso_id.id)],
            'context': {
                'default_coso_id': self.coso_id.id,
                'default_hocsinh_id': self.hocsinh_id.id
            },
        }

    def action_canthiep(self):
        return False

    def action_ketthuc_kehoach(self):
        """Mở Popup cho phép nhập nhận xét và định hướng trước khi đóng kế hoạch"""
        self.ensure_one()
        view_id = self.env.ref('ekids_canthiep.kehoach_ketthuc_form').id
        if (string_util._is_char_empty(self.nhanxet_gv) == False
            and string_util._is_char_empty(self.nhanxet) == True) :
            self.write({'nhanxet': self.nhanxet_gv})
        return {
            'name': f'Đánh giá & Kết thúc kế hoạch: {self.name}',
            'type': 'ir.actions.act_window',
            'res_model': 'ekids.kehoach',
            'res_id': self.id,
            'view_mode': 'form',
            'views': [(view_id, 'form')],
            'target': 'new',
            'context': self.env.context,
        }


    def action_xacnhan_ketthuc_kehoach(self):
        if self.trangthai == kehoach_util.KEHOACH_DANG_CANTHIEP:
            if self.is_ketthuc == True:
                self.trangthai = kehoach_util.KEHOACH_HET_HIEULUC

    def action_nhanxet_gv_kehoach(self):
        self.ensure_one()
        form_view_id = self.env.ref('ekids_canthiep.kehoach_nhanxet_gv_form').id
        url= {
            'name': 'Thêm lĩnh vực can thiệp',
            'type': 'ir.actions.act_window',
            'res_model': 'ekids.kehoach',
            'view_mode': 'form',
            'views': [(form_view_id, 'form')],
            'res_id': self.id,
            'target': 'new',  # 🌟 Bắt buộc 'new' để hiển thị dạng POPUP Modal
            'context': {
                'default_kehoach_id': self.id,
            }
        }
        return url

    def action_xacnhan_nhanxet_gv_kehoach(self):
        return None

    def action_lap_kehoach_6thang(self):
        self.ensure_one()
        form_view_id = self.env.ref('ekids_canthiep.kehoach_ketluan_kehoach_6thang_form').id

        return {
            'name': 'Thêm lĩnh vực can thiệp',
            'type': 'ir.actions.act_window',
            'res_model': 'ekids.kehoach_ketluan',
            'view_mode': 'form',
            'views': [(form_view_id, 'form')],
            'res_id': self.ketluan_id.id,
            'target': 'new',
            'flags': {
                'initial_mode': 'edit',  # 🌟 CHUẨN ODOO: Bắt buộc mở thẳng vào chế độ EDIT
            },
            'context': {
                'default_kehoach_id': self.id,
                'form_view_initial_mode': 'edit',  # Bổ sung cho các bản Odoo cũ/mới tương thích
                'create': True,
                'edit': True,
            }
        }

    def action_luu_refresh_lai_kehoach(self):
        """Hàm đóng popup và ép trình duyệt refresh lại trang phía dưới"""
        self.ensure_one()
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }


    def action_khoitao_lai_kehoach(self):
        self.ensure_one()
        hocsinh = self.hocsinh_id


        if not hocsinh:
            raise UserError("Không tìm thấy thông tin Học sinh để khởi tạo lại kế hoạch!")

        # BƯỚC 2: Xóa kế hoạch cũ
        self.unlink()

        # Ép Odoo xóa hoàn toàn bản ghi xuống DB ngay lập tức để làm sạch bộ nhớ Cache
        self.env.flush_all()

        url =hocsinh.action_lap_kehoach()
        return url

    def write(self, vals):
        if self.env.is_admin():
            if vals.get('trangthai') == kehoach_util.KEHOACH_DANG_PHEDUYET:
                vals['trangthai_pheduyet'] = kehoach_util.PHEDUYET_DOI_DUYET
        return super(KeHoach, self).write(vals)














