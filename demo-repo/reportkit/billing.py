"""Agency fee and budget math. Mistakes here end up on an invoice."""
from decimal import ROUND_HALF_UP, Decimal

from .metrics import total


def agency_fee(rows, client):
    """Fee is a percentage of actual spend, never more than the client's cap."""
    fee = total(rows, "spend") * client["fee_rate"]
    fee = min(fee, client["fee_cap"])
    return fee.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def budget_left(rows):
    """Budget minus spend. Negative means the client went over."""
    return total(rows, "budget") - total(rows, "spend")
