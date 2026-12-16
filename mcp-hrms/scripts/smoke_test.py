from hermes_hrms_mcp.working_days import calculate_c1_working_days
from hermes_hrms_mcp.leave_math import summarize_leaves, summarize_overtime

print("C1 Nov2026", calculate_c1_working_days(2026, 11))
print("C1 Dec2026", calculate_c1_working_days(2026, 12))

leaves = [
    {
        "leave_status": "approved",
        "leaveTimeDuration": "full_day",
        "start_date_time": "03-11-2026 00:00",
        "end_date_time": "03-11-2026 23:59",
    },
    {
        "leave_status": "approved",
        "leaveTimeDuration": "hourly",
        "startHour": 10,
        "endHour": 14,
        "start_date_time": "05-11-2026 10:00",
        "end_date_time": "05-11-2026 14:00",
    },
]
print("leave summary", summarize_leaves(leaves, start_date="2026-11-01", end_date="2026-11-30"))
print(
    "ot summary",
    summarize_overtime(
        [
            {
                "overtime_status": "approved",
                "date": "2026-11-10",
                "start_time": "19:00",
                "end_time": "21:30",
            }
        ]
    ),
)