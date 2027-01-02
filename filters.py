import re


def normalize(text):
    text = (text or "").lower().replace("ё", "е")
    return re.sub(r"\s+", " ", text).strip()


def find_keyword(text, keywords):
    normalized = normalize(text)
    for keyword in keywords:
        key = normalize(keyword)
        if key and key in normalized:
            return keyword
    return None


# Hiring posts are not customer requests, even when they mention bots or websites.
VACANCY_PATTERNS = [
    # "В команду" alone is not a vacancy: a customer may describe the team using the requested site or bot.
    r"\b(вакансия|вакансии|зарплата|оклад|заработная плата)\b",
    r"\b(требования к кандидату|обязанности кандидата|опыт работы от|коммерческий опыт|полный день|гибкий график)\b",
    r"\b(ищу работу|ищу вакансию|рассмотрю предложения о работе)\b",
    r"\b(senior|middle|junior)\s+(backend|frontend|full[- ]?stack|python|php|java|разработчик|developer)\b",
    r"\b(от 1|от 2|от 3|минимум 1|минимум 2)\s+лет\s+(коммерческого\s+)?опыта\b",
    # Hiring language is only decisive with an explicit employment destination.
    r"\b(ищем|нанимаем)\b.{0,100}\b(на работу|на позицию)\b",
    # Hiring a non-development specialist is clearer when the role is tied to a department (e.g. advertising/sales).
    r"\b(ищем|нанимаем)\s+(специалиста|маркетолога|таргетолога|менеджера)\s+по\s+(рекламе|маркетингу|продажам|поддержке|контенту)\b",
    # "В команду нужен дизайнер" alone is ambiguous; reject only when duties/requirements are also stated.
    r"\bв команду\s+(нужен|нужна|нужны|требуется)\s+.{0,60}\b(специалист|дизайнер|разработчик|программист|маркетолог|менеджер)\w*\b.{0,70}\b(который|которая|которые|с опытом|обязанност\w*|требован\w*)\b",
    r"\b(разработчик|инженер|программист)\w*\b.{0,50}\bуровня\s+(senior|middle|junior)\b",
    r"\b(отправляйте|присылайте|направляйте)\s+(свое\s+)?(резюме|cv)\b",
]

EDUCATION_PATTERNS = [
    r"\b(курсов\w*|дипломн\w*|лабораторн\w*|учебн\w+ работ\w*|контрольн\w+ работ\w*)\b",
    r"\bдомашн\w+\s+задан\w*\b",
    r"\b(решить|написать|выполнить)\b.{0,50}\b(домашн\w+ задан\w*|курсов\w*|дипломн\w*)\b",
]

LOW_VALUE_PROMO_PATTERNS = [
    r"\b(обучение|курс|интенсив|вебинар)\b.{0,100}\b(заработ\w*|професс\w*|нейросет\w*|фриланс\w*)\b",
    r"\b(заработай|зарабатывай|пассивн\w+ доход|без опыта и вложений)\b",
    r"\b(партнер\w+ программ\w*|реферальн\w+ ссылк\w*|приводи друзей)\b",
    r"\b(продаю готов\w+ сайт|готов\w+ шаблон\w+ сайт|сайт на продажу)\b",
]

ROUNDUP_PATTERNS = [
    r"\b(подборка|дайджест|список)\s+(заказов|проектов|вакансий|заявок)\b",
    r"\bзаказы\s+в\s+категории\b",
    r"\b(топ|10|пять|несколько)\s+(заказов|проектов|вакансий)\b",
    r"\b\d+[.)]\s*.{0,100}https?://(?:u\.)?habr\.com\b",
    r"\bсмотрите\s+(все\s+)?заказы\b",
]

SELF_PROMO_PATTERNS = [
    # First-person future-tense offers are service-provider ads, not customer requests.
    r"\b(сделаю|создам|разработаю|сверстаю)\b.{0,60}\b(сайт\w*|лендинг\w*|телеграм[- ]?бот\w*|telegram[- ]?бот\w*|бот\w*|автоматизац\w*)\b",
    r"\b(я\s+)?(делаю|создаю|разрабатываю|собираю|верстаю)\b.{0,70}\b(сайт|сайты|лендинг|лендинги|бот|боты)\b",
    r"\b(предлагаю услуги|оказываю услуги|возьму в работу|беру в работу|ищу проекты|ищу клиентов)\b",
    r"\b(мои услуги|мое портфолио|моё портфолио|мои кейсы)\b.{0,100}\b(сайт|лендинг|разработ|дизайн|бот)\w*",
    r"\b(разработчик|веб[- ]дизайнер|фрилансер)\b.{0,80}\b(свободен|свободна|ищу клиентов|готов к заказам|беру заказы)\b",
    r"\bесли\s+вашему\s+проекту\s+нужен\s+(сайт|лендинг|бот)\b.{0,120}\b(напишите|пишите|обращайтесь)\b",
    r"\b(кейс|клиентский проект|для наших клиентов|для нашего клиента)\b.{0,160}\b(сайт|лендинг|бот|разработ)\w*",
    r"\b(сайт|лендинг|бот)\w*.{0,100}\b(мы\s+создавали|мы\s+создали|мы\s+разрабатывали|мы\s+разработали)\b",
    r"\bдля\s+наших\s+клиентов\b.{0,100}\b(мы\s+)?(собрали|создали|разработали|сделали|подготовили)\b",
    r"\b(собрали|создали|разработали|сделали|подготовили)\b.{0,80}\bдля\s+наших\s+клиентов\b",
]

PROMO_PATTERNS = [
    r"\b(поиск остановлен|заказ закрыт|заявка закрыта|исполнитель найден)\b",
    r"\bузнать больше\b",
    r"\bбольше проектов в нашем боте\b",
    r"\bподдержи(те)? наш канал\b",
    r"\bподпишись(те)?\b",
    r"\bпереходи(те)? в бот\b",
    r"\bнаши проекты в боте\b",
]

# Reject clearly advanced product/backend work, but do not reject a lead
# merely because it mentions CRM/ERP/1C as optional context.
COMPLEX_SCOPE_PATTERNS = [
    (r"\b(кошелек|кошелёк|платежн\w+ система|эквайринг|прием платежей|приём платежей)\b", "платежная система или кошелек"),
    (r"\b(крипто|криптовалют|бирж\w+|трейдинг|prediction market|polymarket)\b", "крипто- или торговый функционал"),
    (r"\b(vpn[- ]?сервис|vpn[- ]?сервер|продажа подписок|подписочн\w+ сервис)\b", "VPN или система подписок"),
    (r"\b(личн\w+ кабинет\w*|регистрац\w+ пользователей|авторизац\w+|логин[- ]парол\w+)\b.{0,120}\b(оплат|заказ|покуп|товар|услуг|кошел|crm|модерац|подписк)\w*", "личный кабинет с бизнес-логикой"),
    (r"\b(личн\w+ кабинет\w*|лк)\b.{0,220}\b(избранн\w+|собственн\w+ списк\w+|персональн\w+ рекомендац\w*|рекомендац\w+ на основ\w+ действий|оценк\w+ фильм\w*)\b|\b(избранн\w+|собственн\w+ списк\w+|персональн\w+ рекомендац\w*|рекомендац\w+ на основ\w+ действий|оценк\w+ фильм\w*)\b.{0,220}\b(личн\w+ кабинет\w*|лк)\b", "личный кабинет с рекомендациями и пользовательскими данными"),
    (r"\bлк\b.{0,120}\b(оплат|заказ|покуп|товар|услуг|кошел|crm|модерац|подписк|истори\w*)\w*|\b(оплат|заказ|покуп|товар|услуг|кошел|crm|модерац|подписк|истори\w*)\w*.{0,120}\bлк\b", "личный кабинет с бизнес-логикой"),
    (r"\b(разработ\w*|создан\w*|сдел\w*|сайт\w*)\b.{0,45}\b(личн\w+\s+кабинет\w*|лк)\b|\b(личн\w+\s+кабинет\w*|лк)\b.{0,45}\b(разработ\w*|создан\w*|сдел\w*|сайт\w*)\b", "сайт с личным кабинетом"),
    (r"\bкорзин\w*\b.{0,160}\b(без\s+(всплывающ\w*|диалогов\w*)|не\s+(выпрыгива\w*|появля\w*|открыва\w*))\b|\bавтоматическ\w*.{0,80}\b(добав\w*|попада\w*).{0,40}\bв\s+корзин\w*", "нестандартная логика корзины"),

    (r"\b(маркетплейс|агрегатор услуг|система бронирования|бронирован\w+ система)\b", "маркетплейс или система бронирования"),
    (r"\b(интернет-магазин|онлайн-магазин|e-commerce)\b.{0,100}\b(корзин|эквайринг|оплат|checkout|интеграц)\w*", "интернет-магазин с интеграциями или оплатой"),
    (r"\b(интернет-магазин\w*|онлайн-магазин\w*|e-commerce)\b.{0,120}\b(дополнительн\w+ возможност\w*|дополнительн\w+ функционал\w*|широк\w+ функционал\w*)", "интернет-магазин с дополнительным функционалом"),
    (r"\b(возможност\w+ оплат\w+ через сайт|принимать оплат\w+ через сайт|оплат\w+ услуг на сайте)\b", "онлайн-оплата на сайте"),
    (r"\b(видеотрансляц\w+|видео[-\s]+трансляц\w+|стриминг|видеохостинг|обработк\w+ видео)\b", "видеосервис"),
    (r"\b(telegram mini app|mini app|мини[- ]приложени\w+)\b", "Telegram Mini App или мини-приложение"),
    (r"\b(crm|erp)\b.{0,70}\b(интеграц|синхронизац|обмен данными|api)\w*|\b(интеграц|синхронизац|обмен данными|api)\w*.{0,70}\b(crm|erp)\b", "интеграция CRM/ERP"),
    (r"\b(интеграц|синхронизац|обмен данными|выгрузк|загрузк)\w*.{0,70}\b(1с|битрикс24)\b|\b(1с|битрикс24)\b.{0,70}\b(интеграц|синхронизац|обмен данными|выгрузк|загрузк)\w*", "интеграция с 1С или Битрикс24"),
    (r"\b(разработать|создать|внедрить|доработать)\s+(свою\s+)?(crm|erp)\b", "разработка CRM/ERP"),
    (r"\b(1с[- ]?битрикс|битрикс|1с)\b.{0,80}\b(разработ|доработ|сайт|интернет-магазин|интеграц|модул|каталог)\w*|\b(разработ|доработ|создан)\w*.{0,80}\b(1с[- ]?битрикс|битрикс|1с)\b", "разработка или доработка на 1С/Битрикс"),
]


# A request must be about the service we provide, not merely mention it
# somewhere in a post about hiring a marketer or promoting another product.
SERVICE_TERMS = (
    r"\b(?:сайт\w*|лендинг\w*|веб[- ]?сайт\w*|интернет-магазин\w*|онлайн-магазин\w*|"
    r"mini[- ]?app|мини[- ]?приложени\w*|веб[- ]?разработ\w*|"
    r"телеграм[- ]?бот\w*|telegram[- ]?бот\w*|бот\w*|"
    r"автоматизац\w*)\b"
)

BUYER_INTENT_PATTERNS = [
    r"\b(срочный запрос|есть задача|есть заказ|ищу исполнителя|нужен исполнитель)\b",
    # A generic "нужно" must be tied to the requested service, not an unrelated task.
    r"\b(мне нужен|нам нужен|нужен|нужна|нужно|нужны)\b.{0,50}\b(?:сайт\w*|лендинг\w*|веб[- ]?сайт\w*|телеграм[- ]?бот\w*|telegram[- ]?бот\w*|бот\w*|автоматизац\w*)\b",
    r"\b(ищу|ищем)\b.{0,80}\b(исполнител|фрилансер|человек|специалист|разработчик|дизайнер)\w*\b",
    r"\bкто (может|сможет|умеет|сделает)\b",
    r"\b(подскажите|посоветуйте)\b.{0,80}\b(исполнител|разработчик|дизайнер|сделать|создать)\w*\b",
    r"\b(хочу заказать|хотим заказать|готов(а|ы) оплатить|бюджет на разработку)\b",
    r"\b(кто возьмется|кто возьмётся)\b",
    r"\bзаказ\s*#?\s*\d+\b",
    r"\b(нужно|необходимо)\s+(сделать|создать|разработать|сверстать)\b",
    r"\b(создать|сделать|разработать|сверстать|заказать)\s+(сайт|лендинг|телеграм[- ]?бот|telegram[- ]?бот|бот|автоматизац\w*)\b",
    r"\b(разработка|создание|верстка|доработка)\s+(сайта|лендинга|бота|автоматизац\w*)\b",
    r"\b(заказ|проект|задача)\b.{0,80}\b(сайт\w*|лендинг\w*|бот\w*|автоматизац\w*)\b",
    r"\b(сайт\w*|лендинг\w*|бот\w*|автоматизац\w*)\b.{0,80}\b(заказ|проект|задача)\b",
    r"\b(требуется|требуются|ищем|ищу)\b.{0,90}\b(сайт\w*|лендинг\w*|бот\w*|автоматизац\w*|подрядчик\w*|исполнител\w*|разработчик\w*)\b",
    r"\b(сайт\w*|лендинг\w*|бот\w*)\b.{0,80}\b(сделать|создать|разработать|доработать|сверстать)\b",
    r"\b(нужен|нужна|нужно|нужны)\b.{0,60}\b(подрядчик\w*|исполнител\w*|программист\w*|веб[- ]?разработчик\w*)\b",
]


def _has_service_buyer_intent(text):
    # The buyer-intent phrase must be close to the requested service.
    # This avoids incidental mentions in posts about unrelated vacancies.
    sentences = re.split(r"[.!?;\n]+", text)
    service = re.compile(SERVICE_TERMS, re.IGNORECASE)
    for sentence in sentences:
        sentence = sentence.strip()
        service_matches = list(service.finditer(sentence))
        if not service_matches:
            continue
        for pattern in BUYER_INTENT_PATTERNS:
            for intent_match in re.finditer(pattern, sentence, re.IGNORECASE):
                for service_match in service_matches:
                    # Do not treat a negated mention (e.g. "не нужен сайт")
                    # as evidence that the author wants to order that service.
                    before_service = sentence[max(0, service_match.start() - 48):service_match.start()]
                    if re.search(
                        r"\bне\s+(?:(?:мне|нам)\s+)?(?:нужен|нужна|нужно|нужны|требуется|требуются|надо)\s+(?:ни\s+)?$",
                        before_service,
                    ):
                        continue
                    distance = max(
                        0,
                        service_match.start() - intent_match.end(),
                        intent_match.start() - service_match.end(),
                    )
                    if distance <= 90:
                        return True
    return False


def _matches_any(text, patterns):
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in patterns)


def lead_rejection_reason(text, ignore_words):
    normalized = normalize(text)

    ignored = next(
        (normalize(word) for word in ignore_words if normalize(word) in normalized),
        None
    )
    if ignored:
        return f"стоп-слово: {ignored}"
    if _matches_any(normalized, ROUNDUP_PATTERNS):
        return "подборка нескольких заказов, а не отдельная заявка"
    if _matches_any(normalized, EDUCATION_PATTERNS):
        return "учебное задание, а не коммерческий заказ"
    if _matches_any(normalized, LOW_VALUE_PROMO_PATTERNS):
        return "инфопродукт, заработок или партнёрская реклама"
    if _matches_any(normalized, VACANCY_PATTERNS):
        return "вакансия или поиск сотрудника"
    if _matches_any(normalized, PROMO_PATTERNS):
        return "реклама или агрегатор"
    if _matches_any(normalized, SELF_PROMO_PATTERNS):
        return "самореклама исполнителя"

    if not _has_service_buyer_intent(normalized):
        return "нет явного намерения заказать услугу"
    return None



def classify_lead_risks(text):
    """Return advisory risk labels; never use these labels to reject a lead."""
    normalized = normalize(text)
    risks = []

    if re.search(
        r"\b(оплата|оплатить|расчет|расчёт)\b.{0,45}\b(по факту|после результата|после выполнения)\b|"
        r"\b(по факту|после результата|после выполнения)\b.{0,45}\b(оплата|оплатить|расчет|расчёт)\b",
        normalized,
    ):
        risks.append("⚠️ Оплата по факту — коммерческий риск")

    if re.search(
        r"\b(бесплатн\w*|без оплаты|безвозмездн\w*)\b.{0,70}\b(тестов\w*|макет\w*)\b|"
        r"\b(тестов\w*|макет\w*)\b.{0,70}\b(бесплатн\w*|без оплаты|безвозмездн\w*)\b",
        normalized,
    ) or re.search(r"\b(тестовая страница|тестовое задание)\b", normalized):
        risks.append("⚠️ Бесплатное тестовое — уточнить условия")

    for pattern, reason in COMPLEX_SCOPE_PATTERNS:
        if re.search(pattern, normalized, re.IGNORECASE):
            risks.append(f"⚠️ Сложный объём: {reason}")
            break

    if re.search(
        r"\b(сайт|лендинг|разработ\w* сайта)\b.{0,100}\b("
        r"контекстн\w* реклам\w*|таргет\w* реклам\w*|настройк\w* реклам\w*|"
        r"запуск\w* реклам\w*|директ|рекламн\w* кампани\w*)\b|"
        r"\b(контекстн\w* реклам\w*|таргет\w* реклам\w*|настройк\w* реклам\w*|"
        r"запуск\w* реклам\w*|директ|рекламн\w* кампани\w*)\b.{0,100}\b(сайт|лендинг)\b",
        normalized,
    ):
        risks.append("⚠️ Смешанный объём: сайт + реклама")

    if re.search(r"\b(интернет-магазин\w*|онлайн-магазин\w*|e-commerce)\b", normalized):
        risks.append("❓ Интернет-магазин — уточнить корзину, оплату и интеграции")

    if re.search(
        r"\b(сделать сайт под ключ|создать сайт под ключ|нужен сайт под ключ|"
        r"сайт под ключ|сделать сайт|создать сайт)\b",
        normalized,
    ) and not re.search(
        r"\b(лендинг|сайт-визитк\w*|каталог|5[-– ]?6 экран\w*|"
        r"одностраничн\w*|многостраничн\w*|тильд\w*|tilda|wordpress|figma)\b",
        normalized,
    ):
        risks.append("❓ Мало деталей — уточнить объём и функционал")

    return risks

def looks_like_spam(text, ignore_words):
    return lead_rejection_reason(text, ignore_words) is not None
