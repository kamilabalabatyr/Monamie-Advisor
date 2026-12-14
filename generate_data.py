"""
Generate the demo database for the MonAmie Smart Beauty Advisor prototype.

Creates monamie.db (SQLite) and a data/ folder with one CSV per table.
All customer, order and chat data is SYNTHETIC (generated with a fixed seed).
The product catalogue is REAL: 141 skincare products from monamie.kz
(names, prices, discounts and photos, collected December 6, 2026);
stock levels and skin-type tags are set for the prototype.

Final-exam additions (separate random generator, so the earlier tables stay identical):
suppliers with delivery times, reorder points, an order process with statuses
(new -> paid -> packing -> shipped -> delivered), status history, purchase orders to
suppliers, CRM promotions and user accounts for 3 roles (customer, staff, manager).

Run:  python generate_data.py
"""
import csv
import hashlib
import os
import random
import re
import sqlite3
from datetime import datetime, timedelta

random.seed(42)
HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "monamie.db")
CSV_DIR = os.path.join(HERE, "data")

SKIN_TYPES = ["dry", "oily", "combination", "normal", "sensitive"]
CONCERNS = ["dryness", "acne", "ageing", "pigmentation", "redness", "dullness", "pores"]

# ---------------------------------------------------------------- catalogue
# Real MonAmie skincare products (brand, Russian and English titles, prices, photos) collected
# from monamie.kz on December 6, 2026. Skin types and concerns were tagged from the product
# names for the prototype. Stock levels are simulated.
CATALOG_PATH = os.path.join(HERE, "data_source", "monamie_catalog.psv")
IMG_BASE = "https://www.monamie.kz/upload/iblock/"
INGREDIENTS = [  # keyword in the English name -> key ingredient shown to the customer
    ("niacinamide", "niacinamide"), ("txa", "tranexamic acid"), ("vitamin c", "vitamin C"),
    ("vita c", "vitamin C"), ("hyaluronic", "hyaluronic acid"), ("ceramide", "ceramides"),
    ("panthenol", "panthenol"), ("b5", "panthenol (B5)"), ("pdrn", "PDRN"), ("peptide", "peptides"),
    ("retinol", "retinol"), ("retinal", "retinal"), ("collagen", "collagen"), ("centella", "centella asiatica"),
    ("cica", "centella asiatica"), ("salicylic", "salicylic acid"), ("aha", "AHA/BHA acids"),
    ("zinc", "zinc"), ("snail", "snail mucin"), ("urea", "urea"), ("caffeine", "caffeine"),
    ("micellar", "micellar water"), ("thermal", "thermal water"), ("spf", "UV filters"),
    ("mineral", "mineral UV filters"), ("shea", "shea butter"), ("honey", "honey"), ("sugar", "sugar scrub"),
    ("olive", "olive extract"), ("argan", "argan oil"), ("avocado", "avocado"), ("green tea", "green tea"),
    ("cucumber", "cucumber extract"), ("gold", "colloidal gold"), ("biotin", "biotin (B7)"),
    ("bamboo", "black bamboo charcoal"), ("exosome", "exosomes"), ("oil", "plant oils"),
    ("cold cream", "cold cream"), ("cocoa", "cocoa butter"),
]


def ingredients_for(name):
    low = name.lower()
    found = []
    for key, ing in INGREDIENTS:
        if re.search(r"\b" + re.escape(key) + r"\b", low) and ing not in found:
            found.append(ing)
    return ", ".join(found[:3]) or "see product page"


def build_products():
    products = []
    with open(CATALOG_PATH, encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="|"))
    for pid, r in enumerate(rows, start=1):
        price = int(r["price"])
        old = int(r["old_price"]) if r["old_price"] else None
        skins = r["skin"] or "all"
        stock = random.choice([0, 2, 4, 6, 9, 12, 18, 25, 40]) if random.random() > 0.06 else 0
        ingr = ingredients_for(r["name"])
        desc = (f"{r['brand']} {r['name']} ({r['title_ru']}): {r['cat']} for {skins.replace(',', ', ')} skin"
                + (f", targets {r['concerns'].replace(',', ', ')}" if r["concerns"] else "")
                + f". Key ingredients: {ingr}.")
        products.append(dict(product_id=pid, brand=r["brand"], name=f"{r['brand']} {r['name']}",
                             title_ru=r["title_ru"], category=r["cat"], skin_types=skins,
                             concerns=r["concerns"], key_ingredients=ingr, price_kzt=price,
                             old_price_kzt=old, stock_qty=stock,
                             image_url=IMG_BASE + r["img"] if r["img"] else "", description=desc))
    return products


# ---------------------------------------------------------------- people
FIRST = ["Aigerim", "Dana", "Madina", "Aruzhan", "Kamila", "Dinara", "Zhanna", "Saule", "Asel", "Aliya",
         "Togzhan", "Ainur", "Moldir", "Akbota", "Assem", "Nurdana", "Eleonora", "Karina", "Alina", "Laura",
         "Diana", "Amina", "Zarina", "Tomiris", "Ayana", "Inkar", "Gulnaz", "Sabina", "Arman", "Daniyar"]
LAST = ["Akhmetova", "Bekova", "Serikova", "Nurlanova", "Omarova", "Kassymova", "Zhumabayeva", "Iskakova",
        "Tulegenova", "Abenova", "Sadykova", "Mukanova", "Yesenova", "Kenzhebekova", "Ospanova"]
CITIES = ["Almaty"] * 6 + ["Astana"] * 3 + ["Karaganda", "Shymkent", "Aktau", "Uralsk", "Ust-Kamenogorsk"]
START = datetime(2026, 6, 1)
END = datetime(2026, 11, 30)


def rand_date(a=START, b=END):
    return a + timedelta(seconds=random.randint(0, int((b - a).total_seconds())))


def build_customers(n=220):
    rows = []
    for cid in range(1, n + 1):
        f, l = random.choice(FIRST), random.choice(LAST)
        rows.append(dict(customer_id=cid, name=f"{f} {l}",
                         phone=f"+7 70{random.randint(0, 8)} {random.randint(100, 999)} {random.randint(10, 99)} {random.randint(10, 99)}",
                         email=f"{f.lower()}.{l.lower()}{cid}@example.kz", city=random.choice(CITIES),
                         bonus_level=random.choices(["5%", "10%", "20%"], [0.6, 0.3, 0.1])[0]))
    return rows


def build_profiles(customers):
    rows = []
    pid = 1
    for c in customers:
        if random.random() < 0.7:
            st = random.choices(SKIN_TYPES, [0.22, 0.2, 0.3, 0.13, 0.15])[0]
            pool = {"dry": ["dryness", "ageing", "dullness", "redness"], "oily": ["acne", "pores", "dullness"],
                    "combination": ["pores", "acne", "pigmentation", "dullness"],
                    "normal": ["ageing", "pigmentation", "dullness"], "sensitive": ["redness", "dryness"]}[st]
            conc = ",".join(random.sample(pool, k=random.choice([1, 2])))
            rows.append(dict(profile_id=pid, customer_id=c["customer_id"], skin_type=st, concerns=conc,
                             budget_kzt=random.choice([10000, 15000, 20000, 30000, 50000]),
                             consent_date=rand_date().strftime("%Y-%m-%d")))
            pid += 1
    return rows


def build_orders(customers, products):
    orders, items = [], []
    oid, iid = 1, 1
    in_stock = [p for p in products]
    for c in customers:
        for _ in range(random.choices([0, 1, 2, 3, 4, 5], [0.1, 0.35, 0.25, 0.15, 0.1, 0.05])[0]):
            ch = random.choices(["store", "website", "app"], [0.58, 0.27, 0.15])[0]
            d = rand_date()
            total = 0
            chosen = random.sample(in_stock, k=random.choices([1, 2, 3], [0.55, 0.3, 0.15])[0])
            for p in chosen:
                q = 1 if random.random() < 0.85 else 2
                items.append(dict(item_id=iid, order_id=oid, product_id=p["product_id"], quantity=q,
                                  unit_price_kzt=p["price_kzt"]))
                total += q * p["price_kzt"]
                iid += 1
            orders.append(dict(order_id=oid, customer_id=c["customer_id"], order_date=d.strftime("%Y-%m-%d %H:%M"),
                               channel=ch, total_kzt=total,
                               status=random.choices(["delivered", "issued", "cancelled"], [0.55, 0.4, 0.05])[0]))
            oid += 1
    return orders, items


HANDOFF_REASONS = ["allergy question", "skin irritation", "customer asked for a person",
                   "order or delivery issue", "medical condition mentioned"]
OPERATORS = ["Operator 1", "Operator 2", "Operator 3", "Operator 4", "Operator 5", "Operator 6"]


def build_chats(customers, profiles, products, orders, items):
    """Simulated 6-week pilot of the AI advisor (October 15 - November 30, 2026)."""
    prof = {p["customer_id"]: p for p in profiles}
    sessions, recs, handoffs = [], [], []
    sid, rid, hid = 1, 1, 1
    pilot_start = datetime(2026, 10, 15)
    for _ in range(320):
        c = random.choice(customers)
        # evening-heavy traffic, as the customer survey suggested
        d = rand_date(pilot_start, END).replace(hour=random.choices(range(24), weights=[2, 1, 1, 0, 0, 0, 0, 1, 2, 3, 4, 4, 4, 4, 4, 4, 5, 5, 6, 7, 9, 10, 9, 5])[0],
                                                minute=random.randint(0, 59))
        p = prof.get(c["customer_id"])
        handed = random.random() < 0.14
        answered = "operator" if handed else "AI"
        # recommendations made by the advisor
        pool = [x for x in products if x["stock_qty"] > 0]
        if p:
            pool = [x for x in pool if p["skin_type"] in x["skin_types"] or x["skin_types"] == "all"] or pool
        n_rec = 0 if handed and random.random() < 0.5 else random.choice([1, 2, 3])
        added_any = False
        for x in random.sample(pool, k=min(n_rec, len(pool))):
            added = random.random() < (0.42 if p else 0.25)
            added_any = added_any or added
            recs.append(dict(rec_id=rid, session_id=sid, product_id=x["product_id"], added_to_cart=int(added)))
            rid += 1
        purchased = int(added_any and random.random() < 0.72)
        rating = random.choices([5, 4, 3, 2, 1], [0.45, 0.3, 0.13, 0.07, 0.05])[0] if random.random() < 0.6 else None
        sessions.append(dict(session_id=sid, customer_id=c["customer_id"], started_at=d.strftime("%Y-%m-%d %H:%M"),
                             answered_by=answered, rating=rating, purchased=purchased))
        if handed:
            reason = random.choices(HANDOFF_REASONS, [0.25, 0.3, 0.2, 0.15, 0.1])[0]
            handoffs.append(dict(handoff_id=hid, session_id=sid, reason=reason,
                                 summary=f"Customer {c['name']} ({p['skin_type'] if p else 'no profile'} skin): {reason}.",
                                 operator=random.choice(OPERATORS),
                                 created_at=(d + timedelta(minutes=random.randint(1, 4))).strftime("%Y-%m-%d %H:%M")))
            hid += 1
        sid += 1
    return sessions, recs, handoffs


# ---------------------------------------------------------------- final exam: ERP, supply chain, CRM, roles
rnd = random.Random(2026)  # separate generator: the tables above stay exactly as in the endterm
TODAY = datetime(2026, 12, 14, 12, 0)
SUPPLIER_GROUPS = {  # brand -> (country, typical delivery time in days); company names are made up
    "Korea": (["PAX MOLY", "ANUA", "MEDICUBE", "DR.ALTHEA", "SKIN1004", "HOLIKA HOLIKA", "ARENCIA", "VT COSMETICS",
               "AXIS-Y", "NEEDLY", "CELRANICO", "YEPPDA", "PUREDERM"], (12, 18)),
    "France": (["LA ROCHE-POSAY", "VICHY", "AVENE", "BIODERMA", "URIAGE", "DIOR", "CHANEL", "GUERLAIN"], (16, 24)),
    "Italy": (["COLLISTAR", "PUPA", "NAJ OLEARI", "DOLCE&GABBANA"], (14, 20)),
    "USA / UK": (["LA MER", "ESTÉE LAUDER", "CLINIQUE", "PALMER'S", "GOSH", "BIOTHERM", "SHISEIDO"], (10, 16)),
    "Russia / CIS": (["NOVOSVIT", "KORA", "ПРОПЕЛЛЕР", "EVA MOSAIC", "MIXIT", "SOLOMEYA", "NINELLE",
                      "BEAUTY ASSISTANT", "SATI TALANA", "GARNIER", "WELEDA"], (4, 8)),
}
DISTRIBUTOR_WORDS = ["Distribution", "Trade", "Import", "Supply", "Partners", "Group"]


def build_suppliers(products):
    """One authorised distributor per brand (made-up company names)."""
    brands = sorted({p["brand"] for p in products})
    rows, brand_to_sup = [], {}
    for sid, b in enumerate(brands, start=1):
        country, (lo, hi) = next(((c, lt) for c, (bs, lt) in SUPPLIER_GROUPS.items() if b in bs), ("Kazakhstan", (3, 6)))
        clean = re.sub(r"[^A-Za-z ]", "", b.title()).strip() or "Propeller"
        rows.append(dict(supplier_id=sid, name=f"{clean} {rnd.choice(DISTRIBUTOR_WORDS)} LLP", brand=b, country=country,
                         contact_email=f"orders@{clean.lower().replace(' ', '')}-supply.example.kz",
                         phone=f"+7 727 {rnd.randint(200, 399)} {rnd.randint(10, 99)} {rnd.randint(10, 99)}",
                         lead_time_days=rnd.randint(lo, hi), min_order_qty=rnd.choice([6, 10, 12, 20])))
        brand_to_sup[b] = sid
    return rows, brand_to_sup


DEMO_PRODUCT = "PAX MOLY Niacinamide 5% + Hyaluronic Acid 5% AC Serum"  # first pick for "serum for acne"


def extend_products(products, brand_to_sup):
    for p in products:
        p["supplier_id"] = brand_to_sup[p["brand"]]
        p["cost_kzt"] = int(round(p["price_kzt"] * rnd.uniform(0.55, 0.68), -1))
        p["reorder_point"] = 8 if p["price_kzt"] < 5000 else 5 if p["price_kzt"] < 20000 else 3
        # warehouse after the last delivery: most items well stocked, a few low or out of stock
        if p["stock_qty"] == 0 and rnd.random() < 0.5:
            continue
        p["stock_qty"] = p["stock_qty"] + rnd.randint(8, 30)
    for p in rnd.sample([x for x in products if x["stock_qty"] > 0 and x["name"] != DEMO_PRODUCT], 6):
        p["stock_qty"] = rnd.randint(1, p["reorder_point"])
    for p in products:  # the live demo: one more sale of this serum triggers the low-stock alert
        if p["name"] == DEMO_PRODUCT:
            p["stock_qty"] = p["reorder_point"] + 1


STATUS_FLOW = ["new", "paid", "packing", "shipped", "delivered"]


def add_recent_orders(customers, products, orders, items, n=14):
    """Online orders from the last 10 days, still moving through the order process."""
    oid, iid = len(orders) + 1, len(items) + 1
    for _ in range(n):
        c = rnd.choice(customers)
        d = rand_date(datetime(2026, 12, 4), datetime(2026, 12, 14, 10))
        total = 0
        for p in rnd.sample([x for x in products if x["stock_qty"] > 0], k=rnd.choice([1, 1, 2, 3])):
            items.append(dict(item_id=iid, order_id=oid, product_id=p["product_id"], quantity=1,
                              unit_price_kzt=p["price_kzt"]))
            total += p["price_kzt"]
            iid += 1
        orders.append(dict(order_id=oid, customer_id=c["customer_id"], order_date=d.strftime("%Y-%m-%d %H:%M"),
                           channel=rnd.choice(["website", "app", "website"]), total_kzt=total, status="issued"))
        oid += 1


def extend_orders(orders):
    """Give every order a status from the order process, a payment status and its history."""
    history, hid = [], 1
    for o in orders:
        d = datetime.strptime(o["order_date"], "%Y-%m-%d %H:%M")
        age = (TODAY - d).days
        if o["status"] == "cancelled":
            final, steps = "cancelled", ["new", "cancelled"]
        elif o["channel"] == "store":
            final, steps = "delivered", ["paid", "delivered"]  # bought at the till
        elif age > 21:
            final, steps = "delivered", STATUS_FLOW
        else:
            final = rnd.choice(["new", "paid", "paid", "packing", "shipped", "delivered"])
            steps = STATUS_FLOW[: STATUS_FLOW.index(final) + 1]
        o["status"] = final
        o["payment_status"] = "refunded" if final == "cancelled" and rnd.random() < 0.5 else (
            "unpaid" if final in ("new", "cancelled") else "paid")
        o["payment_method"] = "cash in store" if o["channel"] == "store" else rnd.choice(["card", "Kaspi QR", "card"])
        o["promo_code"] = ""
        o["discount_kzt"] = 0
        t = d
        for st in steps:
            history.append(dict(history_id=hid, order_id=o["order_id"], status=st,
                                changed_at=t.strftime("%Y-%m-%d %H:%M"),
                                changed_by="customer" if st == "new" else ("store" if o["channel"] == "store" else "staff")))
            hid += 1
            t += timedelta(hours=rnd.randint(2, 30))
    return history


def build_purchase_orders(products, suppliers):
    sup = {s["supplier_id"]: s for s in suppliers}
    rows, poid = [], 1
    for p in rnd.sample(products, 34):
        s = sup[p["supplier_id"]]
        created = rand_date(datetime(2026, 9, 1), datetime(2026, 12, 10)).replace(tzinfo=None)
        expected = created + timedelta(days=s["lead_time_days"])
        status = "received" if expected < TODAY else "ordered"
        rows.append(dict(po_id=poid, supplier_id=s["supplier_id"], product_id=p["product_id"],
                         quantity=max(s["min_order_qty"], p["reorder_point"] * 3), unit_cost_kzt=p["cost_kzt"],
                         status=status, created_at=created.strftime("%Y-%m-%d"),
                         expected_at=expected.strftime("%Y-%m-%d"),
                         received_at=expected.strftime("%Y-%m-%d") if status == "received" else ""))
        poid += 1
    return rows


def build_promotions():
    return [
        dict(promo_id=1, segment="At risk", code="COMEBACK15", discount_pct=15, active=1, created_at="2026-11-20",
             message="We miss you! 15% off your next skincare order."),
        dict(promo_id=2, segment="VIP", code="VIPGLOW10", discount_pct=10, active=1, created_at="2026-11-01",
             message="Thank you for being a VIP: 10% off and early access to new arrivals."),
        dict(promo_id=3, segment="New", code="WELCOME5", discount_pct=5, active=0, created_at="2026-10-01",
             message="Welcome to MonAmie: 5% off your second order."),
    ]


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000).hex()


def build_users(customers):
    """Demo accounts for the 3 roles. Passwords are stored only as salted PBKDF2 hashes."""
    rows = [dict(user_id=1, username="customer", role="customer", customer_id=1, display_name=customers[0]["name"]),
            dict(user_id=2, username="staff", role="staff", customer_id=None, display_name="Aliya (warehouse and orders)"),
            dict(user_id=3, username="manager", role="manager", customer_id=None, display_name="Dana (e-commerce manager)")]
    for i, c in enumerate(customers[1:23], start=4):  # more customer logins: email + demo password
        rows.append(dict(user_id=i, username=c["email"], role="customer", customer_id=c["customer_id"],
                         display_name=c["name"]))
    for r in rows:
        pwd = {"customer": "customer123", "staff": "staff123", "manager": "manager123"}[r["role"]]
        r["salt"] = hashlib.sha256(r["username"].encode()).hexdigest()[:16]
        r["password_hash"] = hash_password(pwd, r["salt"])
    return rows


SCHEMA = """
CREATE TABLE Customers (customer_id INTEGER PRIMARY KEY, name TEXT, phone TEXT, email TEXT, city TEXT, bonus_level TEXT);
CREATE TABLE SkinProfiles (profile_id INTEGER PRIMARY KEY, customer_id INTEGER UNIQUE REFERENCES Customers(customer_id),
    skin_type TEXT, concerns TEXT, budget_kzt INTEGER, consent_date TEXT);
CREATE TABLE Suppliers (supplier_id INTEGER PRIMARY KEY, name TEXT, brand TEXT, country TEXT, contact_email TEXT,
    phone TEXT, lead_time_days INTEGER, min_order_qty INTEGER);
CREATE TABLE Products (product_id INTEGER PRIMARY KEY, brand TEXT, name TEXT, title_ru TEXT, category TEXT,
    skin_types TEXT, concerns TEXT, key_ingredients TEXT, price_kzt INTEGER, old_price_kzt INTEGER,
    stock_qty INTEGER, image_url TEXT, description TEXT, supplier_id INTEGER REFERENCES Suppliers(supplier_id),
    cost_kzt INTEGER, reorder_point INTEGER);
CREATE TABLE Orders (order_id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES Customers(customer_id),
    order_date TEXT, channel TEXT, total_kzt INTEGER, status TEXT, payment_status TEXT, payment_method TEXT,
    promo_code TEXT, discount_kzt INTEGER);
CREATE TABLE OrderStatusHistory (history_id INTEGER PRIMARY KEY, order_id INTEGER REFERENCES Orders(order_id),
    status TEXT, changed_at TEXT, changed_by TEXT);
CREATE TABLE PurchaseOrders (po_id INTEGER PRIMARY KEY, supplier_id INTEGER REFERENCES Suppliers(supplier_id),
    product_id INTEGER REFERENCES Products(product_id), quantity INTEGER, unit_cost_kzt INTEGER, status TEXT,
    created_at TEXT, expected_at TEXT, received_at TEXT);
CREATE TABLE Promotions (promo_id INTEGER PRIMARY KEY, segment TEXT, code TEXT UNIQUE, discount_pct INTEGER,
    active INTEGER, created_at TEXT, message TEXT);
CREATE TABLE Users (user_id INTEGER PRIMARY KEY, username TEXT UNIQUE, role TEXT, customer_id INTEGER
    REFERENCES Customers(customer_id), display_name TEXT, salt TEXT, password_hash TEXT);
CREATE TABLE OrderItems (item_id INTEGER PRIMARY KEY, order_id INTEGER REFERENCES Orders(order_id),
    product_id INTEGER REFERENCES Products(product_id), quantity INTEGER, unit_price_kzt INTEGER);
CREATE TABLE ChatSessions (session_id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES Customers(customer_id),
    started_at TEXT, answered_by TEXT, rating INTEGER, purchased INTEGER);
CREATE TABLE Recommendations (rec_id INTEGER PRIMARY KEY, session_id INTEGER REFERENCES ChatSessions(session_id),
    product_id INTEGER REFERENCES Products(product_id), added_to_cart INTEGER);
CREATE TABLE Handoffs (handoff_id INTEGER PRIMARY KEY, session_id INTEGER UNIQUE REFERENCES ChatSessions(session_id),
    reason TEXT, summary TEXT, operator TEXT, created_at TEXT);
"""


def main():
    products = build_products()
    customers = build_customers()
    profiles = build_profiles(customers)
    orders, items = build_orders(customers, products)
    sessions, recs, handoffs = build_chats(customers, profiles, products, orders, items)
    suppliers, brand_to_sup = build_suppliers(products)
    extend_products(products, brand_to_sup)
    add_recent_orders(customers, products, orders, items)
    history = extend_orders(orders)
    pos = build_purchase_orders(products, suppliers)
    tables = {"Customers": customers, "SkinProfiles": profiles, "Suppliers": suppliers, "Products": products,
              "Orders": orders, "OrderItems": items, "OrderStatusHistory": history, "PurchaseOrders": pos,
              "Promotions": build_promotions(), "Users": build_users(customers),
              "ChatSessions": sessions, "Recommendations": recs, "Handoffs": handoffs}

    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA)
    os.makedirs(CSV_DIR, exist_ok=True)
    for name, rows in tables.items():
        cols = list(rows[0].keys())
        con.executemany(f"INSERT INTO {name} ({','.join(cols)}) VALUES ({','.join('?' * len(cols))})",
                        [tuple(r[c] for c in cols) for r in rows])
        with open(os.path.join(CSV_DIR, f"{name}.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)
        print(f"{name:16s} {len(rows):5d} rows")
    con.commit()
    con.close()
    print(f"Saved {DB_PATH}")


if __name__ == "__main__":
    main()
