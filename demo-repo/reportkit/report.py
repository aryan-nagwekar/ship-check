"""Build the text report that gets sent to a client."""
from . import billing, metrics
from .loader import load_campaigns, load_clients, select


def money(value):
    return "n/a" if value is None else f"${value:,.2f}"


def build_report(client_name, month, campaigns=None, clients=None):
    campaigns = load_campaigns() if campaigns is None else campaigns
    clients = load_clients() if clients is None else clients
    client = clients[client_name]
    rows = select(campaigns, client_name, month)
    if not rows:
        raise ValueError(f"No campaigns for {client_name} in {month}")

    roas = metrics.return_on_ad_spend(rows)
    lines = [
        f"{client_name} | {month}",
        f"Your account manager: {client['account_manager']}",
        "",
    ]
    for r in rows:
        lines.append(f"- {r['campaign']} ({r['channel']}): {money(r['spend'])} spent, {r['conversions']} conversions")
    lines += [
        "",
        f"Total spend: {money(metrics.total(rows, 'spend'))}",
        f"Budget left: {money(billing.budget_left(rows))}",
        f"Cost per conversion: {money(metrics.cost_per_conversion(rows))}",
        f"Return on ad spend: {'n/a' if roas is None else f'{roas}x'}",
        f"Agency fee: {money(billing.agency_fee(rows, client))}",
    ]
    return "\n".join(lines)
