"""
Mini-WMS — a small working Warehouse Management System
By Nova Chandu Nadendla

A basic Python + SQLite system that models the end-to-end flow
Chandu works with every day at YQN Logistics in TikTok WMS:
  inbound receiving -> putaway -> storage -> picking -> dispatch
  + exception handling (shortages, discrepancies, overages)

This is a LEARNING / DEMO system. It is NOT SAP EWM and does not
claim to be. It shows that Chandu understands how a WMS works
underneath: stock is always (SKU, location, quantity), and every
movement is a transaction that updates that stock.

Data is SIMULATED and anonymised — not real YQN / Kohli data.

Tables (see schema.sql):
  products, locations, inventory, purchase_orders, po_lines,
  orders, order_lines, exceptions

Run the demo:
  python3 demo.py

Or use the functions in your own script:
  from mini_wms import create_db, receive_po, putaway, create_order, pick_order, dispatch_order, inventory_report
"""
import sqlite3
from pathlib import Path

DB_NAME = "wms.db"


def connect(db_path=DB_NAME):
    """Open a SQLite connection. One file, no server needed."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row  # rows behave like dicts
    return conn


def create_db(db_path=DB_NAME):
    """Create a fresh database from schema.sql (deletes any old wms.db)."""
    path = Path(db_path)
    if path.exists():
        path.unlink()
    conn = connect(db_path)
    schema = Path(__file__).with_name("schema.sql").read_text(encoding="utf-8")
    conn.executescript(schema)
    conn.commit()
    return conn


def seed_data(conn):
    """Seed SIMULATED products and locations."""
    products = [
        ("SKU-1001", "Phone Case", "Electronics Accessories"),
        ("SKU-1002", "USB Cable", "Electronics Accessories"),
        ("SKU-1003", "Wireless Earbuds", "Electronics Accessories"),
        ("SKU-1004", "Storage Box", "Home Goods"),
        ("SKU-1005", "LED Lamp", "Home Goods"),
        ("SKU-1006", "T-Shirt", "Apparel"),
        ("SKU-1007", "Building Blocks", "Toys"),
        ("SKU-1008", "Lip Balm", "Beauty"),
    ]
    conn.executemany(
        "INSERT INTO products (sku, name, category) VALUES (?, ?, ?)", products)
    locations = [
        ("A01", "Near", 500), ("A02", "Near", 500), ("A03", "Near", 500),
        ("B01", "Mid", 500), ("B02", "Mid", 500),
        ("C01", "Far", 500), ("C02", "Far", 500),
    ]
    conn.executemany(
        "INSERT INTO locations (code, zone, capacity) VALUES (?, ?, ?)", locations)
    conn.commit()


def stock_at(conn, sku, location):
    """Current quantity of one SKU at one location (0 if none)."""
    row = conn.execute(
        "SELECT qty FROM inventory WHERE sku = ? AND location = ?",
        (sku, location)).fetchone()
    return row["qty"] if row else 0


def add_stock(conn, sku, location, qty):
    """Add qty to (sku, location). Creates the row if it does not exist."""
    exists = conn.execute(
        "SELECT 1 FROM inventory WHERE sku = ? AND location = ?",
        (sku, location)).fetchone()
    if exists is None:
        conn.execute(
            "INSERT INTO inventory (sku, location, qty) VALUES (?, ?, ?)",
            (sku, location, qty))
    else:
        conn.execute(
            "UPDATE inventory SET qty = qty + ? WHERE sku = ? AND location = ?",
            (qty, sku, location))


def remove_stock(conn, sku, location, qty):
    """Remove qty from (sku, location). Raises ValueError if not enough stock."""
    available = stock_at(conn, sku, location)
    if available < qty:
        raise ValueError(
            f"Not enough stock: {sku} at {location} has {available}, need {qty}")
    conn.execute(
        "UPDATE inventory SET qty = qty - ? WHERE sku = ? AND location = ?",
        (qty, sku, location))


def receive_po(conn, po_id, supplier, lines):
    """
    Inbound receiving: book a purchase order into the system.
    lines = [(sku, qty_received), ...]
    Stock is NOT put away yet — it sits in receiving until putaway().
    """
    conn.execute(
        "INSERT INTO purchase_orders (id, supplier, status) VALUES (?, ?, 'received')",
        (po_id, supplier))
    for sku, qty in lines:
        conn.execute(
            "INSERT INTO po_lines (po_id, sku, qty_received) VALUES (?, ?, ?)",
            (po_id, sku, qty))
    conn.commit()
    print(f"Received {po_id} from {supplier}: {lines}")


def putaway(conn, po_id, sku, location, qty):
    """Putaway: move received stock to a storage location."""
    # Check this PO actually received that SKU in that quantity (basic check).
    row = conn.execute(
        "SELECT qty_received FROM po_lines WHERE po_id = ? AND sku = ?",
        (po_id, sku)).fetchone()
    if row is None:
        raise ValueError(f"{sku} was not on {po_id}")
    add_stock(conn, sku, location, qty)
    conn.commit()
    print(f"Put away {qty}x {sku} -> {location}")


def create_order(conn, order_id, customer, lines):
    """Create a customer order. lines = [(sku, qty_ordered), ...]"""
    conn.execute(
        "INSERT INTO orders (id, customer, status) VALUES (?, ?, 'created')",
        (order_id, customer))
    for sku, qty in lines:
        conn.execute(
            "INSERT INTO order_lines (order_id, sku, qty_ordered, qty_picked) "
            "VALUES (?, ?, ?, 0)", (order_id, sku, qty))
    conn.commit()
    print(f"Created order {order_id} for {customer}: {lines}")


def pick_order(conn, order_id):
    """
    Picking: take stock for an order, location by location.
    Near locations are picked first (same idea as the slotting project).
    If a SKU is short, pick what is available and log an exception.
    """
    lines = conn.execute(
        "SELECT sku, qty_ordered, qty_picked FROM order_lines WHERE order_id = ?",
        (order_id,)).fetchall()
    for line in lines:
        sku = line["sku"]
        needed = line["qty_ordered"] - line["qty_picked"]
        # Locations holding this SKU, Near first, then Mid, then Far.
        stocks = conn.execute(
            "SELECT i.location, i.qty, l.zone FROM inventory i "
            "JOIN locations l ON l.code = i.location "
            "WHERE i.sku = ? AND i.qty > 0 "
            "ORDER BY CASE l.zone WHEN 'Near' THEN 1 WHEN 'Mid' THEN 2 ELSE 3 END",
            (sku,)).fetchall()
        for stock in stocks:
            if needed <= 0:
                break
            take = min(needed, stock["qty"])
            remove_stock(conn, sku, stock["location"], take)
            needed -= take
            print(f"Picked {take}x {sku} from {stock['location']} ({stock['zone']})")
        picked = line["qty_ordered"] - needed
        conn.execute(
            "UPDATE order_lines SET qty_picked = ? WHERE order_id = ? AND sku = ?",
            (picked, order_id, sku))
        if needed > 0:
            log_exception(conn, "Shortage", sku, needed,
                          f"Order {order_id}: {needed} units short at picking")
            print(f"  !! Shortage: {needed}x {sku} could not be picked — exception logged")
    conn.execute("UPDATE orders SET status = 'picked' WHERE id = ?", (order_id,))
    conn.commit()


def dispatch_order(conn, order_id):
    """Dispatch: only if every line was fully picked."""
    short = conn.execute(
        "SELECT sku FROM order_lines WHERE order_id = ? AND qty_picked < qty_ordered",
        (order_id,)).fetchall()
    if short:
        print(f"Cannot dispatch {order_id}: still short on "
              f"{[r['sku'] for r in short]} — resolve the exception first")
        return False
    conn.execute("UPDATE orders SET status = 'dispatched' WHERE id = ?", (order_id,))
    conn.commit()
    print(f"Dispatched {order_id} — complete and on schedule")
    return True


def log_exception(conn, exc_type, sku, qty, description):
    """Log an exception (shortage, discrepancy, overage, damaged)."""
    conn.execute(
        "INSERT INTO exceptions (type, sku, qty, description, status) "
        "VALUES (?, ?, ?, ?, 'open')", (exc_type, sku, qty, description))
    conn.commit()


def resolve_exception(conn, exc_id, note):
    """Mark an exception resolved, with a short note on what was done."""
    conn.execute(
        "UPDATE exceptions SET status = 'resolved', resolution = ? WHERE id = ?",
        (note, exc_id))
    conn.commit()
    print(f"Exception #{exc_id} resolved: {note}")


def inventory_report(conn):
    """Print current stock per SKU / location, and open exceptions."""
    print("\n--- Inventory ---")
    total = 0
    for row in conn.execute(
            "SELECT sku, location, qty FROM inventory WHERE qty > 0 ORDER BY sku, location"):
        print(f"  {row['sku']}  {row['location']}  {row['qty']} units")
        total += row["qty"]
    print(f"Total units in stock: {total}")
    print("\n--- Open exceptions ---")
    rows = conn.execute(
        "SELECT id, type, sku, qty, description FROM exceptions WHERE status = 'open'").fetchall()
    if not rows:
        print("  None — all clear")
    for row in rows:
        print(f"  #{row['id']} {row['type']}: {row['sku']} ({row['qty']}) — {row['description']}")
    return total
