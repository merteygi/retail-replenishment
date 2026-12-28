"""Plan whole store requests from synthetic sales and inventory snapshots."""

from collections import Counter
import csv
from pathlib import Path
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    with (ROOT / "data" / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def project(units, horizon, observed):
    """Round positive projected units to nearest, breaking ties upwards."""
    if observed <= 0 or units < 0 or horizon < 0:
        raise ValueError("Check sales and observation period")
    return (2 * units * horizon + observed) // (2 * observed)


def supply(rows, c):
    result = {}
    for row in rows:
        key = (row["style"], row["size"])
        if key in result:
            raise ValueError("Duplicate warehouse variant")
        physical = int(row["physical"])
        if physical < 0:
            raise ValueError("Negative warehouse stock")
        reserved = project(
            int(row["online_sales"]), c["online_days"], int(row["days_observed"])
        )
        result[key] = max(0, physical - reserved)
    return result


def propose(row, free, c):
    stock = int(row["on_hand"])
    seen = row["recent_record"] == "1"
    sold = row["sold"]
    # A missing sales-list row differs from an observed zero net requirement.
    need = (
        None
        if sold == ""
        else max(0, project(int(sold), c["cover_days"], c["sales_days"]) - stock)
    )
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
    if reasons:
        return need, 0, " / ".join(reasons)

    if need:
        large = need >= c["reduce_from"]
        qty, rule = ((need + 1) // 2, "reduced demand") if large else (need, "demand")
    elif stock > 0:
        qty, rule = 0, "stock present"
    elif not seen:
        qty, rule = 0, "no recent record"
    elif not free:
        qty, rule = 0, "no supply"
    else:
        qty, rule = 1, "adjacent size"
    if gap > qty:
        return need, gap, "minimum stock"
    return need, qty, rule


def plan(stores, warehouse, c):
    free = supply(warehouse, c)
    active = {(x["store"], x["style"]) for x in stores if int(x["sold"] or 0) > 0}
    keys = set()
    running = Counter()
    approved = Counter()
    out = []
    for row in sorted(stores, key=lambda x: x["store"]):
        store, style, size = (row[k] for k in ("store", "style", "size"))
        key = (store, style, size)
        if key in keys:
            raise ValueError("Duplicate store variant")
        keys.add(key)
        if (store, style) not in active:
            continue
        variant = (style, size)
        available = free.get(variant, 0)
        need, ask, reason = propose(row, available, c)
        # Keep rejected proposals in the running total for this variant.
        running[variant] += ask
        send = ask if running[variant] <= available else 0
        approved[variant] += send
        if approved[variant] > available:
            raise ValueError("Supply exceeded")
        out.append(
            dict(
                store=store,
                style=style,
                size=size,
                need=need,
                rule=reason,
                ask=ask,
                running=running[variant],
                transferable=available,
                send=send,
                outcome="approve" if send else "hold" if ask else "exclude",
            )
        )
    return out


def example():
    c = tomllib.loads((ROOT / "config.example.toml").read_text())
    return plan(read("stores.csv"), read("warehouse.csv"), c)


if __name__ == "__main__":
    decisions = example()
    if not decisions:
        raise SystemExit("No qualifying store styles")
    with (ROOT / "examples" / "recommendations.csv").open(
        "w", encoding="utf-8", newline=""
    ) as stream:
        writer = csv.DictWriter(
            stream, lineterminator="\n", fieldnames=decisions[0].keys()
        )
        writer.writeheader()
        writer.writerows(decisions)
    print(
        f"{len(decisions)} decisions, {sum(x['send'] for x in decisions)} units approved"
    )
