from datetime import date
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from payroll.api import app
from payroll.contributions import calculate_period, run_year, totals
from payroll.model import Earnings, Employee, PayFrequency
from payroll.money import money
from payroll.rates import UnknownYear, load_rates

D = Decimal
R = load_rates(2025)


def emp(freq=PayFrequency.BIWEEKLY):
    return Employee(id="E1", name="Test", frequency=freq, hire_date=date(2024, 1, 1))


def test_rates_load_as_decimals():
    assert R.qpp.employee_rate == D("0.064")
    assert R.ei_quebec.max_insurable_earnings == D("65700.00")
    with pytest.raises(UnknownYear):
        load_rates(1999)


def test_money_refuses_floats():
    with pytest.raises(TypeError):
        money(0.1)
    assert money("10.005") == D("10.01")


def test_biweekly_period_hand_calculation():
    # gross 2000.00; QPP exemption 3500/26 = 134.615...
    # QPP  = (2000 - 134.6154) * 0.064   = 119.38
    # EI   = 2000 * 0.0131               =  26.20
    # QPIP = 2000 * 0.00494              =   9.88
    r = calculate_period(emp(), Earnings(regular=D("2000.00")), date(2025, 1, 10), R)
    assert (r.qpp, r.ei, r.qpip, r.qpp_additional) == (D("119.38"), D("26.20"), D("9.88"), D("0.00"))
    assert r.employer_ei == D("36.68")  # 26.20 * 1.4
    assert r.employee_deductions == D("155.46")


def test_second_additional_qpp_applies_only_between_ceilings():
    # Monthly: first ceiling 71300/12 = 5941.67, second 81200/12 = 6766.67
    low = calculate_period(emp(PayFrequency.MONTHLY), Earnings(regular=D("5000")), date(2025, 1, 31), R)
    mid = calculate_period(emp(PayFrequency.MONTHLY), Earnings(regular=D("6500")), date(2025, 1, 31), R)
    high = calculate_period(emp(PayFrequency.MONTHLY), Earnings(regular=D("20000")), date(2025, 1, 31), R)
    assert low.qpp_additional == D("0.00")
    assert mid.qpp_additional == D("22.33")  # (6500 - 5941.667) * 0.04
    assert high.qpp_additional == D("33.00")  # capped band 825.00 * 0.04


def test_zero_earnings_means_zero_deductions():
    r = calculate_period(emp(), Earnings(), date(2025, 1, 10), R)
    assert r.employee_deductions == D("0.00")


def test_model_validation():
    with pytest.raises(ValidationError):
        Employee(id="E", name="x", province="ON", frequency=PayFrequency.WEEKLY, hire_date=date(2025, 1, 1))
    with pytest.raises(ValidationError):
        Earnings(regular=D("-1"))


@pytest.mark.xfail(strict=True, reason="Planned work: year-to-date tracking so contributions stop at the yearly maximum")
def test_high_earner_stops_at_yearly_maximums():
    results = run_year(emp(), [Earnings(regular=D("6000.00"))] * 26, date(2025, 1, 10), R)
    t = totals(results)
    assert t["qpp"] == R.qpp.max_employee_contribution
    assert t["ei"] == R.ei_quebec.max_employee_premium
    assert t["qpip"] == R.qpip.max_employee_premium


def test_api_period():
    body = {
        "employee": {"id": "E1", "name": "Test", "frequency": "biweekly", "hire_date": "2024-01-01"},
        "earnings": {"regular": "2000.00"},
        "pay_date": "2025-01-10",
    }
    r = TestClient(app).post("/pay/period", json=body)
    assert r.status_code == 200 and r.json()["qpp"] == "119.38"
    bad = TestClient(app).post("/pay/period", json={**body, "pay_date": "1999-01-10"})
    assert bad.status_code == 422
