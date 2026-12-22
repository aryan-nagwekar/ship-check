from decimal import Decimal

import pytest

from reportkit import billing, metrics
from reportkit.loader import load_campaigns, load_clients, select
from reportkit.report import build_report


def row(**over):
    base = dict(client="Test Co", campaign="A", channel="search", month="2026-11",
                budget=Decimal("1000"), spend=Decimal("1000"),
                impressions=10000, clicks=200, conversions=10, revenue=Decimal("3000"))
    return {**base, **over}


CLIENT = {"fee_rate": Decimal("0.10"), "fee_cap": Decimal("500")}


def test_select_filters_by_client_and_month():
    rows = select(load_campaigns(), "Maple & Finch Candles", "2026-10")
    assert [r["spend"] for r in rows] == [Decimal("29750.00")]


def test_cost_per_conversion():
    assert metrics.cost_per_conversion([row()]) == Decimal("100.00")


def test_cost_per_conversion_with_no_conversions():
    assert metrics.cost_per_conversion([row(conversions=0)]) is None


def test_return_on_ad_spend():
    assert metrics.return_on_ad_spend([row()]) == Decimal("3.00")


def test_agency_fee_is_percentage_of_spend():
    assert billing.agency_fee([row()], CLIENT) == Decimal("100.00")


def test_agency_fee_stops_at_cap():
    assert billing.agency_fee([row(spend=Decimal("9000"))], CLIENT) == Decimal("500.00")


def test_budget_left_goes_negative_when_over():
    assert billing.budget_left([row(spend=Decimal("1200"))]) == Decimal("-200")


def test_report_has_totals():
    text = build_report("Harbor Lane Shoes", "2026-11")
    assert "Total spend: $15,710.00" in text
    assert "Agency fee: $1,885.20" in text


def test_report_rejects_unknown_month():
    with pytest.raises(ValueError):
        build_report("Harbor Lane Shoes", "2020-01")


def test_every_campaign_has_a_client():
    assert {r["client"] for r in load_campaigns()} <= set(load_clients())
