"""Yearly parameters, stored as versioned JSON files (one per year) and loaded as Decimals."""

from __future__ import annotations

import json
from decimal import Decimal
from functools import lru_cache
from importlib import resources

from pydantic import BaseModel, ConfigDict


class QPPRates(BaseModel):
    model_config = ConfigDict(frozen=True)
    max_pensionable_earnings: Decimal
    basic_exemption: Decimal
    employee_rate: Decimal
    employer_rate: Decimal
    max_employee_contribution: Decimal
    additional_max_pensionable_earnings: Decimal
    additional_rate: Decimal
    max_additional_contribution: Decimal


class EIRates(BaseModel):
    model_config = ConfigDict(frozen=True)
    max_insurable_earnings: Decimal
    employee_rate: Decimal
    employer_multiplier: Decimal
    max_employee_premium: Decimal


class QPIPRates(BaseModel):
    model_config = ConfigDict(frozen=True)
    max_insurable_earnings: Decimal
    employee_rate: Decimal
    employer_rate: Decimal
    max_employee_premium: Decimal


class YearRates(BaseModel):
    model_config = ConfigDict(frozen=True)
    year: int
    qpp: QPPRates
    ei_quebec: EIRates
    qpip: QPIPRates


class UnknownYear(KeyError):
    pass


@lru_cache
def load_rates(year: int) -> YearRates:
    try:
        raw = resources.files("payroll.rate_tables").joinpath(f"{year}.json").read_text(encoding="utf-8")
    except FileNotFoundError:
        raise UnknownYear(f"no rate table for {year}") from None
    data = json.loads(raw)
    data.pop("source_note", None)
    return YearRates.model_validate(data)
