# payroll-qc-engine

A Canadian payroll engine, starting with Québec: gross-to-net pay for every
employee and pay period, with QPP, EI, QPIP, federal and Québec income tax,
yearly maximums, retroactive pay and year-end T4 / RL-1 slips. Every amount
exact to the cent.

## Targets

- every deduction matches official CRA / Revenu Québec calculation examples to the cent
- yearly maximums never exceeded, including mid-year hires, terminations and multiple jobs
- a retroactive change gives exactly the difference a full recalculation would give
- year-end slips equal the sum of all pay periods
- 10,000-employee pay run in under 30 s on 4 cores

## Status

This is the starting scaffold.

| Area | State |
|---|---|
| Money as `Decimal`, rounded half-up to the cent; floats refused | done |
| Yearly parameters as versioned JSON (`rate_tables/2025.json`) | done |
| Employees, pay frequencies (weekly, biweekly, semi-monthly, monthly), earnings | done |
| Per-period QPP (base + first additional), second additional QPP, EI (Québec rate), QPIP, employer shares | done |
| `POST /pay/period` API | done |
| Year-to-date tracking: contributions stop at the yearly maximums | planned |
| Federal and Québec income tax (annualized formulas, credits, Québec abatement) | planned |
| Vacation accrual, taxable benefits rules | planned |
| Retroactive pay, terminations, final pay, multiple jobs | planned |
| PostgreSQL storage of employees and pay history | planned |
| T4 / RL-1 generation | planned |
| Performance at 10,000 employees, property-based tests | planned |

`tests/test_payroll.py` has one test marked `xfail(strict=True)`: an employee
paid 6,000 every two weeks keeps paying QPP, EI and QPIP all year, well past the
yearly maximums. Year-to-date tracking fixes that.

**Rate tables:** the 2025 values are taken from the published 2025 parameters.
Check them against the official Revenu Québec, Retraite Québec, ESDC and CRA
tables before relying on them, and add one file per year instead of editing
an existing one.

## Run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
uvicorn payroll.api:app --reload
```

## License

MIT, see [LICENSE](LICENSE).
