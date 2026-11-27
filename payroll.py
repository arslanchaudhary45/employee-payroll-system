#!/usr/bin/env python3
"""Employee Payroll System — Calculate salaries, attendance deductions, bonuses, and payroll reports.

Architecture
------------
This module is the **service layer**: pure functions that own the data
and the rules. They raise :class:`PayrollError` on bad input or a missing
record instead of printing or exiting, so the command-line app and
the Flask web app (``app.py``) can both use them. Data is stored as
JSON in ``payroll.json`` next to this file. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "payroll.json")

DATA_KEYS = ['employees', 'attendance']

class PayrollError(ValueError):
    """Raised when an operation is invalid (bad input, missing record)."""


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------

def load_data() -> dict:
    """Load the whole store; missing/corrupt file -> empty store."""
    if not os.path.exists(DATA_FILE):
        return {k: [] for k in DATA_KEYS}
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            print(f"Warning: {DATA_FILE} is corrupted; starting empty.",
                  file=sys.stderr)
            return {k: [] for k in DATA_KEYS}
    if not isinstance(data, dict):
        return {k: [] for k in DATA_KEYS}
    for k in DATA_KEYS:
        data.setdefault(k, [])
    return data


def save_data(data: dict) -> None:
    """Persist the whole store as indented JSON."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def next_id(items: list[dict]) -> int:
    """Return the next free id for a list of records."""
    return max((r["id"] for r in items), default=0) + 1


def find(items: list[dict], record_id: int) -> dict | None:
    """Return the record with ``record_id``, or ``None``."""
    for r in items:
        if r["id"] == record_id:
            return r
    return None


def parse_date(value: str, name: str = "date") -> date:
    """Parse a ``YYYY-MM-DD`` string; raise PayrollError on bad input."""
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        raise PayrollError(f"invalid {name} {value!r}: expected YYYY-MM-DD")


def parse_float(value, name: str = "value") -> float:
    """Parse a number; raise PayrollError on bad input."""
    try:
        return float(value)
    except (TypeError, ValueError):
        raise PayrollError(f"invalid {name} {value!r}: expected a number")


def parse_int(value, name: str = "value") -> int:
    """Parse an integer; raise PayrollError on bad input."""
    try:
        return int(value)
    except (TypeError, ValueError):
        raise PayrollError(f"invalid {name} {value!r}: expected a whole number")


def _require_str(value, name: str) -> str:
    value = (value or "").strip() if isinstance(value, str) else value
    if not value or not isinstance(value, str):
        raise PayrollError(f"{name} is required.")
    return value


def _validate(field: dict, value):
    """Validate/coerce one field value; returns the stored value."""
    name, typ = field["name"], field["type"]
    if value is None or value == "":
        if field.get("required"):
            raise PayrollError(f"{field['label']} is required.")
        return field.get("default")
    if typ == "str":
        value = str(value).strip()
        if field.get("required") and not value:
            raise PayrollError(f"{field['label']} is required.")
        return value
    if typ == "float":
        value = parse_float(value, field["label"])
        if value < 0:
            raise PayrollError(f"{field['label']} cannot be negative.")
        return value
    if typ == "int":
        value = parse_int(value, field["label"])
        if value < 0:
            raise PayrollError(f"{field['label']} cannot be negative.")
        return value
    if typ == "date":
        if isinstance(value, date):
            return value.isoformat()
        return parse_date(str(value), field["label"]).isoformat()
    if typ == "select":
        value = str(value).strip()
        if value not in (field.get("choices") or []):
            raise PayrollError(f"invalid {field['label']} {value!r}: expected one of "
                        f"{chr(44).join(field['choices'])}.")
        return value
    return value


# ---------------------------------------------------------------------------
# Employees
# ---------------------------------------------------------------------------

FIELDS_EMPLOYEE = [{'name': 'name', 'type': 'str', 'label': 'Name', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'role', 'type': 'str', 'label': 'Role', 'required': False, 'default': None, 'choices': None, 'step': None}, {'name': 'base_salary', 'type': 'float', 'label': 'Base salary (Rs)', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'bonus', 'type': 'float', 'label': 'Bonus (Rs)', 'required': False, 'default': 0.0, 'choices': None, 'step': None}]


def add_employee(name=None, role=None, base_salary=None, bonus=None) -> dict:
    """Create a employee, persist it and return it."""
    data = load_data()
    record = {"id": next_id(data["employees"])}
    for field in FIELDS_EMPLOYEE:
        record[field["name"]] = _validate(field, locals()[field["name"]])
    data["employees"].append(record)
    save_data(data)
    return record


def list_employees() -> list[dict]:
    """Return all employees."""
    return load_data()["employees"]


def get_employee(record_id: int) -> dict:
    """Return one employee or raise PayrollError."""
    record = find(load_data()["employees"], record_id)
    if record is None:
        raise PayrollError(f"No employee with id {record_id}.")
    return record


def update_employee(record_id: int, name=None, role=None, base_salary=None, bonus=None) -> tuple[dict, list[str]]:
    """Update a employee; returns ``(record, changed_fields)``."""
    data = load_data()
    record = find(data["employees"], record_id)
    if record is None:
        raise PayrollError(f"No employee with id {record_id}.")
    changed: list[str] = []
    for field in FIELDS_EMPLOYEE:
        value = locals()[field["name"]]
        if value is not None and value != "":
            record[field["name"]] = _validate(field, value)
            changed.append(field["label"])
    if not changed:
        raise PayrollError("Nothing to change.")
    save_data(data)
    return record, changed


def delete_employee(record_id: int) -> dict:
    """Delete a employee and return it."""
    data = load_data()
    record = find(data["employees"], record_id)
    if record is None:
        raise PayrollError(f"No employee with id {record_id}.")
    data["employees"].remove(record)
    save_data(data)
    return record


def format_employee(record: dict) -> str:
    """Render one employee as a line for the command line."""
    bits = [f"{f['name']}={record.get(f['name'], '-')}" for f in FIELDS_EMPLOYEE]
    return f"[{record['id']}] " + " | ".join(bits)

# ---------------------------------------------------------------------------
# Attendance
# ---------------------------------------------------------------------------

FIELDS_ATTENDANCE = [{'name': 'employee_id', 'type': 'int', 'label': 'Employee ID', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'month', 'type': 'str', 'label': 'Month (YYYY-MM)', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'days_present', 'type': 'int', 'label': 'Days present', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'days_absent', 'type': 'int', 'label': 'Days absent', 'required': False, 'default': 0, 'choices': None, 'step': None}]


def add_attendance(employee_id=None, month=None, days_present=None, days_absent=None) -> dict:
    """Create a attendance, persist it and return it."""
    data = load_data()
    record = {"id": next_id(data["attendance"])}
    for field in FIELDS_ATTENDANCE:
        record[field["name"]] = _validate(field, locals()[field["name"]])
    if find(data["employees"], record["employee_id"]) is None:
        raise PayrollError(f"No employee with id {record['employee_id']}.")
    import re as _re
    if not _re.fullmatch(r"\d{4}-\d{2}", record["month"] or ""):
        raise PayrollError(f"invalid month {record['month']!r}: expected YYYY-MM")
    data["attendance"].append(record)
    save_data(data)
    return record


def list_attendance() -> list[dict]:
    """Return all attendance."""
    return load_data()["attendance"]


def get_attendance(record_id: int) -> dict:
    """Return one attendance or raise PayrollError."""
    record = find(load_data()["attendance"], record_id)
    if record is None:
        raise PayrollError(f"No attendance with id {record_id}.")
    return record


def update_attendance(record_id: int, employee_id=None, month=None, days_present=None, days_absent=None) -> tuple[dict, list[str]]:
    """Update a attendance; returns ``(record, changed_fields)``."""
    data = load_data()
    record = find(data["attendance"], record_id)
    if record is None:
        raise PayrollError(f"No attendance with id {record_id}.")
    changed: list[str] = []
    for field in FIELDS_ATTENDANCE:
        value = locals()[field["name"]]
        if value is not None and value != "":
            record[field["name"]] = _validate(field, value)
            changed.append(field["label"])
    if not changed:
        raise PayrollError("Nothing to change.")
    save_data(data)
    return record, changed


def delete_attendance(record_id: int) -> dict:
    """Delete a attendance and return it."""
    data = load_data()
    record = find(data["attendance"], record_id)
    if record is None:
        raise PayrollError(f"No attendance with id {record_id}.")
    data["attendance"].remove(record)
    save_data(data)
    return record


def format_attendance(record: dict) -> str:
    """Render one attendance as a line for the command line."""
    bits = [f"{f['name']}={record.get(f['name'], '-')}" for f in FIELDS_ATTENDANCE]
    return f"[{record['id']}] " + " | ".join(bits)


def compute_pay(employee_id: int, month: str) -> dict:
    """Pay for one employee in one month.

    Daily rate is base salary / 30; each absent day deducts one daily
    rate; the bonus is added in full.
    """
    employee = get_employee(employee_id)
    rows = [a for a in load_data()["attendance"]
            if a["employee_id"] == employee_id and a["month"] == month]
    absent = sum(a["days_absent"] for a in rows)
    present = sum(a["days_present"] for a in rows)
    daily = employee["base_salary"] / 30
    deduction = round(daily * absent, 2)
    gross = round(employee["base_salary"] + employee.get("bonus", 0) - deduction, 2)
    return {"employee": employee, "month": month, "present": present,
            "absent": absent, "base": employee["base_salary"],
            "bonus": employee.get("bonus", 0), "deduction": deduction,
            "net": gross}


def monthly_payroll(month: str) -> list[dict]:
    """Pay rows for every employee with attendance in ``month``."""
    data = load_data()
    ids = sorted({a["employee_id"] for a in data["attendance"] if a["month"] == month})
    return [compute_pay(i, month) for i in ids]


def payroll_total(month: str) -> float:
    """Total net payroll for a month."""
    return sum(r["net"] for r in monthly_payroll(month))


def stats() -> list[dict]:
    """Dashboard stat cards."""
    data = load_data()
    month = date.today().strftime("%Y-%m")
    return [
        {"label": "Employees", "value": len(data["employees"]), "class": ""},
        {"label": "Monthly base (Rs)", "value": f"{sum(e['base_salary'] for e in data['employees']):,.0f}", "class": ""},
        {"label": f"Payroll {month} (Rs)", "value": f"{payroll_total(month):,.0f}", "class": ""},
        {"label": "Attendance records", "value": len(data["attendance"]), "class": ""},
    ]


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def _cmd(fn, *args, **kwargs) -> int:
    """Run a service call, printing errors instead of crashing."""
    try:
        result = fn(*args, **kwargs)
    except PayrollError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    if isinstance(result, tuple):
        result = result[0]
    if isinstance(result, dict):
        print(f"OK: {result}")
    elif isinstance(result, list):
        if not result:
            print("No records found.")
        for r in result:
            print(r if isinstance(r, str) else r)
    elif result is not None:
        print(result)
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line argument parser."""
    parser = argparse.ArgumentParser(prog="payroll.py",
        description="Employee Payroll System — Calculate salaries, attendance deductions, bonuses, and payroll reports.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add-employee", help="Add a employee.")
    p.add_argument("--name", default=None, help="Name.")
    p.add_argument("--role", default=None, help="Role.")
    p.add_argument("--base-salary", type=parse_float, default=None, help="Base salary (Rs).")
    p.add_argument("--bonus", type=parse_float, default=None, help="Bonus (Rs).")
    p.set_defaults(func=lambda a: _cmd(add_employee, **{f["name"]: getattr(a, f["name"]) for f in FIELDS_EMPLOYEE}))

    p = sub.add_parser("list-employees", help="List employees.")
    p.set_defaults(func=lambda a: _cmd(list_employees))

    p = sub.add_parser("delete-employee", help="Delete a employee.")
    p.add_argument("id", type=int, help="Employee id.")
    p.set_defaults(func=lambda a: _cmd(delete_employee, a.id))

    p = sub.add_parser("edit-employee", help="Edit a employee.")
    p.add_argument("id", type=int, help="Employees id.")
    p.add_argument("--name", default=None, help="New name.")
    p.add_argument("--role", default=None, help="New role.")
    p.add_argument("--base-salary", type=parse_float, default=None, help="New base salary (rs).")
    p.add_argument("--bonus", type=parse_float, default=None, help="New bonus (rs).")
    p.set_defaults(func=lambda a: _cmd(update_employee, a.id, **{f["name"]: getattr(a, f["name"]) for f in FIELDS_EMPLOYEE}))

    p = sub.add_parser("add-attendance", help="Add a attendance.")
    p.add_argument("--employee-id", type=parse_int, default=None, help="Employee ID.")
    p.add_argument("--month", default=None, help="Month (YYYY-MM).")
    p.add_argument("--days-present", type=parse_int, default=None, help="Days present.")
    p.add_argument("--days-absent", type=parse_int, default=None, help="Days absent.")
    p.set_defaults(func=lambda a: _cmd(add_attendance, **{f["name"]: getattr(a, f["name"]) for f in FIELDS_ATTENDANCE}))

    p = sub.add_parser("list-attendance", help="List attendance.")
    p.set_defaults(func=lambda a: _cmd(list_attendance))

    p = sub.add_parser("delete-attendance", help="Delete a attendance.")
    p.add_argument("id", type=int, help="Attendance id.")
    p.set_defaults(func=lambda a: _cmd(delete_attendance, a.id))

    p = sub.add_parser("edit-attendance", help="Edit a attendance.")
    p.add_argument("id", type=int, help="Attendance id.")
    p.add_argument("--employee-id", type=parse_int, default=None, help="New employee id.")
    p.add_argument("--month", default=None, help="New month (yyyy-mm).")
    p.add_argument("--days-present", type=parse_int, default=None, help="New days present.")
    p.add_argument("--days-absent", type=parse_int, default=None, help="New days absent.")
    p.set_defaults(func=lambda a: _cmd(update_attendance, a.id, **{f["name"]: getattr(a, f["name"]) for f in FIELDS_ATTENDANCE}))


    p = sub.add_parser("payroll", help="Monthly payroll report.")
    p.add_argument("--month", default=None, help="Month as YYYY-MM (default: current month).")
    def _report(a):
        month = a.month or date.today().strftime("%Y-%m")
        rows = monthly_payroll(month)
        if not rows:
            return f"No attendance recorded for {month}."
        lines = [f"Payroll for {month}:"]
        for r in rows:
            lines.append(f"  [{r['employee']['id']}] {r['employee']['name']}: base {r['base']:,.0f} + bonus {r['bonus']:,.0f} - deduction {r['deduction']:,.2f} (absent {r['absent']}d) = net {r['net']:,.2f}")
        lines.append(f"Total net: Rs {payroll_total(month):,.2f}")
        return "\n".join(lines)
    p.set_defaults(func=lambda a: _cmd(_report, a))

    return parser


def main(argv: list[str] | None = None) -> int:
    """Entry point for the command-line app."""
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
