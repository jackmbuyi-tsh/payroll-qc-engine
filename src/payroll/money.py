from decimal import ROUND_HALF_UP, Decimal

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def cents(amount: Decimal) -> Decimal:
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def money(value: object) -> Decimal:
    if isinstance(value, (float, bool)):
        raise TypeError("money must be Decimal, int or str, never float or bool")
    return cents(Decimal(str(value)))
