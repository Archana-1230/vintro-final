frappe.ui.form.on("Task", {
    refresh(frm) {
        toggle_update_btn(frm);
    },
    status(frm) {
        toggle_update_btn(frm);
    }
});

function toggle_update_btn(frm) {
    frm.clear_custom_buttons();

    if (frm.doc.status === "Working" && !frm.is_new()) {
        frm.add_custom_button(
            __("Update Timesheet"),
            () => open_timesheet_dialog(frm)
        );
    }
}

function open_timesheet_dialog(frm) {
    const d = new frappe.ui.Dialog({
        title: __("Update Timesheet"),
        fields: [
            {
                fieldname: "work_time",
                fieldtype: "Data",
                label: __("Working Time (HH:MM)"),
                reqd: 1,
                description: __("Example: 0:30 = 30 minutes")
            },
            {
                fieldname: "description",
                fieldtype: "Small Text",
                label: __("Description"),
                reqd: 1
            },
            {
                fieldname: "activity_type",
                fieldtype: "Link",
                label: __("Activity Type"),
                options: "Activity Type",
                reqd: 1
            }
        ],
        primary_action_label: __("Save"),
        primary_action(values) {

            const hours = hhmm_to_hours(values.work_time);

            frappe.call({
                method: "vintro.api.timesheet.update_timesheet",
                args: {
                    task: frm.doc.name,
                    project: frm.doc.project,
                    hours: hours,
                    description: values.description,
                    activity_type: values.activity_type
                },
                freeze: true,
                callback() {
                    frappe.msgprint({
                        message: __("Timesheet updated successfully"),
                        indicator: "green"
                    });
                    d.hide();
                    frm.reload_doc();
                }
            });
        }
    });

    d.show();
}

function hhmm_to_hours(value) {
    if (!value || !value.includes(":")) {
        frappe.throw(__("Please enter time in HH:MM format (e.g. 0:30)"));
    }

    const parts = value.split(":");
    const hrs = parseInt(parts[0], 10);
    const mins = parseInt(parts[1], 10);

    if (isNaN(hrs) || isNaN(mins) || mins < 0 || mins >= 60) {
        frappe.throw(__("Invalid time format. Use HH:MM"));
    }

    return +(hrs + mins / 60).toFixed(3);
}
