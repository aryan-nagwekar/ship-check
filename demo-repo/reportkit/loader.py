"""Read the campaign and client CSV files."""
import csv
from decimal import Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
MONEY = ("budget", "spend", "revenue")
COUNTS = ("impressions", "clicks", "conversions")


def load_campaigns(path=DATA / "campaigns.csv"):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        for key in MONEY:
            row[key] = Decimal(row[key])
        for key in COUNTS:
            row[key] = int(row[key])
    return rows


def load_clients(path=DATA / "clients.csv"):
    with open(path, newline="") as f:
        clients = {row["client"]: row for row in csv.DictReader(f)}
    for c in clients.values():
        c["fee_rate"] = Decimal(c["fee_rate"])
        c["fee_cap"] = Decimal(c["fee_cap"])
    return clients


def select(campaigns, client, month):
    return [r for r in campaigns if r["client"] == client and r["month"] == month]
