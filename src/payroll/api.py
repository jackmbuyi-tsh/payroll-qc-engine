from datetime import date

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from payroll.contributions import calculate_period
from payroll.model import Earnings, Employee, PayResult
from payroll.rates import UnknownYear, load_rates

app = FastAPI(title="payroll-qc-engine", version="0.1.0")


class PeriodRequest(BaseModel):
    employee: Employee
    earnings: Earnings
    pay_date: date


@app.post("/pay/period")
def pay_period(body: PeriodRequest) -> PayResult:
    try:
        rates = load_rates(body.pay_date.year)
    except UnknownYear as exc:
        raise HTTPException(422, str(exc)) from None
    return calculate_period(body.employee, body.earnings, body.pay_date, rates)
