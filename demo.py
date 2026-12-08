"""
Mini-WMS demo — end-to-end run
By Nova Chandu Nadendla

Run:
  python3 demo.py

What it demonstrates, in order:
  1. Inbound receiving  (a purchase order arrives)
  2. Putaway            (stock goes to storage locations)
  3. Order + picking    (a TikTok Shop-style order, Near locations first)
  4. A shortage         (order asks for more than is in stock -> exception)
  5. A discrepancy      (physical count differs from the system -> exception)
  6. Dispatch           (blocked while short, then completed after a top-up)
  7. Inventory report   (what is left, and what is still open)

All data is SIMULATED — not real YQN / Kohli company data.
No external packages needed: Python standard library only (sqlite3).
"""
from mini_wms import (
    connect, create_db, seed_data, receive_po, putaway, create_order,
    pick_order, dispatch_order, log_exception, resolve_exception,
    inventory_report, stock_at,
)

print("=== Mini-WMS demo (simulated data) ===")
conn = create_db()
seed_data(conn)

# 1. Inbound receiving
print("\n[1] INBOUND RECEIVING")
receive_po(conn, "PO-1001", "Supplier A (simulated)",
           [("SKU-1001", 120), ("SKU-1002", 200), ("SKU-1003", 60)])

# 2. Putaway — fast movers Near, slower ones Mid/Far (see slotting project)
print("\n[2] PUTAWAY")
putaway(conn, "PO-1001", "SKU-1001", "A01", 120)
putaway(conn, "PO-1001", "SKU-1002", "A02", 200)
putaway(conn, "PO-1001", "SKU-1003", "B01", 60)
inventory_report(conn)

# 3. Order + picking
print("\n[3] ORDER + PICKING")
create_order(conn, "ORD-5001", "Customer (simulated)",
             [("SKU-1001", 40), ("SKU-1002", 50)])
pick_order(conn, "ORD-5001")

# 4. A shortage: order more earbuds than are in stock
print("\n[4] SHORTAGE — order asks for more than is in stock")
create_order(conn, "ORD-5002", "Customer (simulated)", [("SKU-1003", 100)])
pick_order(conn, "ORD-5002")
print("Trying to dispatch the short order:")
dispatch_order(conn, "ORD-5002")

# 5. A discrepancy: physical count finds 2 fewer phone cases than the system says
print("\n[5] DISCREPANCY — physical count vs system")
system_qty = stock_at(conn, "SKU-1001", "A01")
physical_qty = system_qty - 2
print(f"System says {system_qty}x SKU-1001 at A01, physical count says {physical_qty}")
log_exception(conn, "Discrepancy", "SKU-1001", -2,
              "Physical count 2 units below system at A01 — recount + check picking")
# In a real warehouse Chandu would recount and correct the system here.
# For the demo, resolve the exception after the recount:
resolve_exception(conn, 2, "Recounted A01, 2 units were picked but not scanned — system corrected")

# 6. Top up the short SKU, re-pick, then dispatch
print("\n[6] TOP-UP + RE-PICK + DISPATCH")
receive_po(conn, "PO-1002", "Supplier A (simulated)", [("SKU-1003", 80)])
putaway(conn, "PO-1002", "SKU-1003", "B01", 80)
pick_order(conn, "ORD-5002")
# The shortage is now fulfilled, so close exception #1 as well.
resolve_exception(conn, 1, "Top-up received (PO-1002), remaining 40 units picked — order complete")
dispatch_order(conn, "ORD-5001")
dispatch_order(conn, "ORD-5002")

# 7. Final report
print("\n[7] FINAL INVENTORY REPORT")
inventory_report(conn)
print("\nDemo finished. The database is saved as wms.db in this folder.")
print("Run 'python3 demo.py' again any time — it rebuilds the database from scratch.")
