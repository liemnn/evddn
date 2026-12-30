from odoo import api, fields, models
from datetime import datetime,date
from odoo.exceptions import ValidationError
import calendar

import logging
_logger = logging.getLogger(__name__)

try:
    from odoo.addons.ekids_func import string_util
    from odoo.addons.ekids_func import hocsinh_util
    from odoo.addons.ekids_func import nghile_util
    from odoo.addons.ekids_func import coso_util
    from odoo.addons.ekids_func import ngay_util
    from odoo.addons.ekids_func import hocsinh_util
except ImportError as e:
    _logger.warning(f"Không thể import ekids_func.string_util: {e}")


class HocPhiNam(models.Model):
    _name = 'ekids.hocphi_nam'
    _description = 'Học phí theo năm Cơ sở'
    _order = "id desc"

    @api.model
    def _get_year_selection(self):
        current_year = datetime.now().year
        # Giữ lại từ năm 2024 (hoặc 2025) để không bị mất các năm cũ khi qua năm mới,
        # và mở sẵn tới 2 năm sau để tạo học phí trước kỳ không bị lỗi.
        return [(str(y), str(y)) for y in range(2024, current_year + 3)]

    coso_id = fields.Many2one("ekids.coso", string="Cơ sở", required=True, ondelete="restrict")
    name = fields.Selection(
        selection='_get_year_selection',
        string="Năm",
        required=True,
        index=True,
        default=lambda self: str(datetime.now().year),
    )

    tong_hocsinh = fields.Integer(string="Tổng học sinh", readonly=True, compute="_compute_tong_hocsinh")
    tong_hocphi = fields.Float(string="Tổng học phí", readonly=True, compute="_compute_tong_hocphi")
    tong_hocphi_giam = fields.Float(string="Tổng tiền giảm học phí",digits=(10, 0), readonly=True,
                                      compute="_compute_tong_hocphi_giam")
    tong_hocphi_thucthu = fields.Float(string="Tổng học phí thực thu",digits=(10, 0), readonly=True,
                                         compute="_compute_tong_hocphi_thucthu")

    _sql_constraints = [
        ('unique_hocphi_nam',
         'UNIQUE(coso_id, name)',
         'Đã tồn tại học phí "Năm" này của cơ sở, vui lòng kiểm tra lại !')
    ]

    @api.constrains('coso_id', 'name')
    def _check_unique_hocphi_nam(self):
        for record in self:
            # Tìm các bản ghi khác có cùng 'code'
            count = self.env['ekids.hocphi_nam'].search_count([
                ('id', '!=', record.id),
                ('coso_id', '=', record.coso_id.id),
                ('name', '=', record.name),

            ])
            if count > 0:
                raise ValidationError("Năm để tính học phí đã tồn tại !")

    def _compute_tong_hocsinh(self):
        for rec in self:
            tu_ngay = date(int(rec.name), 1, 1)
            den_ngay = date(int(rec.name), 12, 31)

            total = hocsinh_util.sum_tong_hocsinh_trong_khoang_thoigian(self, [rec.coso_id.id], tu_ngay,den_ngay)
            rec.tong_hocsinh =total


    def _compute_tong_hocphi(self):
        for nam in self:
            result = self.env['ekids.hocphi'].read_group(
                domain=[('thang_id.nam_id', '=', nam.id)],  # điều kiện lọc (nếu cần)
                fields=['hocphi'],  # tên trường cần tính tổng
                groupby=[]  # không cần group theo trường nào cả
            )

            total = result[0]['hocphi'] if result else 0.0
            nam.tong_hocphi = total

    def _compute_tong_hocphi_giam(self):
        for nam in self:
            result = self.env['ekids.hocphi'].read_group(
                domain=[('thang_id.nam_id', '=', nam.id)],  # điều kiện lọc (nếu cần)
                fields=['hocphi_giam'],  # tên trường cần tính tổng
                groupby=[]  # không cần group theo trường nào cả
            )

            total = result[0]['hocphi_giam'] if result else 0.0
            nam.tong_hocphi_giam = total

    def _compute_tong_hocphi_thucthu(self):
        for nam in self:
            result = self.env['ekids.hocphi'].read_group(
                domain=[('thang_id.nam_id', '=', nam.id)],  # điều kiện lọc (nếu cần)
                fields=['hocphi_phaidong'],  # tên trường cần tính tổng
                groupby=[]  # không cần group theo trường nào cả
            )

            total = result[0]['hocphi_phaidong'] if result else 0.0
            nam.tong_hocphi_thucthu = total

    def action_form_hocphi_nam(self):
        """action view year tuition"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Mở Form Cấu Hình',
            'res_model': 'ekids.hocphi_nam',
            'view_mode': 'form',
            'res_id': self.id,
        }
    def action_view_kanban_hocphi_thang(self):
        """action view year tuition"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'NĂM '+self.name.upper(),
            'res_model': 'ekids.hocphi_thang',
            'view_mode': 'kanban,list,form',
            'domain': [('nam_id', '=', self.id)],
            'context': {
                'default_nam_id': self.id,
                'default_coso_id': self.coso_id.id
            }
        }