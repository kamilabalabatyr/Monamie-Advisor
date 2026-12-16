"""AI beauty consultant Ami: safety gate, catalogue retrieval and Gemini generation (RAG)."""
import re
import time

import streamlit as st

from core import kzt, q
from i18n import LANG_NAME, skin_label, tr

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
# Products that are NOT in the catalogue (it has only skincare): Ami says so instead of guessing
OUT_OF_SCOPE_WORDS = ["консилер", "тональн", "тоналк", "пудр", "румян", "тушь", "тени для", "подводк",
                      "карандаш для", "хайлайтер", "бронзер", "помад", "блеск для губ", "лак для ногт",
                      "парфюм", "духи", "туалетная вода", "шампун", "для волос",
                      "concealer", "foundation", "mascara", "eyeshadow", "eye shadow", "eyeliner", "blush",
                      "bronzer", "highlighter", "lipstick", "lip gloss", "nail polish", "perfume", "eau de",
                      "shampoo", "hair",
                      "тональды", "далап", "далаб", "иіссу", "сусабын", "шашқа"]
IN_SCOPE_EXCEPTIONS = ["снят", "демакияж", "remov", "гигиен"]  # make-up remover, lip balm: we have these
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


def out_of_scope(text):
    """True when the customer asks for make-up, perfume or hair products, which the catalogue does not have."""
    t = text.lower()
    if any(w in t for w in IN_SCOPE_EXCEPTIONS):
        return False
    return any(w in t for w in OUT_OF_SCOPE_WORDS)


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
- The chat has already started with your greeting. NEVER greet again: no "Hello", "Hi", "Привет", "Здравствуйте",
  "Сәлем". Start directly with the answer.
- Recommend ONLY products from the CANDIDATE PRODUCTS list. Never invent products, prices or ingredients.
- When the customer asks for products, recommend 1 to 3 and explain in one sentence each why they fit the customer's
  skin type, concerns and budget.
- When the customer asks a follow-up about products you already recommended (how to use, texture, make-up, ingredients,
  how it works), just answer the question about THOSE products, recommend nothing new and end with IDS: none.
  In a follow-up do NOT repeat the full product name or the price: say "this cream", "it", "этот крем", "он",
  "бұл крем" (or a short name like "крем SATI TALANA" if several products were shown).
- When you recommend a product for the first time, name it in **bold** exactly by its display name; write prices like
  "9 630 ₸" (never "KZT");
  never show product_id numbers.
- Reply in {language} (the language chosen on the website) unless the customer clearly writes in another language.
  Be warm and short (max 120 words).
- You are not a doctor: do not diagnose skin conditions. If the customer describes allergy, irritation, pain or a
  medical condition, say a MonAmie specialist will help and do not recommend products.
- If important information is missing (skin type or what product they need), ask ONE short question and recommend nothing.
- After the answer add a separate line: NEXT: <3 short follow-up questions the customer may want to ask next,
  in the reply language, max 5 words each, separated by |>.
- End with a separate last line exactly in the form: IDS: <comma-separated product_id numbers> (or IDS: none)."""


GREETING = re.compile(r"^\s*(привет|здравствуйте|добрый\s+(день|вечер)|сәлем(етсіз\s+бе)?|hello|hi|hey)"
                      r"(\s*,?\s*[А-ЯA-ZӘІҢҒҮҰҚӨҺ][\w-]*)?\s*[!.,]+\s*", re.I)


def strip_greeting(text):
    """Ami greets once at the start of the chat; drop a greeting the model still adds to later answers."""
    out = GREETING.sub("", text, count=1)
    return out[:1].upper() + out[1:] if out else text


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
        f"skin: {r.skin_types} | targets: {r.concerns or '-'} | {r.key_ingredients} | {kzt(r.price_kzt)} | "
        f"in stock: {r.stock_qty}" for r in candidates.itertuples())
    prof = (f"skin type {profile['skin_type']}, concerns {profile['concerns']}, budget {kzt(profile['budget_kzt'])}"
            if profile is not None else "no skin profile yet")
    hist = ", ".join(orders["name"].head(5)) if len(orders) else "no previous purchases"
    convo = "\n".join(f"{m['role']}: {m['content']}" for m in history[-6:] if m.get("content"))
    shown = [i for m in history if m.get("role") == "assistant" for i in (m.get("products") or [])][-3:]
    shown_names = ", ".join(display_name(r._asdict(), lang) for r in candidates.itertuples()
                            if int(r.product_id) in shown) or "none"
    prompt = (f"CUSTOMER PROFILE: {prof}\nPREVIOUS PURCHASES: {hist}\nDETECTED: {ctx}\n\n"
              f"CANDIDATE PRODUCTS:\n{cand_lines}\n\nALREADY RECOMMENDED IN THIS CHAT: {shown_names}\n\n"
              f"CONVERSATION SO FAR:\n{convo}\n\nCUSTOMER: {text}")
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
                        placeholder.markdown(strip_greeting(re.sub(IDS_LINE, "", out, flags=re.I | re.S)) + " ▌")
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
    answer = strip_greeting(answer)
    valid = set(candidates["product_id"].astype(int))
    ids = [i for i in ids if i in valid]
    said_none = bool(m and m.group(1).strip().lower() == "none")
    if not ids and not said_none:  # no ID line at all: find the candidate products the answer names
        low = answer.lower()
        ids = [int(r.product_id) for r in candidates.itertuples()
               if r.name.lower() in low or display_name(r._asdict(), lang).lower() in low]
    return answer, ids[:3], nexts


# ------------------------------------------------------------------ follow-up questions without a key
FOLLOW_WORDS = {
    "apply": ["apply", "how to use", "how do i use", "how should i use", "наносить", "нанести", "наношу",
              "использовать", "применять", "пользоваться", "жағу", "жағамын", "қолдану", "қолданамын"],
    "cheaper": ["cheaper", "less expensive", "дешевле", "подешевле", "бюджетн", "арзан"],
    "pair": ["pair", "goes with", "combine", "в пару", "сочета", "вместе с", "жұб", "бірге"],
}
NEXT_STEP = {"cleanser": ["serum", "moisturiser"], "serum": ["moisturiser", "sunscreen"],
             "moisturiser": ["serum", "sunscreen"], "sunscreen": ["cleanser", "moisturiser"],
             "mask": ["serum", "moisturiser"], "eye": ["serum", "moisturiser"], "lips": ["moisturiser", "sunscreen"]}
HOW_TO = {
    "cleanser": {"en": "morning and evening on damp skin, massage for 30–60 seconds, rinse with warm water.",
                 "ru": "утром и вечером на влажную кожу, помассируйте 30–60 секунд и смойте тёплой водой.",
                 "kz": "таңертең және кешке дымқыл теріге жағып, 30–60 секунд уқалап, жылы сумен шайыңыз."},
    "serum": {"en": "after cleansing, 2–3 drops on dry skin, pat in gently; then your cream.",
              "ru": "после очищения 2–3 капли на сухую кожу, распределите похлопывающими движениями, затем крем.",
              "kz": "тазартқаннан кейін құрғақ теріге 2–3 тамшы, ақырын қағып сіңіріңіз, содан соң крем."},
    "moisturiser": {"en": "a pea-sized amount after serum, morning and evening, along the massage lines.",
                    "ru": "небольшое количество (с горошину) после сыворотки, утром и вечером, по массажным линиям.",
                    "kz": "сарысудан кейін бұршақтай мөлшерде, таңертең және кешке, массаж сызықтары бойымен."},
    "sunscreen": {"en": "the last morning step, 15 minutes before going out; reapply every 2–3 hours outdoors.",
                  "ru": "последним шагом утром, за 15 минут до выхода; на улице обновляйте каждые 2–3 часа.",
                  "kz": "таңғы соңғы қадам, сыртқа шығудан 15 минут бұрын; далада әр 2–3 сағат сайын жаңартыңыз."},
    "mask": {"en": "1–2 times a week on clean skin for 10–15 minutes, then rinse or pat in the rest.",
             "ru": "1–2 раза в неделю на чистую кожу на 10–15 минут, затем смойте или вбейте остатки.",
             "kz": "аптасына 1–2 рет таза теріге 10–15 минутқа, содан соң шайыңыз немесе қалғанын сіңіріңіз."},
    "eye": {"en": "a tiny amount with the ring finger, tap along the bone around the eye, morning and evening.",
            "ru": "совсем немного безымянным пальцем, вбивайте по косточке вокруг глаза, утром и вечером.",
            "kz": "аз ғана мөлшерді аты жоқ саусақпен көз айналасындағы сүйек бойымен қағып жағыңыз, таңертең және кешке."},
    "lips": {"en": "as often as needed during the day and a thicker layer before sleep.",
             "ru": "в течение дня по необходимости и более плотным слоем перед сном.",
             "kz": "күні бойы қажетінше және ұйықтар алдында қалыңырақ қабатпен."},
}
FOLLOW_TEXT = {
    "apply": {"en": "How to use them:", "ru": "Как пользоваться:", "kz": "Қалай қолдану керек:"},
    "cheaper": {"en": "More affordable options:", "ru": "Варианты подешевле:", "kz": "Арзанырақ нұсқалар:"},
    "pair": {"en": "These go well with your picks:", "ru": "Хорошо дополнят ваш выбор:",
             "kz": "Таңдауыңызды жақсы толықтырады:"},
    "none": {"en": "These are already the most affordable options for your skin.",
             "ru": "Это уже самые доступные варианты для вашей кожи.",
             "kz": "Бұл сіздің теріңізге ең қолжетімді нұсқалар."},
}


def _product_line(r, lang):
    skins = ", ".join(skin_label(s, lang) for s in str(r["skin_types"]).split(","))
    line = f"• **{display_name(r, lang)}** — {kzt(r['price_kzt'])}. {tr('rb_for', lang)}: {skins}."
    if r["key_ingredients"] and r["key_ingredients"] != "see product page":
        line += f" {r['key_ingredients']}."
    return line


def _rank(df, skin):
    df = df.copy()
    df["fit"] = df["skin_types"].apply(lambda s: 2 if skin and skin in s else (1 if s == "all" else 0))
    return df.sort_values(["fit", "price_kzt"], ascending=[False, True])


def follow_up_answer(text, last_ids, ctx, lang):
    """Answers the follow-up chips (apply / cheaper / pair) about the products Ami just showed."""
    intent = next((k for k in ("apply", "cheaper", "pair") if any(w in text.lower() for w in FOLLOW_WORDS[k])), None)
    if not intent or not last_ids:
        return None
    marks = ",".join("?" * len(last_ids))
    last = q(f"SELECT * FROM Products WHERE product_id IN ({marks})", tuple(int(i) for i in last_ids))
    if last.empty:
        return None
    skin = ctx.get("skin")
    last_skins = [x for v in last["skin_types"] for x in str(v).split(",") if x != "all"]
    if last_skins and not any(skin and skin in str(v) for v in last["skin_types"]):
        skin = max(set(last_skins), key=last_skins.count)  # keep the skin type the customer just asked about
    lines = [FOLLOW_TEXT[intent][lang]]
    if intent == "apply":
        for cat, grp in last.groupby("category", sort=False):
            names = ", ".join(display_name(r, lang) for r in grp.to_dict("records"))
            lines.append(f"• **{names}** — {HOW_TO[cat][lang]}")
        lines.append(tr("rb_outro", lang))
        return "\n\n".join(lines), [], tr("follow", lang)
    stock = q(f"SELECT * FROM Products WHERE stock_qty > 0 AND product_id NOT IN ({marks})",
              tuple(int(i) for i in last_ids))
    if intent == "cheaper":
        cat = last.iloc[0]["category"]
        pool = stock[(stock.category == cat) & (stock.price_kzt < last[last.category == cat].price_kzt.max())]
        pool = _rank(pool, skin)
        pool = pool[pool.fit > 0] if (pool.fit > 0).any() else pool
        top = pool.head(3)
        if top.empty:
            return FOLLOW_TEXT["none"][lang], [], tr("follow", lang)
    else:
        cats = NEXT_STEP.get(last.iloc[0]["category"], ["moisturiser"])
        top = _rank(stock[stock.category.isin(cats)], skin).groupby("category").head(1).head(2)
    lines += [_product_line(r, lang) for r in top.to_dict("records")]
    lines.append(tr("rb_outro", lang))
    return "\n\n".join(lines), list(top["product_id"].astype(int)), tr("follow", lang)


def rule_based_answer(candidates, ctx, lang, text="", last_ids=()):
    """Fallback when no API key: template answer from the retrieved products."""
    follow = follow_up_answer(text, last_ids, ctx, lang) if text else None
    if follow:
        return follow
    if not ctx["skin"] and not ctx["concerns"] and not ctx["categories"]:
        return tr("rb_ask", lang), [], tr("suggest", lang)
    top = candidates.head(3)
    lines = [tr("rb_intro", lang, n=len(top))]
    lines += [_product_line(r, lang) for r in top.to_dict("records")]
    lines.append(tr("rb_outro", lang))
    return "\n\n".join(lines), list(top["product_id"].astype(int)), tr("follow", lang)
