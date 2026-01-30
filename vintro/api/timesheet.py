import frappe
from datetime import timedelta
from frappe.utils import now_datetime, get_datetime, getdate


@frappe.whitelist()
def update_timesheet(
    task,
    project,
    hours,
    description,
    activity_type="Development"
):
    """
    Server-time based Timesheet entry
    - UI sends decimal hours converted from HH:MM
    - to_time = server current time
    - from_time = to_time - hours
    """

    # 1️⃣ Server time
    to_time = now_datetime()

    if isinstance(hours, str):
        hours = float(hours)

    if hours <= 0:
        frappe.throw("Working time must be greater than zero")

    from_time = to_time - timedelta(hours=hours)

    # 2️⃣ User → Employee
    user = frappe.session.user
    employee = frappe.db.get_value("Employee", {"user_id": user}, "name")
    if not employee:
        frappe.throw("Employee not linked to this user")

    # 3️⃣ Week range (SERVER date)
    entry_date = getdate(to_time)
    week_start = entry_date - timedelta(days=entry_date.weekday())
    week_end = week_start + timedelta(days=6)

    # 4️⃣ Find draft Timesheet
    ts_name = frappe.db.sql("""
        SELECT DISTINCT ts.name
        FROM `tabTimesheet` ts
        LEFT JOIN `tabTimesheet Detail` td
            ON td.parent = ts.name
        WHERE
            ts.employee = %s
            AND ts.docstatus = 0
            AND (
                td.from_time BETWEEN %s AND %s
                OR td.to_time BETWEEN %s AND %s
            )
        LIMIT 1
    """, (employee, week_start, week_end, week_start, week_end), as_dict=False)

    ts_name = ts_name[0][0] if ts_name else None

    if ts_name:
        ts = frappe.get_doc("Timesheet", ts_name)
    else:
        ts = frappe.get_doc({
            "doctype": "Timesheet",
            "employee": employee
        })

    # 5️⃣ Overlap protection
    for log in ts.get("time_logs") or []:
        log_from = get_datetime(log.from_time)
        log_to = get_datetime(log.to_time)
        if from_time < log_to and to_time > log_from:
            frappe.throw(
                f"Time overlap with existing entry "
                f"({log_from} - {log_to})"
            )

    # 6️⃣ Append entry
    ts.append("time_logs", {
        "activity_type": activity_type,
        "task": task,
        "project": project,
        "description": description,
        "from_time": from_time,
        "to_time": to_time,
        "hours": hours
    })

    ts.save(ignore_permissions=True)
    frappe.db.commit()

    return {
        "message": "Timesheet saved successfully",
        "from_time": from_time,
        "to_time": to_time,
        "hours": hours
    }
