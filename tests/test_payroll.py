"""Tests for payroll core logic."""

import pytest

import payroll

@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    """Point the JSON store at a temp file so tests never touch real data."""
    monkeypatch.setattr(payroll, "DATA_FILE", str(tmp_path / "payroll.json"))
    return tmp_path

def test_add_list_delete_employee():
    r = payroll.add_employee(**{'name': 'Test Name', 'role': 'Test Role', 'base_salary': 10.5, 'bonus': 10.5})
    assert r["id"] == 1
    assert len(payroll.list_employees()) == 1
    deleted = payroll.delete_employee(1)
    assert deleted["id"] == 1
    assert payroll.list_employees() == []

def test_delete_missing_employee_raises():
    with pytest.raises(payroll.PayrollError):
        payroll.delete_employee(999)

def test_add_employee_blank_required_raises():
    with pytest.raises(payroll.PayrollError):
        payroll.add_employee(**{'name': '   ', 'role': 'Test Role', 'base_salary': 10.5, 'bonus': 10.5})

def test_add_employee_negative_raises():
    with pytest.raises(payroll.PayrollError):
        payroll.add_employee(**{'name': 'Test Name', 'role': 'Test Role', 'base_salary': -1, 'bonus': 10.5})

def test_add_list_delete_attendance():
    payroll.add_employee(**{'name': 'Test Name', 'role': 'Test Role', 'base_salary': 10.5, 'bonus': 10.5})
    r = payroll.add_attendance(**{'employee_id': 1, 'month': '2026-11', 'days_present': 3, 'days_absent': 3})
    assert r["id"] == 1
    assert len(payroll.list_attendance()) == 1
    deleted = payroll.delete_attendance(1)
    assert deleted["id"] == 1
    assert payroll.list_attendance() == []

def test_delete_missing_attendance_raises():
    with pytest.raises(payroll.PayrollError):
        payroll.delete_attendance(999)

def test_add_attendance_blank_required_raises():
    with pytest.raises(payroll.PayrollError):
        payroll.add_attendance(**{'employee_id': 1, 'month': '   ', 'days_present': 3, 'days_absent': 3})

def test_add_attendance_negative_raises():
    with pytest.raises(payroll.PayrollError):
        payroll.add_attendance(**{'employee_id': -1, 'month': '2026-11', 'days_present': 3, 'days_absent': 3})


def test_compute_pay_deduction_and_bonus():
    payroll.add_employee(name="Test", role="Cashier", base_salary=30000.0, bonus=1000.0)
    payroll.add_attendance(employee_id=1, month="2026-11", days_present=28, days_absent=2)
    r = payroll.compute_pay(1, "2026-11")
    assert r["deduction"] == 2000.0  # 30000/30 * 2
    assert r["net"] == 29000.0
    assert payroll.payroll_total("2026-11") == 29000.0


def test_attendance_bad_month_raises():
    payroll.add_employee(name="Test", role="Cashier", base_salary=30000.0, bonus=0.0)
    with pytest.raises(payroll.PayrollError):
        payroll.add_attendance(employee_id=1, month="Nov 2026", days_present=20, days_absent=0)
