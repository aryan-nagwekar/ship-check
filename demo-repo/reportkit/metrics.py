"""Performance numbers shown in the client report."""
from decimal import Decimal


def total(rows, key):
    return sum((r[key] for r in rows), Decimal(0))


def cost_per_conversion(rows):
    """Spend divided by conversions, or None when nothing converted."""
    conversions = total(rows, "conversions")
    if conversions == 0:
        return None
    return (total(rows, "spend") / conversions).quantize(Decimal("0.01"))


def return_on_ad_spend(rows):
    """Revenue divided by spend, or None when nothing was spent."""
    spend = total(rows, "spend")
    if spend == 0:
        return None
    return (total(rows, "revenue") / spend).quantize(Decimal("0.01"))
