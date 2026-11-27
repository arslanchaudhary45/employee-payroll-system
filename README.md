# Employee Payroll System

Calculate salaries, attendance deductions, bonuses, and payroll reports. Data is stored in `payroll.json` next to the code. Use it from the command line or from the web app below.

## Web app

```bash
cd employee-payroll-system
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 in your browser. The web app covers employees and monthly attendance, and produces a payroll report with deductions and bonuses.
 Set the `PORT` environment variable to run on a different port.

## Requirements

- Python 3.12+
- Flask (for the web app only; see `requirements.txt`)

## Command line

```bash
cd employee-payroll-system
python3 payroll.py --help
```

### Employees

```bash
python3 payroll.py add-employee --name <name> --base-salary <base_salary>
python3 payroll.py list-employees
python3 payroll.py edit-employee 1 --name <new-value>
python3 payroll.py delete-employee 1
```

### Attendance

```bash
python3 payroll.py add-attendance --employee-id <employee_id> --month <month> --days-present <days_present>
python3 payroll.py list-attendance
python3 payroll.py edit-attendance 1 --employee-id <new-value>
python3 payroll.py delete-attendance 1
```

## Tests

```bash
python -m pytest tests/ -q
```

## Data

Records are saved in `payroll.json` in this folder.
