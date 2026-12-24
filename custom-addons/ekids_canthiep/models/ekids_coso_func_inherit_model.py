from odoo import models, fields, api, _
from datetime import datetime, timedelta, date
from odoo.osv import expression

import logging

_logger = logging.getLogger(__name__)

try:
    from odoo.addons.ekids_func import string_util
    from odoo.addons.ekids_func import kehoach_util
    from odoo.addons.ekids_func import coso_util
    from odoo.addons.ekids_func import ngay_util
    from odoo.addons.ekids_func import giaovien_util
except ImportError as e:
    _logger.warning(f"Không thể import ekids_func: {e}")


def _extract_distinct_hs_ids(rows):
    """Lấy tập ID học sinh duy nhất từ kết quả search_read(['hocsinh_id'])."""
    return {
        row["hocsinh_id"][0]
        for row in rows
        if row.get("hocsinh_id")
    }


class CoSo(models.Model):
    _inherit = "ekids.coso"

    def func_count_hocsinh_dang_theo_hoc(self):
        HocSinh = self.env["ekids.hocsinh"].sudo()
        domain = [
            ("coso_id", "=", self.id),
            ("trangthai", "=", "1"),  # Trạng thái Đang theo học
        ]
        return HocSinh.search_count(domain)

    def func_count_hocsinh_co_ketluan_cho_phep_lap_kehoach(self):
        KetLuan = self.env["ekids.kehoach_ketluan"].sudo()
        domain = [
            ("coso_id", "=", self.id),
            ("trangthai", "in", [kehoach_util.KETLUAN_CHOPHEP_LAP_KEHOACH,kehoach_util.KETLUAN_DANG_TAO]),
            ("hocsinh_id.trangthai", "=","1"),
        ]
        rows = KetLuan.search_read(domain, ["hocsinh_id"])
        return len(_extract_distinct_hs_ids(rows))

    def func_count_hocsinh_chuaco_ketluan(self):
        so_hocsinh = self.func_count_hocsinh_dang_theo_hoc()
        so_hocsinh_coketluan = self.func_count_hocsinh_co_ketluan_cho_phep_lap_kehoach()
        return max(0, so_hocsinh - so_hocsinh_coketluan)

    def func_count_hocsinh_chuaco_kehoach(self):
        # Bước 1: Lấy danh sách học sinh do giáo viên hiện tại phụ trách lập kế hoạch
        giaovien = giaovien_util.func_get_giaovien_tu_user(self)
        if not giaovien:
            return 0

        KetLuan = self.env["ekids.kehoach_ketluan"].sudo()
        kl_rows = KetLuan.search_read(
            [
                ("coso_id", "=", self.id),
                ("gv_canthiep_ids", "in", [giaovien.id]),
                ("trangthai", "in", ["1", "-1"]),
                ("hocsinh_id.trangthai", "=", "1"),
            ],
            ["hocsinh_id"],
        )
        hocsinh_phutrach_ids = _extract_distinct_hs_ids(kl_rows)
        if not hocsinh_phutrach_ids:
            return 0

        # Bước 2: Lấy học sinh đã có kế hoạch ở các trạng thái đang lập / duyệt / đang can thiệp
        KeHoach = self.env["ekids.kehoach"].sudo()
        kh_rows = KeHoach.search_read(
            [
                ("coso_id", "=", self.id),
                ("ketluan_id.gv_canthiep_ids", "in", [giaovien.id]),
                ("hocsinh_id", "in", list(hocsinh_phutrach_ids)),
                ("trangthai", "in", [
                    kehoach_util.KEHOACH_DANG_PHEDUYET,
                    kehoach_util.KEHOACH_DANG_CANTHIEP,
                ]),
            ],
            ["hocsinh_id"],
        )
        hs_da_co_kehoach_ids = _extract_distinct_hs_ids(kh_rows)

        # Bước 3: Số lượng học sinh phụ trách chưa có kế hoạch
        return len(hocsinh_phutrach_ids - hs_da_co_kehoach_ids)

    def func_count_hocsinh_co_kehoach_doi_duyet(self):
        giaoviens = giaovien_util.func_get_giaoviens_tu_user(self)
        if not giaoviens:
            return 0

        KeHoach = self.env["ekids.kehoach"].sudo()
        rows = KeHoach.search_read(
            [
                ("coso_id", "=", self.id),
                ("ketluan_id.gv_kiemduyet_id", "in", giaoviens.ids),
                ("trangthai", "=", kehoach_util.KEHOACH_DANG_PHEDUYET),
                ("trangthai_pheduyet", "=", kehoach_util.PHEDUYET_DOI_DUYET),
                ("hocsinh_id.trangthai", "=", "1"),
            ],
            ["hocsinh_id"],
        )
        return len(_extract_distinct_hs_ids(rows))

    def func_count_hocsinh_can_capnhat_canthiep_hangngay(self):
        giaovien = giaovien_util.func_get_giaovien_tu_user(self)
        if not giaovien:
            return 0

        domain_base = [
            ("coso_id", "=", self.id),
            ("trangthai", "=", kehoach_util.KEHOACH_DANG_CANTHIEP),
            ("hocsinh_id.trangthai", "=", "1"),
        ]
        domain_th1 = [("gv_lapkehoach_id", "=", giaovien.id)]
        domain_th2 = [
            ("ketluan_id.is_chung_kehoach", "=", True),
            ("ketluan_id.gv_canthiep_ids", "in", [giaovien.id]),
        ]
        domain = expression.AND([domain_base, expression.OR([domain_th1, domain_th2])])

        KeHoach = self.env["ekids.kehoach"].sudo()
        rows = KeHoach.search_read(domain, ["hocsinh_id"])
        return len(_extract_distinct_hs_ids(rows))

    def func_count_hocsinh_can_danhgia(self):
        giaoviens = giaovien_util.func_get_giaoviens_tu_user(self)
        if not giaoviens:
            return 0

        KeHoach = self.env["ekids.kehoach"].sudo()
        rows = KeHoach.search_read(
            [
                ("coso_id", "=", self.id),
                ("trangthai", "=", kehoach_util.KEHOACH_DANG_CANTHIEP),
                ("ketluan_id.gv_kiemduyet_id", "in", giaoviens.ids),
                ("hocsinh_id.trangthai", "=", "1"),
            ],
            ["hocsinh_id"],
        )
        return len(_extract_distinct_hs_ids(rows))