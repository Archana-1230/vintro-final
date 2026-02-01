import frappe
from frappe.utils import getdate, now_datetime
from datetime import timedelta


def auto_submit_weekly_timesheets():
    """
    Auto-submit all draft Timesheets
    every Sunday at 11:55 PM (server time)
    """

    today = getdate(now_datetime())

    # Run ONLY on Sunday
    if today.weekday() != 6:  # Monday=0 ... Sunday=6
        return

    # Week range: Monday → Sunday
    week_start = today - timedelta(days=6)
    week_end = today

    frappe.logger().info(
        f"[AUTO SUBMIT] Timesheets from {week_start} to {week_end}"
    )

    timesheets = frappe.db.sql("""
        SELECT DISTINCT ts.name
        FROM `tabTimesheet` ts
        JOIN `tabTimesheet Detail` td
            ON td.parent = ts.name
        WHERE
            ts.docstatus = 0
            AND td.from_time BETWEEN %s AND %s
    """, (week_start, week_end), as_dict=True)

    for row in timesheets:
        try:
            ts = frappe.get_doc("Timesheet", row.name)
            ts.submit()
            frappe.db.commit()

            frappe.logger().info(
                f"[AUTO SUBMIT] Submitted Timesheet {row.name}"
            )

        except Exception:
            frappe.log_error(
                frappe.get_traceback(),
                f"Auto Submit Failed for Timesheet {row.name}"
            )
