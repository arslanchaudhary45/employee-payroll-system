#!/usr/bin/env python3
"""Employee Payroll System — web UI (Flask).

Reuses the logic in payroll.py; this file only adds HTTP routes and pages.
Run it with:

    pip install -r requirements.txt
    python app.py

Then open http://127.0.0.1:5000 in your browser.
Set the PORT environment variable to use a different port.
The command-line app still works exactly as before: python3 payroll.py --help
"""

import os
import sys
from datetime import date, datetime

from flask import Flask, flash, redirect, render_template, request, url_for

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import payroll

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-key")

APP_NAME = "Employee Payroll System"
APP_TAGLINE = "Calculate salaries, attendance deductions, bonuses, and payroll reports."

ENTITIES = [{'key': 'employees', 'singular': 'employee', 'label': 'Employees', 'fields': [{'name': 'name', 'type': 'str', 'label': 'Name', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'role', 'type': 'str', 'label': 'Role', 'required': False, 'default': None, 'choices': None, 'step': None}, {'name': 'base_salary', 'type': 'float', 'label': 'Base salary (Rs)', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'bonus', 'type': 'float', 'label': 'Bonus (Rs)', 'required': False, 'default': 0.0, 'choices': None, 'step': None}]}, {'key': 'attendance', 'singular': 'attendance', 'label': 'Attendance', 'fields': [{'name': 'employee_id', 'type': 'int', 'label': 'Employee ID', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'month', 'type': 'str', 'label': 'Month (YYYY-MM)', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'days_present', 'type': 'int', 'label': 'Days present', 'required': True, 'default': None, 'choices': None, 'step': None}, {'name': 'days_absent', 'type': 'int', 'label': 'Days absent', 'required': False, 'default': 0, 'choices': None, 'step': None}], 'extra_add': '    if find(data["employees"], record["employee_id"]) is None:\n        raise PayrollError(f"No employee with id {record[\'employee_id\']}.")\n    import re as _re\n    if not _re.fullmatch(r"\\d{4}-\\d{2}", record["month"] or ""):\n        raise PayrollError(f"invalid month {record[\'month\']!r}: expected YYYY-MM")'}]


def _entity(key):
    for e in ENTITIES:
        if e["key"] == key:
            return e
    return None


def _parse_field(field, raw):
    """Coerce one form value; returns None for blank, raises ValueError."""
    raw = (raw or "").strip()
    if not raw:
        return None
    typ = field["type"]
    if typ == "float":
        return float(raw)
    if typ == "int":
        return int(raw)
    if typ == "date":
        return datetime.strptime(raw, "%Y-%m-%d").date()
    return raw


def _display(record, field, data):
    """Human-readable cell value; resolves *_id fields to names."""
    value = record.get(field["name"])
    if value is None or value == "":
        return "–"
    name = field["name"]
    if name.endswith("_id"):
        plural = name[:-3] + "s"
        if plural.endswith("ys"):
            plural = plural[:-3] + "ies"
        for other in data.get(plural, []):
            if other["id"] == value:
                return other.get("name") or other.get("title") or str(value)
        return str(value)
    if isinstance(value, float):
        return f"{value:,.2f}"
    return str(value)


@app.context_processor
def inject_globals():
    return {"app_name": APP_NAME, "app_tagline": APP_TAGLINE}


@app.route("/")
def index():
    data = payroll.load_data()
    stats = payroll.stats() if hasattr(payroll, "stats") else []
    sections = []
    for e in ENTITIES:
        rows = []
        for r in data.get(e["key"], []):
            cells = [_display(r, f, data) for f in e["fields"]]
            rows.append({"id": r["id"], "cells": cells, "raw": r})
        sections.append({**e, "rows": rows})
    extra = {}
    if hasattr(payroll, "index_extra"):
        extra = payroll.index_extra(data) or {}
    return render_template("index.html", stats=stats, sections=sections, extra=extra)


@app.route("/add/<key>", methods=["POST"])
def add(key):
    e = _entity(key)
    if e is None:
        flash(f"Unknown section {key}.", "error")
        return redirect(url_for("index"))
    kwargs = {}
    try:
        for f in e["fields"]:
            kwargs[f["name"]] = _parse_field(f, request.form.get(f["name"]))
    except ValueError:
        flash("Check the numbers and dates — one value was invalid.", "error")
        return redirect(url_for("index"))
    try:
        record = getattr(payroll, "add_" + e["singular"])(**kwargs)
    except Exception as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    flash(f"Added {e['singular']} #{record['id']}.", "success")
    return redirect(url_for("index"))


@app.route("/delete/<key>/<int:record_id>", methods=["POST"])
def delete(key, record_id):
    e = _entity(key)
    if e is None:
        flash(f"Unknown section {key}.", "error")
        return redirect(url_for("index"))
    try:
        getattr(payroll, "delete_" + e["singular"])(record_id)
    except Exception as exc:
        flash(str(exc), "error")
    else:
        flash(f"Deleted {e['singular']} #{record_id}.", "success")
    return redirect(url_for("index"))


@app.route("/edit/<key>/<int:record_id>")
def edit_form(key, record_id):
    e = _entity(key)
    if e is None:
        flash(f"Unknown section {key}.", "error")
        return redirect(url_for("index"))
    try:
        record = getattr(payroll, "get_" + e["singular"])(record_id)
    except Exception as exc:
        flash(str(exc), "error")
        return redirect(url_for("index"))
    return render_template("edit.html", entity=e, record=record)


@app.route("/edit/<key>/<int:record_id>", methods=["POST"])
def edit(key, record_id):
    e = _entity(key)
    if e is None:
        flash(f"Unknown section {key}.", "error")
        return redirect(url_for("index"))
    kwargs = {}
    try:
        for f in e["fields"]:
            kwargs[f["name"]] = _parse_field(f, request.form.get(f["name"]))
    except ValueError:
        flash("Check the numbers and dates — one value was invalid.", "error")
        return redirect(url_for("edit_form", key=key, record_id=record_id))
    try:
        getattr(payroll, "update_" + e["singular"])(record_id, **kwargs)
    except Exception as exc:
        flash(str(exc), "error")
        return redirect(url_for("edit_form", key=key, record_id=record_id))
    flash(f"Updated {e['singular']} #{record_id}.", "success")
    return redirect(url_for("index"))



@app.route("/payroll")
def payroll_report():
    month = request.args.get("month") or date.today().strftime("%Y-%m")
    rows = payroll.monthly_payroll(month)
    return render_template("payroll.html", rows=rows, month=month,
                           total=payroll.payroll_total(month))



if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port)
