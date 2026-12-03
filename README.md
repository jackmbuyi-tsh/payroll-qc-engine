# payroll-qc-engine

A rules and calculation engine with deterministic replay and a full audit trail, with Canadian payroll (Québec first) as its first real use. What goes wrong in payroll is rarely the formula. It's the history: a raise approved in March but backdated to January, a rate table corrected after three pay runs, a hire date fixed months later. Each one means recalculating the past without breaking what was already paid.

The engine is built on three ideas:
- **Bitemporal facts:** every employee fact (salary, hours, hire date, tax credits) records both when it applies and when it was learned, so the engine can answer "what did we pay on 15 March, based on what we knew that day?" and "what should we have paid, based on what we know now?"
- **Rules as versioned data:** rates, ceilings and formulas are effective-dated rules written in a small expression language, not code. Each calculation records exactly which rule versions it used.
- **Deterministic replay:** a pay stub is a pure function of (facts known at a given time, rules in force), so any past stub can be reproduced exactly and every amount explained line by line.

## The hard problem

Consistent retroactive recalculation. When a backdated change arrives, the engine finds every affected period, recalculates it, and posts only the differences in the current open period, without touching closed periods. This must hold even with knock-on effects: a backdated raise can push an employee past the yearly QPP or EI maximum earlier in the year, which changes the deductions on every later pay. Incremental retroactive recalculation must always equal a full recalculation from scratch.

## Targets

- for any sequence of backdated events, incremental retroactive recalculation gives exactly the same result as a naive reference implementation that recomputes everything from scratch (property-based tests with random event histories across thousands of employees and several years)
- replaying any past pay stub "as known at the time" reproduces it to the cent
- closed periods never change; every correction is a delta in an open period
- every amount can be explained: inputs, rule versions, formula steps
- yearly maximums are never exceeded, even after retroactive changes
- full replay of 10,000 employees over 5 years (about 1.3 million pay calculations) in under 10 minutes on 4 cores; a retroactive change for one employee processed in under 200 ms

## Plan

1. Bitemporal event store for employee facts, versioned rule tables, pure calculation function, deterministic replay of a pay stub "as known at time T".
2. The rules language (parser, type checks, evaluator), year-to-date accumulators and yearly maximums, QPP, EI, QPIP, and federal and Québec income tax expressed as rules.
3. Retroactive recalculation: dependency tracking to find affected periods, deltas posted to the open period, the naive reference implementation, equivalence checks between the two.
4. Explanation and audit of every amount, performance at 10,000 employees x 5 years, property-based tests with random backdated events, T4 / RL-1 slips as a projection of the pay history.

## Stack

Python 3.12, `decimal` for every amount, PostgreSQL for the bitemporal event store and pay history, SQLAlchemy 2, FastAPI, pydantic, pytest and hypothesis. The rules language is written in the project, with no external rules engine. The workspace has no internet, so official rate tables are stored as versioned data files in the repo, and employees and event histories are generated with seeds. No GPU or Docker needed.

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
| Bitemporal event store for employee facts (valid time + recorded time) | planned |
| Rules language (parser, type checks, evaluator); rules versioned and effective-dated | planned |
| Deterministic replay of any pay stub "as known at time T" | planned |
| Naive reference recalculation and equivalence checks with incremental retro | planned |
| Explanation of every amount (inputs, rule versions, formula steps) | planned |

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
