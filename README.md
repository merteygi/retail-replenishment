# Omnichannel retail replenishment

**What should each store receive from a shared warehouse, and how much stock should stay available for online orders?**

A store can have a genuine shortage and still receive nothing. Another branch may have already claimed the transferable stock, or a store-specific restriction may rule out the product. This Python project keeps **estimated need**, **proposed quantity** and **approved transfer** separate so a planner can trace the difference.

[Python implementation](src/replenishment.py) · [Decision log](examples/recommendations.csv) · [Policy settings](config.example.toml) · [Tests](tests/test_rules.py)

This independent example uses synthetic data and illustrative policy settings. All stores, products and results are fictional.

## How a replenishment run works

```mermaid
flowchart TD
    A["Collect sales, inventory and stock history"] --> B["Estimate demand by store and product"]
    B --> C["Review the local assortment and recent stock records"]
    C --> D{"Eligible for replenishment?"}
    D -->|No| E["Record exclusion reasons"]
    D -->|Yes| F["Calculate the initial quantity"]
    F --> G{"Does a minimum stock rule apply?"}
    G -->|Yes| H["Raise the quantity if needed"]
    G -->|No| I["Keep the initial quantity"]
    H --> J["Compare cumulative requests with transferable stock"]
    I --> J
    W["Warehouse stock less online reserve"] --> J
    J --> K{"Enough stock for the full request?"}
    K -->|No| L["Hold the request"]
    K -->|Yes| M["Approve the transfer"]
    L --> N["Validate allocations against supply"]
    M --> N
    N --> O["Export quantities, outcomes and reasons"]
    E --> O
```

## From sales to a transfer decision

Three stores request the same Tempo jersey variant. The warehouse holds **six units**. Online shoppers bought eight units in 28 days, so keeping seven days of online cover reserves **two units**. That leaves **four** for stores.

The stores use 14 days of cover. Each has zero units on hand. The example processes them alphabetically.

| Store | Sales in 28 days | Estimated need | Proposed | Cumulative requests | Approved |
|---|---:|---:|---:|---:|---:|
| Alder | 6 | 3 | 3 | 3 | **3** |
| Brook | 4 | 2 | 2 | 5 | **0** |
| Cove | 2 | 1 | 1 | 6 | **0** |

**Why is one unit left when Cove needs one?** The rule checks whole requests against the running total. Brook’s two units remain in that total even after its request is held. Cove therefore reaches six against four transferable units. The policy prevents over-allocation but can leave stock unused. Processing order matters, and alphabetical order here is only a reproducible example.

## What changes a recommendation?

| Decision | Example from the run | Result |
|---|---|---|
| Estimate local need | Brook sold two Stride units in 28 days. It already holds the one unit needed for the next 14 days. | No transfer |
| Limit large requests | Alder’s projected Stride shortage is eight. Large requests are halved and rounded up. | Propose **4** |
| Maintain a minimum | Alder needs one more Range M based on sales. It holds one and the minimum is three. | Raise **1 to 2** |
| Respect commercial restrictions | Brook has the same Range M shortage but fails the margin check. Cove has excluded the product family. | Exclude both |
| Protect online availability | Six Tempo M units are on hand at the warehouse. Two are reserved for online orders. | Limit transfers to **4** |

The minimum applies to selected products with recent store history. It can relax the demand and stock-cap checks. It cannot override a margin, lifecycle, product-family or individual-size exclusion. The planner takes the larger of the initial advice and the minimum shortfall to avoid counting the same need twice.

### A less obvious case — missing sizes

Sales of M put the whole Tempo style on Alder’s review list. **If S and L were missing from the shelf, their sales history could understate demand.** Both are empty, have recent inventory records and pass the other checks. The store receives **1 S, 3 M and 1 L**. XL has no recent record and receives nothing.

This adjacent-size rule considers other eligible sizes of the same style, regardless of their distance from M. A recent record does not prove a missed sale. To assess the rule, compare total style margin, availability and unsold units across comparable stores with and without starter units.

## Operational output and checks

The [sample CSV](examples/recommendations.csv) contains **15 decisions across three stores**. Six requests are approved for **14 units**, two are held for supply and seven are excluded. Each row retains the rule, proposed quantity, cumulative requests, available supply and final quantity.

- **Exclude** means the product or request did not qualify. The reason is recorded before allocation.
- **Hold** means the store qualified but warehouse supply could not cover the cumulative request.
- **Approve** means the full proposal passed the supply check.

The script rejects duplicate store–variant and warehouse–variant records. It verifies that approved quantities stay within transferable stock for every variant. A missing warehouse record gives zero transferable units.

## How the code is organised

| Module | Responsibility |
|---|---|
| [replenishment.py](src/replenishment.py) | Project demand, reserve online stock, size each request and allocate shared inventory in store order. |
| [eligibility.py](src/eligibility.py) | Apply margin, lifecycle and store restrictions. Decide when a minimum can override a covered need or stock cap. |
| [validation.py](src/validation.py) | Check inputs and duplicate records, then independently reconcile approved transfers with supply before export. |

## Run the example

From the repository root with Python 3.11 or later, run

```bash
python src/replenishment.py
python -m unittest discover -s tests -v
```

The standard library is sufficient. The supplied example writes **15 decisions and 14 approved units** to [recommendations.csv](examples/recommendations.csv). The Quiet style has no qualifying sales at Alder, so it never enters the decision log.

### Inputs and scope

- [Store data](data/stores.csv) contains one row per store, style and size. The example assumes a complete candidate size list. Blank sales denote absence from the qualifying sales list. History and exclusions are prepared flags.
- [Warehouse data](data/warehouse.csv) supplies physical units, online sales and observed days for each variant. Missing warehouse rows give zero transferable units.
- [Configuration](config.example.toml) contains illustrative policy values. Rerunning the example replaces the output CSV. The tests and examples refer to the supplied settings.
- The example simplifies sales qualification, lifecycle rules and exceptions. It treats negative stock as a review condition. There are no live integrations, orders or customer records.
