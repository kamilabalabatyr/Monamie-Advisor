"""
MonAmie Smart Beauty Advisor - working prototype (Endterm, Fundamentals of Business for IS).

Features
 1. "Ami" - an AI beauty consultant chat: recognises the logged-in customer, uses skin profile and
    order history, recommends 1-3 in-stock products from the REAL MonAmie catalogue
    (retrieval + Gemini), shown as product cards with photos.
 2. Add to bag and checkout from the chat (advice -> sale is recorded).
 3. Hand-off to a human operator with a summary when allergy, irritation or a medical
    question is detected, or the customer asks for a person.
 4. Skin profile form with separate consent.
 5. Operator queue, manager BI dashboard (KPIs) and an SQL page with business queries.
 6. Interface in Kazakh, Russian and English (KZ / RU / EN switcher).

Run:  streamlit run app.py
"""
import html
import os
import re
import sqlite3
import time
from datetime import datetime

import pandas as pd
import streamlit as st

from i18n import LANG_NAME, LANGS, concern_label, skin_label, tr

HERE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(HERE, "monamie.db")
SQL_PATH = os.path.join(HERE, "queries.sql")
AVATAR = os.path.join(HERE, "static", "ami_avatar.png")
STATIC = "app/static/"  # files in ./static are served here (see .streamlit/config.toml)

if "lang" not in st.session_state:
    st.session_state.lang = "ru"
st.set_page_config(page_title=tr("tab_title", st.session_state.lang), page_icon=AVATAR, layout="wide")

ACCENT = "#C2185B"
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=Manrope:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea {font-family: 'Manrope', system-ui, sans-serif;}
[data-testid="stHeader"] {background: transparent;}
.block-container {padding-top: 1.2rem; max-width: 1320px;}
[data-testid="stSidebar"] {background: #FBF7FA; border-right: 1px solid #F1E7EF;}
h1, h2, h3, .ma-serif {font-family: 'Cormorant Garamond', Georgia, serif !important; letter-spacing: .2px;}

/* top bar */
.ma-word {font-family: 'Cormorant Garamond', Georgia, serif; font-size: 2rem; font-weight: 700; color: #1E1A22;
          letter-spacing: 3px; line-height: 1;}
.ma-word small {display: block; font-family: 'Manrope', sans-serif; font-size: .7rem; letter-spacing: 2.5px;
                color: #9A8CA0; font-weight: 600; margin-top: 4px; text-transform: uppercase;}

/* hero video banner */
.ma-hero {position: relative; border-radius: 30px; overflow: hidden; height: 360px; margin: 6px 0 22px;
          background: linear-gradient(100deg, #F3ECF8 0%, #E3D3EF 34%, #D9C2E6 60%, #EBCFDB 100%);}
.ma-hero video {position: absolute; top: 0; right: 0; width: 70%; height: 100%; object-fit: cover; object-position: 50% 40%;
          -webkit-mask-image: linear-gradient(90deg, transparent 0%, #000 24%); mask-image: linear-gradient(90deg, transparent 0%, #000 24%);}
.ma-hero .txt {position: absolute; left: 44px; top: 50%; transform: translateY(-50%); max-width: 36%;}
.ma-hero .kick {font-size: .72rem; letter-spacing: 2.4px; text-transform: uppercase; color: #8A5F86; font-weight: 700;}
.ma-hero h1 {font-family: 'Cormorant Garamond', Georgia, serif; font-size: 3.3rem; line-height: 1.02; margin: 10px 0 10px;
          color: #22182A; font-weight: 600; padding: 0; white-space: nowrap;}
.ma-hero p {color: #4A3E52; font-size: 1rem; line-height: 1.5; margin: 0 0 16px;}
.ma-badge {display: inline-block; background: rgba(255,255,255,.85); border-radius: 999px; padding: 5px 12px;
          font-size: .76rem; font-weight: 600; color: #4A3E52; margin: 0 6px 6px 0; box-shadow: 0 2px 10px rgba(120,80,140,.08);}

/* chat panel */
.st-key-chatpanel {background: linear-gradient(165deg, #EFE5FA 0%, #FAEFF5 52%, #FFF1E9 100%);
          border-radius: 30px; padding: 22px 24px 14px;}
.ma-chathead {display: flex; align-items: center; gap: 12px; padding-bottom: 14px; margin-bottom: 6px;
          border-bottom: 1px solid rgba(160,120,170,.18);}
.ma-chathead img {width: 52px; height: 52px; border-radius: 50%; object-fit: cover; border: 2px solid #fff;
          box-shadow: 0 4px 14px rgba(150,100,160,.25);}
.ma-chathead b {font-family: 'Cormorant Garamond', Georgia, serif; font-size: 1.5rem; color: #22182A; display: block; line-height: 1;}
.ma-chathead span {font-size: .8rem; color: #7E6E86;}
.ma-dot {display: inline-block; width: 8px; height: 8px; background: #3BB273; border-radius: 50%; margin-right: 6px;}

[data-testid="stChatMessage"] {background: transparent !important; padding: 4px 0; gap: 10px;}
[data-testid="stChatMessage"] [data-testid="stChatMessageContent"] {background: #fff; border-radius: 22px 22px 22px 6px;
          padding: 12px 16px 6px; box-shadow: 0 4px 18px rgba(130,90,150,.08); flex: 0 1 auto; max-width: 86%;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {justify-content: flex-end !important;}
[data-testid="stChatMessageAvatarUser"] {display: none;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
          background: #1C1720; color: #fff; border-radius: 22px 22px 6px 22px; margin: 0 0 0 auto !important; max-width: 75%;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) p {color: #fff;}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stCaptionContainer"] p {color: rgba(255,255,255,.55);}
[data-testid="stChatMessage"] > img, [data-testid="stChatMessage"] > div:first-child img {width: 40px; height: 40px;
          border-radius: 50% !important; border: 2px solid #fff; box-shadow: 0 3px 10px rgba(150,100,160,.22); object-fit: cover;}
[data-testid="stCaptionContainer"] p {font-size: .72rem;}

.ma-typing {display: inline-flex; gap: 4px; margin-right: 8px; vertical-align: middle;}
.ma-typing i {width: 7px; height: 7px; border-radius: 50%; background: #C79BD3; animation: ma-b 1.2s infinite ease-in-out;}
.ma-typing i:nth-child(2) {animation-delay: .15s;} .ma-typing i:nth-child(3) {animation-delay: .3s;}
@keyframes ma-b {0%, 80%, 100% {transform: translateY(0); opacity: .45;} 40% {transform: translateY(-5px); opacity: 1;}}
.ma-muted {color: #8A7C90; font-size: .84rem;}

/* language switch and toolbar */
[data-testid="stAppDeployButton"] {display: none;}
.st-key-langbar {justify-content: flex-end;}
.st-key-langbar button {min-height: 34px; padding: 2px 14px; border-radius: 999px; font-size: .8rem; letter-spacing: 1px;}
.st-key-langbar button[kind="primary"] {background: #22182A; border-color: #22182A;}

/* suggestion chips */
[data-testid="stBaseButton-pills"] {background: #fff !important; border: 1px solid rgba(170,130,180,.18) !important;
          border-radius: 999px !important; box-shadow: 0 2px 10px rgba(130,90,150,.07); color: #3B3042 !important;}
[data-testid="stBaseButton-pills"]:hover {border-color: #C79BD3 !important;}

/* product cards */
[class*="st-key-pc_"] {background: #fff; border-radius: 22px; padding: 12px 12px 14px; gap: 6px;
          box-shadow: 0 6px 22px rgba(130,90,150,.10);}
.pc-img {position: relative; height: 150px; border-radius: 16px; background-size: contain, cover;
          background-repeat: no-repeat; background-position: center;}
.pc-badge {position: absolute; top: 8px; left: 8px; background: #1C1720; color: #fff; font-size: .7rem; font-weight: 700;
          border-radius: 999px; padding: 3px 9px;}
.pc-heart {position: absolute; top: 6px; right: 10px; color: #B58AC0; font-size: 1.15rem;}
.pc-brand {font-size: .68rem; letter-spacing: 1.6px; text-transform: uppercase; color: #8A7C90; font-weight: 700; margin-top: 8px;}
.pc-title {font-weight: 600; color: #22182A; font-size: .9rem; line-height: 1.3; min-height: 2.35rem;
          display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;}
.pc-sub {font-size: .74rem; color: #9A8CA0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;}
.pc-price {margin-top: 6px; font-size: 1.02rem; font-weight: 700; color: #22182A;}
.pc-price s {color: #A99BAE; font-weight: 500; font-size: .82rem; margin-left: 6px;}
.pc-stock {font-size: .72rem; color: #7E6E86; margin-bottom: 14px;}
.pc-stock.low {color: #C2185B;}

/* buttons */
.stButton button, .stFormSubmitButton button {border-radius: 999px; font-weight: 600;}

/* right-hand cards */
[class*="st-key-side_"] {background: #fff; border: 1px solid #F1E6EF; border-radius: 24px; padding: 18px 18px 16px;}
.ma-chip {display: inline-block; padding: 3px 11px; border-radius: 999px; background: #F6ECF7; color: #6E4A7A;
          font-size: .76rem; margin: 3px 4px 3px 0; white-space: nowrap; font-weight: 500;}
.ma-chip.peach {background: #FFF0E8; color: #9A5A3C;}
.ma-avatar {width: 46px; height: 46px; border-radius: 50%; background: linear-gradient(135deg, #CDB2EA, #F7C8C9);
          color: #fff; display: inline-flex; align-items: center; justify-content: center; font-weight: 700; margin-right: 12px;}
.ma-row {display: flex; align-items: center;}
.ma-item {display: flex; justify-content: space-between; gap: 10px; padding: 7px 0; border-bottom: 1px solid #F4ECF2; font-size: .85rem;}
.ma-item:last-child {border-bottom: none;}
.ma-item .ma-muted, .ma-item b {white-space: nowrap;}
.ma-side-title {font-family: 'Cormorant Garamond', Georgia, serif; font-size: 1.3rem; font-weight: 600; color: #22182A; margin-bottom: 6px;}
.ma-disclaimer {font-size: .72rem; color: #9A8CA0; text-align: center; margin-top: 6px;}
.ma-pagehead h1 {font-size: 2.6rem; margin: 0; padding: 0; color: #22182A;}
.ma-pagehead p {color: #7E6E86; margin: 2px 0 18px;}
[data-testid="stMetric"] {background: #FBF6FA; border-radius: 18px;}
</style>
""", unsafe_allow_html=True)


def kzt(v):
    return f"{int(v):,}".replace(",", " ") + " ₸"


def chips(items, cls="ma-chip"):
    return "".join(f'<span class="{cls}">{html.escape(str(x))}</span>' for x in items if x)


def page_head(title, subtitle):
    st.markdown(f'<div class="ma-pagehead"><h1>{title}</h1><p>{subtitle}</p></div>', unsafe_allow_html=True)


def clock():
    return datetime.now().strftime("%H:%M")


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
    "moisturiser": ["крем", "увлажн", "cream", "moistur", "ылғал", "лосьон для лица"],
    "serum": ["сыворот", "serum", "сарысу", "ампул", "эссенц", "essence", "ampoule"],
    "cleanser": ["умыв", "очищ", "пенк", "мицел", "cleans", "wash", "тазала", "тоник", "toner", "демакияж"],
    "sunscreen": ["spf", "солнц", "sunscreen", "sun ", "күн"],
    "mask": ["маск", "mask"],
    "eye": ["глаз", "eye", "көз", "век", "патч"],
    "lips": ["губ", "lip", "ерін"],
}
CONCERN_WORDS = {
    "acne": ["акне", "прыщ", "высыпан", "acne", "blemish", "безеу"],
    "dryness": ["сух", "шелуш", "dry", "зим", "winter", "құрғақ", "стянут", "увлажн"],
    "ageing": ["морщин", "возраст", "anti-age", "wrinkle", "ageing", "aging", "әжім", "упруг", "лифт"],
    "pigmentation": ["пигмент", "пятн", "pigment", "dark spot", "дақ", "постакне"],
    "redness": ["покрасн", "красн", "redness", "қызар", "чувствит", "купероз"],
    "dullness": ["тускл", "сияни", "glow", "dull", "жарқ", "отёк", "темные круги", "тёмные круги"],
    "pores": ["пор", "pore", "жирн", "блеск", "oily", "тесік"],
}
# Questions that must go to a human (human in the loop)
MEDICAL_WORDS = ["аллерг", "allerg", "раздраж", "irritat", "жжен", "burn", "сыпь", "rash", "дерматит",
                 "dermatit", "экзем", "eczema", "отёк лица", "swelling", "болит", "pain", "кровь",
                 "беремен", "pregnan", "лекарств", "medicat", "бөртпе", "қышу", "қыши", "зуд", "itch", "жүкті"]
SKIN_WORDS = {  # skin type written in the message itself
    "dry": ["сухая кожа", "сухой кожи", "сухую кожу", "dry skin", "құрғақ тері"],
    "oily": ["жирн", "oily", "майлы"],
    "combination": ["комбинир", "combination", "аралас"],
    "sensitive": ["чувствит", "sensitive", "сезімтал"],
    "normal": ["нормальн", "normal skin", "қалыпты"],
}
SPECIFIC_CATEGORIES = ["eye", "lips", "sunscreen", "mask", "serum", "cleanser"]  # beat the generic "cream"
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
    if any(w in t for w in ["раздраж", "irritat", "жжен", "burn", "сыпь", "rash", "зуд", "itch", "қышу", "қыши",
                            "бөртпе", "күйд"]):
        return "skin irritation"
    if any(w in t for w in MEDICAL_WORDS):
        return "medical condition mentioned"
    return None


def retrieve(text, profile, k=8):
    products = q("SELECT * FROM Products WHERE stock_qty > 0")
    cats = detect(text, CATEGORY_WORDS)
    if any(c in SPECIFIC_CATEGORIES for c in cats):  # "eye cream" is an eye product, not a moisturiser
        cats = [c for c in cats if c != "moisturiser"]
    concerns = set(detect(text, CONCERN_WORDS))
    said_skin = detect(text, SKIN_WORDS)
    skin = said_skin[0] if said_skin else (profile["skin_type"] if profile is not None else None)
    if profile is not None and profile["concerns"]:
        concerns |= set(profile["concerns"].split(","))
    budget = parse_budget(text) or (int(profile["budget_kzt"]) if profile is not None and profile["budget_kzt"] else None)

    def score(p):
        s = 0.0
        if cats:
            s += 4 if p["category"] in cats else -3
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


def display_name(p, lang):
    """Name shown to the customer: Russian title for KZ/RU (as on monamie.kz), English for EN."""
    return f"{p['brand']} {p['title_ru']}" if lang in ("ru", "kz") and p["title_ru"] else p["name"]


# ------------------------------------------------------------------ generation ("G" in RAG)
SYSTEM_PROMPT = """You are Ami, the AI beauty consultant of MonAmie, a perfume and cosmetics retailer in Kazakhstan.
Rules:
- Recommend ONLY products from the CANDIDATE PRODUCTS list. Never invent products, prices or ingredients.
- Recommend 1 to 3 products, explain in one sentence each why they fit the customer's skin type, concerns and budget.
- In the text, name products in **bold** exactly by their display name, with the price; never show product_id numbers.
- Reply in {language} (the language chosen on the website) unless the customer clearly writes in another language.
  Be warm and short (max 120 words).
- You are not a doctor: do not diagnose skin conditions. If the customer describes allergy, irritation, pain or a
  medical condition, say a MonAmie specialist will help and do not recommend products.
- If important information is missing (skin type or what product they need), ask ONE short question and recommend nothing.
- After the answer add a separate line: NEXT: <3 short follow-up questions the customer may want to ask next,
  in the reply language, max 5 words each, separated by |>.
- End with a separate last line exactly in the form: IDS: <comma-separated product_id numbers> (or IDS: none)."""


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
IDS_LINE = r"(^|\n)[ \t*_]*(NEXT\s*:|IDS\b).*$"  # service lines at the end of the answer


def ask_gemini(api_key, model, history, text, candidates, ctx, profile, orders, lang, placeholder=None):
    from google.genai import types
    cand_lines = "\n".join(
        f"- product_id {r.product_id}: display name \"{display_name(r._asdict(), lang)}\" ({r.name}) | {r.category} | "
        f"skin: {r.skin_types} | targets: {r.concerns or '-'} | {r.key_ingredients} | {r.price_kzt} KZT | "
        f"in stock: {r.stock_qty}" for r in candidates.itertuples())
    prof = (f"skin type {profile['skin_type']}, concerns {profile['concerns']}, budget {profile['budget_kzt']} KZT"
            if profile is not None else "no skin profile yet")
    hist = ", ".join(orders["name"].head(5)) if len(orders) else "no previous purchases"
    convo = "\n".join(f"{m['role']}: {m['content']}" for m in history[-6:] if m.get("content"))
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
            cfg = dict(system_instruction=SYSTEM_PROMPT.format(language=LANG_NAME[lang]),
                       temperature=0.4, max_output_tokens=4096)
            if thinking:
                cfg["thinking_config"] = types.ThinkingConfig(**thinking)
            out = ""
            for chunk in client.models.generate_content_stream(model=model, contents=prompt,
                                                               config=types.GenerateContentConfig(**cfg)):
                if chunk.text:
                    out += chunk.text
                    if placeholder is not None:
                        placeholder.markdown(re.sub(IDS_LINE, "", out, flags=re.I | re.S) + " ▌")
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
    nm = re.search(r"NEXT\s*:\s*(.+)", out, flags=re.I)
    nexts = [x.strip(" *_-\"«»") for x in nm.group(1).split("|")] if nm else []
    nexts = [x for x in nexts if x and "IDS" not in x.upper()][:3]
    m = re.search(r"IDS\W*([\d,\s]+|none)\W*$", out, flags=re.I)
    ids = [int(x) for x in re.findall(r"\d+", m.group(1))] if m else []
    answer = re.sub(IDS_LINE, "", out, flags=re.I | re.S).strip()
    answer = re.sub(r"\(?product[_ ]id\s*\d+\)?\s*[:\-–—]?\s*", "", answer, flags=re.I)  # hide internal IDs
    valid = set(candidates["product_id"].astype(int))
    ids = [i for i in ids if i in valid]
    if not ids:  # no ID line: find the candidate products the answer names
        low = answer.lower()
        ids = [int(r.product_id) for r in candidates.itertuples()
               if r.name.lower() in low or display_name(r._asdict(), lang).lower() in low]
    return answer, ids[:3], nexts


def rule_based_answer(candidates, ctx, lang):
    """Fallback when no API key: template answer from the retrieved products."""
    if not ctx["skin"] and not ctx["concerns"] and not ctx["categories"]:
        return tr("rb_ask", lang), [], tr("suggest", lang)
    top = candidates.head(3)
    lines = [tr("rb_intro", lang, n=len(top))]
    for r in top.itertuples():
        skins = ", ".join(skin_label(s, lang) for s in r.skin_types.split(","))
        lines.append(f"• **{display_name(r._asdict(), lang)}** — {kzt(r.price_kzt)}. "
                     f"{tr('rb_for', lang)}: {skins}. {r.key_ingredients}.")
    lines.append(tr("rb_outro", lang))
    return "\n\n".join(lines), list(top["product_id"].astype(int)), tr("follow", lang)


# ------------------------------------------------------------------ top bar: wordmark + language
def set_lang(code):
    st.session_state.lang = code


top_l, top_r = st.columns([5, 1.3], vertical_alignment="center")
with top_r, st.container(key="langbar", horizontal=True, gap="small"):
    for code, label in LANGS.items():
        st.button(label, key=f"lang_{code}", on_click=set_lang, args=(code,),
                  type="primary" if st.session_state.lang == code else "secondary")
lang = st.session_state.lang
top_l.markdown('<div class="ma-word">MON AMIE<small>Smart beauty advisor · prototype</small></div>',
               unsafe_allow_html=True)

# ------------------------------------------------------------------ sidebar: login + AI settings
customers = q("SELECT c.customer_id, c.name, c.city, s.skin_type FROM Customers c "
              "LEFT JOIN SkinProfiles s USING(customer_id) ORDER BY c.customer_id")
labels = {r.customer_id: f"{r.name} · {r.city} · "
          + (f"{skin_label(r.skin_type, lang)}" if r.skin_type else tr("no_profile_short", lang))
          for r in customers.itertuples()}
PAGES = {"chat": ":material/auto_awesome:", "profile": ":material/face_retouching_natural:",
         "operator": ":material/support_agent:", "dashboard": ":material/insights:", "sql": ":material/database:"}

with st.sidebar:
    st.markdown('<div class="ma-word" style="font-size:1.6rem">MON AMIE<small>Smart beauty advisor</small></div>',
                unsafe_allow_html=True)
    st.write("")
    page = st.radio("Page", list(PAGES), format_func=lambda p: f"{PAGES[p]} {tr('nav_' + p, lang)}",
                    label_visibility="collapsed")
    st.divider()
    cid = st.selectbox(f":material/person: {tr('logged_in', lang)}", list(labels.keys()), format_func=lambda i: labels[i],
                       index=0, help=tr("login_help", lang))
    st.divider()
    key_default = os.environ.get("GEMINI_API_KEY", "")
    try:
        key_default = key_default or st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        pass
    with st.expander(tr("ai_settings", lang), icon=":material/tune:", expanded=not key_default):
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
        if st.session_state.get("ai_debug"):
            st.caption("Diagnostics:")
            for line in st.session_state.ai_debug:
                st.caption("· " + line)
    status = (":green[●] " + tr("ai_mode_on", lang)) if api_key else (":orange[●] " + tr("ai_mode_off", lang))
    st.caption(f"AI: **{status}**")
    if st.session_state.get("ai_used"):
        st.caption(f"Last answer: **{st.session_state.ai_used}**"
                   + (f" · {st.session_state.ai_seconds} s" if st.session_state.get("ai_seconds") else ""))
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


def photo_url(pid, remote):
    """Local copy from static/products (after download_images.py) if it exists, else the monamie.kz photo."""
    ext = os.path.splitext(remote)[1] or ".jpg"
    if os.path.exists(os.path.join(HERE, "static", "products", f"{pid}{ext}")):
        return f"{STATIC}products/{pid}{ext}"
    return remote


def product_cards(msg_i, pids):
    cols = st.columns(3, gap="small")
    for col, pid in zip(cols, pids):
        p = q("SELECT * FROM Products WHERE product_id = ?", (pid,)).iloc[0]
        in_cart = any(x["product_id"] == pid for x in st.session_state.cart)
        bought = pid in st.session_state.get("bought", [])
        stock_n = int(p["stock_qty"])
        label = (tr("bought", lang) if bought else tr("in_cart", lang) if in_cart
                 else tr("out_stock", lang) if stock_n <= 0 else tr("add_cart", lang))
        title = p["title_ru"] if lang in ("ru", "kz") else p["name"][len(p["brand"]) + 1:]
        sub = p["name"][len(p["brand"]) + 1:] if lang in ("ru", "kz") else ""
        old = int(p["old_price_kzt"]) if pd.notna(p["old_price_kzt"]) else None
        badge = f'<span class="pc-badge">−{round(100 * (1 - int(p["price_kzt"]) / old))}%</span>' if old else ""
        stock = (tr("out_stock", lang) if stock_n <= 0 else tr("left", lang, n=stock_n) if stock_n <= 5
                 else tr("in_stock", lang))
        img = f"url('{photo_url(pid, p['image_url'])}'), " if p["image_url"] else ""
        with col:
            with st.container(key=f"pc_{msg_i}_{pid}"):
                st.markdown(
                    f'<div class="pc-img" style="background-image:{img}linear-gradient(150deg,#F4ECF8,#FFF3EC)">'
                    f'{badge}<span class="pc-heart">♡</span></div>'
                    f'<div class="pc-brand">{html.escape(p["brand"])}</div>'
                    f'<div class="pc-title">{html.escape(title)}</div>'
                    f'<div class="pc-sub">{html.escape(sub)}</div>'
                    f'<div class="pc-price">{kzt(p["price_kzt"])}{f"<s>{kzt(old)}</s>" if old else ""}</div>'
                    f'<div class="pc-stock{" low" if stock_n <= 5 else ""}">{stock}</div>',
                    unsafe_allow_html=True)
                add = st.button(label, key=f"add_{msg_i}_{pid}", disabled=in_cart or bought or stock_n <= 0,
                                type="primary" if label == tr("add_cart", lang) else "secondary", width="stretch")
        if add:
            st.session_state.cart.append(dict(product_id=pid, name=display_name(p, lang), price_kzt=int(p["price_kzt"])))
            run("UPDATE Recommendations SET added_to_cart = 1 WHERE session_id = ? AND product_id = ?",
                (st.session_state.session_id, pid))
            st.rerun()


def use_suggestion(key):
    choice = st.session_state.get(key)
    if choice:
        ensure_session()
        st.session_state.messages.append({"role": "user", "content": choice, "time": clock()})


# ================================================================== PAGE 1: chat with Ami
if page == "chat":
    hero()
    left, right = st.columns([2.35, 1], gap="large")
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
            n = len(st.session_state.cart)
            st.markdown(f'<div class="ma-side-title">{tr("cart", lang)} {chips([str(n)]) if n else ""}</div>',
                        unsafe_allow_html=True)
            if st.session_state.cart:
                st.markdown("".join(f'<div class="ma-item"><span>{html.escape(it["name"])}</span><b>{kzt(it["price_kzt"])}</b></div>'
                                    for it in st.session_state.cart), unsafe_allow_html=True)
                total = sum(it["price_kzt"] for it in st.session_state.cart)
                if st.button(tr("checkout", lang, total=kzt(total)), type="primary", width="stretch"):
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
                    st.toast(tr("order_placed", lang, oid=oid), icon=":material/check_circle:")
                    st.rerun()
            else:
                st.caption(tr("empty_cart", lang))
        if st.session_state.session_id:
            st.caption(tr("rate", lang))
            rating = st.feedback("stars", key=f"rate_{st.session_state.session_id}")
            if rating is not None:
                run("UPDATE ChatSessions SET rating = ? WHERE session_id = ?", (rating + 1, st.session_state.session_id))
                st.caption(tr("thanks_rate", lang))
        if st.button(tr("new_chat", lang), width="stretch"):
            st.session_state.update(messages=[], session_id=None, cart=[], bought=[], handed_off=False)
            st.rerun()

    with left, st.container(key="chatpanel"):
        st.markdown(f'<div class="ma-chathead"><img src="{STATIC}ami_avatar.png" alt="Ami">'
                    f'<div><b>{tr("ami", lang)}</b><span><i class="ma-dot"></i>{tr("chat_role", lang)}</span></div></div>',
                    unsafe_allow_html=True)
        if not st.session_state.messages:  # greeting is re-rendered in the chosen language
            st.session_state.messages.append({"role": "assistant", "greet": True, "products": [], "time": clock()})

        for i, m in enumerate(st.session_state.messages):
            is_ai = m["role"] == "assistant"
            with st.chat_message(m["role"], avatar=AVATAR if is_ai else None):
                if m.get("greet"):
                    st.markdown(tr("greet_profile" if profile is not None else "greet_noprofile", lang,
                                   name=cust["name"].split()[0]))
                elif m.get("handoff"):
                    st.markdown(tr("handoff_msg", lang))
                else:
                    st.markdown(m["content"])
                st.caption(m.get("time", ""))
            if m.get("products"):
                product_cards(i, m["products"])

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
                st.session_state.messages.append({"role": "assistant", "handoff": True, "content": "",
                                                  "products": [], "time": clock()})
            else:
                candidates, ctx = retrieve(text, profile)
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
                        answer, ids, nexts = rule_based_answer(candidates, ctx, lang)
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
        else:  # quick replies under Ami's last answer, like Sephora's AI Beauty Chat
            last = st.session_state.messages[-1]
            opts = tr("suggest", lang) if last.get("greet") else last.get("next", [])
            if last["role"] == "assistant" and opts:
                key = f"suggest_{len(st.session_state.messages)}"
                st.pills("suggestions", opts, key=key, on_change=use_suggestion, args=(key,),
                         label_visibility="collapsed")

        text = st.chat_input(tr("placeholder", lang), disabled=st.session_state.handed_off)
        st.markdown(f'<div class="ma-disclaimer">{tr("disclaimer", lang)}</div>', unsafe_allow_html=True)
        if text:
            ensure_session()
            st.session_state.messages.append({"role": "user", "content": text, "time": clock()})
            st.rerun()

# ================================================================== PAGE 2: skin profile
elif page == "profile":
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
                if profile is not None:
                    run("UPDATE SkinProfiles SET skin_type=?, concerns=?, budget_kzt=?, consent_date=? WHERE customer_id=?",
                        (skin, ",".join(conc), budget, datetime.now().strftime("%Y-%m-%d"), cid))
                else:
                    run("INSERT INTO SkinProfiles (customer_id, skin_type, concerns, budget_kzt, consent_date) VALUES (?,?,?,?,?)",
                        (cid, skin, ",".join(conc), budget, datetime.now().strftime("%Y-%m-%d")))
                st.success(tr("f_saved", lang))
    if profile is not None and st.button(tr("f_delete", lang)):
        run("DELETE FROM SkinProfiles WHERE customer_id = ?", (cid,))
        st.rerun()
    st.subheader(tr("orders_hist", lang))
    st.dataframe(orders, hide_index=True, width="stretch")

# ================================================================== PAGE 3: operator queue
elif page == "operator":
    page_head(tr("nav_operator", lang), tr("op_sub", lang))
    hq = q("SELECT h.created_at, h.reason, h.summary, h.operator, c.name AS customer, c.phone "
           "FROM Handoffs h JOIN ChatSessions s USING(session_id) JOIN Customers c USING(customer_id) "
           "ORDER BY h.created_at DESC")
    waiting = hq[hq.operator == "waiting"]
    st.metric(tr("op_waiting", lang), len(waiting), border=True)
    st.dataframe(hq, hide_index=True, width="stretch")

# ================================================================== PAGE 4: dashboard
elif page == "dashboard":
    page_head(tr("nav_dashboard", lang), tr("dash_sub", lang))
    st.caption(tr("dash_note", lang))
    s = q("SELECT * FROM ChatSessions")
    o = q("SELECT * FROM Orders WHERE status <> 'cancelled'")
    rep = q("SELECT COUNT(*) n, SUM(k>=2) r FROM (SELECT customer_id, COUNT(*) k FROM Orders "
            "WHERE status <> 'cancelled' GROUP BY customer_id)").iloc[0]
    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric(tr("k_cons", lang), border=True, value=f"{len(s)}")
    k2.metric(tr("k_conv", lang), border=True, value=f"{100 * s.purchased.mean():.1f}%")
    k3.metric(tr("k_hand", lang), border=True, value=f"{100 * (s.answered_by == 'operator').mean():.1f}%")
    k4.metric(tr("k_rate", lang), border=True, value=f"{s.rating.mean():.2f} / 5")
    k5.metric(tr("k_rep", lang), border=True, value=f"{100 * rep.r / rep.n:.1f}%")
    k6.metric(tr("k_online", lang), border=True, value=f"{100 * o[o.channel != 'store'].total_kzt.sum() / o.total_kzt.sum():.1f}%")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader(tr("c_rev", lang))
        st.bar_chart(o.groupby("channel").total_kzt.sum(), horizontal=True, color=ACCENT)
        st.subheader(tr("c_hours", lang))
        hours = pd.to_datetime(s.started_at).dt.hour.value_counts().reindex(range(24), fill_value=0)
        st.bar_chart(hours, color=ACCENT)
        late = hours.loc[20:23].sum() + hours.loc[0:6].sum()
        st.caption(tr("c_late", lang, p=f"{100 * late / hours.sum():.0f}"))
    with c2:
        st.subheader(tr("c_conc", lang))
        prof = q("SELECT concerns FROM SkinProfiles")
        counts = prof.concerns.str.split(",").explode().value_counts()
        counts.index = [concern_label(c, lang) for c in counts.index]
        st.bar_chart(counts, horizontal=True, color=ACCENT)
        st.subheader(tr("c_conv", lang))
        st.bar_chart(s.groupby("answered_by").purchased.mean() * 100, color=ACCENT)
    st.info(tr("decisions", lang))

# ================================================================== PAGE 5: SQL
else:
    page_head(tr("nav_sql", lang), tr("sql_sub", lang))
    blocks = re.split(r"\n(?=-- Q\d+:)", open(SQL_PATH, encoding="utf-8").read())[1:]
    for b in blocks:
        title = b.splitlines()[0].replace("-- ", "")
        sql = "\n".join(b.splitlines()[1:]).strip()
        with st.expander(title):
            st.code(sql, language="sql")
            st.dataframe(q(sql), hide_index=True, width="stretch")
    st.subheader(tr("sql_own", lang))
    custom = st.text_area("SQL", "SELECT brand, title_ru, price_kzt, old_price_kzt, stock_qty FROM Products "
                                 "ORDER BY price_kzt DESC LIMIT 10;")
    if st.button(tr("sql_run", lang)):
        if not custom.strip().lower().startswith("select"):
            st.error(tr("sql_only", lang))
        else:
            try:
                st.dataframe(q(custom), hide_index=True, width="stretch")
            except Exception as e:
                st.error(str(e))
