# Retail replenishment by store and size

**A store sold six jerseys in M. Should we also send S and L?**

Sales tell us what shoppers bought in the sizes they could find. If S and L were missing from the shelf, a sales-only replenishment list could keep them missing. The first decision is therefore which **styles** deserve a review at each store. The second is which **sizes** to send.

[Python implementation](src/replenishment.py) · [Sample inventory](data/stores.csv) · [Decision log](examples/recommendations.csv) · [Tests](tests/test_rules.py)

> This is a simplified, independent Python example. All products, stores, quantities, time windows and commercial settings are fictional.

## 1. Restore a size range without assuming every size will sell

Alder sold six Tempo jerseys in M over 28 days. At that pace it needs three for the next 14 days. The branch has none left. That puts Tempo on the review list and brings the other sizes into consideration.

| Size | Qualifying sales | On hand | Recent stock record | Send | Why |
|:---:|---:|---:|:---:|---:|---|
| S | — | 0 | Yes | **1** | Restore a missing size with a small initial quantity |
| M | 6 | 0 | Yes | **3** | Six sales × 14 / 28 days, less zero on hand |
| L | — | 0 | Yes | **1** | Same check as S, independently of M’s quantity |
| XL | — | 0 | No | **0** | No recent record at this branch |

**The recommendation is five units.** Three follow observed demand. Two give shoppers a chance to buy missing sizes. We cannot tell from these records whether anyone tried to buy S or L.

“Adjacent size” means another eligible size of the same style. The code does not calculate the nearest two sizes. XL could qualify too. A recent inventory record links a size to the store, but it does not establish how many days that size was available.

```mermaid
flowchart TD
    A["Store has qualifying sales for this style"] --> B["Review each size separately"]
    B --> C{"Commercial rules pass?"}
    C -->|No| X["Exclude and record why"]
    C -->|Yes| D{"Sales-list status?"}
    D -->|Positive need| M["M · request 3"]
    D -->|No sales row| E{"Empty size with recent history and supply?"}
    E -->|Yes| S["S and L · request 1 each"]
    E -->|No| F["XL · no starter unit"]
    D -->|Need already covered| G["No demand request"]
    M --> H["Check eligible minimums and shared supply"]
    S --> H
    F --> H
    G --> H
```

**Why the blank matters.** A dash means no qualifying sales-list row. A calculated need of zero means the size was evaluated and demand is covered. These take different paths. An eligible minimum-stock rule can still raise a covered request.

### Same jersey, different store

Brook sold four M jerseys. S already has one unit on the shelf. L is empty and has history, but the store has explicitly excluded that size. Neither receives a starter unit. M still generates a request for two units, subject to the warehouse check below.

## 2. Decide which rule wins

The store can decline a whole product family or one size. Neither a sale nor a stock minimum overrides that decision. Low margin and lifecycle exclusions also take precedence.

| Example | Calculation or conflict | Proposal |
|---|---|---:|
| Alder · Range M | Four sales imply two units of cover. One is on hand. Demand asks for one, but the core minimum of three requires two more. | **2** |
| Alder · Range S | Empty core size with history. The starter quantity is one. The minimum raises it to three. | **3** |
| Brook · Range M | Same sales and stock as Alder, but margin is below the illustrative minimum. | **0** |
| Cove · Range M | A family exclusion applies to all sizes at this store. | **0** |
| Alder · Stride M | Sixteen sales imply eight units. The large-request rule halves this amount, rounding up for odd quantities. | **4** |
| Brook · Stride M | Two sales imply one unit. The store already has one. | **0** |

For selected core sizes with history, a shortfall can relax the demand and stock-cap checks. The final proposal is the larger of the initial advice and the minimum shortfall. Adding them would count part of the need twice.

## 3. Protect online stock before releasing transfers

The warehouse has six Tempo M jerseys. Online sales were eight units over 28 days. Reserving seven days of online cover sets aside two, leaving **four transferable units**. Each size has its own supply pool.

```mermaid
flowchart TD
    A["Physical inventory"] --> C["Transferable stock per style and size"]
    B["Reserve projected online demand"] --> C
    D["Store proposals in processing order"] --> E["Accumulate requests per size"]
    E --> F{"Running requests within supply?"}
    C --> F
    F -->|Yes| G["Approve full quantity"]
    F -->|No| H["Hold full quantity"]
    G --> I["Validate totals and export reasons"]
    H --> I
```

| Tempo M | Request | Running requests | Approved | Transferable stock left |
|---|---:|---:|---:|---:|
| Alder | 3 | 3 | **3** | 1 |
| Brook | 2 | 5 | **0** | 1 |
| Cove | 1 | 6 | **0** | 1 |

**Why does Cove get nothing when one unit remains?** The running total includes Brook’s held request. Once the queue exceeds supply, later requests are also held. The implementation uses whole requests and leaves the last unit unallocated. Store order therefore matters. Alphabetical order makes the example reproducible. It does not imply that Alder has higher commercial priority.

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

### How to evaluate the adjacent-size rule

Compare eligible store–style groups with and without starter units while keeping demand-based replenishment unchanged. Track size availability, sell-through of starter units, total style margin after transfers and returns, and unsold units. A sale in S could replace one in M. Total style performance helps distinguish substitution from incremental demand.
