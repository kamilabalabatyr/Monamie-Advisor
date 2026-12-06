"""
MonAmie Smart Beauty Advisor - working prototype (Endterm, Fundamentals of Business for IS).

Features
 1. AI beauty consultant chat: recognises the logged-in customer, uses skin profile and
    order history, recommends 1-3 in-stock products from the catalogue (retrieval + Gemini).
 2. Add to cart and checkout from the chat (advice -> sale is recorded).
 3. Hand-off to a human operator with a summary when allergy, irritation or a medical
    question is detected, or the customer asks for a person.
 4. Skin profile form with separate consent.
 5. Operator queue, manager BI dashboard (KPIs) and an SQL page with business queries.

Run:  streamlit run app.py
"""
import os
import re
import sqlite3
import time
from datetime import datetime

import pandas as pd
import streamlit as st

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "monamie.db")
SQL_PATH = os.path.join(HERE, "queries.sql")

st.set_page_config(page_title="MonAmie Smart Beauty Advisor", page_icon="🦋", layout="wide")


# ------------------------------------------------------------------ database helpers
def conn():
    if not os.path.exists(DB_PATH):
        import generate_data
        generate_data.main()
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.row_factory = sqlite3.Row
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


# ------------------------------------------------------------------ retrieval ("R" in RAG)
CATEGORY_WORDS = {
    "moisturiser": ["крем", "увлажн", "cream", "moistur", "ылғал"],
    "serum": ["сыворот", "serum", "сарысу"],
    "cleanser": ["умыв", "очищ", "пенк", "мицел", "cleans", "wash", "тазала"],
    "sunscreen": ["spf", "солнц", "sunscreen", "sun ", "күн"],
    "toner": ["тоник", "toner"],
    "mask": ["маск", "mask"],
    "foundation": ["тональ", "foundation"],
    "eye": ["глаз", "eye", "көз"],
    "lips": ["губ", "lip", "ерін"],
    "perfume": ["парфюм", "духи", "аромат", "perfume", "fragrance", "иіс"],
}
CONCERN_WORDS = {
    "acne": ["акне", "прыщ", "высыпан", "acne", "blemish", "безеу"],
    "dryness": ["сух", "шелуш", "dry", "зим", "winter", "құрғақ", "стянут"],
    "ageing": ["морщин", "возраст", "anti-age", "wrinkle", "ageing", "aging", "әжім", "упруг"],
    "pigmentation": ["пигмент", "пятн", "pigment", "dark spot", "дақ"],
    "redness": ["покрасн", "красн", "redness", "қызар", "чувствит"],
    "dullness": ["тускл", "сияни", "glow", "dull", "жарқ"],
    "pores": ["пор", "pore", "жирн", "блеск", "oily"],
}
# Questions that must go to a human (human in the loop)
MEDICAL_WORDS = ["аллерг", "allerg", "раздраж", "irritat", "жжен", "burn", "сыпь", "rash", "дерматит",
                 "dermatit", "экзем", "eczema", "отёк", "отек", "swelling", "болит", "pain", "кровь",
                 "беремен", "pregnan", "лекарств", "medicat", "бөртпе", "қышу", "зуд", "itch"]
HUMAN_WORDS = ["оператор", "человек", "живой", "консультант-человек", "operator", "human", "real person", "адам"]


def parse_budget(text):
    nums = [int(n.replace(" ", "").replace(" ", "")) for n in re.findall(r"\d[\d  ]{2,}\d|\d{4,}", text)]
    nums = [n for n in nums if 1000 <= n <= 1_000_000]
    return max(nums) if nums else None


def detect(text, vocab):
    t = text.lower()
    return [k for k, words in vocab.items() if any(w in t for w in words)]


def needs_human(text):
    t = text.lower()
    if any(w in t for w in HUMAN_WORDS):
        return "customer asked for a person"
    if any(w in t for w in ["аллерг", "allerg"]):
        return "allergy question"
    if any(w in t for w in ["раздраж", "irritat", "жжен", "burn", "сыпь", "rash", "зуд", "itch", "қышу", "бөртпе"]):
        return "skin irritation"
    if any(w in t for w in MEDICAL_WORDS):
        return "medical condition mentioned"
    return None


def retrieve(text, profile, k=8):
    products = q("SELECT * FROM Products WHERE stock_qty > 0")
    cats = detect(text, CATEGORY_WORDS)
    concerns = set(detect(text, CONCERN_WORDS))
    skin = profile["skin_type"] if profile is not None else None
    if profile is not None and profile["concerns"]:
        concerns |= set(profile["concerns"].split(","))
    budget = parse_budget(text) or (int(profile["budget_kzt"]) if profile is not None and profile["budget_kzt"] else None)

    def score(p):
        s = 0.0
        if cats:
            s += 4 if p["category"] in cats else -3
        elif p["category"] == "perfume":
            s -= 5
        if skin:
            s += 3 if skin in p["skin_types"] else (1 if p["skin_types"] == "all" else -2)
        s += 2 * len(concerns & set(str(p["concerns"]).split(",")))
        if budget:
            s += 1 if p["price_kzt"] <= budget else -6
        return s

    products["score"] = products.apply(score, axis=1)
    if cats and products["category"].isin(cats).any():
        products = products[products["category"].isin(cats)]
    top = products.sort_values(["score", "price_kzt"], ascending=[False, True]).head(k)
    return top, dict(categories=cats, concerns=sorted(concerns), skin=skin, budget=budget)


# ------------------------------------------------------------------ generation ("G" in RAG)
SYSTEM_PROMPT = """You are the AI beauty consultant of MonAmie, a perfume and cosmetics retailer in Kazakhstan.
Rules:
- Recommend ONLY products from the CANDIDATE PRODUCTS list. Never invent products, prices or ingredients.
- Recommend 1 to 3 products, explain in one sentence each why they fit the customer's skin type, concerns and budget.
- In the text, name products in **bold** with their price; never show product_id numbers to the customer.
- Reply in the same language as the customer (Russian, Kazakh or English). Be warm and short (max 120 words).
- You are not a doctor: do not diagnose skin conditions. If the customer describes allergy, irritation, pain or a
  medical condition, say a MonAmie specialist will help and do not recommend products.
- If important information is missing (skin type or what product they need), ask ONE short question and recommend nothing.
- End your answer with a separate last line exactly in the form: IDS: <comma-separated product_id numbers> (or IDS: none)."""


@st.cache_resource(show_spinner=False)
def gemini_client(api_key):
    from google import genai
    from google.genai import types
    # Fail fast instead of waiting minutes: 30 s timeout, no automatic retries.
    return genai.Client(api_key=api_key, http_options=types.HttpOptions(
        timeout=30_000, retry_options=types.HttpRetryOptions(attempts=1)))


@st.cache_data(show_spinner=False, ttl=3600)
def available_models(api_key):
    """Text 'flash' models this API key can use, best first (newest stable full model, then lite)."""
    try:
        names = []
        for m in gemini_client(api_key).models.list():
            acts = m.supported_actions or []
            n = m.name.replace("models/", "")
            if "generateContent" in acts and "flash" in n and not any(
                    x in n for x in ["image", "tts", "audio", "live", "embedding", "thinking", "exp"]):
                names.append(n)

        def rank(n):
            v = re.findall(r"(\d+(?:\.\d+)?)", n)
            return ("preview" not in n, float(v[0]) if v else 0, "lite" not in n, -len(n))
        return sorted(set(names), key=rank, reverse=True)
    except Exception:
        return []


THINKING_OPTIONS = ({"thinking_level": "minimal"}, {"thinking_budget": 0}, {"thinking_level": "low"}, None)


def ask_gemini(api_key, model, history, text, candidates, ctx, profile, orders, placeholder=None):
    from google.genai import types
    cand_lines = "\n".join(
        f"- product_id {r.product_id}: {r.name} | {r.category} | skin: {r.skin_types} | targets: {r.concerns or '-'} | "
        f"{r.key_ingredients} | {r.price_kzt} KZT | in stock: {r.stock_qty}" for r in candidates.itertuples())
    prof = (f"skin type {profile['skin_type']}, concerns {profile['concerns']}, budget {profile['budget_kzt']} KZT"
            if profile is not None else "no skin profile yet")
    hist = ", ".join(orders["name"].head(5)) if len(orders) else "no previous purchases"
    convo = "\n".join(f"{m['role']}: {m['content']}" for m in history[-6:])
    prompt = (f"CUSTOMER PROFILE: {prof}\nPREVIOUS PURCHASES: {hist}\nDETECTED: {ctx}\n\n"
              f"CANDIDATE PRODUCTS:\n{cand_lines}\n\nCONVERSATION SO FAR:\n{convo}\n\nCUSTOMER: {text}")
    client = gemini_client(api_key)
    # Newer Gemini models "think" before answering, which is slow and can cut the answer short.
    # Ask for no / little thinking; the first setting the model accepts is remembered, so retries
    # happen only once per app session. The answer is streamed so the text appears as it is written.
    order = list(range(len(THINKING_OPTIONS)))
    ok = st.session_state.get("thinking_ok")
    if ok is not None:
        order = [ok] + [i for i in order if i != ok]
    out, last_err = "", None
    st.session_state.ai_debug = []
    for idx in order:
        thinking = THINKING_OPTIONS[idx]
        t_try = time.time()
        try:
            cfg = dict(system_instruction=SYSTEM_PROMPT, temperature=0.4, max_output_tokens=4096)
            if thinking:
                cfg["thinking_config"] = types.ThinkingConfig(**thinking)
            out = ""
            for chunk in client.models.generate_content_stream(model=model, contents=prompt,
                                                               config=types.GenerateContentConfig(**cfg)):
                if chunk.text:
                    out += chunk.text
                    if placeholder is not None:
                        placeholder.markdown(re.sub(r"(^|\n)[ \t*_]*IDS\b.*$", "", out, flags=re.I | re.S) + " ▌")
            st.session_state.ai_debug.append(f"{thinking or 'default'}: ok in {time.time() - t_try:.1f} s")
            if out.strip():
                st.session_state.thinking_ok = idx
                break
        except Exception as e:
            last_err = e
            st.session_state.ai_debug.append(
                f"{thinking or 'default'}: {type(e).__name__} after {time.time() - t_try:.1f} s — {str(e)[:120]}")
    if not out.strip():
        raise last_err or RuntimeError("empty answer from Gemini")
    out = out.strip()
    m = re.search(r"IDS\W*([\d,\s]+|none)\W*$", out, flags=re.I)
    ids = [int(x) for x in re.findall(r"\d+", m.group(1))] if m else []
    answer = re.sub(r"(^|\n)[ \t*_]*IDS\b.*$", "", out, flags=re.I | re.S).strip()
    answer = re.sub(r"\(?product[_ ]id\s*\d+\)?\s*[:\-–—]?\s*", "", answer, flags=re.I)  # hide internal IDs
    valid = set(candidates["product_id"].astype(int))
    ids = [i for i in ids if i in valid]
    if not ids:  # no ID line: find the candidate products the answer names
        low = answer.lower()
        ids = [int(r.product_id) for r in candidates.itertuples() if r.name.lower() in low]
    return answer, ids[:3]


def rule_based_answer(candidates, ctx):
    """Fallback when no API key: template answer from the retrieved products."""
    if not ctx["skin"] and not ctx["concerns"] and not ctx["categories"]:
        return ("Подскажите, пожалуйста, какой у вас тип кожи (сухая, жирная, комбинированная, нормальная, "
                "чувствительная) и какое средство вы ищете?"), []
    top = candidates.head(3)
    lines = [f"Подобрала для вас {len(top)} средства из каталога MonAmie:"]  # template answer
    for r in top.itertuples():
        price = f"{r.price_kzt:,}".replace(",", " ")
        target = "помогает при: " + r.concerns.replace(",", ", ") if r.concerns else "универсальное"
        lines.append(f"• **{r.name}** — {price} ₸. Для кожи: {r.skin_types.replace(',', ', ')}; "
                     f"{target}. Состав: {r.key_ingredients}.")
    lines.append("Если появится раздражение, напишите — подключу специалиста.")
    return "\n\n".join(lines), list(top["product_id"].astype(int))


# ------------------------------------------------------------------ sidebar: login + AI settings
customers = q("SELECT c.customer_id, c.name, c.city, s.skin_type FROM Customers c "
              "LEFT JOIN SkinProfiles s USING(customer_id) ORDER BY c.customer_id")
labels = {r.customer_id: f"{r.name} · {r.city}" + (f" · {r.skin_type} skin" if r.skin_type else " · no profile")
          for r in customers.itertuples()}

with st.sidebar:
    st.markdown("## 🦋 MonAmie")
    page = st.radio("Page", ["💬 AI Beauty Advisor", "🧴 My skin profile", "🎧 Operator queue",
                             "📊 Manager dashboard", "🗄️ SQL queries"], label_visibility="collapsed")
    st.divider()
    st.caption("Demo login (the chat recognises the logged-in customer)")
    cid = st.selectbox("Logged in as", list(labels.keys()), format_func=lambda i: labels[i], index=0)
    st.divider()
    key_default = os.environ.get("GEMINI_API_KEY", "")
    try:
        key_default = key_default or st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        pass
    api_key = st.text_input("Gemini API key", value=key_default, type="password",
                            help="Free key from aistudio.google.com. Without a key the advisor uses rule-based answers.")
    models = available_models(api_key) if api_key else []
    if models:
        lite = [i for i, n in enumerate(models) if "lite" in n]
        model = st.selectbox("Model", models, index=lite[0] if lite else 0,
                             help="Models your key can use. A '-lite' model answers faster.")
    else:
        model = st.text_input("Model", value="", disabled=not api_key,
                              help="Type a Gemini model name if the list could not be loaded.")
    st.caption("AI mode: **Gemini + catalogue retrieval**" if api_key else "AI mode: **rule-based (no key)**")
    if st.session_state.get("ai_used"):
        st.caption(f"Last answer generated by: **{st.session_state.ai_used}**"
                   + (f" in {st.session_state.ai_seconds} s" if st.session_state.get("ai_seconds") else ""))
    if st.session_state.get("ai_debug"):
        with st.expander("AI diagnostics"):
            for line in st.session_state.ai_debug:
                st.caption(line)
    if api_key and st.session_state.get("ai_error"):
        st.error(f"Gemini error, rule-based answer used instead:\n\n{st.session_state.ai_error}")

# reset chat when the logged-in customer changes
if st.session_state.get("cid") != cid:
    st.session_state.update(cid=cid, messages=[], session_id=None, cart=[], bought=[], handed_off=False)

profile_df = q("SELECT * FROM SkinProfiles WHERE customer_id = ?", (cid,))
profile = profile_df.iloc[0] if len(profile_df) else None
orders = q("SELECT o.order_date, p.name, oi.quantity, oi.unit_price_kzt FROM Orders o "
           "JOIN OrderItems oi USING(order_id) JOIN Products p USING(product_id) "
           "WHERE o.customer_id = ? ORDER BY o.order_date DESC", (cid,))
cust = q("SELECT * FROM Customers WHERE customer_id = ?", (cid,)).iloc[0]


def ensure_session():
    if not st.session_state.session_id:
        st.session_state.session_id = run(
            "INSERT INTO ChatSessions (customer_id, started_at, answered_by, rating, purchased) VALUES (?,?,?,?,?)",
            (cid, now(), "AI", None, 0))
    return st.session_state.session_id


# ================================================================== PAGE 1: chat
if page.startswith("💬"):
    st.title("AI Beauty Advisor")
    left, right = st.columns([2.2, 1])
    with right:
        st.markdown(f"**{cust['name']}** · {cust['city']} · bonus {cust['bonus_level']}")
        if profile is not None:
            st.success(f"Skin: **{profile['skin_type']}** · concerns: {profile['concerns'].replace(',', ', ')} · "
                       f"budget ≤ {int(profile['budget_kzt']):,} ₸")
        else:
            st.warning("No skin profile yet — fill it in on **My skin profile** for better advice.")
        st.markdown("**Recent purchases**")
        st.dataframe(orders.head(5)[["order_date", "name"]], hide_index=True, width="stretch")
        st.markdown("**🛒 Cart**")
        if st.session_state.cart:
            cart_df = pd.DataFrame(st.session_state.cart)
            st.dataframe(cart_df[["name", "price_kzt"]], hide_index=True, width="stretch")
            total = int(cart_df["price_kzt"].sum())
            if st.button(f"Checkout · {total:,} ₸", type="primary", width="stretch"):
                sid = ensure_session()
                oid = run("INSERT INTO Orders (customer_id, order_date, channel, total_kzt, status) VALUES (?,?,?,?,?)",
                          (cid, now(), "website", total, "issued"))
                for it in st.session_state.cart:
                    run("INSERT INTO OrderItems (order_id, product_id, quantity, unit_price_kzt) VALUES (?,?,?,?)",
                        (oid, it["product_id"], 1, it["price_kzt"]))
                    run("UPDATE Products SET stock_qty = MAX(stock_qty - 1, 0) WHERE product_id = ?", (it["product_id"],))
                run("UPDATE ChatSessions SET purchased = 1 WHERE session_id = ?", (sid,))
                st.session_state.bought = st.session_state.get("bought", []) + [x["product_id"] for x in st.session_state.cart]
                st.session_state.cart = []
                st.toast(f"Order #{oid} placed — advice converted into a sale ✅")
                st.rerun()
        else:
            st.caption("Empty")
        if st.session_state.session_id:
            rating = st.feedback("stars", key=f"rate_{st.session_state.session_id}")
            if rating is not None:
                run("UPDATE ChatSessions SET rating = ? WHERE session_id = ?", (rating + 1, st.session_state.session_id))
                st.caption("Thanks for rating the consultation!")
        if st.button("Start new consultation", width="stretch"):
            st.session_state.update(messages=[], session_id=None, cart=[], bought=[], handed_off=False)
            st.rerun()

    with left:
        if not st.session_state.messages:
            hello = f"Здравствуйте, {cust['name'].split()[0]}! Я AI-консультант MonAmie. "
            hello += ("Вижу ваш профиль кожи и прошлые покупки — расскажите, что ищете?" if profile is not None
                      else "Расскажите о вашей коже и что вы ищете — подберу средства из нашего каталога.")
            st.session_state.messages.append({"role": "assistant", "content": hello, "products": [], "time": datetime.now().strftime("%H:%M")})

        for i, m in enumerate(st.session_state.messages):
            with st.chat_message(m["role"], avatar="🦋" if m["role"] == "assistant" else None):
                st.markdown(m["content"])
                if m.get("time"):
                    st.caption(m["time"])
                for pid in m.get("products", []):
                    p = q("SELECT * FROM Products WHERE product_id = ?", (pid,)).iloc[0]
                    c1, c2 = st.columns([3, 1])
                    c1.markdown(f"**{p['name']}** · {p['category']} · {int(p['price_kzt']):,} ₸ · in stock: {int(p['stock_qty'])}")
                    in_cart = any(x["product_id"] == pid for x in st.session_state.cart)
                    bought = pid in st.session_state.get("bought", [])
                    no_stock = int(p["stock_qty"]) <= 0
                    label = ("✓ Bought" if bought else "✓ In cart" if in_cart
                             else "Out of stock" if no_stock else "Add to cart")
                    if c2.button(label, key=f"add_{i}_{pid}", disabled=in_cart or bought or no_stock):
                        st.session_state.cart.append(dict(product_id=pid, name=p["name"], price_kzt=int(p["price_kzt"])))
                        run("UPDATE Recommendations SET added_to_cart = 1 WHERE session_id = ? AND product_id = ?",
                            (st.session_state.session_id, pid))
                        st.rerun()

        # 1) a new message is shown immediately; 2) the answer is generated on the next run
        pending = (st.session_state.messages and st.session_state.messages[-1]["role"] == "user"
                   and not st.session_state.handed_off)
        if pending:
            text = st.session_state.messages[-1]["content"]
            sid = ensure_session()
            reason = needs_human(text)
            if reason:
                summary = (f"{cust['name']} ({profile['skin_type'] + ' skin' if profile is not None else 'no profile'}, "
                           f"{cust['city']}): {reason}. Message: \"{text[:160]}\"")
                run("INSERT INTO Handoffs (session_id, reason, summary, operator, created_at) VALUES (?,?,?,?,?)",
                    (sid, reason, summary, "waiting", now()))
                run("UPDATE ChatSessions SET answered_by = 'operator' WHERE session_id = ?", (sid,))
                st.session_state.handed_off = True
                answer = ("Это вопрос для специалиста — я не ставлю диагнозов. Передаю чат оператору MonAmie "
                          "вместе с кратким описанием, чтобы вам не пришлось повторять. Обычно отвечают в течение пары минут.")
                st.session_state.messages.append({"role": "assistant", "content": answer, "products": [], "time": datetime.now().strftime("%H:%M")})
            else:
                candidates, ctx = retrieve(text, profile)
                with st.chat_message("assistant", avatar="🦋"):
                    box = st.empty()
                    t0 = time.time()
                    with st.spinner("Подбираю средства из каталога…"):
                        try:
                            if not api_key:
                                raise RuntimeError("no key")
                            answer, ids = ask_gemini(api_key, model, st.session_state.messages[:-1], text,
                                                     candidates, ctx, profile, orders, placeholder=box)
                            st.session_state.ai_error = None
                            st.session_state.ai_used = "Gemini"
                        except Exception as e:
                            answer, ids = rule_based_answer(candidates, ctx)
                            st.session_state.ai_used = "rule-based"
                            if api_key:
                                st.session_state.ai_error = f"{type(e).__name__}: {str(e)[:300]}"
                st.session_state.ai_seconds = round(time.time() - t0, 1)
                for pid in ids:
                    run("INSERT INTO Recommendations (session_id, product_id, added_to_cart) VALUES (?,?,0)", (sid, pid))
                st.session_state.messages.append({"role": "assistant", "content": answer, "products": ids, "time": datetime.now().strftime("%H:%M")})
            st.rerun()

        if st.session_state.handed_off:
            st.info("🎧 This chat is now with a MonAmie operator. The AI advisor has stopped answering.")

        text = st.chat_input("Например: подберите увлажняющий крем на зиму до 15 000 ₸",
                             disabled=st.session_state.handed_off)
        if text:
            ensure_session()
            st.session_state.messages.append({"role": "user", "content": text, "time": datetime.now().strftime("%H:%M")})
            st.rerun()

# ================================================================== PAGE 2: skin profile
elif page.startswith("🧴"):
    st.title("My skin profile")
    st.caption(f"{cust['name']} · {cust['phone']} · {cust['email']}")
    skin_opts = ["dry", "oily", "combination", "normal", "sensitive"]
    conc_opts = ["dryness", "acne", "ageing", "pigmentation", "redness", "dullness", "pores"]
    with st.form("profile"):
        skin = st.selectbox("Skin type", skin_opts,
                            index=skin_opts.index(profile["skin_type"]) if profile is not None else 0)
        conc = st.multiselect("Main concerns", conc_opts,
                              default=profile["concerns"].split(",") if profile is not None else [])
        budget = st.select_slider("Usual budget per product, ₸", [5000, 10000, 15000, 20000, 30000, 50000],
                                  value=int(profile["budget_kzt"]) if profile is not None else 15000)
        consent = st.checkbox("I agree that MonAmie stores my skin profile to give personal recommendations "
                              "(Law of the RK No. 94-V). I can delete it at any time.", value=profile is not None)
        if st.form_submit_button("Save profile", type="primary"):
            if not consent:
                st.error("Consent is required to store a skin profile.")
            elif not conc:
                st.error("Choose at least one concern.")
            else:
                if profile is not None:
                    run("UPDATE SkinProfiles SET skin_type=?, concerns=?, budget_kzt=?, consent_date=? WHERE customer_id=?",
                        (skin, ",".join(conc), budget, datetime.now().strftime("%Y-%m-%d"), cid))
                else:
                    run("INSERT INTO SkinProfiles (customer_id, skin_type, concerns, budget_kzt, consent_date) VALUES (?,?,?,?,?)",
                        (cid, skin, ",".join(conc), budget, datetime.now().strftime("%Y-%m-%d")))
                st.success("Profile saved — the AI advisor will use it in the next consultation.")
    if profile is not None and st.button("Delete my skin profile"):
        run("DELETE FROM SkinProfiles WHERE customer_id = ?", (cid,))
        st.rerun()
    st.subheader("Order history")
    st.dataframe(orders, hide_index=True, width="stretch")

# ================================================================== PAGE 3: operator queue
elif page.startswith("🎧"):
    st.title("Operator queue")
    st.caption("Chats the AI handed over to people, with a ready summary — no need to ask the customer again.")
    hq = q("SELECT h.created_at, h.reason, h.summary, h.operator, c.name AS customer, c.phone "
           "FROM Handoffs h JOIN ChatSessions s USING(session_id) JOIN Customers c USING(customer_id) "
           "ORDER BY h.created_at DESC")
    waiting = hq[hq.operator == "waiting"]
    st.metric("Waiting for an operator", len(waiting))
    st.dataframe(hq, hide_index=True, width="stretch")

# ================================================================== PAGE 4: dashboard
elif page.startswith("📊"):
    st.title("Manager dashboard")
    st.caption("Pilot data (Oct 15 – Nov 30, 2026) is simulated for the prototype.")
    s = q("SELECT * FROM ChatSessions")
    o = q("SELECT * FROM Orders WHERE status <> 'cancelled'")
    rep = q("SELECT COUNT(*) n, SUM(k>=2) r FROM (SELECT customer_id, COUNT(*) k FROM Orders "
            "WHERE status <> 'cancelled' GROUP BY customer_id)").iloc[0]
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Consultations", f"{len(s)}")
    k2.metric("Conversion after advice", f"{100 * s.purchased.mean():.1f}%")
    k3.metric("Hand-off rate", f"{100 * (s.answered_by == 'operator').mean():.1f}%")
    k4.metric("Avg rating", f"{s.rating.mean():.2f} / 5")
    k5.metric("Repeat-customer rate", f"{100 * rep.r / rep.n:.1f}%")
    k6.metric("Online revenue share", f"{100 * o[o.channel != 'store'].total_kzt.sum() / o.total_kzt.sum():.1f}%")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Revenue by channel, ₸")
        st.bar_chart(o.groupby("channel").total_kzt.sum(), horizontal=True)
        st.subheader("Consultations by hour")
        hours = pd.to_datetime(s.started_at).dt.hour.value_counts().reindex(range(24), fill_value=0)
        st.bar_chart(hours)
        late = hours.loc[20:23].sum() + hours.loc[0:6].sum()
        st.caption(f"{100 * late / hours.sum():.0f}% of chats arrive between 20:00 and 07:00, "
                   "when the human chat is closed.")
    with c2:
        st.subheader("Top skin concerns")
        prof = q("SELECT concerns FROM SkinProfiles")
        st.bar_chart(prof.concerns.str.split(",").explode().value_counts(), horizontal=True)
        st.subheader("Conversion: AI vs operator, %")
        st.bar_chart(s.groupby("answered_by").purchased.mean() * 100)
    st.info("**Decision 1 (managerial, semi-structured):** how many operators to keep on evening shifts — "
            "uses hand-off rate and consultations by hour.  \n"
            "**Decision 2 (operational, structured):** which advised products to restock first — "
            "uses recommendations and stock levels (SQL Q8).")

# ================================================================== PAGE 5: SQL
else:
    st.title("SQL queries")
    st.caption("Business questions answered directly from the database (queries.sql).")
    blocks = re.split(r"\n(?=-- Q\d+:)", open(SQL_PATH, encoding="utf-8").read())[1:]
    for b in blocks:
        title = b.splitlines()[0].replace("-- ", "")
        sql = "\n".join(b.splitlines()[1:]).strip()
        with st.expander(title):
            st.code(sql, language="sql")
            st.dataframe(q(sql), hide_index=True, width="stretch")
    st.subheader("Try your own SELECT")
    custom = st.text_area("SQL", "SELECT name, price_kzt, stock_qty FROM Products ORDER BY price_kzt DESC LIMIT 10;")
    if st.button("Run"):
        if not custom.strip().lower().startswith("select"):
            st.error("Only SELECT queries are allowed here.")
        else:
            try:
                st.dataframe(q(custom), hide_index=True, width="stretch")
            except Exception as e:
                st.error(str(e))
