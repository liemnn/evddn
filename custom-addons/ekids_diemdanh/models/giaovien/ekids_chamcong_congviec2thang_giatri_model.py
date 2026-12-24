from odoo import models, fields, api, _
import re
from datetime import date

import calendar
from .ekids_chamcong_func_abstractmodel import  ChamCongFuncAbstractModel




import logging
_logger = logging.getLogger(__name__)
try:
    from odoo.addons.ekids_func import string_util
    from odoo.addons.ekids_func import giaovien_util
    from odoo.addons.ekids_func import nghile_util
    from odoo.addons.ekids_func import coso_util
    from odoo.addons.ekids_func import ngay_util
except ImportError as e:
    _logger.warning(f"Không thể import ekids_func.string_util: {e}")



class ChamCongCongViec2ThangGiaTri(models.Model,ChamCongFuncAbstractModel):
    _name = "ekids.chamcong_congviec2thang_giatri"
    _description = "Chấm công giáo viên"
    _order = "giaovien_id asc"

    sequence = fields.Integer(string="TT", compute="_compute_sequence")
    coso_id = fields.Many2one("ekids.coso", string="Cơ sở",required=True)
    name = fields.Char(string="Học sinh",compute="_compute_name")
    chamcong_loai2thang_id = fields.Many2one("ekids.chamcong_loai2thang", string="Thuộc",required=True, ondelete="cascade")
    giaovien_id = fields.Many2one('ekids.giaovien', string="Họ và tên",
                                 domain="[('coso_id','=',coso_id)]",required=True,ondelete="cascade")
    d1=fields.Float('1', digits=(6, 3))
    for day in range(1, 32):
        locals()[f'd{day}'] = fields.Char(
            string=str(day),

            default="")
        locals()[f'is_d{day}_nghi'] = fields.Boolean(
            string="Nghỉ",
            compute="_compute_all_is_d_nghi",
            store=False,
            default=True
        )

    tong_str = fields.Char(string="Tổng", compute="_compute_tong")

    tong = fields.Float(string="Tổng", compute="_compute_tong", digits=(10, 3),store=True,default=0)

    tong1 = fields.Float(string="Tổng", digits=(10, 3), store=True, default=0)
    tong2 = fields.Float(string="Tổng", digits=(10, 3), store=True, default=0)
    tong3 = fields.Float(string="Tổng", digits=(10, 3), store=True, default=0)

    # 🌟 OVERRIDE export_data: Áp dụng cho cả d1..d31 và các cột tổng (tong, tong1, tong2, tong3)


    @api.model
    def export_data(self, fields_to_export):
        response = super().export_data(fields_to_export)
        datas = response.get("datas", [])
        if not datas:
            return response

        day_col_map = {}
        total_indices = set()
        total_fields = {"tong", "tong1", "tong2", "tong3"}

        for idx, field_path in enumerate(fields_to_export):
            field_name = field_path.split("/")[0].split(".")[0]
            match = re.match(r"^d(\d{1,2})$", field_name)
            if match:
                day_num = int(match.group(1))
                if 1 <= day_num <= 31:
                    day_col_map[idx] = day_num
            elif field_name in total_fields:
                total_indices.add(idx)

        record_ids = response.get("ids") or self.ids
        records = self.browse(record_ids) if record_ids else self
        hoatdong_cache = {}

        for row_idx, row in enumerate(datas):
            rec = records[row_idx] if row_idx < len(records) else self.browse()
            coso = rec.coso_id if rec else self.env["ekids.coso"]
            giaovien = rec.giaovien_id if rec else self.env["ekids.giaovien"]
            loai2thang = rec.chamcong_loai2thang_id if rec else False

            nam = thang = None
            if loai2thang:
                try:
                    nam = int(loai2thang.nam)
                    thang = int(loai2thang.thang)
                except (ValueError, TypeError, AttributeError):
                    nam = thang = None

            max_day = calendar.monthrange(nam, thang)[1] if (nam and thang) else None

            for idx, cell_val in enumerate(row):
                if idx in total_indices:
                    try:
                        val_float = float(cell_val)
                        row[idx] = "" if val_float <= 0.0 else f"{val_float:g}"
                    except (ValueError, TypeError):
                        pass
                    continue

                if idx not in day_col_map:
                    continue

                try:
                    val_float = float(cell_val)
                    row[idx] = "" if val_float <= 0.0 else f"{val_float:g}"
                except (ValueError, TypeError):
                    if cell_val in (None, False):
                        row[idx] = ""

                if not (coso and nam and thang):
                    continue

                day_num = day_col_map[idx]
                if day_num > max_day:
                    row[idx] = ""
                    continue

                ngay = date(nam, thang, day_num)
                cache_key = (coso.id, ngay)
                if cache_key not in hoatdong_cache:
                    hoatdong_cache[cache_key] = bool(
                        coso_util.func_is_coso_hoatdong(coso, ngay)
                    )

                if not hoatdong_cache[cache_key]:
                    row[idx] = ""
                    continue

                if giaovien:
                    dilam_tungay = getattr(giaovien, "dilam_tungay", False)
                    dilam_denngay = getattr(giaovien, "dilam_denngay", False)
                    if dilam_tungay and ngay < dilam_tungay:
                        row[idx] = ""
                    elif dilam_denngay and ngay > dilam_denngay:
                        row[idx] = ""

        return response

    @api.depends(
        'd1', 'd2', 'd3', 'd4', 'd5', 'd6', 'd7', 'd8', 'd9', 'd10',
        'd11', 'd12', 'd13', 'd14', 'd15', 'd16', 'd17', 'd18', 'd19', 'd20',
        'd21', 'd22', 'd23', 'd24', 'd25', 'd26', 'd27', 'd28', 'd29', 'd30', 'd31'
    )
    def _compute_tong(self):
        for record in self:
            dm_chamcong = record.chamcong_loai2thang_id.chamcong_loai_id.dm_chamcong_id
            lamtron=1
            if dm_chamcong:
                lamtron = int(dm_chamcong.lamtron)
            tong = 0.0
            tong1 = 0.0
            tong2 = 0.0
            tong3 = 0.0
            for i in range(1, 32):
                giatri_str = getattr(record, f'd{i}', None)
                giatri = 0.0
                try:
                    giatri = round(float(giatri_str), lamtron) if giatri_str not in (None, '') else 0.0
                except (ValueError, TypeError):
                    giatri = 0.0
                giatri = round(giatri, lamtron)

                # tinh toan ca 1, 2, 3 trong ngay
                # tinh toan ca 1, 2, 3 trong ngay
                if giatri > 0:
                    # 1. Tự động rót vào tong1 (dù là 0.5 hay 1.5 thì min() sẽ tự lo liệu)
                    tong1 = tong1 + min(giatri, 1.0)

                    # 2. Tự động rót phần dư vào tong2
                    phan_du_1 = max(0.0, giatri - 1.0)
                    tong2 = tong2 + min(phan_du_1, 1.0)

                    # 3. Tự động rót phần dư vào tong3 (Đã sửa lỗi chặn tối đa 1.0)
                    phan_du_2 = max(0.0, giatri - 2.0)
                    tong3 = tong3 + float(phan_du_2)


                tong = tong + giatri

            # Gộp tất cả giá trị vào một từ điển duy nhất và update một lần duy nhất
            record.write({
                "tong_str": str(round(tong, lamtron)),
                "tong": round(tong, lamtron),
                "tong1": round(tong1, lamtron),
                "tong2": round(tong2, lamtron),
                "tong3": round(tong3, lamtron)
            })


    def _compute_sequence(self):
        index =1
        for record in self:
            record.sequence = index
            index +=1

    def _compute_name(self):
        for record in self:
            if record.giaovien_id:
                record.name = record.giaovien_id.name
            else:
                record.name =""




    def _compute_all_is_d_nghi(self):
        nam = int(self.chamcong_loai2thang_id.nam)
        thang = int(self.chamcong_loai2thang_id.thang)
        days = ngay_util.func_get_cacngay_trong_thang(nam,thang)
        ngay_dauthang  =days[0]
        ngay_cuoithang = days[len(days)-1]
        nghiles = nghile_util.func_get_nghiles_trong_khoang_thoigian(self, self.coso_id, None, ngay_dauthang, ngay_cuoithang)
        coso_hoatdongs =coso_util.func_get_ngay_hoatdongs(self.coso_id,nam,thang)
        nghipheps = giaovien_util.func_get_nghipheps_tatca_giaovien(self, self.coso_id,nam,thang)
        today =date.today()
        for record in self:
            for day in range(1, 32):  # từ 1 đến 32
                field_name = f'is_d{day}_nghi'
                try:
                    ngay =date(nam,thang,day)
                    dilam_tungay = record.giaovien_id.dilam_tungay
                    dilam_denngay = record.giaovien_id.dilam_denngay
                    is_hoatdong = True
                    if ngay > today:
                        is_hoatdong = False
                    elif (dilam_denngay and ngay > dilam_denngay):
                        is_hoatdong = False
                    elif ngay < dilam_tungay:
                        is_hoatdong = False
                    else:
                        is_hoatdong = coso_hoatdongs.get(str(ngay))
                        if is_hoatdong == True:
                            is_nghile = nghiles.get(str(ngay))
                            if is_nghile:
                                is_hoatdong = False
                            else:
                                key = str(record.giaovien_id.id)+":"+str(ngay)
                                is_giaovien_nghi = nghipheps.get(key)
                                if is_giaovien_nghi:
                                    is_hoatdong = False
                                else:
                                    is_hoatdong = True
                        else:
                            is_hoatdong = False
                    setattr(record, field_name, False if is_hoatdong else True)
                except Exception as e:
                    setattr(record, field_name, True)

    def action_xoa_taolai_congviec2thang(self):
        context = self.env.context
        coso_id = context.get("default_coso_id")
        thang = context.get("default_thang")
        nam = context.get("default_nam")
        coso_util.func_check_errors(int(nam), int(thang))
        if thang and nam:
            chamcong_loai2thang = self.env['ekids.chamcong_loai2thang'].search([
                ('coso_id', '=', coso_id)
                , ('nam', '=', nam)
                , ('thang', '=', thang)
                , ('chamcong_loai_id.dm_chamcong_id.loai', '=', '2')
            ])
            if chamcong_loai2thang:
                congviec2thang_ids = chamcong_loai2thang.congviec2thang_ids
                #B1 xoa
                if congviec2thang_ids:
                    for congviec2thang_id in congviec2thang_ids:
                        congviec2thang_id.unlink()
                #B2 tinh toan
                chamcong_loai2thang.func_tao_macdinh_chamcong()



    def action_mo_popup_chamcong_congviec2ngay_giatri(self, record_id=None, field_name=None, field_value='1'):
        if record_id is not None and field_name and field_value is not None:
            if self:
                coso = self.chamcong_loai2thang_id.coso_id
                thang = self.chamcong_loai2thang_id.thang
                nam = self.chamcong_loai2thang_id.nam
                coso_util.func_is_dl_diemdanh_locked(self,coso,int(nam),int(thang))
                ngay = field_name.lstrip("d")
                day = date.today()
                if ngay != "tong_str":
                    day = date(int(nam), int(thang), int(ngay))


                giatri = getattr(self,field_name)
                if giatri == "0.0" or giatri == "":
                    giatri = "1.0"




                # Tạo default các ca can thiệp theo ngày
                view_form_id = self.env.ref("ekids_diemdanh.chamcong_congviec2ngay_giatri_wizard_form").id
                return {
                        "type": "ir.actions.act_window",
                        "name": "Điểm danh ngày",
                        "res_model": "ekids.chamcong_congviec2ngay_giatri_wizard",
                        "view_id": view_form_id,
                        "view_mode": "form",
                        "views": [(view_form_id, "form")],
                        "target": "new",
                        "context": {
                            "default_congviec2thang_giatri_id": self.id,
                            'default_ngay': day,
                            'default_giatri':giatri
                        }
                    }

    def unlink(self):
        # Duyệt qua từng bản ghi được chọn xóa
        for rec in self:
            nam = int(rec.chamcong_loai2thang_id.nam)
            thang = int(rec.chamcong_loai2thang_id.thang)

            # Kiểm tra khóa dữ liệu cho từng bản ghi độc lập
            coso_util.func_is_dl_diemdanh_locked(rec, rec.coso_id, nam, thang)

        # Nếu tất cả các dòng đều không bị khóa, tiến hành lệnh xóa hệ thống
        return super().unlink()

