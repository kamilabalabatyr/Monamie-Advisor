"""
Generate the demo database for the MonAmie Smart Beauty Advisor prototype.

Creates monamie.db (SQLite) and a data/ folder with one CSV per table.
All customer, order and chat data is SYNTHETIC (generated with a fixed seed).
The product catalogue is an ILLUSTRATIVE sample modelled on a perfume and
cosmetics retailer; prices are approximate and should be replaced with real
prices from monamie.kz before any real use.

Run:  python generate_data.py
"""
import csv
import os
import random
import sqlite3
from datetime import datetime, timedelta

random.seed(42)
HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "monamie.db")
CSV_DIR = os.path.join(HERE, "data")

SKIN_TYPES = ["dry", "oily", "combination", "normal", "sensitive"]
CONCERNS = ["dryness", "acne", "ageing", "pigmentation", "redness", "dullness", "pores"]

# ---------------------------------------------------------------- catalogue
# (category, product line name, skin types, concerns, key ingredients, base price KZT)
TEMPLATES = [
    ("cleanser", "Gentle Foaming Cleanser", "oily,combination", "acne,pores", "salicylic acid, zinc", 7900),
    ("cleanser", "Hydrating Cream Cleanser", "dry,normal,sensitive", "dryness,redness", "ceramides, glycerin", 8400),
    ("cleanser", "Micellar Cleansing Water", "all", "dullness", "micellar water, cucumber extract", 5900),
    ("toner", "Pore Refining Toner", "oily,combination", "pores,acne", "niacinamide, witch hazel", 9200),
    ("toner", "Soothing Hydrating Toner", "dry,sensitive,normal", "redness,dryness", "panthenol, centella", 8800),
    ("serum", "Vitamin C Brightening Serum", "normal,combination,dry", "pigmentation,dullness", "vitamin C, ferulic acid", 18900),
    ("serum", "Hyaluronic Moisture Serum", "all", "dryness", "hyaluronic acid, B5", 15400),
    ("serum", "Niacinamide Blemish Serum", "oily,combination", "acne,pores", "niacinamide 10%, zinc", 12900),
    ("serum", "Retinol Night Serum", "normal,combination,oily", "ageing,pigmentation", "retinol 0.3%, squalane", 21900),
    ("serum", "Calming Cica Serum", "sensitive,dry", "redness", "centella asiatica, madecassoside", 14200),
    ("moisturiser", "Oil-Free Gel Cream", "oily,combination", "acne,pores", "hyaluronic acid, niacinamide", 13900),
    ("moisturiser", "Rich Barrier Cream", "dry,sensitive", "dryness,redness", "ceramides, shea butter", 14900),
    ("moisturiser", "Daily Moisture Lotion", "normal,combination", "dullness", "glycerin, vitamin E", 11900),
    ("moisturiser", "Firming Anti-Age Cream", "dry,normal", "ageing", "peptides, retinyl palmitate", 24900),
    ("moisturiser", "Winter Repair Balm", "dry,sensitive", "dryness", "squalane, oat extract", 16500),
    ("sunscreen", "Light Fluid SPF 50", "all", "pigmentation,ageing", "UV filters, vitamin E", 12500),
    ("sunscreen", "Mattifying Sun Gel SPF 50", "oily,combination", "pores,acne", "UV filters, silica", 13200),
    ("mask", "Clay Purifying Mask", "oily,combination", "pores,acne", "kaolin, charcoal", 9900),
    ("mask", "Overnight Hydrating Mask", "dry,normal", "dryness,dullness", "hyaluronic acid, squalane", 12400),
    ("eye", "Depuffing Eye Gel", "all", "ageing", "caffeine, peptides", 14600),
    ("foundation", "Anti-Blemish Liquid Foundation", "oily,combination", "acne", "salicylic acid, mineral pigments", 17340),
    ("foundation", "Hydrating Satin Foundation", "dry,normal", "dryness,dullness", "hyaluronic acid, pigments", 18900),
    ("lips", "Nourishing Lip Balm", "all", "dryness", "shea butter, beeswax", 4900),
    ("perfume", "Eau de Parfum 50 ml", "all", "", "fragrance", 39900),
]
BRANDS = ["Clinique", "La Roche-Posay", "Vichy", "Bioderma", "CeraVe", "Lancome",
          "Estee Lauder", "Garnier", "Kiehl's", "Shiseido", "Clarins", "L'Oreal Paris"]
PREMIUM = {"Lancome": 1.6, "Estee Lauder": 1.6, "Shiseido": 1.5, "Clarins": 1.45, "Kiehl's": 1.35, "Clinique": 1.25}
BUDGET = {"Garnier": 0.55, "L'Oreal Paris": 0.65, "CeraVe": 0.8, "Bioderma": 0.85}


def build_products():
    products = []
    pid = 1
    for brand in BRANDS:
        for t in random.sample(TEMPLATES, 10):
            cat, line, skins, concerns, ingr, base = t
            factor = PREMIUM.get(brand, BUDGET.get(brand, 1.0))
            price = int(round(base * factor * random.uniform(0.9, 1.1), -2))
            stock = random.choice([0, 2, 5, 8, 12, 20, 35, 50]) if random.random() > 0.08 else 0
            desc = (f"{brand} {line}: {cat} for {skins.replace(',', ', ')} skin"
                    + (f", targets {concerns.replace(',', ', ')}" if concerns else "")
                    + f". Key ingredients: {ingr}.")
            products.append(dict(product_id=pid, brand=brand, name=f"{brand} {line}", category=cat,
                                 skin_types=skins, concerns=concerns, key_ingredients=ingr,
                                 price_kzt=price, stock_qty=stock, description=desc))
            pid += 1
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
        pool = [x for x in products if x["stock_qty"] > 0 and x["category"] != "perfume"]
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


SCHEMA = """
CREATE TABLE Customers (customer_id INTEGER PRIMARY KEY, name TEXT, phone TEXT, email TEXT, city TEXT, bonus_level TEXT);
CREATE TABLE SkinProfiles (profile_id INTEGER PRIMARY KEY, customer_id INTEGER UNIQUE REFERENCES Customers(customer_id),
    skin_type TEXT, concerns TEXT, budget_kzt INTEGER, consent_date TEXT);
CREATE TABLE Products (product_id INTEGER PRIMARY KEY, brand TEXT, name TEXT, category TEXT, skin_types TEXT,
    concerns TEXT, key_ingredients TEXT, price_kzt INTEGER, stock_qty INTEGER, description TEXT);
CREATE TABLE Orders (order_id INTEGER PRIMARY KEY, customer_id INTEGER REFERENCES Customers(customer_id),
    order_date TEXT, channel TEXT, total_kzt INTEGER, status TEXT);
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
    tables = {"Customers": customers, "SkinProfiles": profiles, "Products": products, "Orders": orders,
              "OrderItems": items, "ChatSessions": sessions, "Recommendations": recs, "Handoffs": handoffs}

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
