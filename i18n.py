"""Interface texts in Kazakh, Russian and English (KZ / RU / EN switcher)."""

LANGS = {"kz": "KZ", "ru": "RU", "en": "EN"}
LANG_NAME = {"kz": "Kazakh", "ru": "Russian", "en": "English"}

T = {
    # ---------------------------------------------------------------- navigation
    "nav_chat": {"kz": "Ами-кеңесші", "ru": "Ами-консультант", "en": "Ami advisor"},
    "nav_profile": {"kz": "Тері профилім", "ru": "Мой профиль кожи", "en": "My skin profile"},
    "nav_operator": {"kz": "Оператор кезегі", "ru": "Очередь операторов", "en": "Operator queue"},
    "nav_dashboard": {"kz": "Менеджер панелі", "ru": "Панель менеджера", "en": "Manager dashboard"},
    "nav_sql": {"kz": "SQL сұраулары", "ru": "SQL-запросы", "en": "SQL queries"},
    "logged_in": {"kz": "Кім ретінде кірдіңіз", "ru": "Вы вошли как", "en": "Logged in as"},
    "login_help": {"kz": "Демо-кіру: чат клиентті таниды.", "ru": "Демо-вход: чат узнаёт клиента.",
                   "en": "Demo login: the chat recognises the logged-in customer."},
    "no_profile_short": {"kz": "профиль жоқ", "ru": "нет профиля", "en": "no profile"},
    "ai_settings": {"kz": "ЖИ баптаулары", "ru": "Настройки ИИ", "en": "AI settings"},
    "ai_mode_on": {"kz": "Gemini + каталогтан іздеу", "ru": "Gemini + поиск по каталогу",
                   "en": "Gemini + catalogue retrieval"},
    "ai_mode_off": {"kz": "Ережелік режим (кілт жоқ)", "ru": "Режим по правилам (нет ключа)",
                    "en": "Rule-based mode (no key)"},

    # ---------------------------------------------------------------- hero banner
    "hero_kicker": {"kz": "MonAmie · AI beauty-кеңесші", "ru": "MonAmie · AI beauty-консультант",
                    "en": "MonAmie · AI beauty advisor"},
    "hero_title": {"kz": "Сәлем! Мен Ами", "ru": "Привет! Я Ами", "en": "Hi! I'm Ami"},
    "hero_sub": {"kz": "Теріңізге сай күтімді MonAmie каталогынан тәулік бойы таңдап беремін.",
                 "ru": "Подберу уход под вашу кожу из каталога MonAmie — круглосуточно.",
                 "en": "I pick skincare for your skin from the MonAmie catalogue, day and night."},
    "hero_b1": {"kz": "24/7 онлайн", "ru": "24/7 онлайн", "en": "24/7 online"},
    "hero_b2": {"kz": "{n} нақты тауар", "ru": "{n} реальных товаров", "en": "{n} real products"},
    "hero_b3": {"kz": "Қажет болса — маман", "ru": "Специалист, если нужно", "en": "A specialist when needed"},

    # ---------------------------------------------------------------- chat
    "ami": {"kz": "Ами", "ru": "Ами", "en": "Ami"},
    "chat_role": {"kz": "AI beauty-кеңесші · онлайн", "ru": "AI beauty-консультант · онлайн",
                  "en": "AI beauty advisor · online"},
    "greet_profile": {
        "kz": "Сәлеметсіз бе, {name}! Мен Ами, MonAmie кеңесшісімін. Тері профиліңіз бен бұрынғы сатып алуларыңызды көріп тұрмын — не іздеп жүрсіз?",
        "ru": "Здравствуйте, {name}! Я Ами, консультант MonAmie. Вижу ваш профиль кожи и прошлые покупки — что ищете сегодня?",
        "en": "Hello, {name}! I'm Ami, MonAmie's beauty advisor. I can see your skin profile and past purchases — what are you looking for today?"},
    "greet_noprofile": {
        "kz": "Сәлеметсіз бе, {name}! Мен Ами, MonAmie кеңесшісімін. Теріңіз туралы айтыңыз — каталогтан лайықты күтім табамын.",
        "ru": "Здравствуйте, {name}! Я Ами, консультант MonAmie. Расскажите о своей коже — подберу уход из нашего каталога.",
        "en": "Hello, {name}! I'm Ami, MonAmie's beauty advisor. Tell me about your skin and I'll find the right care in our catalogue."},
    "suggest": {
        "kz": ["Қысқа ылғалдандыратын крем", "Безеуге қарсы сарысу", "Пигментацияға SPF", "Көз айналасына күтім"],
        "ru": ["Увлажняющий крем на зиму", "Сыворотка от акне", "SPF от пигментации", "Уход для кожи вокруг глаз"],
        "en": ["Moisturiser for winter", "Serum for acne", "SPF for dark spots", "Eye care"]},
    "follow": {
        "kz": ["Арзанырақ нұсқа бар ма?", "Қалай дұрыс жағу керек?", "Жұбына не қосуға болады?"],
        "ru": ["Есть вариант дешевле?", "Как правильно наносить?", "Что добавить в пару?"],
        "en": ["Anything cheaper?", "How should I apply it?", "What pairs well with it?"]},
    "tab_title": {"kz": "MonAmie — Ами, AI beauty-кеңесші", "ru": "MonAmie — Ами, AI beauty-консультант",
                  "en": "MonAmie — Ami, AI beauty advisor"},
    "placeholder": {"kz": "Ами-ге жазыңыз… мысалы: құрғақ теріге 15 000 ₸ дейін крем",
                    "ru": "Напишите Ами… например: крем для сухой кожи до 15 000 ₸",
                    "en": "Message Ami… e.g. a cream for dry skin under 15,000 ₸"},
    "thinking": {"kz": "Ами каталогтан таңдап жатыр", "ru": "Ами подбирает из каталога",
                 "en": "Ami is searching the catalogue"},
    "disclaimer": {"kz": "Ами — жасанды интеллект, қателесуі мүмкін және диагноз қоймайды. Аллергия немесе тітіркену болса, маман көмектеседі.",
                   "ru": "Ами — искусственный интеллект: может ошибаться и не ставит диагнозов. При аллергии или раздражении подключится специалист.",
                   "en": "Ami is an AI: it can make mistakes and does not diagnose. For allergies or irritation a specialist will join."},
    "handoff_msg": {"kz": "Бұл маманға арналған сұрақ — мен диагноз қоймаймын. Чатты қысқаша сипаттамасымен MonAmie операторына беремін, қайталаудың қажеті жоқ. Әдетте бірнеше минутта жауап береді.",
                    "ru": "Это вопрос для специалиста — я не ставлю диагнозов. Передаю чат оператору MonAmie вместе с кратким описанием, чтобы вам не пришлось повторять. Обычно отвечают в течение пары минут.",
                    "en": "This is a question for a specialist — I don't diagnose. I'm passing the chat to a MonAmie operator with a short summary, so you won't have to repeat yourself. They usually reply within a few minutes."},
    "handed_info": {"kz": "Чат енді MonAmie операторында. Ами жауап беруді тоқтатты.",
                    "ru": "Чат передан оператору MonAmie. Ами больше не отвечает в этом чате.",
                    "en": "This chat is now with a MonAmie operator. Ami has stopped answering."},
    "rb_ask": {"kz": "Теріңіздің түрі қандай (құрғақ, майлы, аралас, қалыпты, сезімтал) және қандай құрал іздеп жүрсіз?",
               "ru": "Подскажите, какой у вас тип кожи (сухая, жирная, комбинированная, нормальная, чувствительная) и какое средство вы ищете?",
               "en": "What is your skin type (dry, oily, combination, normal, sensitive) and what product are you looking for?"},
    "rb_intro": {"kz": "MonAmie каталогынан {n} құрал таңдадым:", "ru": "Подобрала для вас {n} средства из каталога MonAmie:",
                 "en": "I picked {n} products from the MonAmie catalogue for you:"},
    "rb_for": {"kz": "Тері түрі", "ru": "Для кожи", "en": "For skin"},
    "rb_outro": {"kz": "Тітіркену пайда болса, жазыңыз — маманды қосамын.",
                 "ru": "Если появится раздражение, напишите — подключу специалиста.",
                 "en": "If you notice any irritation, tell me and I'll bring in a specialist."},

    # ---------------------------------------------------------------- product cards
    "add_cart": {"kz": "Себетке", "ru": "В корзину", "en": "Add to bag"},
    "in_cart": {"kz": "✓ Себетте", "ru": "✓ В корзине", "en": "✓ In bag"},
    "bought": {"kz": "✓ Сатып алынды", "ru": "✓ Куплено", "en": "✓ Bought"},
    "out_stock": {"kz": "Жоқ", "ru": "Нет в наличии", "en": "Out of stock"},
    "left": {"kz": "{n} дана қалды", "ru": "осталось {n} шт.", "en": "only {n} left"},
    "in_stock": {"kz": "қоймада бар", "ru": "в наличии", "en": "in stock"},

    # ---------------------------------------------------------------- right column
    "skin_profile": {"kz": "Тері профилі", "ru": "Профиль кожи", "en": "Skin profile"},
    "skin": {"kz": "тері", "ru": "кожа", "en": "skin"},
    "budget": {"kz": "бюджет ≤", "ru": "бюджет ≤", "en": "budget ≤"},
    "no_profile_warn": {"kz": "Профиль әлі жоқ — дәлірек кеңес үшін «Тері профилім» бетін толтырыңыз.",
                        "ru": "Профиля пока нет — заполните «Мой профиль кожи», чтобы советы были точнее.",
                        "en": "No skin profile yet — fill in “My skin profile” for better advice."},
    "recent": {"kz": "Соңғы сатып алулар", "ru": "Последние покупки", "en": "Recent purchases"},
    "no_purchases": {"kz": "Әзірге сатып алу жоқ", "ru": "Покупок пока нет", "en": "No purchases yet"},
    "cart": {"kz": "Себет", "ru": "Корзина", "en": "Bag"},
    "empty_cart": {"kz": "Бос — чаттан тауар қосыңыз", "ru": "Пусто — добавьте товары из чата",
                   "en": "Empty — add products from the chat"},
    "checkout": {"kz": "Рәсімдеу · {total}", "ru": "Оформить · {total}", "en": "Checkout · {total}"},
    "order_placed": {"kz": "№{oid} тапсырыс рәсімделді — кеңес сатылымға айналды",
                     "ru": "Заказ №{oid} оформлен — совет превратился в продажу",
                     "en": "Order #{oid} placed — advice turned into a sale"},
    "rate": {"kz": "Консультацияны бағалаңыз", "ru": "Оцените консультацию", "en": "Rate this consultation"},
    "thanks_rate": {"kz": "Бағаңызға рахмет!", "ru": "Спасибо за оценку!", "en": "Thanks for your rating!"},
    "new_chat": {"kz": "Жаңа консультация бастау", "ru": "Начать новую консультацию", "en": "Start a new consultation"},

    # ---------------------------------------------------------------- skin profile page
    "profile_sub": {"kz": "Ами бұл профильді әр кеңесте пайдаланады. Тек келісіміңізбен сақталады.",
                    "ru": "Ами использует этот профиль в каждой консультации. Хранится только с вашего согласия.",
                    "en": "Ami uses this profile in every consultation. Stored only with your consent."},
    "f_skin": {"kz": "Тері түрі", "ru": "Тип кожи", "en": "Skin type"},
    "f_conc": {"kz": "Негізгі мәселелер", "ru": "Основные проблемы", "en": "Main concerns"},
    "f_budget": {"kz": "Бір тауарға әдеттегі бюджет, ₸", "ru": "Обычный бюджет на одно средство, ₸",
                 "en": "Usual budget per product, ₸"},
    "f_consent": {"kz": "MonAmie жеке ұсыныстар беру үшін тері профилімді сақтауына келісемін (ҚР № 94-V Заңы). Оны кез келген уақытта өшіре аламын.",
                  "ru": "Я согласна(-ен), что MonAmie хранит мой профиль кожи для персональных рекомендаций (Закон РК № 94-V). Я могу удалить его в любой момент.",
                  "en": "I agree that MonAmie stores my skin profile to give personal recommendations (Law of the RK No. 94-V). I can delete it at any time."},
    "f_save": {"kz": "Профильді сақтау", "ru": "Сохранить профиль", "en": "Save profile"},
    "f_need_consent": {"kz": "Профильді сақтау үшін келісім қажет.", "ru": "Для сохранения профиля нужно согласие.",
                       "en": "Consent is required to store a skin profile."},
    "f_need_conc": {"kz": "Кемінде бір мәселені таңдаңыз.", "ru": "Выберите хотя бы одну проблему.",
                    "en": "Choose at least one concern."},
    "f_saved": {"kz": "Профиль сақталды — Ами оны келесі кеңесте пайдаланады.",
                "ru": "Профиль сохранён — Ами учтёт его в следующей консультации.",
                "en": "Profile saved — Ami will use it in the next consultation."},
    "f_delete": {"kz": "Тері профилімді өшіру", "ru": "Удалить мой профиль кожи", "en": "Delete my skin profile"},
    "orders_hist": {"kz": "Тапсырыстар тарихы", "ru": "История заказов", "en": "Order history"},

    # ---------------------------------------------------------------- operator / dashboard / SQL
    "op_sub": {"kz": "Ами адамға берген чаттар — дайын қысқаша сипаттамасымен.",
               "ru": "Чаты, которые Ами передала людям, — с готовым кратким описанием.",
               "en": "Chats Ami handed to people — with a ready summary, no need to ask again."},
    "op_waiting": {"kz": "Операторды күтуде", "ru": "Ждут оператора", "en": "Waiting for an operator"},
    "dash_sub": {"kz": "AI-кеңесші пилотының «кеңес → сатылым» көрсеткіштері.",
                 "ru": "Показатели «совет → продажа» для пилота AI-консультанта.",
                 "en": "Advice-to-sale KPIs for the AI beauty advisor pilot."},
    "dash_note": {"kz": "Пилот деректері (15 қаз – 30 қар 2026) прототип үшін модельденген.",
                  "ru": "Данные пилота (15 окт – 30 ноя 2026) смоделированы для прототипа.",
                  "en": "Pilot data (Oct 15 – Nov 30, 2026) is simulated for the prototype."},
    "k_cons": {"kz": "Кеңестер", "ru": "Консультации", "en": "Consultations"},
    "k_conv": {"kz": "Кеңес → сатылым", "ru": "Совет → продажа", "en": "Advice → sale"},
    "k_hand": {"kz": "Адамға беру", "ru": "Передача человеку", "en": "Hand-off rate"},
    "k_rate": {"kz": "Орташа баға", "ru": "Средняя оценка", "en": "Avg rating"},
    "k_rep": {"kz": "Қайта сатып алу", "ru": "Повторные покупки", "en": "Repeat-customer rate"},
    "k_online": {"kz": "Онлайн табыс үлесі", "ru": "Доля онлайн-выручки", "en": "Online revenue share"},
    "c_rev": {"kz": "Арна бойынша табыс, ₸", "ru": "Выручка по каналам, ₸", "en": "Revenue by channel, ₸"},
    "c_hours": {"kz": "Сағат бойынша кеңестер", "ru": "Консультации по часам", "en": "Consultations by hour"},
    "c_late": {"kz": "Чаттардың {p}% 20:00–07:00 аралығында келеді, бұл кезде адам-чат жабық.",
               "ru": "{p}% чатов приходят с 20:00 до 07:00, когда чат с людьми закрыт.",
               "en": "{p}% of chats arrive between 20:00 and 07:00, when the human chat is closed."},
    "c_conc": {"kz": "Тері мәселелері", "ru": "Частые проблемы кожи", "en": "Top skin concerns"},
    "c_conv": {"kz": "Конверсия: ЖИ мен оператор, %", "ru": "Конверсия: ИИ и оператор, %",
               "en": "Conversion: AI vs operator, %"},
    "decisions": {
        "kz": "**1-шешім (басқарушылық, жартылай құрылымдалған):** кешкі ауысымда қанша оператор ұстау — адамға беру үлесі мен сағат бойынша кеңестерге сүйенеді.  \n**2-шешім (операциялық, құрылымдалған):** ұсынылған тауарлардың қайсысын бірінші толықтыру — ұсыныстар мен қойма қалдығына сүйенеді (SQL Q8).",
        "ru": "**Решение 1 (управленческое, слабоструктурированное):** сколько операторов держать на вечерних сменах — по доле передач и консультациям по часам.  \n**Решение 2 (операционное, структурированное):** какие рекомендуемые товары пополнить первыми — по рекомендациям и остаткам (SQL Q8).",
        "en": "**Decision 1 (managerial, semi-structured):** how many operators to keep on evening shifts — uses hand-off rate and consultations by hour.  \n**Decision 2 (operational, structured):** which advised products to restock first — uses recommendations and stock levels (SQL Q8)."},
    "sql_sub": {"kz": "Бизнес сұрақтарына тікелей дерекқордан жауап.", "ru": "Ответы на бизнес-вопросы прямо из базы данных.",
                "en": "Business questions answered directly from the database."},
    "sql_own": {"kz": "Өз SELECT сұрауыңызды көріңіз", "ru": "Попробуйте свой SELECT", "en": "Try your own SELECT"},
    "sql_run": {"kz": "Іске қосу", "ru": "Выполнить", "en": "Run"},
    "sql_only": {"kz": "Мұнда тек SELECT сұраулары рұқсат.", "ru": "Здесь можно только SELECT-запросы.",
                 "en": "Only SELECT queries are allowed here."},
}

SKIN_LABEL = {
    "dry": {"kz": "құрғақ", "ru": "сухая", "en": "dry"},
    "oily": {"kz": "майлы", "ru": "жирная", "en": "oily"},
    "combination": {"kz": "аралас", "ru": "комбинированная", "en": "combination"},
    "normal": {"kz": "қалыпты", "ru": "нормальная", "en": "normal"},
    "sensitive": {"kz": "сезімтал", "ru": "чувствительная", "en": "sensitive"},
    "all": {"kz": "барлық түрі", "ru": "любая", "en": "all"},
}
CONCERN_LABEL = {
    "dryness": {"kz": "құрғақтық", "ru": "сухость", "en": "dryness"},
    "acne": {"kz": "безеу", "ru": "акне", "en": "acne"},
    "ageing": {"kz": "әжімдер", "ru": "возрастные изменения", "en": "ageing"},
    "pigmentation": {"kz": "пигментация", "ru": "пигментация", "en": "pigmentation"},
    "redness": {"kz": "қызару", "ru": "покраснения", "en": "redness"},
    "dullness": {"kz": "күңгірттік", "ru": "тусклость", "en": "dullness"},
    "pores": {"kz": "кеңейген тесіктер", "ru": "расширенные поры", "en": "pores"},
}


def tr(key, lang, **kw):
    text = T[key][lang]
    return text.format(**kw) if kw and isinstance(text, str) else text


def skin_label(code, lang):
    return SKIN_LABEL.get(code, {}).get(lang, code)


def concern_label(code, lang):
    return CONCERN_LABEL.get(code, {}).get(lang, code)
