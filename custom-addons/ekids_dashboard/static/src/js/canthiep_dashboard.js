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

export class EkidsCanthiepDashboard extends Component {
    static template = "ekids_dashboard.CanthiepDashboardTemplate";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");

        this.state = useState({
            loading: true,
            centerId: "",      // Backend tự mặc định chọn 1 cơ sở đầu tiên
            monthStr: "",      // Backend tự mặc định chọn tháng hiện tại
            weekIndex: null,   // Backend tự mặc định chọn tuần hiện tại
            rowFilter: "all",  // 'all' | 'pending' | 'done'
            data: null,
        });

        // State quản lý thẻ cài đặt PWA trên điện thoại (đồng bộ giao diện Phụ huynh & Giáo viên)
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
            await this.loadData();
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

        // Đã mở từ icon App ngoài màn hình chính hoặc người dùng đã tắt trong phiên này -> ẩn
        if (isStandalone || sessionStorage.getItem("ct_pwa_hide") === "1") {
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
            // Luôn hiển thị thẻ kèm nút xanh "Cài đặt App eVDDN ngay"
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
        sessionStorage.setItem("ct_pwa_hide", "1");
    }

    async loadData() {
        this.state.loading = true;
        try {
            const result = await this.orm.call(
                "ekids.dashboard_canthiep",
                "get_dashboard_data",
                [],
                {
                    center_id: this.state.centerId || false,
                    month_str: this.state.monthStr || false,
                    week_index: this.state.weekIndex || false,
                }
            );
            this.state.data = result;
            this.state.centerId = String(result.selected_center_id);
            this.state.monthStr = String(result.selected_month);
            this.state.weekIndex = Number(result.selected_week_index);
        } finally {
            this.state.loading = false;
        }
    }

    async onChangeCenter(ev) {
        this.state.centerId = ev.target.value;
        await this.loadData();
    }

    async onChangeMonth(ev) {
        this.state.monthStr = ev.target.value;
        this.state.weekIndex = null; // Reset để tự chọn tuần 1 (hoặc tuần hiện tại nếu là tháng này)
        await this.loadData();
    }

    async onChangeWeek(ev) {
        this.state.weekIndex = parseInt(ev.target.value, 10);
        await this.loadData();
    }

    async goiActionCoSo(tenHam, thamSoBoSung = {}) {
        const cosoId = parseInt(this.state.centerId || this.state.coso_id, 10);
        if (!cosoId || !tenHam) return;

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

        // Bắt buộc chuyển 'view_mode' -> 'views' vì Odoo 18 _preprocessAction gọi action.views.map(...)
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

        await this.action.doAction(actionRes);
    }

    setRowFilter(mode) {
        this.state.rowFilter = mode;
    }

    get filteredWeeklyStudents() {
        if (!this.state.data) return [];
        const mode = this.state.rowFilter;
        const students = this.state.data.weekly.students;
        if (mode === "all") return students;

        return students
            .map((st) => ({
                ...st,
                plans: st.plans.filter((p) => (mode === "done" ? p.is_done : !p.is_done)),
            }))
            .filter((st) => st.plans.length > 0);
    }

    getMiniGaugeSvg(pct, color) {
        const size = 38, stroke = 4.5, c = size / 2, r = c - stroke, circ = 2 * Math.PI * r;
        const svg = `<svg viewBox="0 0 ${size} ${size}" style="width:100%;height:100%;transform:rotate(-90deg);">
            <circle cx="${c}" cy="${c}" r="${r}" fill="none" stroke="#e2e8f0" stroke-width="${stroke}"/>
            <circle cx="${c}" cy="${c}" r="${r}" fill="none" stroke="${color}" stroke-width="${stroke}"
                    stroke-dasharray="${(pct / 100) * circ} ${circ}" stroke-linecap="round"/>
            <text x="${c}" y="${c + 3.5}" transform="rotate(90 ${c} ${c})" text-anchor="middle" font-size="9.5" font-weight="800" fill="${color}">${pct}%</text>
        </svg>`;
        return markup(svg);
    }

    getComboChartSvg() {
        if (!this.state.data) return "";
        const { labels, bars, lines } = this.state.data.chart_compare;
        const barColor = "#2563eb";   // Xanh dương tươi
        const lineColor = "#dc2626";  // Đỏ đậm
        const width = 680, height = 210;
        const pL = 24, pR = 24, pT = 26, pB = 24;
        const w = width - pL - pR, h = height - pT - pB;
        const max = Math.max(...bars, ...lines, 1) * 1.18;
        const step = w / Math.max(labels.length, 1);
        const barW = Math.min(26, step * 0.46);

        let svg = `<svg viewBox="0 0 ${width} ${height}" style="width:100%;height:auto;display:block;">`;

        // Lưới ngang mảnh
        for (let i = 0; i <= 3; i++) {
            const y = pT + (h * i) / 3;
            svg += `<line x1="${pL}" y1="${y}" x2="${width - pR}" y2="${y}" stroke="#f1f5f9" stroke-width="1"/>`;
        }
        // Đường trục đáy
        svg += `<line x1="${pL}" y1="${pT + h}" x2="${width - pR}" y2="${pT + h}" stroke="#94a3b8" stroke-width="1.3"/>`;

        let pts = [];
        labels.forEach((lbl, i) => {
            const cx = pL + step * i + step / 2;
            const bH = (bars[i] / max) * h;
            const bY = pT + h - bH;

            // Cột xanh dương
            svg += `<rect x="${cx - barW / 2}" y="${bY}" width="${barW}" height="${bH}" rx="4" fill="${barColor}" opacity="0.82"/>`;
            // Số trên đỉnh cột (màu xanh dương đậm)
            svg += `<text x="${cx}" y="${bY - 6}" text-anchor="middle" font-size="11" font-weight="800" fill="#1d4ed8">${bars[i]}</text>`;

            const lY = pT + h - (lines[i] / max) * h;
            pts.push({ x: cx, y: lY, val: lines[i], bY });

            // Nhãn tháng T1..T12 dưới trục X
            svg += `<text x="${cx}" y="${height - 5}" text-anchor="middle" font-size="11.5" font-weight="800" fill="#475569">${lbl}</text>`;
        });

        // Đường nối màu đỏ đậm
        svg += `<polyline fill="none" stroke="${lineColor}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" points="${pts.map(p => `${p.x},${p.y}`).join(' ')}"/>`;

        // Điểm tròn và nhãn số màu đỏ đậm có nền trắng chống đè chữ
        pts.forEach(p => {
            svg += `<circle cx="${p.x}" cy="${p.y}" r="4.2" fill="${lineColor}" stroke="#ffffff" stroke-width="1.8"/>`;
            const lblY = p.val === 0 ? p.y - 9 : (Math.abs(p.y - p.bY) < 18 ? p.y + 17 : p.y - 9);
            const textStr = String(p.val);
            const pillW = Math.max(18, textStr.length * 7 + 8);
            svg += `<rect x="${p.x - pillW / 2}" y="${lblY - 10}" width="${pillW}" height="13" rx="3.5" fill="#ffffff" stroke="#fecaca" stroke-width="0.8" opacity="0.95"/>`;
            svg += `<text x="${p.x}" y="${lblY}" text-anchor="middle" font-size="10.5" font-weight="900" fill="#b91c1c">${textStr}</text>`;
        });

        svg += `</svg>`;
        return markup(svg);
    }

    openList(title, model, domain = []) {
        const finalDomain = [...domain];
        if (this.state.centerId && this.state.centerId !== "0") {
            finalDomain.push(["coso_id", "=", parseInt(this.state.centerId, 10)]);
        }
        this.action.doAction({
            type: "ir.actions.act_window",
            name: title,
            res_model: model,
            view_mode: "list,form",
            views: [[false, "list"], [false, "form"]],
            domain: finalDomain,
            target: "current",
        });
    }

    openPlanForm(planId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: "Đánh giá kết quả can thiệp",
            res_model: "ekids.kehoach",
            res_id: planId,
            view_mode: "form",
            views: [[false, "form"]],
            target: "current",
        });
    }
}

registry.category("actions").add("ekids_dashboard.canthiep_action", EkidsCanthiepDashboard);