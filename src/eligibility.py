"""Store assortment and commercial eligibility rules."""


def assess(row, need, c):
    """Return the eligible floor shortfall and all applicable exclusion reasons.

    Missing sales history (None) can qualify for a starter unit. A known
    zero need normally blocks replenishment unless the floor applies.
    """
    stock = int(row["on_hand"])
    seen = row["recent_record"] == "1"
    gap = (
        max(0, c["floor_units"] - stock)
        if seen and row["core"] == "1" and stock >= 0
        else 0
    )
    reasons = []
    if row["restriction"]:
        reasons.append(row["restriction"] + " block")
    if float(row["margin_pct"]) < c["minimum_margin"]:
        reasons.append("low margin")
    if stock < 0:
        reasons.append("check inventory")
    if stock >= c["stock_cap"] and not gap:
        reasons.append("stock cap")
    if need == 0 and not gap:
        reasons.append("demand covered")
    return gap if not reasons else 0, reasons
