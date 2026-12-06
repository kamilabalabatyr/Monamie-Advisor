# MonAmie Smart Beauty Advisor — prototype

Working prototype for the Endterm project (Fundamentals of Business for IS).
An AI beauty consultant for MonAmie's online shop: it recognises the logged-in customer,
uses their skin profile and purchase history, recommends 1–3 in-stock products from the
catalogue, and hands allergy or irritation questions to a human operator.

## What is inside

| File | What it is |
| --- | --- |
| `app.py` | Streamlit web app (5 pages) |
| `i18n.py` | Interface texts in Kazakh, Russian and English |
| `static/` | Ami the fairy: banner video, poster and chat avatar |
| `data_source/monamie_catalog.psv` | Real MonAmie catalogue (141 skincare products, prices, photos), collected from monamie.kz |
| `generate_data.py` | Creates `monamie.db` and the CSV files with a fixed seed |
| `monamie.db` | SQLite database, 8 tables (same as the ERD) |
| `data/*.csv` | The same tables as CSV (for Excel / the report) |
| `queries.sql` | 8 SQL queries that answer business questions |
| `evaluate.py` | Part 4: tests Ami on 30 labelled questions (hand-off accuracy, suitable picks, grounding); results in `data/evaluation_results.csv` |

Dataset size: 141 real products, 220 customers, 158 skin profiles, 445 orders, 720 order items,
320 chat sessions, 575 recommendations, 40 hand-offs.

**Data note for the report:** customers, orders and chats are synthetic (generated, no real people).
The product catalogue is real: 141 skincare products from monamie.kz (names, prices, discounts, photos, December 6, 2026). Stock levels and skin-type tags are set for the prototype. Product photos load from monamie.kz, so the app needs internet.

## Working features (for the demo)

1. **Ami, the AI beauty advisor** — a fairy mascot greets the customer in a video banner; the chat recommends real MonAmie products as cards with photo, price, discount and a "В корзину" button. Interface and answers in **KZ / RU / EN** (switcher at the top right).
2. **Checkout from the chat** — creates a real order (channel `website`) and marks the consultation as converted.
3. **Hand-off to a human** — words like "аллергия", "жжение", "раздражение", "оператор" stop the AI and send the chat with a summary to the **Operator queue**.
4. **My skin profile** — form with a separate consent checkbox; the advisor uses it immediately.
5. **Manager dashboard** — 6 KPIs and 4 charts. **SQL queries** — runs all queries from `queries.sql`.

## How to run (Mac)

1. Install Python 3.10+ from python.org if you don't have it.
2. Open **Terminal**, go to the folder and install the libraries:
   ```bash
   cd ~/Downloads/monamie_advisor
   python3 -m pip install -r requirements.txt
   ```
3. Start the app:
   ```bash
   python3 -m streamlit run app.py
   ```
   The browser opens at http://localhost:8501.
4. **Turn on the real AI (free):** get a key at https://aistudio.google.com → "Get API key",
   paste it into **Gemini API key** in the left sidebar. Without a key the app still works in rule-based mode.
   To avoid pasting it every time: `export GEMINI_API_KEY="your-key"` before step 3.

**Product photos offline (recommended before the defence):** `python3 download_images.py` saves all photos
into `static/products/`; the app then uses the local copies and does not need monamie.kz.

To reset all data to the original state: `python3 generate_data.py`.

## Demo script (4–5 min)

1. Log in as a customer with a profile → the advisor greets by name and already knows the skin type.
2. Ask: *«Подберите увлажняющий крем на зиму до 15 000 ₸»* → 1–3 products with prices → **Add to cart** → **Checkout**.
3. Ask: *«После крема у меня покраснение и жжение»* → the AI hands the chat to an operator.
4. Open **Operator queue** → the new case with a summary is on top.
5. Open **Manager dashboard** → KPIs updated; explain the two decisions.
6. Open **SQL queries** → show 2–3 queries.

## How the AI works

Retrieval-augmented generation (RAG):
1. **Retrieve** — the app scores in-stock products by product type, skin type, concerns and budget
   (from the message and the saved profile) and keeps the top 8.
2. **Generate** — only those 8 products are sent to Gemini with rules: recommend 1–3 of them, never invent products,
   no diagnoses, answer in the customer's language. Product IDs in the answer are checked against the list.
3. **Human in the loop** — medical words are caught *before* the AI is called, so those chats always go to a person.
No name, phone or e-mail is sent to Gemini.
