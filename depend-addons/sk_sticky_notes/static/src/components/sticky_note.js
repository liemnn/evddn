/** @odoo-module **/
import { registry } from "@web/core/registry";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { Component, useState, onWillStart } from "@odoo/owl";
import { Dropdown } from "@web/core/dropdown/dropdown";
import { DropdownItem } from "@web/core/dropdown/dropdown_item";
import { Dialog } from "@web/core/dialog/dialog";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";

function getTodayISO() {
    const now = new Date();
    const offset = now.getTimezoneOffset();
    const local = new Date(now.getTime() - offset * 60 * 1000);
    return local.toISOString().split("T")[0];
}

function formatDateVN(isoDate) {
    if (!isoDate) return "";
    const parts = String(isoDate).split("-");
    if (parts.length !== 3) return isoDate;
    return `${parts[2]}/${parts[1]}/${parts[0]}`;
}

/* -------------------------------------------------------------------------- */
/*                            Add Note Modal (ORM)                            */
/* -------------------------------------------------------------------------- */
class AddNoteModal extends Component {
    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.state = useState({
            ngay: getTodayISO(),
            name: "",
            noteText: "",
        });
    }

    cancel() {
        this.env.services.dialog.close();
    }

    async saveNote() {
        const ngay = this.state.ngay || getTodayISO();
        const text = (this.state.noteText || "").trim();
        const name = (this.state.name || "").trim() || text.split("\n")[0] || "Ghi chú mới";

        if (!name && !text) {
            this.notification.add("Vui lòng nhập tiêu đề hoặc nội dung ghi chú!", { type: "warning" });
            return;
        }

        try {
            const ids = await this.orm.create("sticky.note", [{
                ngay,
                name,
                text,
            }]);

            const createdId = Array.isArray(ids) ? ids[0] : ids;
            const [newNote] = await this.orm.read("sticky.note", [createdId], ["id", "ngay", "name", "text"]);

            this.notification.add("Đã lưu ghi chú thành công!", { type: "success" });
            this.props.close({ newNote });
        } catch (error) {
            console.error("Error creating note:", error);
            this.notification.add("Không thể tạo ghi chú", { type: "danger" });
        }
    }
}
AddNoteModal.template = "add_note_modal";
AddNoteModal.components = { Dialog };

/* -------------------------------------------------------------------------- */
/*                           View Notes Modal (ORM)                           */
/* -------------------------------------------------------------------------- */
class ViewNotesModal extends Component {
    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.dialog = useService("dialog");

        this.state = useState({
            notes: [],
            searchQuery: "",
            editingId: null,
            editNgay: "",
            editName: "",
            editText: "",
        });

        onWillStart(async () => {
            this.state.notes = await this.orm.searchRead(
                "sticky.note",
                [],
                ["id", "ngay", "name", "text"],
                { order: "ngay desc, id desc" }
            );
        });
    }

    get filteredNotes() {
        const q = (this.state.searchQuery || "").trim().toLowerCase();
        if (!q) return this.state.notes;
        return this.state.notes.filter((n) => {
            const ngayStr = formatDateVN(n.ngay).toLowerCase();
            const nameStr = (n.name || "").toLowerCase();
            const textStr = (n.text || "").toLowerCase();
            return ngayStr.includes(q) || nameStr.includes(q) || textStr.includes(q);
        });
    }

    formatDate(isoDate) {
        return formatDateVN(isoDate);
    }

    cancel() {
        this.props.close();
    }

    /* ---------------------------- DELETE NOTE ---------------------------- */
    async deleteNote(ev) {
        const id = Number(ev.currentTarget.dataset.id);
        try {
            this.dialog.add(ConfirmationDialog, {
                title: _t("Xóa ghi chú"),
                body: _t("Bạn có chắc chắn muốn xóa ghi chú này không?"),
                confirmClass: "btn-danger",
                confirm: async () => {
                    await this.orm.unlink("sticky.note", [id]);
                    this.state.notes = this.state.notes.filter((n) => n.id !== id);
                    this.notification.add("Đã xóa ghi chú", { type: "success" });
                },
                confirmLabel: _t("Xóa"),
                cancelLabel: _t("Hủy"),
                cancel: () => {},
            });
        } catch (error) {
            this.notification.add("Lỗi khi xóa ghi chú", { type: "danger" });
            console.error(error);
        }
    }

    /* ----------------------------- EDIT NOTE ----------------------------- */
    startEdit(ev) {
        const id = Number(ev.currentTarget.dataset.id);
        const note = this.state.notes.find((n) => n.id === id);
        if (note) {
            this.state.editingId = id;
            this.state.editNgay = note.ngay || getTodayISO();
            this.state.editName = note.name || "";
            this.state.editText = note.text || "";
        }
    }

    onKeydownEdit(ev) {
        if (ev.key === "Enter" && ev.ctrlKey) {
            this.saveEdit();
        } else if (ev.key === "Escape") {
            this.cancelEdit();
        }
    }

    async saveEdit() {
        const id = this.state.editingId;
        if (!id) return;

        const ngay = this.state.editNgay || getTodayISO();
        const text = (this.state.editText || "").trim();
        const name = (this.state.editName || "").trim() || text.split("\n")[0] || "Ghi chú";

        try {
            await this.orm.write("sticky.note", [id], { ngay, name, text });
            const note = this.state.notes.find((n) => n.id === id);
            if (note) {
                note.ngay = ngay;
                note.name = name;
                note.text = text;
            }

            this.state.editingId = null;
            this.state.editNgay = "";
            this.state.editName = "";
            this.state.editText = "";
            this.notification.add("Đã cập nhật ghi chú", { type: "success" });
        } catch (error) {
            this.notification.add("Cập nhật ghi chú thất bại", { type: "danger" });
            console.error(error);
        }
    }

    cancelEdit() {
        this.state.editingId = null;
        this.state.editNgay = "";
        this.state.editName = "";
        this.state.editText = "";
    }
}
ViewNotesModal.template = "view_notes_modal";
ViewNotesModal.components = { Dialog };

/* -------------------------------------------------------------------------- */
/*                           Systray Dropdown Entry                           */
/* -------------------------------------------------------------------------- */
class SystrayDropdown extends Component {
    setup() {
        this.dialog = useService("dialog");
        this.orm = useService("orm");
        this.notification = useService("notification");

        this.state = useState({
            notes: [],
        });

        onWillStart(async () => {
            this.state.notes = await this.orm.searchRead(
                "sticky.note",
                [],
                ["id", "ngay", "name", "text"],
                { order: "ngay desc, id desc" }
            );
        });
    }

    /* ---------------------------- OPEN MODALS ---------------------------- */
    openAddNoteModal() {
        this.dialog.add(AddNoteModal, {
            close: async (result) => {
                if (result && result.newNote) {
                    this.state.notes.unshift(result.newNote);
                }
            },
        });
    }

    openViewNotesModal() {
        this.dialog.add(ViewNotesModal);
    }
}
SystrayDropdown.template = "systray_dropdown";
SystrayDropdown.components = { Dropdown, DropdownItem };

export const systrayItem = { Component: SystrayDropdown };
registry.category("systray").add("SystrayDropdown", systrayItem, { sequence: 1 });