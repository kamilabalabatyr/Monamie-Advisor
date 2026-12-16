# MonAmie information system — Final Exam project

**Course:** Fundamentals of Business for Information Systems (INFT3106), KBTU, Fall 2026
**Company:** MonAmie, a perfume and cosmetics retail chain in Kazakhstan (28 stores, online shop since 2015)

MonAmie says: *our work is slow, our customers are not satisfied with our service and our competitors are growing.*
This is one working information system with **one shared database** that fixes it: ERP, the order process,
supply chain, CRM, e-commerce on a phone, a BI dashboard and an AI beauty consultant called Ami.
Data entered in one part shows up in all the others.

## How to open it

1. Install Python 3.10 or newer (python.org).
2. In a terminal, in this folder:
   ```bash
   python3 -m pip install -r requirements.txt
   python3 generate_data.py        # creates a fresh monamie.db (run again any time to reset the data)
   python3 download_images.py      # optional: saves product photos locally, so the demo works offline
   python3 -m streamlit run app.py
   ```
3. The browser opens at http://localhost:8501. **On a phone:** connect the phone to the same Wi-Fi and open
   the "Network URL" that Streamlit prints (for example `http://192.168.1.5:8501`).
4. Optional, real AI answers: get a free key at https://aistudio.google.com and paste it into **AI settings**
   in the sidebar, or save it in `.streamlit/secrets.toml` as `GEMINI_API_KEY = "..."` (this file is in
   `.gitignore` and never goes to GitHub). Without a key Ami answers with rule-based templates.

### Logins for the 3 roles

| Role | Login | Password | What this role sees |
| --- | --- | --- | --- |
| Customer | `customer` | `customer123` | Shop, Ami chat, bag and test payment, my orders with tracking, skin profile |
| Staff | `staff` | `staff123` | Orders (status steps), stock and suppliers, customers, chat hand-offs |
| Manager | `manager` | `manager123` | Dashboard, customers and promotions, stock, orders, AI quality, SQL |

22 more customer accounts: their e-mail from the `Users` table, password `customer123`.
New customers can open an account on the **Create account** tab (name, e-mail, city, password) and then fill in
their skin profile; with Google set up (below) they can also use **Continue with Google**.
Passwords are stored only as salted PBKDF2 hashes.

**Test payment:** card `4242 4242 4242 4242`, any expiry date and CVC, or "Kaspi QR (test)".
No real money is taken and real card numbers are refused.

### Public link (Streamlit Community Cloud)

1. Sign in at https://share.streamlit.io with GitHub → **Create app** → repository `kamilabalabatyr/Monamie-Advisor`,
   branch `main`, file `app.py`; in **Advanced settings** choose Python 3.12.
2. In **Secrets** paste (top-level keys first, then the `[auth]` tables):
   ```toml
   GEMINI_API_KEY = "your Gemini key"

   [auth]
   redirect_uri = "https://<your-app>.streamlit.app/oauth2callback"
   cookie_secret = "any long random string"

   [auth.google]
   client_id = "....apps.googleusercontent.com"
   client_secret = "..."
   server_metadata_url = "https://accounts.google.com/.well-known/openid-configuration"
   ```
   Without the `[auth]` part the site works as before, just without the Google button.
3. **Google sign-in** (optional): in https://console.cloud.google.com create a project → *APIs & Services* →
   *OAuth consent screen* (External, app name MonAmie, then **Publish app**) → *Credentials* → *Create
   credentials* → *OAuth client ID* → *Web application*; add the redirect URI
   `https://<your-app>.streamlit.app/oauth2callback` (and `http://localhost:8501/oauth2callback` for local tests).
   Copy the client ID and secret into the secrets above. The first Google sign-in creates the customer.
4. The cloud copy keeps new orders and accounts until the app restarts; **Reboot app** brings back the clean
   `monamie.db` from GitHub. Product photos load from monamie.kz there.

## How to test it: the full story (about 5 minutes)

1. **Customer, on a phone** — log in as `customer` (Madina, a VIP customer). The shop shows her personal
   VIP promotion. Open **Ami**, tap *"Serum for acne"* → Ami recommends 3 real products.
2. Add **PAX MOLY Niacinamide 5% + Hyaluronic Acid 5% serum** to the bag → **Bag** → the VIP discount is applied
   automatically → pay with the test card → order **paid**.
3. **Stock goes down:** that serum had 6 units with a reorder point of 5; now it has 5.
4. **Staff** — log in as `staff` → **Orders**: the new order is waiting → *Mark as packing* → *shipped*.
   The customer sees each step in **My orders**.
5. **Low-stock alert:** **Stock and suppliers** now lists the serum with a reorder suggestion from the demand
   forecast and the supplier's delivery time → **Create purchase order** → later **Receive delivery** → stock goes up.
6. **Manager** — log in as `manager` → **Dashboard**: revenue today, orders to process and low-stock products
   have changed. **Customers and promotions**: switch a group promotion on or off.

## What the system does (requirements → where to find it)

| Requirement | Course topic | Where in the system |
| --- | --- | --- |
| One database: customers, products, suppliers, orders, stock; a new order updates stock and sales | ERP (weeks 2, 5) | `monamie.db` (13 tables); `core.place_order` lowers stock in the same transaction |
| Main business process step by step with a status | Business processes (10) | new → paid → packing → shipped → delivered, every step saved in `OrderStatusHistory`; staff **Orders** |
| Low-stock alert, reorder suggestion, supplier list with delivery times | Supply chain (3) | staff **Stock and suppliers**; `PurchaseOrders`; `Suppliers.lead_time_days` |
| Customer groups, order history per customer, automatic promo for one group | CRM (4) | **Customers and promotions**: 5 groups (VIP, Loyal, New, At risk, No orders), history per customer, `Promotions` applied in the bag automatically |
| Browse, add to cart, pay (test mode), track an order — on a phone | E-commerce and mobile (6) | customer **Shop**, **Bag**, **My orders**; layout stacks into one column on phones |
| Dashboard with 4 numbers from the system's data and a decision | Decisions and BI (11) | manager **Dashboard**: revenue 30 days, orders to process, low-stock products, AI advice → sale |
| One working AI feature | AI in business (13) | **Ami**, a chatbot that answers customer questions and recommends in-stock products (retrieval + Gemini); plus a demand forecast for reorder suggestions |
| Login for 3 roles, each sees different screens | IS in business (1) | `Users` table, login page, menus per role |

## Data

All people, orders and chats are made up (generated with a fixed seed, no real customers).
The 141 products (names, prices, discounts, photos) are real, collected from monamie.kz on 6 December 2026;
supplier company names, stock levels and costs are made up.

| Table | Rows | Table | Rows |
| --- | --- | --- | --- |
| Customers | 220 | OrderStatusHistory | 1,460 |
| Users | 25 | PurchaseOrders | 34 |
| Suppliers | 43 | Promotions | 3 |
| Products | 141 | SkinProfiles | 158 |
| Orders | 459 | ChatSessions | 320 |
| OrderItems | 748 | Recommendations / Handoffs | 575 / 40 |

## Files

| File | What it is |
| --- | --- |
| `app.py` | The web app: login, screens for customer, staff and manager |
| `core.py` | Business logic on the shared database: orders, statuses, stock, reorder, CRM groups, promotions, KPIs |
| `ai.py` | Ami: safety gate, catalogue search and Gemini (retrieval-augmented generation) |
| `i18n.py`, `styles.py` | Texts in Kazakh, Russian, English; design for desktop and phone |
| `generate_data.py` | Creates `monamie.db` and `data/*.csv` |
| `queries.sql` | 12 SQL queries for business questions (shown on the manager's SQL page) |
| `evaluate.py` | Tests Ami on 30 labelled questions: `python3 evaluate.py` |
| `CONTRIBUTIONS.md` | Who did what |

## How Ami works

1. **Safety gate** — words about allergy, irritation, pregnancy, medication or "I want a person" stop the AI;
   the chat goes to staff (**Chat hand-offs**) with a summary.
2. **Retrieve** — in-stock products are scored by category, skin type, concerns and budget; the top 8 are kept.
3. **Generate** — only those 8 go to Gemini, with rules: recommend 1–3, never invent products, no diagnoses.
   Prices and stock always come from the database. No name, phone or e-mail is sent to Gemini.
