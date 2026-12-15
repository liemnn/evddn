/** @odoo-module **/

import { Component, useState, onWillStart, onMounted, onWillUnmount, markup } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

// Bắt sớm sự kiện cài đặt PWA toàn cục ngay khi trang /odoo tải (trước khi OWL component mount)
window.__ekidsDeferredPwaPrompt = window.__ekidsDeferredPwaPrompt || null;
if (!window.__ekidsPwaListenerBound) {
    window.__ekidsPwaListenerBound = true;
    window.addEventListener("beforeinstallprompt", (e) => {
        e.preventDefault();
        window.__ekidsDeferredPwaPrompt = e;
        window.dispatchEvent(new Event("ekids-pwa-ready"));
    });
}

export class EkidsGiaovienDashboard extends Component {
    static template = "ekids_dashboard.GiaovienDashboardTemplate";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");

        this.state = useState({
            dang_tai: true,
            thang_nam: "",
            loc_dong: "tatca",
            dulieu: null,
        });

        // State quản lý thẻ cài đặt PWA trên điện thoại (giống giao diện Phụ huynh)
        this.pwaState = useState({
            hien_thi: false,
            loai: "", // 'inapp' | 'ios' | 'android'
            hien_huongdan_phu_android: false,
        });

        this._onPwaReady = () => {
            if (this.pwaState.hien_thi && this.pwaState.loai === "android") {
                this.pwaState.hien_huongdan_phu_android = false;
            }
        };

        this._onAppInstalled = () => {
            this.pwaState.hien_thi = false;
            window.__ekidsDeferredPwaPrompt = null;
        };

        onWillStart(async () => {
            await this.taiDuLieu();
        });

        onMounted(() => {
            this._khoiTaoKiemTraPwa();
            window.addEventListener("ekids-pwa-ready", this._onPwaReady);
            window.addEventListener("appinstalled", this._onAppInstalled);
        });

        onWillUnmount(() => {
            window.removeEventListener("ekids-pwa-ready", this._onPwaReady);
            window.removeEventListener("appinstalled", this._onAppInstalled);
        });
    }

    _khoiTaoKiemTraPwa() {
        const ua = window.navigator.userAgent;
        const isStandalone =
            window.navigator.standalone === true ||
            window.matchMedia("(display-mode: standalone)").matches;

        // Đã mở từ icon App ngoài màn hình chính hoặc giáo viên đã tắt trong phiên này -> ẩn
        if (isStandalone || sessionStorage.getItem("gv_pwa_hide") === "1") {
            return;
        }

        const isIOS =
            /iPad|iPhone|iPod/.test(ua) ||
            (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);
        const isAndroid = /Android/i.test(ua);

        // Chỉ hiển thị trên điện thoại / máy tính bảng
        if (!isIOS && !isAndroid) {
            return;
        }

        const isInApp = /Zalo|FBAN|FBAV|Line|Instagram|Messenger/i.test(ua);
        if (isInApp) {
            this.pwaState.loai = "inapp";
            this.pwaState.hien_thi = true;
            return;
        }

        if (isIOS) {
            this.pwaState.loai = "ios";
            this.pwaState.hien_thi = true;
            return;
        }

        if (isAndroid) {
            // Luôn hiển thị thẻ kèm nút xanh "Cài đặt App eVDDN ngay" giống bên Phụ huynh
            this.pwaState.loai = "android";
            this.pwaState.hien_thi = true;
        }
    }

    async caiDatPwaAndroid() {
        const promptEvent = window.__ekidsDeferredPwaPrompt;
        if (promptEvent) {
            promptEvent.prompt();
            const choice = await promptEvent.userChoice;
            if (choice.outcome === "accepted") {
                this.pwaState.hien_thi = false;
            }
            window.__ekidsDeferredPwaPrompt = null;
        } else {
            // Trường hợp trình duyệt chặn popup tự động hoặc đã cài trước đó -> hiện hướng dẫn 2 bước ngay bên dưới nút
            this.pwaState.hien_huongdan_phu_android = true;
        }
    }

    dongBannerPwa() {
        this.pwaState.hien_thi = false;
        sessionStorage.setItem("gv_pwa_hide", "1");
    }

    async taiDuLieu() {
        this.state.dang_tai = true;
        try {
            const ketqua = await this.orm.call(
                "ekids.dashboard_giaovien",
                "get_dashboard_data",
                [],
                { thang_nam: this.state.thang_nam || false }
            );
            this.state.dulieu = ketqua;
            if (ketqua && ketqua.co_giaovien) {
                this.state.thang_nam = String(ketqua.thang_nam);
            }
        } finally {
            this.state.dang_tai = false;
        }
    }

    async khiDoiThang(ev) {
        this.state.thang_nam = ev.target.value;
        await this.taiDuLieu();
    }

    _chuanHoaActionOdoo18(actionRes, extraContext = {}) {
        if ((actionRes.type || "ir.actions.act_window") === "ir.actions.act_window") {
            actionRes.type = "ir.actions.act_window";
            if (!Array.isArray(actionRes.views)) {
                const modes = (actionRes.view_mode || "list,form")
                    .split(",")
                    .map((m) => m.trim())
                    .filter(Boolean);
                actionRes.views = modes.map((mode) => [false, mode]);
            }
            if (!Array.isArray(actionRes.domain)) {
                actionRes.domain = [];
            }
            actionRes.context = {
                ...(typeof actionRes.context === "object" && actionRes.context !== null ? actionRes.context : {}),
                ...extraContext,
            };
        }
        return actionRes;
    }

    async goiActionCoSo(tenHam, thamSoBoSung = {}) {
        if (!tenHam) return;

        const dl = this.state.dulieu || {};
        let rawCosoId =
            dl.coso_id ||
            dl.giaovien?.coso_id ||
            this.state.centerId ||
            this.state.coso_id;

        if (Array.isArray(rawCosoId)) {
            rawCosoId = rawCosoId[0];
        }
        let cosoId = parseInt(rawCosoId, 10);

        if (!cosoId) {
            try {
                const cosos = await this.orm.searchRead("ekids.coso", [], ["id"], { limit: 1 });
                if (cosos && cosos.length > 0) {
                    cosoId = cosos[0].id;
                }
            } catch (e) {
                console.warn("Không thể tự lấy ekids.coso:", e);
            }
        }

        if (!cosoId) return;

        const extraContext = {
            active_id: cosoId,
            active_ids: [cosoId],
            active_model: "ekids.coso",
            default_coso_id: cosoId,
            ...thamSoBoSung,
        };

        const actionRes = await this.orm.call(
            "ekids.coso",
            tenHam,
            [[cosoId]],
            { context: extraContext }
        );

        if (!actionRes || typeof actionRes !== "object") return;
        await this.action.doAction(this._chuanHoaActionOdoo18(actionRes, extraContext));
    }

    async moBangLuongGiaoVien() {
        const dl = this.state.dulieu || {};
        const gvId = dl.giaovien?.id;
        let cosoId = dl.coso_id || dl.giaovien?.coso_id;
        if (Array.isArray(cosoId)) cosoId = cosoId[0];

        const extraContext = {
            ...(gvId ? {
                active_id: gvId,
                active_ids: [gvId],
                default_giaovien_id: gvId,
                search_default_giaovien_id: gvId,
            } : {}),
            ...(cosoId ? { default_coso_id: parseInt(cosoId, 10) } : {}),
            thang_nam: this.state.thang_nam || false,
        };

        const actionRes = await this.orm.call(
            "ekids.luong",
            "action_danhsach_bangluong_giaovien",
            [[]],
            { context: extraContext }
        );

        if (!actionRes || typeof actionRes !== "object") return;
        await this.action.doAction(this._chuanHoaActionOdoo18(actionRes, extraContext));
    }

    async moKeHoachCanCapNhatTuan(moFormDauTien = false) {
        const dl = this.state.dulieu || {};
        const gvId = dl.giaovien?.id;
        if (!gvId) return;

        const dsDong = dl.ds_dong_hocsinh || [];
        const dsChuaCham = dsDong.filter((r) => r.trangthai === "chua_capnhat" && r.kehoach_id);
        const dsTatCaKhIds = dsDong.filter((r) => r.kehoach_id).map((r) => r.kehoach_id);

        if (moFormDauTien && dsChuaCham.length > 0) {
            return this.moFormKeHoach(dsChuaCham[0].kehoach_id);
        }

        const dsChuaChamIds = dsChuaCham.map((r) => r.kehoach_id);
        const domain = dsChuaChamIds.length > 0
            ? [["id", "in", dsChuaChamIds]]
            : (dsTatCaKhIds.length > 0
                ? [["id", "in", dsTatCaKhIds]]
                : [["giaovien_id", "=", gvId], ["trangthai", "=", "1"]]);

        await this.action.doAction({
            type: "ir.actions.act_window",
            name: dsChuaChamIds.length > 0
                ? "Kế hoạch cần cập nhật tuần này"
                : "Danh sách kế hoạch can thiệp tháng",
            res_model: "ekids.kehoach",
            view_mode: "list,form",
            views: [[false, "list"], [false, "form"]],
            domain: domain,
            context: {
                default_giaovien_id: gvId,
                search_default_giaovien_id: gvId,
                thang_nam: this.state.thang_nam || false,
            },
            target: "current",
        });
    }

    datBoLocDong(che_do) {
        this.state.loc_dong = che_do;
    }

    get dsDongDaLoc() {
        if (!this.state.dulieu || !this.state.dulieu.co_giaovien) return [];
        const ds_dong = this.state.dulieu.ds_dong_hocsinh || [];
        if (this.state.loc_dong === "tatca") return ds_dong;
        return ds_dong.filter((r) => r.trangthai === this.state.loc_dong);
    }

    veBieuDoLuong() {
        if (!this.state.dulieu || !this.state.dulieu.co_giaovien) return "";
        const { nhan_thang, giatri_cot, nhan_trieu, nhan_daydu } = this.state.dulieu.bieudo_luong;
        if (!nhan_thang || !nhan_thang.length) return "";

        const rong = 760, cao = 210;
        const pL = 24, pR = 24, pT = 30, pB = 24;
        const w = rong - pL - pR, h = cao - pT - pB;
        const giatri_max = Math.max(...giatri_cot, 1) * 1.18;
        const buoc = w / nhan_thang.length;
        const rong_cot = Math.min(32, buoc * 0.48);

        let svg = `<svg viewBox="0 0 ${rong} ${cao}" style="width:100%;height:auto;display:block;">`;
        for (let i = 0; i <= 3; i++) {
            const y = pT + (h * i) / 3;
            svg += `<line x1="${pL}" y1="${y}" x2="${rong - pR}" y2="${y}" stroke="#f1f5f9" stroke-width="1"/>`;
        }
        svg += `<line x1="${pL}" y1="${pT + h}" x2="${rong - pR}" y2="${pT + h}" stroke="#94a3b8" stroke-width="1.3"/>`;

        let ds_diem = [];
        nhan_thang.forEach((nhan, i) => {
            const cx = pL + buoc * i + buoc / 2;
            const cao_cot = (giatri_cot[i] / giatri_max) * h;
            const y_cot = pT + h - cao_cot;

            svg += `<g><title>Lương thực lĩnh ${nhan}: ${nhan_daydu[i]}</title>`;
            svg += `<rect x="${cx - rong_cot / 2}" y="${y_cot}" width="${rong_cot}" height="${cao_cot}" rx="4.5" fill="#16a34a" opacity="0.82"/>`;
            svg += `<text x="${cx}" y="${y_cot - 7}" text-anchor="middle" font-size="10.5" font-weight="800" fill="#15803d">${nhan_trieu[i]}</text>`;
            svg += `</g>`;
            svg += `<text x="${cx}" y="${cao - 5}" text-anchor="middle" font-size="11" font-weight="800" fill="#475569">${nhan}</text>`;
            ds_diem.push({ x: cx, y: y_cot });
        });

        svg += `<polyline fill="none" stroke="#2563eb" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" points="${ds_diem.map((p) => `${p.x},${p.y}`).join(" ")}"/>`;
        ds_diem.forEach((p) => {
            svg += `<circle cx="${p.x}" cy="${p.y}" r="3.8" fill="#2563eb" stroke="#ffffff" stroke-width="1.8"/>`;
        });
        svg += `</svg>`;
        return markup(svg);
    }

    moDanhSach(tieu_de, ten_model, domain = [], context = {}) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: tieu_de,
            res_model: ten_model,
            view_mode: "list,form",
            views: [[false, "list"], [false, "form"]],
            domain: domain,
            context: context,
            target: "current",
        });
    }

    moFormKeHoach(kehoachId, hocsinhId = false) {
        const gvId = this.state.dulieu.giaovien.id;
        const action = {
            type: "ir.actions.act_window",
            name: kehoachId ? "Kế hoạch can thiệp" : "Lập kế hoạch can thiệp mới",
            res_model: "ekids.kehoach",
            view_mode: "form",
            views: [[false, "form"]],
            context: {
                default_hocsinh_id: hocsinhId || false,
                default_gv_lapkehoach_id: gvId,
                default_giaovien_id: gvId,
            },
            target: "current",
        };
        if (kehoachId) {
            action.res_id = kehoachId;
        }
        this.action.doAction(action);
    }
}

registry.category("actions").add("ekids_dashboard.giaovien_action", EkidsGiaovienDashboard);