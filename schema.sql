-- Mini-WMS database schema (SQLite)
-- By Nova Chandu Nadendla
-- All data is SIMULATED — not real YQN / Kohli company data.

CREATE TABLE IF NOT EXISTS products (
    sku TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS locations (
    code TEXT PRIMARY KEY,
    zone TEXT NOT NULL CHECK (zone IN ('Near', 'Mid', 'Far')),
    capacity INTEGER NOT NULL
);

-- Stock is always (SKU, location, quantity). This is the core WMS idea:
-- the same SKU can sit in several locations, and the system must know
-- exactly how much is where.
CREATE TABLE IF NOT EXISTS inventory (
    sku TEXT NOT NULL,
    location TEXT NOT NULL,
    qty INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (sku, location),
    FOREIGN KEY (sku) REFERENCES products (sku),
    FOREIGN KEY (location) REFERENCES locations (code)
);

CREATE TABLE IF NOT EXISTS purchase_orders (
    id TEXT PRIMARY KEY,
    supplier TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'received'
);

CREATE TABLE IF NOT EXISTS po_lines (
    po_id TEXT NOT NULL,
    sku TEXT NOT NULL,
    qty_received INTEGER NOT NULL,
    PRIMARY KEY (po_id, sku),
    FOREIGN KEY (po_id) REFERENCES purchase_orders (id),
    FOREIGN KEY (sku) REFERENCES products (sku)
);

CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    customer TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'created'
);

CREATE TABLE IF NOT EXISTS order_lines (
    order_id TEXT NOT NULL,
    sku TEXT NOT NULL,
    qty_ordered INTEGER NOT NULL,
    qty_picked INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (order_id, sku),
    FOREIGN KEY (order_id) REFERENCES orders (id),
    FOREIGN KEY (sku) REFERENCES products (sku)
);

CREATE TABLE IF NOT EXISTS exceptions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL,
    sku TEXT,
    qty INTEGER,
    description TEXT,
    status TEXT NOT NULL DEFAULT 'open',
    resolution TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
