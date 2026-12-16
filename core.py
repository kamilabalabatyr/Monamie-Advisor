"""
Business logic of the MonAmie information system: one shared SQLite database for
ERP (customers, products, orders, stock), the order process, the supply chain,
CRM segments and promotions, user roles and the BI numbers.
All screens in app.py call these functions, so data entered in one part shows up in the others.
"""
import hashlib
import re
import secrets
import math
import os
import sqlite3
from datetime import datetime, timedelta

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "monamie.db")

STATUS_FLOW = ["new", "paid", "packing", "shipped", "delivered"]
NEXT_STATUS = {"paid": "packing", "packing": "shipped", "shipped": "delivered"}
ACTIVE_STATUSES = ("new", "paid", "packing", "shipped")
SAFETY_DAYS = 14          # extra stock to cover after a supplier delivery arrives
FORECAST_WINDOW = 90      # days of sales used for the demand forecast
TEST_CARD = "4242424242424242"


# ------------------------------------------------------------------ database helpers
def conn():
    if not os.path.exists(DB_PATH):
        import generate_data
        generate_data.main()
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    c.execute("""CREATE TABLE IF NOT EXISTS Favorites (customer_id INTEGER REFERENCES Customers(customer_id),
                 product_id INTEGER REFERENCES Products(product_id), added_at TEXT, PRIMARY KEY (customer_id, product_id))""")
    return c


def q(sql, params=()):
    with conn() as c:
        return pd.read_sql_query(sql, c, params=params)


def run(sql, params=()):
    with conn() as c:
        cur = c.execute(sql, params)
        c.commit()
        return cur.lastrowid


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def kzt(v):
    return f"{int(v):,}".replace(",", " ") + " ₸"


# ------------------------------------------------------------------ users and roles
def check_login(username, password):
    """Returns the user row (dict) when the password matches its salted PBKDF2 hash, else None."""
    df = q("SELECT * FROM Users WHERE lower(username) = lower(?)", (username.strip(),))
    if df.empty:
        return None
    u = df.iloc[0].to_dict()
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), u["salt"].encode(), 100_000).hex()
    return u if h == u["password_hash"] else None


def _new_user(email, name, city, password):
    """Creates a Customer and its customer login in one transaction. Returns the user row (dict)."""
    salt = secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()
    with conn() as c:
        cid = c.execute("INSERT INTO Customers (name, phone, email, city, bonus_level) VALUES (?,?,?,?,?)",
                        (name, "", email, city, "5%")).lastrowid
        c.execute("INSERT INTO Users (username, role, customer_id, display_name, salt, password_hash) VALUES (?,?,?,?,?,?)",
                  (email, "customer", cid, name, salt, h))
    return q("SELECT * FROM Users WHERE username = ?", (email,)).iloc[0].to_dict()


def register_customer(name, email, city, password):
    """Sign-up for a new customer. Returns (user, None) or (None, reason): name, email, password or exists."""
    name, email = (name or "").strip(), (email or "").strip().lower()
    if len(name) < 2:
        return None, "name"
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", email):
        return None, "email"
    if len(password or "") < 6:
        return None, "password"
    if len(q("SELECT 1 FROM Users WHERE lower(username) = ?", (email,))):
        return None, "exists"
    return _new_user(email, name, city, password), None


def customer_from_google(email, name):
    """Google sign-in: the customer with this e-mail, created on the first visit (no password is stored)."""
    email = email.strip().lower()
    df = q("SELECT * FROM Users WHERE lower(username) = ?", (email,))
    if len(df):
        return df.iloc[0].to_dict()
    return _new_user(email, name or email.split("@")[0], "Almaty", secrets.token_hex(16))


# ------------------------------------------------------------------ CRM: segments and promotions
SEGMENT_RULES = [
    ("VIP", "Spent 60,000 ₸ or more"),
    ("Loyal", "2 or more orders, the last one within 90 days"),
    ("New", "First order within the last 90 days"),
    ("At risk", "Last order more than 90 days ago"),
    ("No orders", "Registered, never bought"),
]


def customer_table():
    """One row per customer with order count, total spent, last order and CRM segment."""
    df = q("""SELECT c.customer_id, c.name, c.city, c.phone, c.email, c.bonus_level,
                     COUNT(o.order_id) AS orders, COALESCE(SUM(o.total_kzt), 0) AS spent_kzt,
                     MAX(o.order_date) AS last_order
              FROM Customers c LEFT JOIN Orders o
                   ON o.customer_id = c.customer_id AND o.status <> 'cancelled'
              GROUP BY c.customer_id ORDER BY spent_kzt DESC""")
    cutoff = (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")

    def seg(r):
        if r.orders == 0:
            return "No orders"
        if r.spent_kzt >= 60000:
            return "VIP"
        if r.last_order < cutoff:
            return "At risk"
        return "Loyal" if r.orders >= 2 else "New"
    df["segment"] = df.apply(seg, axis=1)
    return df


def segment_of(customer_id):
    t = customer_table()
    row = t[t.customer_id == customer_id]
    return row.segment.iloc[0] if len(row) else "No orders"


def promo_for(customer_id):
    """The active automatic promotion for the customer's segment, if any (dict) — CRM -> e-commerce."""
    seg = segment_of(customer_id)
    df = q("SELECT * FROM Promotions WHERE active = 1 AND segment = ? ORDER BY discount_pct DESC", (seg,))
    return df.iloc[0].to_dict() if len(df) else None


def favorites(customer_id):
    """Product ids the customer saved with the heart."""
    return set(q("SELECT product_id FROM Favorites WHERE customer_id = ?", (customer_id,)).product_id.astype(int))


def toggle_favorite(customer_id, product_id):
    """Adds or removes a favourite; returns True when the product is now saved."""
    if product_id in favorites(customer_id):
        run("DELETE FROM Favorites WHERE customer_id = ? AND product_id = ?", (customer_id, product_id))
        return False
    run("INSERT INTO Favorites (customer_id, product_id, added_at) VALUES (?,?,?)", (customer_id, product_id, now()))
    return True


def check_code(code, customer_id):
    """A promo code typed in the bag. Valid when it exists, is active and is for the customer's group or for all
    customers. Returns (promo dict, None) or (None, reason): not_found, inactive or group."""
    code = (code or "").strip().upper()
    df = q("SELECT * FROM Promotions WHERE UPPER(code) = ?", (code,))
    if df.empty:
        return None, "not_found"
    p = df.iloc[0].to_dict()
    if not p["active"]:
        return None, "inactive"
    if p["segment"] not in ("All", segment_of(customer_id)):
        return None, "group"
    return p, None


# ------------------------------------------------------------------ e-commerce: orders and payment
def place_order(customer_id, cart, channel, payment_method, card_number=None, session_id=None, promo_code=None):
    """Creates an order from the cart in one transaction: checks stock, applies the segment promo,
    takes a TEST payment, lowers stock and writes the status history. Returns (order_id, message)."""
    if not cart:
        return None, "The bag is empty."
    digits = "".join(ch for ch in (card_number or "") if ch.isdigit())
    if payment_method == "card" and digits != TEST_CARD:
        return None, "Test mode: use the test card 4242 4242 4242 4242. Real cards are never accepted."
    promo = check_code(promo_code, customer_id)[0] if promo_code else None
    promo = promo or promo_for(customer_id)  # a typed code replaces the automatic group promotion
    with conn() as c:
        for it in cart:
            stock = c.execute("SELECT stock_qty FROM Products WHERE product_id = ?", (it["product_id"],)).fetchone()[0]
            if stock < it.get("qty", 1):
                return None, f"Only {stock} left of {it['name']}."
        subtotal = sum(it["price_kzt"] * it.get("qty", 1) for it in cart)
        discount = round(subtotal * promo["discount_pct"] / 100) if promo else 0
        t = now()
        method = "test card •••• 4242" if payment_method == "card" else "Kaspi QR (test)"
        cur = c.execute("""INSERT INTO Orders (customer_id, order_date, channel, total_kzt, status, payment_status,
                           payment_method, promo_code, discount_kzt) VALUES (?,?,?,?,?,?,?,?,?)""",
                        (customer_id, t, channel, subtotal - discount, "paid", "paid", method,
                         promo["code"] if promo else "", discount))
        oid = cur.lastrowid
        for it in cart:
            c.execute("INSERT INTO OrderItems (order_id, product_id, quantity, unit_price_kzt) VALUES (?,?,?,?)",
                      (oid, it["product_id"], it.get("qty", 1), it["price_kzt"]))
            c.execute("UPDATE Products SET stock_qty = stock_qty - ? WHERE product_id = ?",
                      (it.get("qty", 1), it["product_id"]))
        for st in ("new", "paid"):
            c.execute("INSERT INTO OrderStatusHistory (order_id, status, changed_at, changed_by) VALUES (?,?,?,?)",
                      (oid, st, t, "customer" if st == "new" else "payment (test)"))
        if session_id:
            c.execute("UPDATE ChatSessions SET purchased = 1 WHERE session_id = ?", (session_id,))
        c.commit()
    return oid, "ok"


def advance_order(order_id, by="staff"):
    """Moves an order one step: paid -> packing -> shipped -> delivered."""
    with conn() as c:
        st = c.execute("SELECT status FROM Orders WHERE order_id = ?", (order_id,)).fetchone()[0]
        nxt = NEXT_STATUS.get(st)
        if not nxt:
            return None
        c.execute("UPDATE Orders SET status = ? WHERE order_id = ?", (nxt, order_id))
        c.execute("INSERT INTO OrderStatusHistory (order_id, status, changed_at, changed_by) VALUES (?,?,?,?)",
                  (order_id, nxt, now(), by))
        c.commit()
    return nxt


def cancel_order(order_id, by="staff"):
    """Cancels an order that is not shipped yet and puts its items back in stock."""
    with conn() as c:
        st = c.execute("SELECT status FROM Orders WHERE order_id = ?", (order_id,)).fetchone()[0]
        if st not in ("new", "paid", "packing"):
            return False
        for pid, qty in c.execute("SELECT product_id, quantity FROM OrderItems WHERE order_id = ?", (order_id,)).fetchall():
            c.execute("UPDATE Products SET stock_qty = stock_qty + ? WHERE product_id = ?", (qty, pid))
        c.execute("UPDATE Orders SET status = 'cancelled', payment_status = CASE WHEN payment_status = 'paid' "
                  "THEN 'refunded' ELSE payment_status END WHERE order_id = ?", (order_id,))
        c.execute("INSERT INTO OrderStatusHistory (order_id, status, changed_at, changed_by) VALUES (?,?,?,?)",
                  (order_id, "cancelled", now(), by))
        c.commit()
    return True


# ------------------------------------------------------------------ supply chain
def reorder_suggestions():
    """Low-stock products (stock at or below the reorder point) with a reorder suggestion.

    Demand forecast: average daily units sold over the last 90 days. Suggested quantity covers the
    supplier's delivery time plus 14 safety days, rounded up to the supplier's minimum order."""
    since = (datetime.now() - timedelta(days=FORECAST_WINDOW)).strftime("%Y-%m-%d")
    df = q("""SELECT p.product_id, p.brand, p.name, p.title_ru, p.stock_qty, p.reorder_point, p.cost_kzt,
                     s.supplier_id, s.name AS supplier, s.lead_time_days, s.min_order_qty,
                     COALESCE((SELECT SUM(oi.quantity) FROM OrderItems oi JOIN Orders o USING(order_id)
                               WHERE oi.product_id = p.product_id AND o.status <> 'cancelled'
                                 AND o.order_date >= ?), 0) AS sold_90d,
                     COALESCE((SELECT SUM(po.quantity) FROM PurchaseOrders po
                               WHERE po.product_id = p.product_id AND po.status = 'ordered'), 0) AS on_order
              FROM Products p JOIN Suppliers s USING(supplier_id)
              WHERE p.stock_qty <= p.reorder_point
              ORDER BY p.stock_qty ASC, sold_90d DESC""", (since,))
    df["daily_demand"] = (df.sold_90d / FORECAST_WINDOW).round(2)

    def qty(r):
        need = r.daily_demand * (r.lead_time_days + SAFETY_DAYS) + r.reorder_point - r.stock_qty - r.on_order
        need = max(need, r.reorder_point * 2 - r.stock_qty - r.on_order, 0)
        return int(math.ceil(need / r.min_order_qty) * r.min_order_qty) if need > 0 else 0
    df["suggested_qty"] = df.apply(qty, axis=1) if len(df) else []
    return df


def create_purchase_order(product_id, quantity):
    p = q("""SELECT p.product_id, p.cost_kzt, s.supplier_id, s.lead_time_days FROM Products p
             JOIN Suppliers s USING(supplier_id) WHERE p.product_id = ?""", (product_id,)).iloc[0]
    today = datetime.now()
    return run("""INSERT INTO PurchaseOrders (supplier_id, product_id, quantity, unit_cost_kzt, status,
                  created_at, expected_at, received_at) VALUES (?,?,?,?,?,?,?,?)""",
               (int(p.supplier_id), int(product_id), int(quantity), int(p.cost_kzt), "ordered",
                today.strftime("%Y-%m-%d"), (today + timedelta(days=int(p.lead_time_days))).strftime("%Y-%m-%d"), ""))


def receive_purchase_order(po_id):
    """The supplier delivery arrives: stock goes up and the purchase order is closed."""
    with conn() as c:
        row = c.execute("SELECT product_id, quantity, status FROM PurchaseOrders WHERE po_id = ?", (po_id,)).fetchone()
        if not row or row[2] != "ordered":
            return False
        c.execute("UPDATE Products SET stock_qty = stock_qty + ? WHERE product_id = ?", (row[1], row[0]))
        c.execute("UPDATE PurchaseOrders SET status = 'received', received_at = ? WHERE po_id = ?",
                  (datetime.now().strftime("%Y-%m-%d"), po_id))
        c.commit()
    return True


# ------------------------------------------------------------------ BI numbers
def kpis():
    """The 4 dashboard numbers, all computed from the system's own data."""
    since30 = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
    today = datetime.now().strftime("%Y-%m-%d")
    o = q("SELECT order_date, total_kzt, status FROM Orders WHERE status <> 'cancelled' AND order_date >= ?", (since30,))
    s = q("SELECT purchased FROM ChatSessions")
    return dict(
        revenue_30d=int(o.total_kzt.sum()),
        revenue_today=int(o[o.order_date >= today].total_kzt.sum()),
        orders_today=int((o.order_date >= today).sum()),
        to_process=int(q("SELECT COUNT(*) n FROM Orders WHERE status IN ('new','paid','packing')").n[0]),
        low_stock=int(q("SELECT COUNT(*) n FROM Products WHERE stock_qty <= reorder_point").n[0]),
        out_of_stock=int(q("SELECT COUNT(*) n FROM Products WHERE stock_qty <= 0").n[0]),
        ai_conversion=float(100 * s.purchased.mean()) if len(s) else 0.0,
        consultations=int(len(s)),
    )
