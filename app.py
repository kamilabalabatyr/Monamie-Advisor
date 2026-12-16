"""
MonAmie information system — Final Exam project (Fundamentals of Business for IS).

One system, one shared database (monamie.db), three roles:
  * customer — shop, Ami the AI beauty consultant, bag with TEST payment, order tracking, skin profile
  * staff    — order process (paid -> packing -> shipped -> delivered), stock and suppliers
               (low-stock alerts, reorder suggestions, purchase orders), CRM customers, chat hand-offs
  * manager  — BI dashboard (4 numbers + decisions), CRM promotions, supply chain, AI quality, SQL

Run:  streamlit run app.py      Demo logins: customer / staff / manager (passwords in README.md)
"""
import html
import os
import re
import time
from datetime import datetime

import pandas as pd
import streamlit as st

import core
from ai import (CATEGORY_WORDS, ask_gemini, available_models, display_name, needs_human, out_of_scope, retrieve,
                rule_based_answer)
from core import kzt, now, q, run
from i18n import LANGS, concern_label, skin_label, tr
from styles import CSS

HERE = os.path.dirname(os.path.abspath(__file__))
SQL_PATH = os.path.join(HERE, "queries.sql")
AVATAR = os.path.join(HERE, "static", "ami_avatar.png")
STATIC = "app/static/"  # files in ./static are served here (see .streamlit/config.toml)
ACCENT = "#C2185B"

if "lang" not in st.session_state:
    st.session_state.lang = "ru"
st.set_page_config(page_title=tr("tab_title", st.session_state.lang), page_icon=AVATAR, layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
for k, v in dict(user=None, cart=[], messages=[], session_id=None, bought=[], handed_off=False, page=None).items():
    st.session_state.setdefault(k, v)


# ------------------------------------------------------------------ small helpers
def chips(items, cls="ma-chip"):
    return "".join(f'<span class="{cls}">{html.escape(str(x))}</span>' for x in items if x)


def page_head(title, subtitle=""):
    st.markdown(f'<div class="ma-pagehead"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def clock():
    return datetime.now().strftime("%H:%M")


def status_chip(s, lang):
    return f'<span class="ma-status {s}">{tr("st_" + s, lang)}</span>'


def photo_url(pid, remote):
    """Local copy from static/products (after download_images.py) if it exists, else the monamie.kz photo."""
    ext = os.path.splitext(remote or "")[1] or ".jpg"
    if os.path.exists(os.path.join(HERE, "static", "products", f"{pid}{ext}")):
        return f"{STATIC}products/{pid}{ext}"
    return remote


def go(page):
    st.session_state.page = page


def set_lang(code):
    st.session_state.lang = code


def top_bar(subtitle):
    top_l, top_r = st.columns([5, 1.3], vertical_alignment="center")
    with top_r, st.container(key="langbar", horizontal=True, gap="small"):
        for code, label in LANGS.items():
            st.button(label, key=f"lang_{code}", on_click=set_lang, args=(code,),
                      type="primary" if st.session_state.lang == code else "secondary")
    top_l.markdown(f'<div class="ma-word">MON AMIE<small>{subtitle}</small></div>', unsafe_allow_html=True)


lang = st.session_state.lang


# ================================================================== LOGIN (3 roles)
def google_ready():
    """Google sign-in is shown only when [auth.google] is set in secrets.toml (see README)."""
    try:
        return "google" in st.secrets.get("auth", {})
    except Exception:
        return False


def start_session(u):
    st.session_state.update(user=u, page=None, cart=[], messages=[], session_id=None, bought=[], handed_off=False)


def login_page():
    top_bar("Smart beauty information system")
    with st.container(key="loginbox"):
        st.markdown(f'<img class="ami" src="{STATIC}ami_avatar.png" alt="Ami">'
                    f'<div class="ma-center"><h2 style="margin:0">{tr("login_title", lang)}</h2>'
                    f'<p class="ma-muted">{tr("login_sub", lang)}</p></div>', unsafe_allow_html=True)
        if google_ready():
            st.button(tr("google_btn", lang), icon=":material/account_circle:", width="stretch",
                      on_click=st.login, args=("google",))
            st.caption(f"<div class='ma-center'>{tr('or_email', lang)}</div>", unsafe_allow_html=True)
        t_in, t_up = st.tabs([tr("login_title", lang), tr("signup_tab", lang)])
        with t_in:
            with st.form("login"):
                user = st.text_input(tr("username", lang), placeholder="customer")
                pwd = st.text_input(tr("password", lang), type="password")
                ok = st.form_submit_button(tr("login_btn", lang), type="primary", width="stretch")
            if ok:
                u = core.check_login(user, pwd)
                if u:
                    start_session(u)
                    st.rerun()
                st.error(tr("login_bad", lang))
            with st.expander(tr("demo_accounts", lang)):
                st.markdown("| Role | Login | Password |\n|---|---|---|\n"
                            "| Customer | `customer` | `customer123` |\n| Staff | `staff` | `staff123` |\n"
                            "| Manager | `manager` | `manager123` |")
                st.caption("Other customers: their e-mail (see the Users table) with the password customer123.")
        with t_up:
            cities = q("SELECT DISTINCT city FROM Customers ORDER BY city").city.tolist()
            with st.form("signup"):
                name = st.text_input(tr("f_fullname", lang))
                email = st.text_input("E-mail", placeholder="name@mail.kz")
                city = st.selectbox(tr("f_city", lang), cities, index=cities.index("Almaty") if "Almaty" in cities else 0)
                p1 = st.text_input(tr("password", lang), type="password", help=tr("pwd_rule", lang))
                ok2 = st.form_submit_button(tr("signup_btn", lang), type="primary", width="stretch")
            if ok2:
                u, err = core.register_customer(name, email, city, p1)
                if u:
                    start_session(u)
                    st.session_state.page = "profile"  # first step: the skin profile for Ami
                    st.rerun()
                st.error(tr("signup_" + err, lang))


if not st.session_state.user and google_ready() and getattr(st.user, "is_logged_in", False) and st.user.get("email"):
    start_session(core.customer_from_google(st.user.email, st.user.get("name")))
if not st.session_state.user:
    login_page()
    st.stop()

user = st.session_state.user
role = user["role"]

# ------------------------------------------------------------------ navigation by role
NAV = {
    "customer": {"shop": ":material/storefront:", "chat": ":material/auto_awesome:", "bag": ":material/shopping_bag:",
                 "myorders": ":material/local_shipping:", "profile": ":material/face_retouching_natural:"},
    "staff": {"orders": ":material/inventory_2:", "stock": ":material/warehouse:", "crm": ":material/groups:",
              "handoffs": ":material/support_agent:"},
    "manager": {"dashboard": ":material/insights:", "crm": ":material/groups:", "stock": ":material/warehouse:",
                "orders": ":material/inventory_2:", "ai": ":material/auto_awesome:", "sql": ":material/database:"},
}
NAV_NAMES = {"orders": "Orders", "stock": "Stock and suppliers", "crm": "Customers and promotions",
             "handoffs": "Chat hand-offs", "dashboard": "Dashboard", "ai": "AI advisor quality", "sql": "SQL queries"}


def nav_label(p):
    if role == "customer":
        name = tr({"chat": "nav_chat", "profile": "nav_profile"}.get(p, "nav_" + p), lang)
    else:
        name = NAV_NAMES[p]
    return f"{NAV[role][p]} {name}"


pages = list(NAV[role])
if st.session_state.page not in pages:
    st.session_state.page = pages[0]

with st.sidebar:
    st.markdown('<div class="ma-word" style="font-size:1.6rem">MON AMIE<small>Smart beauty system</small></div>',
                unsafe_allow_html=True)
    st.write("")
    page = st.radio("Page", pages, key="page", format_func=nav_label, label_visibility="collapsed")
    if role == "customer" and st.session_state.cart:
        n_bag = sum(i["qty"] for i in st.session_state.cart)
        st.button(f"{tr('nav_bag', lang)}: {n_bag} · {kzt(sum(i['qty'] * i['price_kzt'] for i in st.session_state.cart))}",
                  icon=":material/shopping_bag:", on_click=go, args=("bag",), type="primary", width="stretch")
    st.divider()
    st.caption(f":material/person: {tr('signed_in', lang)}: **{user['display_name']}** · {tr('role_' + role, lang)}")
    if st.button(tr("logout", lang), icon=":material/logout:", width="stretch"):
        st.session_state.update(user=None, cart=[], messages=[], session_id=None, bought=[], handed_off=False)
        if google_ready() and getattr(st.user, "is_logged_in", False):
            st.logout()
        st.rerun()
    st.divider()
    key_default = os.environ.get("GEMINI_API_KEY", "")
    try:
        key_default = key_default or st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        pass
    api_key, model = key_default, ""
    if role in ("customer", "manager"):
        with st.expander(tr("ai_settings", lang), icon=":material/tune:", expanded=False):
            api_key = st.text_input("Gemini API key", value=key_default, type="password",
                                    help="Free key from aistudio.google.com. Without a key Ami uses rule-based answers.")
            models = available_models(api_key) if api_key else []
            if models:
                lite = [i for i, n in enumerate(models) if "lite" in n]
                model = st.selectbox("Model", models, index=lite[0] if lite else 0)
            else:
                model = st.text_input("Model", value="", disabled=not api_key)
            if st.session_state.get("ai_debug"):
                for line in st.session_state.ai_debug:
                    st.caption("· " + line)
        status = (":green[●] " + tr("ai_mode_on", lang)) if api_key else (":orange[●] " + tr("ai_mode_off", lang))
        st.caption(f"AI: **{status}**")
        if api_key and st.session_state.get("ai_error"):
            st.error(f"Gemini error, rule-based answer used instead:\n\n{st.session_state.ai_error}")

top_bar({"customer": "Smart beauty advisor", "staff": "Staff workspace", "manager": "Manager workspace"}[role])


# ================================================================== CUSTOMER SIDE
def add_to_cart(p, from_chat=False):
    for it in st.session_state.cart:
        if it["product_id"] == int(p["product_id"]):
            if it["qty"] < int(p["stock_qty"]):
                it["qty"] += 1
            break
    else:
        st.session_state.cart.append(dict(product_id=int(p["product_id"]), name=display_name(p, lang),
                                          price_kzt=int(p["price_kzt"]), qty=1))
    if from_chat and st.session_state.session_id:
        run("UPDATE Recommendations SET added_to_cart = 1 WHERE session_id = ? AND product_id = ?",
            (st.session_state.session_id, int(p["product_id"])))


def card_texts(p):
    title = p["title_ru"] if lang in ("ru", "kz") else p["name"][len(p["brand"]) + 1:]
    sub = p["name"][len(p["brand"]) + 1:] if lang in ("ru", "kz") else ""
    old = int(p["old_price_kzt"]) if pd.notna(p["old_price_kzt"]) and p["old_price_kzt"] else None
    stock_n = int(p["stock_qty"])
    stock = (tr("out_stock", lang) if stock_n <= 0 else tr("left", lang, n=stock_n) if stock_n <= 5
             else tr("in_stock", lang))
    return title, sub, old, stock_n, stock


def heart(pid, key):
    """The favourite button on a card or in the product window."""
    cid = (st.session_state.user or {}).get("customer_id")
    if not cid:
        return
    fav = pid in core.favorites(cid)
    with st.container(key=f"favwrap_{key}_{pid}"):
        if st.button("♥" if fav else "♡", key=f"fav_{key}_{pid}", type="tertiary",
                     help=tr("fav_remove" if fav else "fav_add", lang)):
            core.toggle_favorite(cid, pid)
            st.rerun(scope="fragment" if key == "dlg" else "app")  # inside the product window: keep it open


def product_window(p, from_chat):
    title, sub, old, stock_n, stock = card_texts(p)
    pid = int(p["product_id"])

    def body():
        img = photo_url(pid, p["image_url"]) if p["image_url"] else ""
        a, b = st.columns([1, 1.3], gap="large")
        a.markdown(f'<div class="pc-img pd-img" style="background-image:{f"url({chr(39)}{img}{chr(39)}), " if img else ""}'
                   f'linear-gradient(150deg,#F4ECF8,#FFF3EC)"></div>', unsafe_allow_html=True)
        with b:
            st.markdown(f'<div class="pc-brand">{html.escape(p["brand"])}</div>'
                        f'<div class="pd-title">{html.escape(title)}</div>'
                        f'<div class="pc-sub">{html.escape(sub)}</div>'
                        f'<div class="pc-price">{kzt(p["price_kzt"])}{f"<s>{kzt(old)}</s>" if old else ""}</div>'
                        f'<div class="pc-stock{" low" if stock_n <= 5 else ""}">{stock}</div>', unsafe_allow_html=True)
            skins = ", ".join(skin_label(s, lang) for s in str(p["skin_types"]).split(","))
            concerns = ", ".join(concern_label(s, lang) for s in str(p["concerns"]).split(",") if s)
            st.markdown(f"**{tr('d_skin', lang)}:** {skins}  \n**{tr('d_concerns', lang)}:** {concerns or '—'}  \n"
                        f"**{tr('d_ingredients', lang)}:** {p['key_ingredients']}")
            in_cart = next((it["qty"] for it in st.session_state.cart if it["product_id"] == pid), 0)
            c1, c2 = st.columns([3, 1], vertical_alignment="center")
            if c1.button(f"{tr('in_cart', lang)} · {in_cart}" if in_cart else tr("add_cart", lang), key=f"dadd_{pid}",
                         type="secondary" if in_cart else "primary", width="stretch", disabled=stock_n <= in_cart):
                add_to_cart(p, from_chat)
                st.rerun()
            with c2:
                heart(pid, "dlg")
    st.dialog(f"{p['brand']}", width="large")(body)()


def product_card(p, key, from_chat=False):
    pid = int(p["product_id"])
    in_cart = next((it["qty"] for it in st.session_state.cart if it["product_id"] == pid), 0)
    title, sub, old, stock_n, stock = card_texts(p)
    badge = f'<span class="pc-badge">−{round(100 * (1 - int(p["price_kzt"]) / old))}%</span>' if old else ""
    img = f"url('{photo_url(pid, p['image_url'])}'), " if p["image_url"] else ""
    with st.container(key=f"pc_{key}_{pid}"):
        heart(pid, key)
        st.markdown(
            f'<div class="pc-img" style="background-image:{img}linear-gradient(150deg,#F4ECF8,#FFF3EC)">'
            f'{badge}</div>'
            f'<div class="pc-brand">{html.escape(p["brand"])}</div>'
            f'<div class="pc-title">{html.escape(title)}</div>'
            f'<div class="pc-sub">{html.escape(sub)}</div>'
            f'<div class="pc-price">{kzt(p["price_kzt"])}{f"<s>{kzt(old)}</s>" if old else ""}</div>'
            f'<div class="pc-stock{" low" if stock_n <= 5 else ""}">{stock}</div>', unsafe_allow_html=True)
        if st.button(tr("details", lang), key=f"det_{key}_{pid}", type="tertiary", icon=":material/info:"):
            product_window(p, from_chat)
        bought = pid in st.session_state.bought and not in_cart
        label = (tr("bought", lang) if bought else f"{tr('in_cart', lang)} · {in_cart}" if in_cart
                 else tr("out_stock", lang) if stock_n <= 0 else tr("add_cart", lang))
        if st.button(label, key=f"add_{key}_{pid}", disabled=stock_n <= in_cart,
                     type="secondary" if in_cart or bought else "primary", width="stretch"):
            add_to_cart(p, from_chat)
            st.rerun()


def promo_banner(cid):
    promo = core.promo_for(cid)
    if promo:
        st.markdown(f'<div class="ma-promo">{tr("promo_banner", lang, pct=int(promo["discount_pct"]), code="<b>" + promo["code"] + "</b>")}</div>',
                    unsafe_allow_html=True)
    return promo


def shop_page(cid):
    n = int(q("SELECT COUNT(*) n FROM Products").n[0])
    page_head(tr("shop_title", lang), tr("shop_sub", lang, n=n))
    promo_banner(cid)
    c1, c2 = st.columns([3, 1.2])
    text = c1.text_input(tr("search", lang), label_visibility="collapsed", placeholder=tr("search", lang),
                         icon=":material/search:")
    sort = c2.selectbox(tr("sort", lang), ["pop", "low", "high", "disc"], format_func=lambda s: tr("sort_" + s, lang),
                        label_visibility="collapsed")
    cats = list(CATEGORY_WORDS)
    cat = st.pills("cat", ["all"] + cats + ["fav"], default="all", key="shop_cat", label_visibility="collapsed",
                   format_func=lambda c: tr("all", lang) if c == "all" else tr("fav_pill", lang) if c == "fav" else {
                       "moisturiser": "Moisturisers", "serum": "Serums", "cleanser": "Cleansers", "sunscreen": "SPF",
                       "mask": "Masks", "eye": "Eye care", "lips": "Lips"}[c] if lang == "en" else {
                       "moisturiser": "Кремы", "serum": "Сыворотки", "cleanser": "Очищение", "sunscreen": "SPF",
                       "mask": "Маски", "eye": "Для глаз", "lips": "Для губ"}[c])
    df = q("""SELECT p.*, COALESCE((SELECT SUM(quantity) FROM OrderItems oi WHERE oi.product_id = p.product_id), 0)
              AS sold FROM Products p""")
    if cat == "fav":
        df = df[df.product_id.isin(core.favorites(cid))]
        if df.empty:
            st.info(tr("fav_empty", lang))
    elif cat and cat != "all":
        df = df[df.category == cat]
    if text:
        t = text.lower()
        df = df[df.name.str.lower().str.contains(t, regex=False) | df.title_ru.str.lower().str.contains(t, regex=False)
                | df.brand.str.lower().str.contains(t, regex=False)]
    df["disc"] = (1 - df.price_kzt / df.old_price_kzt.fillna(df.price_kzt)).fillna(0)
    df = df.sort_values({"pop": "sold", "low": "price_kzt", "high": "price_kzt", "disc": "disc"}[sort],
                        ascending=sort == "low")
    df = pd.concat([df[df.stock_qty > 0], df[df.stock_qty <= 0]])  # out of stock goes last
    st.caption(tr("found", lang, n=len(df)))
    shown = st.session_state.get("shop_shown", 12)
    rows = [r for _, r in df.head(shown).iterrows()]
    for i in range(0, len(rows), 4):
        cols = st.columns(4, gap="small")
        for col, p in zip(cols, rows[i:i + 4]):
            with col:
                product_card(p, "shop")
    if len(df) > shown and st.button(tr("more", lang), width="stretch"):
        st.session_state.shop_shown = shown + 12
        st.rerun()


def ensure_session(cid):
    if not st.session_state.session_id:
        st.session_state.session_id = run(
            "INSERT INTO ChatSessions (customer_id, started_at, answered_by, rating, purchased) VALUES (?,?,?,?,?)",
            (cid, now(), "AI", None, 0))
    return st.session_state.session_id


def hero():
    n = int(q("SELECT COUNT(*) n FROM Products").n[0])
    badges = "".join(f'<span class="ma-badge">{b}</span>'
                     for b in [tr("hero_b1", lang), tr("hero_b2", lang, n=n), tr("hero_b3", lang)])
    st.html(f"""
<div class="ma-hero">
  <video autoplay muted playsinline preload="auto" poster="{STATIC}ami_hello_first.jpg">
    <source src="{STATIC}ami_hello.mp4" type="video/mp4">
  </video>
  <div class="txt">
    <div class="kick">{tr("hero_kicker", lang)}</div>
    <h1>{tr("hero_title", lang)}</h1>
    <p>{tr("hero_sub", lang)}</p>
    {badges}
  </div>
</div>""")


def chat_page(cid, cust, profile, orders):
    hero()
    left, right = st.columns([2.35, 1], gap="large")

    def use_suggestion(key):
        choice = st.session_state.get(key)
        if choice:
            ensure_session(cid)
            st.session_state.messages.append({"role": "user", "content": choice, "time": clock()})

    with right:
        with st.container(key="side_profile"):
            initials = "".join(w[0] for w in cust["name"].split()[:2]).upper()
            st.markdown(f'<div class="ma-row"><span class="ma-avatar">{initials}</span><div><b>{cust["name"]}</b><br>'
                        f'<span class="ma-muted">{cust["city"]}</span> {chips(["bonus " + cust["bonus_level"]], "ma-chip peach")}'
                        f'</div></div>', unsafe_allow_html=True)
            if profile is not None:
                st.markdown(f'<div class="ma-muted" style="margin-top:12px">{tr("skin_profile", lang)}</div>'
                            + chips([f"{skin_label(profile['skin_type'], lang)} {tr('skin', lang)}"]
                                    + [concern_label(c, lang) for c in profile["concerns"].split(",")])
                            + chips([f"{tr('budget', lang)} {kzt(profile['budget_kzt'])}"], "ma-chip peach"),
                            unsafe_allow_html=True)
            else:
                st.warning(tr("no_profile_warn", lang))
        with st.container(key="side_recent"):
            st.markdown(f'<div class="ma-side-title">{tr("recent", lang)}</div>', unsafe_allow_html=True)
            if len(orders):
                st.markdown("".join(f'<div class="ma-item"><span>{html.escape(r.name)}</span>'
                                    f'<span class="ma-muted">{r.order_date[:10]}</span></div>'
                                    for r in orders.head(4).itertuples()), unsafe_allow_html=True)
            else:
                st.caption(tr("no_purchases", lang))
        with st.container(key="side_cart"):
            n = sum(i["qty"] for i in st.session_state.cart)
            st.markdown(f'<div class="ma-side-title">{tr("cart", lang)} {chips([str(n)]) if n else ""}</div>',
                        unsafe_allow_html=True)
            if st.session_state.cart:
                st.markdown("".join(f'<div class="ma-item"><span>{html.escape(it["name"])} × {it["qty"]}</span>'
                                    f'<b>{kzt(it["price_kzt"] * it["qty"])}</b></div>'
                                    for it in st.session_state.cart), unsafe_allow_html=True)
                st.button(tr("go_checkout", lang), type="primary", width="stretch", on_click=go, args=("bag",))
            else:
                st.caption(tr("empty_cart", lang))
        if st.session_state.session_id:
            st.caption(tr("rate", lang))
            rating = st.feedback("stars", key=f"rate_{st.session_state.session_id}")
            if rating is not None:
                run("UPDATE ChatSessions SET rating = ? WHERE session_id = ?", (rating + 1, st.session_state.session_id))
                st.caption(tr("thanks_rate", lang))
        if st.button(tr("new_chat", lang), width="stretch"):
            st.session_state.update(messages=[], session_id=None, handed_off=False)
            st.rerun()

    with left, st.container(key="chatpanel"):
        st.markdown(f'<div class="ma-chathead"><img src="{STATIC}ami_avatar.png" alt="Ami">'
                    f'<div><b>{tr("ami", lang)}</b><span><i class="ma-dot"></i>{tr("chat_role", lang)}</span></div></div>',
                    unsafe_allow_html=True)
        if not st.session_state.messages:  # greeting is re-rendered in the chosen language
            st.session_state.messages.append({"role": "assistant", "greet": True, "products": [], "time": clock()})
        for i, m in enumerate(st.session_state.messages):
            with st.chat_message(m["role"], avatar=AVATAR if m["role"] == "assistant" else None):
                if m.get("greet"):
                    st.markdown(tr("greet_profile" if profile is not None else "greet_noprofile", lang,
                                   name=cust["name"].split()[0]))
                elif m.get("handoff"):
                    st.markdown(tr("handoff_msg", lang))
                else:
                    st.markdown(m["content"])
                st.caption(m.get("time", ""))
            if m.get("products"):
                prods = q(f"SELECT * FROM Products WHERE product_id IN ({','.join('?' * len(m['products']))})",
                          tuple(m["products"]))
                cols = st.columns(3, gap="small")
                for col, pid in zip(cols, m["products"]):
                    with col:
                        product_card(prods[prods.product_id == pid].iloc[0], f"msg{i}", from_chat=True)

        pending = (st.session_state.messages and st.session_state.messages[-1]["role"] == "user"
                   and not st.session_state.handed_off)
        if pending:
            text = st.session_state.messages[-1]["content"]
            sid = ensure_session(cid)
            reason = needs_human(text)
            if reason:
                summary = (f"{cust['name']} ({profile['skin_type'] + ' skin' if profile is not None else 'no profile'}, "
                           f"{cust['city']}): {reason}. Message: \"{text[:160]}\"")
                run("INSERT INTO Handoffs (session_id, reason, summary, operator, created_at) VALUES (?,?,?,?,?)",
                    (sid, reason, summary, "waiting", now()))
                run("UPDATE ChatSessions SET answered_by = 'operator' WHERE session_id = ?", (sid,))
                st.session_state.handed_off = True
                st.session_state.messages.append({"role": "assistant", "handoff": True, "content": "",
                                                  "products": [], "time": clock()})
            elif out_of_scope(text):  # make-up, perfume, hair: not in the catalogue, so Ami says so honestly
                st.session_state.messages.append({"role": "assistant", "content": tr("out_of_scope", lang),
                                                  "products": [], "next": tr("suggest", lang), "time": clock()})
            else:
                candidates, ctx = retrieve(text, profile)
                last_ids = next((m.get("products") for m in reversed(st.session_state.messages[:-1])
                                 if m["role"] == "assistant" and m.get("products")), [])
                missing = [i for i in last_ids if i not in set(candidates["product_id"].astype(int))]
                if missing:  # keep the products already shown, so follow-up questions can be about them
                    extra = q(f"SELECT * FROM Products WHERE product_id IN ({','.join('?' * len(missing))})",
                              tuple(int(i) for i in missing))
                    candidates = pd.concat([candidates, extra], ignore_index=True)
                with st.chat_message("assistant", avatar=AVATAR):
                    box = st.empty()
                    box.markdown(f'<span class="ma-typing"><i></i><i></i><i></i></span>'
                                 f'<span class="ma-muted">{tr("thinking", lang)}…</span>', unsafe_allow_html=True)
                    t0 = time.time()
                    try:
                        if not api_key:
                            raise RuntimeError("no key")
                        answer, ids, nexts = ask_gemini(api_key, model, st.session_state.messages[:-1], text,
                                                        candidates, ctx, profile, orders, lang, placeholder=box)
                        st.session_state.ai_error = None
                        st.session_state.ai_used = "Gemini"
                    except Exception as e:
                        answer, ids, nexts = rule_based_answer(candidates, ctx, lang, text, last_ids)
                        st.session_state.ai_used = "rule-based"
                        if api_key:
                            st.session_state.ai_error = f"{type(e).__name__}: {str(e)[:300]}"
                st.session_state.ai_seconds = round(time.time() - t0, 1)
                for pid in ids:
                    run("INSERT INTO Recommendations (session_id, product_id, added_to_cart) VALUES (?,?,0)", (sid, pid))
                st.session_state.messages.append({"role": "assistant", "content": answer, "products": ids,
                                                  "next": nexts or tr("follow", lang), "time": clock()})
            st.rerun()

        if st.session_state.handed_off:
            st.info(tr("handed_info", lang), icon=":material/support_agent:")
        else:
            last = st.session_state.messages[-1]
            opts = tr("suggest", lang) if last.get("greet") else last.get("next", [])
            if last["role"] == "assistant" and opts:
                key = f"suggest_{len(st.session_state.messages)}"
                st.pills("suggestions", opts, key=key, on_change=use_suggestion, args=(key,),
                         label_visibility="collapsed")
        text = st.chat_input(tr("placeholder", lang), disabled=st.session_state.handed_off)
        st.markdown(f'<div class="ma-disclaimer">{tr("disclaimer", lang)}</div>', unsafe_allow_html=True)
        if text:
            ensure_session(cid)
            st.session_state.messages.append({"role": "user", "content": text, "time": clock()})
            st.rerun()


def bag_page(cid, cust):
    page_head(tr("bag_title", lang))
    cart = st.session_state.cart
    if st.session_state.get("last_order"):
        oid = st.session_state.last_order
        st.success(tr("paid_ok", lang, oid=oid), icon=":material/check_circle:")
        st.button(tr("track", lang), on_click=go, args=("myorders",), type="primary")
    if not cart:
        if not st.session_state.get("last_order"):
            st.info(tr("bag_empty", lang))
            st.button(tr("go_shop", lang), on_click=go, args=("shop",))
        return
    st.session_state.last_order = None
    promo = promo_banner(cid)
    typed = st.session_state.get("promo_code")
    if typed:
        p, _ = core.check_code(typed, cid)
        if p: promo = p
        else: st.session_state.promo_code = None
    left, right = st.columns([1.6, 1], gap="large")
    with left:
        stock = q(f"SELECT product_id, stock_qty FROM Products WHERE product_id IN ({','.join('?' * len(cart))})",
                  tuple(i["product_id"] for i in cart)).set_index("product_id").stock_qty
        for it in list(cart):
            with st.container(key=f"card_bag_{it['product_id']}"):
                a, b, c = st.columns([3, 1.4, 0.6], vertical_alignment="center")
                a.markdown(f"**{html.escape(it['name'])}**  \n{kzt(it['price_kzt'])}")
                qty = b.number_input("qty", 1, max(1, int(stock.get(it["product_id"], 1))), it["qty"],
                                     key=f"qty_{it['product_id']}", label_visibility="collapsed")
                if qty != it["qty"]:
                    it["qty"] = int(qty)
                    st.rerun()
                if c.button("", icon=":material/delete:", key=f"rm_{it['product_id']}", help=tr("remove", lang)):
                    cart.remove(it)
                    st.rerun()
    with right, st.container(key="card_pay"):
        subtotal = sum(i["price_kzt"] * i["qty"] for i in cart)
        discount = round(subtotal * promo["discount_pct"] / 100) if promo else 0
        st.markdown(f'<div class="ma-item"><span>{tr("subtotal", lang)}</span><b>{kzt(subtotal)}</b></div>'
                    + (f'<div class="ma-item"><span>{tr("discount", lang)} · {promo["code"]}</span>'
                       f'<b style="color:{ACCENT}">−{kzt(discount)}</b></div>' if promo else "")
                    + f'<div class="ma-item"><span><b>{tr("total", lang)}</b></span><b>{kzt(subtotal - discount)}</b></div>'
                    + f'<p class="ma-muted" style="margin-top:8px">{tr("delivery_to", lang, city=cust["city"])}</p>',
                    unsafe_allow_html=True)
        with st.form("promo_form", border=False):
            p1, p2 = st.columns([2, 1], vertical_alignment="bottom")
            code_in = p1.text_input(tr("promo_label", lang), placeholder="GLOW20", max_chars=16)
            if p2.form_submit_button(tr("promo_apply", lang), width="stretch"):
                p, err = core.check_code(code_in, cid)
                if p:
                    st.session_state.promo_code = p["code"]; st.rerun()
                else:
                    st.error(tr("promo_" + err, lang), icon=":material/error:")
        if st.session_state.get("promo_code"):
            st.success(tr("promo_ok", lang, code=st.session_state.promo_code, pct=int(promo["discount_pct"])),
                       icon=":material/sell:")
        st.warning(tr("test_mode", lang), icon=":material/science:")
        method = st.radio(tr("payment", lang), ["card", "kaspi"], horizontal=True,
                          format_func=lambda m: tr("pay_" + m, lang))
        card = None
        if method == "card":
            card = st.text_input(tr("card_number", lang), value="4242 4242 4242 4242", max_chars=19)
            e1, e2 = st.columns(2)
            e1.text_input(tr("expiry", lang), value="12/29", max_chars=5)
            e2.text_input("CVC", value="123", type="password", max_chars=3)
        if st.button(tr("pay_btn", lang, total=kzt(subtotal - discount)), type="primary", width="stretch",
                     icon=":material/lock:"):
            oid, msg = core.place_order(cid, cart, "website", method, card, st.session_state.session_id,
                                        st.session_state.get("promo_code"))
            if oid:
                st.session_state.promo_code = None
                st.session_state.bought += [i["product_id"] for i in cart]
                st.session_state.cart = []
                st.session_state.last_order = oid
                st.rerun()
            st.error(msg)


STEPS = ["paid", "packing", "shipped", "delivered"]


def tracker(status):
    if status == "cancelled":
        return status_chip("cancelled", lang)
    idx = STEPS.index(status) if status in STEPS else -1
    return '<div class="ma-track">' + "".join(
        f'<div class="ma-step{" done" if i <= idx else ""}"><div class="dot">{"✓" if i <= idx else ""}</div>'
        f'{tr("st_" + s, lang)}</div>' for i, s in enumerate(STEPS)) + "</div>"


def my_orders_page(cid):
    page_head(tr("myorders_title", lang))
    o = q("SELECT * FROM Orders WHERE customer_id = ? ORDER BY order_date DESC", (cid,))
    if o.empty:
        st.info(tr("no_orders", lang))
        return
    for r in o.itertuples():
        with st.container(key=f"card_order_{r.order_id}"):
            st.markdown(f"**№{r.order_id}** · {r.order_date} · {kzt(r.total_kzt)} · {r.channel} &nbsp; "
                        f"{status_chip(r.status, lang)}", unsafe_allow_html=True)
            if r.channel != "store":
                st.markdown(tracker(r.status), unsafe_allow_html=True)
            items = q("""SELECT p.brand, p.title_ru, p.name, oi.quantity, oi.unit_price_kzt FROM OrderItems oi
                         JOIN Products p USING(product_id) WHERE oi.order_id = ?""", (r.order_id,))
            st.caption(" · ".join(f"{(x.brand + ' ' + x.title_ru) if lang != 'en' else x.name} × {x.quantity}"
                                  for x in items.itertuples()))
            with st.expander(tr("history", lang)):
                h = q("SELECT changed_at, status, changed_by FROM OrderStatusHistory WHERE order_id = ? ORDER BY history_id",
                      (r.order_id,))
                h["status"] = h.status.map(lambda s: tr("st_" + s, lang))
                st.dataframe(h, hide_index=True, width="stretch")


def profile_page(cid, cust, profile):
    page_head(tr("nav_profile", lang), tr("profile_sub", lang))
    st.caption(f"{cust['name']} · {cust['phone']} · {cust['email']}")
    skin_opts = ["dry", "oily", "combination", "normal", "sensitive"]
    conc_opts = ["dryness", "acne", "ageing", "pigmentation", "redness", "dullness", "pores"]
    with st.form("profile"):
        skin = st.selectbox(tr("f_skin", lang), skin_opts, format_func=lambda s: skin_label(s, lang),
                            index=skin_opts.index(profile["skin_type"]) if profile is not None else 0)
        conc = st.multiselect(tr("f_conc", lang), conc_opts, format_func=lambda c: concern_label(c, lang),
                              default=profile["concerns"].split(",") if profile is not None else [])
        budget = st.select_slider(tr("f_budget", lang), [5000, 10000, 15000, 20000, 30000, 50000],
                                  value=int(profile["budget_kzt"]) if profile is not None else 15000)
        consent = st.checkbox(tr("f_consent", lang), value=profile is not None)
        if st.form_submit_button(tr("f_save", lang), type="primary"):
            if not consent:
                st.error(tr("f_need_consent", lang))
            elif not conc:
                st.error(tr("f_need_conc", lang))
            else:
                today = datetime.now().strftime("%Y-%m-%d")
                if profile is not None:
                    run("UPDATE SkinProfiles SET skin_type=?, concerns=?, budget_kzt=?, consent_date=? WHERE customer_id=?",
                        (skin, ",".join(conc), budget, today, cid))
                else:
                    run("INSERT INTO SkinProfiles (customer_id, skin_type, concerns, budget_kzt, consent_date) VALUES (?,?,?,?,?)",
                        (cid, skin, ",".join(conc), budget, today))
                st.success(tr("f_saved", lang))
    if profile is not None and st.button(tr("f_delete", lang)):
        run("DELETE FROM SkinProfiles WHERE customer_id = ?", (cid,))
        st.rerun()


# ================================================================== STAFF AND MANAGER SIDE
def orders_page():
    page_head("Orders", "The order process: new → paid → packing → shipped → delivered. Every step is saved with time and user.")
    counts = q("SELECT status, COUNT(*) n FROM Orders GROUP BY status").set_index("status").n
    cols = st.columns(5)
    for col, s in zip(cols, ["new", "paid", "packing", "shipped", "delivered"]):
        col.metric(tr("st_" + s, "en"), int(counts.get(s, 0)), border=True)
    show = st.pills("Show", ["To process", "Shipped", "Delivered", "Cancelled", "All"], default="To process",
                    key="ord_filter")
    where = {"To process": "o.status IN ('new','paid','packing')", "Shipped": "o.status = 'shipped'",
             "Delivered": "o.status = 'delivered'", "Cancelled": "o.status = 'cancelled'", "All": "1=1"}[show or "All"]
    o = q(f"""SELECT o.*, c.name AS customer, c.city, c.phone FROM Orders o JOIN Customers c USING(customer_id)
              WHERE {where} AND o.channel <> 'store' ORDER BY o.order_date DESC LIMIT 40""")
    if o.empty:
        st.markdown('<div class="ma-ok">Nothing waiting. All orders are processed.</div>', unsafe_allow_html=True)
    for r in o.itertuples():
        with st.expander(f"№{r.order_id} · {r.customer} · {r.city} · {kzt(r.total_kzt)} · {r.status.upper()} · {r.order_date}"):
            items = q("""SELECT p.brand, p.name, oi.quantity, oi.unit_price_kzt, p.stock_qty AS stock_now FROM OrderItems oi
                         JOIN Products p USING(product_id) WHERE oi.order_id = ?""", (r.order_id,))
            st.dataframe(items, hide_index=True, width="stretch")
            st.caption(f"Payment: {r.payment_status} · {r.payment_method}"
                       + (f" · promo {r.promo_code} −{kzt(r.discount_kzt)}" if r.promo_code else "") + f" · {r.phone}")
            a, b, _ = st.columns([1.3, 1, 2])
            nxt = core.NEXT_STATUS.get(r.status)
            if nxt and a.button(f"Mark as {nxt}", key=f"adv_{r.order_id}", type="primary", icon=":material/arrow_forward:"):
                core.advance_order(r.order_id, by=user["username"])
                st.rerun()
            if r.status in ("new", "paid", "packing") and b.button("Cancel and restock", key=f"can_{r.order_id}"):
                core.cancel_order(r.order_id, by=user["username"])
                st.rerun()
            h = q("SELECT changed_at, status, changed_by FROM OrderStatusHistory WHERE order_id = ? ORDER BY history_id",
                  (r.order_id,))
            st.caption("History: " + " → ".join(f"{x.status} ({x.changed_at[5:]}, {x.changed_by})" for x in h.itertuples()))


def stock_page():
    page_head("Stock and suppliers", "Low-stock alerts, reorder suggestions from the demand forecast, purchase orders and suppliers.")
    sug = core.reorder_suggestions()
    if len(sug):
        out = int((sug.stock_qty <= 0).sum())
        st.markdown(f'<div class="ma-alert"><b>Low-stock alert:</b> {len(sug)} products are at or below their reorder '
                    f'point ({out} out of stock). Suggested quantities cover the supplier delivery time plus '
                    f'{core.SAFETY_DAYS} days of forecast demand.</div>', unsafe_allow_html=True)
        st.markdown("##### Reorder suggestions")
        for r in sug.itertuples():
            with st.container(key=f"card_re_{r.product_id}"):
                a, b, c = st.columns([3.2, 1, 1.3], vertical_alignment="center")
                a.markdown(f"**{html.escape(r.name)}**  \nStock **{r.stock_qty}** · reorder point {r.reorder_point} · "
                           f"sold {r.sold_90d} in 90 days ({r.daily_demand}/day) · on order {r.on_order}  \n"
                           f"Supplier: {html.escape(r.supplier)} · delivery {r.lead_time_days} days · min order {r.min_order_qty}")
                qty = b.number_input("Qty", 0, 500, int(r.suggested_qty), step=int(r.min_order_qty),
                                     key=f"poq_{r.product_id}", label_visibility="collapsed")
                if c.button("Create purchase order", key=f"po_{r.product_id}", type="primary", disabled=qty <= 0,
                            width="stretch"):
                    po = core.create_purchase_order(r.product_id, qty)
                    st.toast(f"Purchase order #{po} sent to {r.supplier}", icon=":material/local_shipping:")
                    st.rerun()
    else:
        st.markdown('<div class="ma-ok">All products are above their reorder point.</div>', unsafe_allow_html=True)

    st.markdown("##### Open purchase orders")
    po = q("""SELECT po.po_id, po.created_at, po.expected_at, p.name AS product, s.name AS supplier, po.quantity,
                     po.quantity * po.unit_cost_kzt AS cost_kzt FROM PurchaseOrders po
              JOIN Products p USING(product_id) JOIN Suppliers s ON s.supplier_id = po.supplier_id
              WHERE po.status = 'ordered' ORDER BY po.expected_at""")
    if po.empty:
        st.caption("No open purchase orders.")
    for r in po.itertuples():
        a, b = st.columns([4, 1.2], vertical_alignment="center")
        a.markdown(f"**PO-{r.po_id}** · {html.escape(r.product)} × {r.quantity} · {html.escape(r.supplier)} · "
                   f"expected {r.expected_at} · {kzt(r.cost_kzt)}")
        if b.button("Receive delivery", key=f"rcv_{r.po_id}", width="stretch"):
            core.receive_purchase_order(r.po_id)
            st.rerun()

    t1, t2 = st.tabs(["Suppliers", "Inventory"])
    with t1:
        st.dataframe(q("""SELECT s.name, s.brand, s.country, s.lead_time_days, s.min_order_qty, s.contact_email, s.phone,
                                 COUNT(p.product_id) AS products FROM Suppliers s LEFT JOIN Products p USING(supplier_id)
                          GROUP BY s.supplier_id ORDER BY s.lead_time_days"""), hide_index=True, width="stretch")
    with t2:
        inv = q("""SELECT product_id, brand, name, category, stock_qty, reorder_point, price_kzt, cost_kzt FROM Products
                   ORDER BY stock_qty""")
        inv["status"] = inv.apply(lambda r: "OUT" if r.stock_qty <= 0 else "LOW" if r.stock_qty <= r.reorder_point
                                  else "ok", axis=1)
        st.dataframe(inv, hide_index=True, width="stretch")


def crm_page():
    page_head("Customers and promotions", "CRM: customer groups, order history per customer and automatic promotions for a group.")
    t = core.customer_table()
    seg_counts = t.segment.value_counts()
    cols = st.columns(len(core.SEGMENT_RULES))
    for col, (s, rule) in zip(cols, core.SEGMENT_RULES):
        col.metric(s, int(seg_counts.get(s, 0)), help=rule, border=True)
    promos = q("SELECT * FROM Promotions ORDER BY promo_id")
    st.markdown("##### Automatic promotions")
    st.caption("An active group promotion is shown to every customer of its group and applied in the bag automatically. "
               "Any active code can also be typed in the bag by a customer of its group; \"All customers\" codes work for everyone.")
    for r in promos.itertuples():
        a, b, c = st.columns([3.5, 1, 1], vertical_alignment="center")
        a.markdown(f"**{r.code}** · −{r.discount_pct}% for **{r.segment}** ({int(seg_counts.get(r.segment, 0))} customers)  \n"
                   f"<span class='ma-muted'>{html.escape(r.message)}</span>", unsafe_allow_html=True)
        used = int(q("SELECT COUNT(*) n FROM Orders WHERE promo_code = ?", (r.code,)).n[0])
        b.caption(f"Used {used} times")
        if role == "manager":
            new = c.toggle("Active", value=bool(r.active), key=f"promo_{r.promo_id}")
            if new != bool(r.active):
                run("UPDATE Promotions SET active = ? WHERE promo_id = ?", (int(new), r.promo_id))
                st.rerun()
        else:
            c.markdown("active" if r.active else "off")
    if role == "manager":
        with st.expander("Create a promotion for a group", icon=":material/add:"):
            with st.form("new_promo"):
                seg = st.selectbox("Customer group", ["All"] + [s for s, _ in core.SEGMENT_RULES[:4]],
                                   format_func=lambda s: "All customers (code typed in the bag)" if s == "All" else s)
                code = st.text_input("Code", value="GLOW20").upper().strip()
                pct = st.slider("Discount, %", 5, 30, 10, 5)
                msg = st.text_input("Message to customers", value="A special offer for you: 10% off skincare.")
                if st.form_submit_button("Launch promotion", type="primary"):
                    if not re.fullmatch(r"[A-Z0-9]{4,16}", code):
                        st.error("Code: 4–16 letters or digits.")
                    elif code in set(promos.code):
                        st.error("This code already exists.")
                    else:
                        run("INSERT INTO Promotions (segment, code, discount_pct, active, created_at, message) VALUES (?,?,?,?,?,?)",
                            (seg, code, pct, 1, datetime.now().strftime("%Y-%m-%d"), msg))
                        st.rerun()

    st.markdown("##### Customers")
    c1, c2 = st.columns([1, 2])
    segf = c1.selectbox("Group", ["All"] + [s for s, _ in core.SEGMENT_RULES])
    name = c2.text_input("Search by name or phone")
    view = t if segf == "All" else t[t.segment == segf]
    if name:
        view = view[view.name.str.contains(name, case=False) | view.phone.str.contains(name, regex=False)]
    st.dataframe(view[["customer_id", "name", "city", "segment", "orders", "spent_kzt", "last_order", "bonus_level"]],
                 hide_index=True, width="stretch")
    pick = st.selectbox("Order history of", view.customer_id.tolist(),
                        format_func=lambda i: t.set_index("customer_id").name[i]) if len(view) else None
    if pick:
        h = q("""SELECT o.order_id, o.order_date, o.channel, o.status, o.total_kzt, o.promo_code,
                        GROUP_CONCAT(p.brand || ' ' || p.title_ru, '; ') AS items
                 FROM Orders o JOIN OrderItems oi USING(order_id) JOIN Products p USING(product_id)
                 WHERE o.customer_id = ? GROUP BY o.order_id ORDER BY o.order_date DESC""", (pick,))
        prof = q("SELECT skin_type, concerns, budget_kzt FROM SkinProfiles WHERE customer_id = ?", (pick,))
        if len(prof):
            st.caption(f"Skin profile: {prof.skin_type[0]} · {prof.concerns[0]} · budget {kzt(prof.budget_kzt[0])}")
        st.dataframe(h, hide_index=True, width="stretch")


def handoffs_page():
    page_head(tr("nav_operator", "en"), tr("op_sub", "en"))
    hq = q("""SELECT h.handoff_id, h.created_at, h.reason, h.summary, h.operator, c.name AS customer, c.phone
              FROM Handoffs h JOIN ChatSessions s USING(session_id) JOIN Customers c USING(customer_id)
              ORDER BY h.created_at DESC""")
    waiting = hq[hq.operator == "waiting"]
    st.metric(tr("op_waiting", "en"), len(waiting), border=True)
    for r in waiting.itertuples():
        with st.container(key=f"card_ho_{r.handoff_id}"):
            a, b = st.columns([4, 1], vertical_alignment="center")
            a.markdown(f"**{html.escape(r.customer)}** · {r.phone} · {r.created_at}  \n**{r.reason}** — {html.escape(r.summary)}")
            if b.button("Take this chat", key=f"take_{r.handoff_id}", type="primary"):
                run("UPDATE Handoffs SET operator = ? WHERE handoff_id = ?", (user["display_name"], r.handoff_id))
                st.rerun()
    st.dataframe(hq.drop(columns=["handoff_id"]), hide_index=True, width="stretch")


def dashboard_page():
    page_head("Dashboard", "Four numbers from the system's own data, updated live with every order, delivery and chat.")
    k = core.kpis()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Revenue, last 30 days", kzt(k["revenue_30d"]), delta=f"+{kzt(k['revenue_today'])} today", border=True)
    c2.metric("Orders to process", k["to_process"], delta=f"{k['orders_today']} new today", delta_color="off", border=True)
    c3.metric("Low-stock products", k["low_stock"], delta=f"{k['out_of_stock']} out of stock", delta_color="inverse",
              border=True)
    c4.metric("AI advice → sale", f"{k['ai_conversion']:.1f}%", delta=f"{k['consultations']} consultations",
              delta_color="off", border=True)
    seg = core.customer_table().segment.value_counts()
    st.markdown(f"""<div class="ma-decision"><b>Decisions this dashboard supports</b><br>
1. <b>Reorder now</b> (operational): {k['low_stock']} products are at or below the reorder point → open Stock and suppliers and send purchase orders.<br>
2. <b>Who gets a promotion</b> (tactical): {int(seg.get('At risk', 0))} customers are “at risk” (no order for 90+ days) → keep the COMEBACK15 promotion on or change its discount.<br>
3. <b>Staff for packing</b> (operational): {k['to_process']} orders wait for packing or payment → add a packer if this stays above 10.</div>""",
                unsafe_allow_html=True)
    st.write("")
    o = q("""SELECT substr(order_date, 1, 10) AS day, SUM(total_kzt) AS revenue FROM Orders
             WHERE status <> 'cancelled' AND order_date >= date('now', '-30 days') GROUP BY day ORDER BY day""")
    a, b = st.columns(2)
    with a:
        st.subheader("Revenue by day, ₸")
        st.bar_chart(o.set_index("day"), color=ACCENT)
        st.subheader("Orders by status")
        st.bar_chart(q("SELECT status, COUNT(*) AS orders FROM Orders WHERE channel <> 'store' GROUP BY status")
                     .set_index("status"), horizontal=True, color=ACCENT)
    with b:
        st.subheader("Top products, last 90 days")
        top = q("""SELECT p.brand || ' ' || substr(p.title_ru, 1, 28) AS product, SUM(oi.quantity) AS units
                   FROM OrderItems oi JOIN Orders o USING(order_id) JOIN Products p USING(product_id)
                   WHERE o.status <> 'cancelled' AND o.order_date >= date('now', '-90 days')
                   GROUP BY p.product_id ORDER BY units DESC LIMIT 8""")
        st.bar_chart(top.set_index("product"), horizontal=True, color=ACCENT)
        st.subheader("Revenue by channel, ₸")
        st.bar_chart(q("SELECT channel, SUM(total_kzt) AS revenue FROM Orders WHERE status <> 'cancelled' GROUP BY channel")
                     .set_index("channel"), horizontal=True, color=ACCENT)


def ai_quality_page():
    page_head("AI advisor quality", "How Ami, the AI beauty consultant, performs: conversion, hand-offs, ratings and hours.")
    s = q("SELECT * FROM ChatSessions")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Consultations", len(s), border=True)
    k2.metric("Advice → sale", f"{100 * s.purchased.mean():.1f}%", border=True)
    k3.metric("Hand-off to a person", f"{100 * (s.answered_by == 'operator').mean():.1f}%", border=True)
    k4.metric("Average rating", f"{s.rating.mean():.2f} / 5", border=True)
    a, b = st.columns(2)
    with a:
        st.subheader("Consultations by hour")
        hours = pd.to_datetime(s.started_at).dt.hour.value_counts().reindex(range(24), fill_value=0)
        st.bar_chart(hours, color=ACCENT)
        late = hours.loc[20:23].sum() + hours.loc[0:6].sum()
        st.caption(f"{100 * late / hours.sum():.0f}% of chats arrive between 20:00 and 07:00, when the human chat is closed.")
    with b:
        st.subheader("Top skin concerns")
        counts = q("SELECT concerns FROM SkinProfiles").concerns.str.split(",").explode().value_counts()
        st.bar_chart(counts, horizontal=True, color=ACCENT)
        st.subheader("Conversion: AI vs operator, %")
        st.bar_chart(s.groupby("answered_by").purchased.mean() * 100, color=ACCENT)


def sql_page():
    page_head("SQL queries", "Business questions answered directly from the shared database.")
    blocks = re.split(r"\n(?=-- Q\d+:)", open(SQL_PATH, encoding="utf-8").read())[1:]
    for b in blocks:
        title = b.splitlines()[0].replace("-- ", "")
        sql = "\n".join(b.splitlines()[1:]).strip()
        with st.expander(title):
            st.code(sql, language="sql")
            st.dataframe(q(sql), hide_index=True, width="stretch")
    custom = st.text_area("Try your own SELECT", "SELECT name, stock_qty, reorder_point FROM Products "
                                                 "WHERE stock_qty <= reorder_point ORDER BY stock_qty;")
    if st.button("Run"):
        if not custom.strip().lower().startswith("select"):
            st.error("Only SELECT queries are allowed here.")
        else:
            try:
                st.dataframe(q(custom), hide_index=True, width="stretch")
            except Exception as e:
                st.error(str(e))


# ================================================================== ROUTER
if role == "customer":
    cid = int(user["customer_id"])
    cust = q("SELECT * FROM Customers WHERE customer_id = ?", (cid,)).iloc[0]
    prof = q("SELECT * FROM SkinProfiles WHERE customer_id = ?", (cid,))
    profile = prof.iloc[0] if len(prof) else None
    orders = q("""SELECT o.order_date, p.name, oi.quantity, oi.unit_price_kzt FROM Orders o JOIN OrderItems oi USING(order_id)
                  JOIN Products p USING(product_id) WHERE o.customer_id = ? ORDER BY o.order_date DESC""", (cid,))
    {"shop": lambda: shop_page(cid), "chat": lambda: chat_page(cid, cust, profile, orders),
     "bag": lambda: bag_page(cid, cust), "myorders": lambda: my_orders_page(cid),
     "profile": lambda: profile_page(cid, cust, profile)}[page]()
else:
    {"orders": orders_page, "stock": stock_page, "crm": crm_page, "handoffs": handoffs_page,
     "dashboard": dashboard_page, "ai": ai_quality_page, "sql": sql_page}[page]()
