"""Per-period QPP, EI (Québec rate) and QPIP.

Current version: each period is calculated on its own, with the basic QPP
exemption prorated by pay frequency. Known gap: nothing tracks year-to-date
totals, so high earners keep contributing after reaching the yearly maximum.
Carrying year-to-date amounts across periods (and across job changes) is
planned work; see the xfail test.

The second additional QPP contribution (earnings between the two ceilings) is
also simplified here: it is computed on per-period earnings above the prorated
first ceiling, without year-to-date tracking.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from payroll.model import Earnings, Employee, PayResult
from payroll.money import ZERO, cents
from payroll.rates import YearRates


def calculate_period(employee: Employee, earnings: Earnings, pay_date: date, rates: YearRates) -> PayResult:
    n = employee.frequency.periods_per_year
    gross = cents(earnings.gross)
    q, ei, qp = rates.qpp, rates.ei_quebec, rates.qpip

    # QPP base + first additional, on earnings above the prorated exemption.
    exemption = q.basic_exemption / n
    pensionable = max(ZERO, gross - exemption)
    qpp = cents(pensionable * q.employee_rate)
    employer_qpp = cents(pensionable * q.employer_rate)

    # Second additional QPP, on earnings above the prorated first ceiling.
    above_first = max(ZERO, gross - q.max_pensionable_earnings / n)
    band = min(above_first, (q.additional_max_pensionable_earnings - q.max_pensionable_earnings) / n)
    qpp2 = cents(band * q.additional_rate)

    ei_premium = cents(gross * ei.employee_rate)
    qpip_premium = cents(gross * qp.employee_rate)

    return PayResult(
        employee_id=employee.id,
        pay_date=pay_date,
        gross=gross,
        qpp=qpp,
        qpp_additional=qpp2,
        ei=ei_premium,
        qpip=qpip_premium,
        employer_qpp=employer_qpp,
        employer_qpp_additional=qpp2,
        employer_ei=cents(ei_premium * ei.employer_multiplier),
        employer_qpip=cents(gross * qp.employer_rate),
    )


def run_year(employee: Employee, earnings: list[Earnings], first_pay_date: date, rates: YearRates) -> list[PayResult]:
    """Run consecutive pay periods for one employee (pay dates are illustrative)."""
    from datetime import timedelta

    step = {52: 7, 26: 14, 24: 15, 12: 30}[employee.frequency.periods_per_year]
    return [
        calculate_period(employee, e, first_pay_date + timedelta(days=step * i), rates)
        for i, e in enumerate(earnings)
    ]


def totals(results: list[PayResult]) -> dict[str, Decimal]:
    keys = ("gross", "qpp", "qpp_additional", "ei", "qpip")
    return {k: sum((getattr(r, k) for r in results), ZERO) for k in keys}
