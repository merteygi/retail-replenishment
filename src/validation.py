"""Input checks and final transfer reconciliation."""

from collections import Counter


def check_projection(units, horizon, observed):
    if observed <= 0 or units < 0 or horizon < 0:
        raise ValueError("Check sales and observation period")


def check_warehouse(key, physical, existing):
    if key in existing:
        raise ValueError("Duplicate warehouse variant")
    if physical < 0:
        raise ValueError("Negative warehouse stock")


def check_store(key, existing):
    if key in existing:
        raise ValueError("Duplicate store variant")


def check_allocations(decisions, supply):
    """Recount final transfers independently of cumulative proposals."""
    approved = Counter()
    for row in decisions:
        variant = row["style"], row["size"]
        if row["ask"] < 0 or row["send"] not in (0, row["ask"]):
            raise ValueError("Expected a whole request or a hold")
        approved[variant] += row["send"]
        if approved[variant] > supply.get(variant, 0):
            raise ValueError("Supply exceeded")
