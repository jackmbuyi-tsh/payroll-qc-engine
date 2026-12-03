from __future__ import annotations

from datetime import date
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PayFrequency(StrEnum):
    WEEKLY = "weekly"
    BIWEEKLY = "biweekly"
    SEMI_MONTHLY = "semi_monthly"
    MONTHLY = "monthly"

    @property
    def periods_per_year(self) -> int:
        return {"weekly": 52, "biweekly": 26, "semi_monthly": 24, "monthly": 12}[self.value]


class Employee(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    name: str
    province: str = "QC"
    frequency: PayFrequency
    hire_date: date

    @field_validator("province")
    @classmethod
    def _quebec_only_for_now(cls, v: str) -> str:
        if v != "QC":
            raise ValueError("only Québec employees are supported for now")
        return v


class Earnings(BaseModel):
    """Earnings for one pay period. All amounts in CAD, as Decimal."""

    model_config = ConfigDict(frozen=True)

    regular: Decimal = Field(default=Decimal("0"), ge=0)
    overtime: Decimal = Field(default=Decimal("0"), ge=0)
    vacation_pay: Decimal = Field(default=Decimal("0"), ge=0)
    taxable_benefits: Decimal = Field(default=Decimal("0"), ge=0)  # non-cash, pensionable + insurable here

    @property
    def gross(self) -> Decimal:
        return self.regular + self.overtime + self.vacation_pay + self.taxable_benefits

    @property
    def cash(self) -> Decimal:
        return self.regular + self.overtime + self.vacation_pay


class PayResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    employee_id: str
    pay_date: date
    gross: Decimal
    qpp: Decimal
    qpp_additional: Decimal
    ei: Decimal
    qpip: Decimal
    employer_qpp: Decimal
    employer_qpp_additional: Decimal
    employer_ei: Decimal
    employer_qpip: Decimal
    income_tax_federal: Decimal | None = None  # planned
    income_tax_quebec: Decimal | None = None  # planned

    @property
    def employee_deductions(self) -> Decimal:
        return self.qpp + self.qpp_additional + self.ei + self.qpip
