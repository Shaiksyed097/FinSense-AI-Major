"""Exact INR and paise conversion utilities."""

from decimal import Decimal, InvalidOperation


MAX_PAISE = 2**63 - 1


def rupees_to_paise(amount):

    if isinstance(amount, bool):

        raise ValueError("Invalid monetary amount")

    try:

        value = Decimal(str(amount))

    except (InvalidOperation, ValueError, TypeError):

        raise ValueError("Invalid monetary amount")

    if not value.is_finite() or value <= 0:

        raise ValueError("Amount must be positive and finite")

    if value > Decimal(MAX_PAISE) / 100:

        raise ValueError("Amount exceeds storage limit")

    paise = value * 100

    if paise != paise.to_integral_value():

        raise ValueError("Amount has fractional paise")

    return int(paise)


def paise_to_rupees(amount_paise):

    if type(amount_paise) is not int:

        raise ValueError("Paise must be an integer")

    if not 0 <= amount_paise <= MAX_PAISE:

        raise ValueError("Invalid paise amount")

    return Decimal(amount_paise) / Decimal(100)
