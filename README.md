# Mini-WMS — a Small Working Warehouse Management System

**By Nova Chandu Nadendla** — MSc Technical Logistics, Universität Duisburg-Essen
Team Lead – Inbound & Outbound Operations, YQN Logistics, Dormagen

> **All data in this project is SIMULATED and anonymised.** It is not real
> YQN Logistics or Kohli Polymers company data. It is modelled on the
> warehouse flow described below.

## The problem

A warehouse management system (WMS) is, underneath, a simple idea:
stock is always **(SKU, location, quantity)**, and every movement —
receiving, putaway, picking, dispatch — is a transaction that updates
that stock. If a transaction is missed, the system and the shelf
disagree, and that is exactly the discrepancy work Chandu does daily.

At YQN Logistics I work in TikTok WMS every day: PDA scanning,
inbound and outbound operations for TikTok Shop orders, storage
location allocation, exception orders, and reconciling physical
counts against WMS records. This project rebuilds that flow from
scratch in Python + SQLite, so I can explain — and show — how a WMS
works, not just that I have used one.

**This is NOT SAP EWM.** It does not claim to be. It is a learning /
demo system that models the same end-to-end logic (receiving →
putaway → picking → dispatch → exceptions) that SAP EWM implements
at enterprise scale.

## What this project does

- **Inbound receiving** — book a purchase order into the system.
- **Putaway** — move received stock to a storage location (Near / Mid / Far).
- **Storage** — stock held per SKU per location, with capacity per location.
- **Picking** — pick an order, Near locations first (same idea as the
  slotting project), location by location.
- **Dispatch** — only if every line was fully picked; a short order is
  blocked until the shortage is resolved.
- **Exception handling** — shortages, discrepancies and overages are
  logged, then resolved with a note on what was done.

## Demo scenario (simulated)

`demo.py` runs this end to end:

1. Receive PO-1001: 120 phone cases, 200 USB cables, 60 earbuds.
2. Putaway: cases → A01 (Near), cables → A02 (Near), earbuds → B01 (Mid).
3. Pick order ORD-5001 (40 cases, 50 cables) — dispatched cleanly.
4. **Shortage:** order ORD-5002 asks for 100 earbuds, only 60 in stock.
   60 are picked, a shortage exception is logged, dispatch is blocked.
5. **Discrepancy:** a physical count finds 2 fewer phone cases than
   the system says — exception logged, recount resolves it.
6. Top-up PO-1002 (80 earbuds) arrives, the remaining 40 are picked,
   the shortage exception is closed, both orders dispatch.
7. Final report: 270 units left in stock (80 cases, 150 cables,
   40 earbuds), no open exceptions.

## Tools used

- Python (basic) — standard library only (`sqlite3`, no packages to install)
- SQL — schema, joins, and stock queries (see `schema.sql`)
- Coursework / work: Logistics Systems, Material Flow, TikTok WMS,
  PDA scanning, SAP EWM (conceptual understanding only — this code
  is not SAP)

## Files

| File | What it is |
|---|---|
| `mini_wms.py` | The WMS itself: `create_db`, `receive_po`, `putaway`, `create_order`, `pick_order`, `dispatch_order`, `log_exception`, `resolve_exception`, `inventory_report`. Well commented, Python-basic level. |
| `schema.sql` | Database schema: products, locations, inventory, purchase_orders, po_lines, orders, order_lines, exceptions. |
| `demo.py` | The end-to-end demo described above. Run it to see the whole flow. |
| `wms.db` | The SQLite database created by running `demo.py` (regenerated on every run). |
| `README.md` | This file. |

## How to run it (2-minute demo)

```bash
cd mini-wms-python-sql
python3 demo.py
```

No installation needed — Python 3 with `sqlite3` (standard library)
is enough. `demo.py` rebuilds `wms.db` from scratch on every run,
so it is safe to run repeatedly.

To try it yourself in a Python shell:

```python
from mini_wms import *
conn = create_db()
seed_data(conn)
receive_po(conn, "PO-9001", "Supplier (simulated)", [("SKU-1001", 50)])
putaway(conn, "PO-9001", "SKU-1001", "A01", 50)
create_order(conn, "ORD-9001", "Customer (simulated)", [("SKU-1001", 10)])
pick_order(conn, "ORD-9001")
dispatch_order(conn, "ORD-9001")
inventory_report(conn)
```

## Interview talking points

- "Stock is (SKU, location, quantity) — everything else is a
  transaction on that."
- "Picking goes Near first, because fast movers live Near — that's
  the slotting project applied here."
- "Dispatch is blocked while an order is short. That is the rule
  that stops incomplete shipments leaving the warehouse."
- "An exception is not finished when the stock is fixed — it is
  finished when the root cause is written down and the case is closed."

## Skills demonstrated

Warehouse Management Systems (conceptual), SAP EWM (conceptual
understanding only), SQL, Python, Exception Handling, Inventory
Management, PDA / scanning workflows (in the underlying process).
