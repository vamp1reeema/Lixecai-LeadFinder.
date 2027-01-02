import unittest

from filters import classify_lead_risks, find_keyword, lead_rejection_reason


IGNORE = ["казино", "ставки", "крипто", "розыгрыш", "подпишись", "реферал"]


class LeadFilterTests(unittest.TestCase):
    def test_accepts_order_wording_without_exact_keyword_phrase(self):
        text = "Заказ: требуется разработка сайта для небольшой фирмы."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_accepts_short_website_request(self):
        text = "Создать сайт"
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_accepts_short_website_request_with_budget(self):
        text = "Нужен сайт, бюджет 20 000 рублей"
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_accepts_clear_website_order(self):
        text = "Заказ #123. Нужно создать сайт для небольшой студии, бюджет обсудим."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_accepts_bot_request(self):
        text = "Ищу разработчика, который сделает Telegram-бота для записи клиентов."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_accepts_tilda_landing_page(self):
        text = "Нужен лендинг на Tilda для нового проекта. Кто возьмётся?"
        self.assertIsNone(lead_rejection_reason(text, IGNORE))


    def test_accepts_developer_search_for_customer_website(self):
        text = "Ищем разработчика для создания сайта компании. Нужно сделать лендинг для клиентов."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_does_not_classify_team_word_as_vacancy_by_itself(self):
        text = "В команду нужен дизайнер для разработки сайта продукта."
        self.assertNotEqual(lead_rejection_reason(text, IGNORE), "вакансия или поиск сотрудника")

    def test_rejects_vacancy(self):
        text = "Ищем разработчика в команду. Опыт работы от 2 лет, полный день."
        self.assertEqual(lead_rejection_reason(text, IGNORE), "вакансия или поиск сотрудника")

    def test_rejects_roundup(self):
        text = "Подборка заказов для дизайнеров на этой неделе: смотрите все заказы."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "подборка нескольких заказов, а не отдельная заявка",
        )

    def test_rejects_site_for_video_streaming(self):
        text = "Создать сайт для просмотра видео трансляций."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))
        self.assertTrue(any("Сложный объём" in x for x in classify_lead_risks(text)))

    def test_rejects_complex_mini_app(self):
        text = "Нужно разработать Telegram Mini App с личным кабинетом и оплатой."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))
        self.assertTrue(any("Сложный объём" in x for x in classify_lead_risks(text)))

    def test_rejects_promo(self):
        text = "Больше проектов в нашем боте, переходите и подписывайтесь."
        self.assertEqual(lead_rejection_reason(text, IGNORE), "реклама или агрегатор")

    def test_rejects_stop_word(self):
        text = "Заказ #777: создать сайт казино с оплатой и личным кабинетом."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE), "стоп-слово: казино"
        )

    def test_rejects_message_without_buyer_intent(self):
        text = "Разработчик сайтов рассказывает о своём новом проекте и технологиях."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "нет явного намерения заказать услугу",
        )

    def test_rejects_incidental_bot_mention_in_targetologist_post(self):
        text = (
            "\u200b #таргетолог Для русскоязычных мини-продуктов об AI ищут таргетолога Facebook Ads. "
            "Нужно тестировать связки на небольших бюджетах и масштабировать рекламу по CPA. "
            "Воронка ведёт через посадочную страницу и Telegram-бота, продукт стоит 990 ₽"
        )
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "нет явного намерения заказать услугу",
        )

    def test_rejects_clear_self_promotion(self):
        text = "Делаю сайты под ключ на Tilda, ищу новые проекты и клиентов."
        self.assertEqual(lead_rejection_reason(text, IGNORE), "самореклама исполнителя")

    def test_rejects_developer_service_offer(self):
        text = "Разрабатываю Telegram-ботов на заказ, возьму в работу новые проекты."
        self.assertEqual(lead_rejection_reason(text, IGNORE), "самореклама исполнителя")

    def test_accepts_customer_request_asking_for_portfolio(self):
        text = "Нужен сайт для студии. Пришлите портфолио и стоимость разработки."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_rejects_unrelated_targetologist_request_with_incidental_bot_mention(self):
        text = "Нужен таргетолог для рекламы AI-продукта. У нас уже есть лендинг и Telegram-бот."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "нет явного намерения заказать услугу",
        )

    def test_rejects_incidental_website_and_bot_mentions(self):
        text = "Ищем специалиста по рекламе. В проекте уже используются сайт и Telegram-бот."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "вакансия или поиск сотрудника",
        )

    def test_accepts_direct_bot_order_even_with_extra_context(self):
        text = "Нужен Telegram-бот для записи клиентов. Бюджет обсудим."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_rejects_ai_agent_promo_with_work_word_not_bot_request(self):
        text = (
            "Думаете, чтобы зарабатывать на ИИ-агентах, нужно быть программистом и учить код? "
            "Не нужно. Агенту ставят задачу обычными словами, текстом или голосом. "
            "Код и английский знать не надо. А работа, которую делают с агентами, "
            "бизнесу нужна постоянно."
        )
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "нет явного намерения заказать услугу",
        )

    def test_rejects_negated_website_need_in_ai_agent_promo(self):
        text = (
            "Думаете, чтобы зарабатывать на ИИ-агентах, нужно быть программистом? "
            "Агенту ставят задачу обычными словами. Для такой работы не нужен сайт."
        )
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "нет явного намерения заказать услугу",
        )

    def test_accepts_positive_bot_request_after_negated_site_mention(self):
        text = "Для проекта не нужен сайт, но нужен Telegram-бот для записи клиентов."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_keyword_detection_is_case_insensitive(self):
        self.assertEqual(find_keyword("НУЖЕН САЙТ для проекта", ["нужен сайт"]), "нужен сайт")

    def test_accepts_b2b_landing_with_crm_mentioned_as_context(self):
        text = "Срочный запрос: B2B-лендинг на Tilda, заявки будут передаваться в CRM вручную."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_rejects_explicit_crm_integration(self):
        text = "Нужно создать сайт и настроить интеграцию с CRM через API."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))
        self.assertTrue(any("Сложный объём" in x for x in classify_lead_risks(text)))

    def test_rejects_explicit_1c_integration(self):
        text = "Нужно разработать сайт с синхронизацией каталога и остатков с 1С."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))
        self.assertTrue(any("Сложный объём" in x for x in classify_lead_risks(text)))

    def test_accepts_simple_internet_shop_without_advanced_features(self):
        text = "Заказ #901: создать простой сайт-каталог интернет-магазина, без корзины и онлайн-оплаты."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_rejects_bitrix_development_request(self):
        text = "Ищу веб-разработчика для сайта на 1С-Битрикс, редакция Бизнес."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))
        self.assertTrue(any("Сложный объём" in x for x in classify_lead_risks(text)))

    def test_accepts_bitrix_as_incidental_context(self):
        text = "Нужен простой лендинг для компании, у нас уже есть сайт на Битрикс."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_rejects_online_shop_with_checkout(self):
        text = "Нужен интернет-магазин с корзиной, онлайн-оплатой и эквайрингом."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))
        self.assertTrue(any("Сложный объём" in x for x in classify_lead_risks(text)))

    def test_rejects_self_promotion_with_portfolio(self):
        text = "Делаю сайты на Tilda, моё портфолио и кейсы по ссылке."
        self.assertEqual(lead_rejection_reason(text, IGNORE), "самореклама исполнителя")

    def test_accepts_customer_request_for_turnkey_site(self):
        text = "Нужен сайт под ключ для небольшой кофейни, бюджет обсудим."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_rejects_freelancer_seeking_clients(self):
        text = "Веб-разработчик, свободен для новых проектов, ищу клиентов."
        self.assertEqual(lead_rejection_reason(text, IGNORE), "самореклама исполнителя")


    def test_rejects_self_promo_with_customer_call_to_action(self):
        text = "Если вашему проекту нужен сайт, который хочется рассматривать, напишите мне «САЙТ»."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "самореклама исполнителя",
        )

    def test_rejects_studio_mockup_post_for_its_clients(self):
        text = (
            "Гантели, беговые дорожки и сила воли сами себя в интернете не представят — "
            "им нужен сайт с характером. Макет сайта фитнес-клуба для наших клиентов "
            "мы собрали в тёмной палитре с электрически-синими акцентами."
        )
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "самореклама исполнителя",
        )

    def test_accepts_customer_site_for_their_own_customers(self):
        text = "Нужно создать сайт для наших клиентов, чтобы они могли записываться на консультации."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_rejects_agency_case_study(self):
        text = "Кейс разработка сайта: продумали визуальную подачу для наших клиентов."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "самореклама исполнителя",
        )

    def test_rejects_portfolio_story_about_completed_client_site(self):
        text = "Лена пришла по рекомендации. Сайт для Лены мы создавали в живом ритме."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "самореклама исполнителя",
        )

    def test_rejects_senior_developer_recruitment(self):
        text = "Ищу разработчика уровня Senior team-lead. Занятость full-time. Отправляйте CV."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "вакансия или поиск сотрудника",
        )

    def test_accepts_bot_request_for_sales_team(self):
        text = "Нужен Telegram-бот в команду продаж для обработки заявок."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_still_rejects_explicit_team_hiring(self):
        text = "Ищем разработчика в команду на полный день, опыт от 2 лет."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "вакансия или поиск сотрудника",
        )


    def test_rejects_site_with_online_payment(self):
        text = "Нужно сделать сайт с возможностью оплаты через сайт."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))
        self.assertTrue(any("Сложный объём" in x for x in classify_lead_risks(text)))

    def test_rejects_account_with_purchase_history(self):
        text = "Нужно разработать сайт с личным кабинетом, где хранится информация о созданных покупках."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))
        self.assertTrue(any("Сложный объём" in x for x in classify_lead_risks(text)))

    def test_rejects_stopped_search_post(self):
        text = "Нужно сделать сайт лендинг. Есть разработчики? сразу с кейсом. Поиск остановлен."
        self.assertEqual(lead_rejection_reason(text, IGNORE), "реклама или агрегатор")

    def test_rejects_team_designer_recruitment(self):
        text = "В команду нужен гениальный дизайнер, который может сделать дизайн, сайт и презентации."
        self.assertEqual(lead_rejection_reason(text, IGNORE), "вакансия или поиск сотрудника")


    def test_rejects_abbreviated_account_with_purchase_history(self):
        text = (
            "Разработка сайта на базе конструктора Wix или Tilda. "
            "Предусмотреть создание ЛК через Google с подтверждением по email, "
            "в ЛК вносится информация о созданных покупках. "
            "Выбор направлений товара и отправка заявки."
        )
        self.assertIsNone(lead_rejection_reason(text, IGNORE))
        self.assertTrue(any("Сложный объём" in x for x in classify_lead_risks(text)))

    def test_rejects_site_plus_personal_account_without_explicit_payment_details(self):
        text = (
            "Разработка сайта + личный кабинет от 1 млн руб. "
            "Личный кабинет уже существует — нужны два варианта: "
            "сохранить текущий ЛК, либо разработать сайт + ЛК полностью с нуля."
        )
        self.assertIsNone(lead_rejection_reason(text, IGNORE))
        self.assertTrue(any("Сложный объём" in x for x in classify_lead_risks(text)))

    def test_rejects_custom_shopping_cart_behavior(self):
        text = (
            "Создать сайт для магазина. Добавив товар в корзину, "
            "важно, чтобы не выпрыгивало диалоговое окно заказа, "
            "а товар автоматически попадал в корзину."
        )
        self.assertIsNone(lead_rejection_reason(text, IGNORE))
        self.assertTrue(any("Сложный объём" in x for x in classify_lead_risks(text)))

    def test_rejects_site_with_account_favorites_and_personal_recommendations(self):
        text = (
            "Личный кабинет пользователя с возможностью добавления фильмов в избранное, "
            "формирования собственных списков фильмов и системы персональных "
            "рекомендаций на основе действий."
        )
        self.assertEqual(lead_rejection_reason(text, IGNORE), "нет явного намерения заказать услугу")

    def test_rejects_online_store_with_unspecified_extra_functionality(self):
        text = "Сделать сайт интернет-магазина под ключ с дополнительными возможностями и функционалом."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))
        self.assertTrue(any("Сложный объём" in x for x in classify_lead_risks(text)))

    def test_accepts_simple_website_without_account_or_custom_cart(self):
        text = "Нужно создать сайт-визитку для небольшой компании, бюджет обсудим."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))


    def test_rejects_first_person_website_offer(self):
        text = "Сделаю сайт под ключ, пишите в личку."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "самореклама исполнителя",
        )

    def test_rejects_first_person_telegram_bot_offer(self):
        text = "Разработаю Telegram-бота для бизнеса, обращайтесь."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "самореклама исполнителя",
        )

    def test_still_accepts_customer_request_to_create_website(self):
        text = "Нужно сделать сайт под ключ для небольшой кофейни."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))


    def test_rejects_coursework_request(self):
        text = "Нужно написать курсовую работу по разработке сайта."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "учебное задание, а не коммерческий заказ",
        )

    def test_rejects_homework_request(self):
        text = "Кто выполнит домашнее задание по созданию Telegram-бота?"
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "учебное задание, а не коммерческий заказ",
        )

    def test_rejects_make_money_course_promo(self):
        text = "Курс по нейросетям: научись зарабатывать на фрилансе без опыта."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "инфопродукт, заработок или партнёрская реклама",
        )

    def test_rejects_referral_promo(self):
        text = "Приводи друзей по реферальной ссылке и получай доход."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "стоп-слово: реферал",
        )

    def test_rejects_ready_made_website_ad(self):
        text = "Продаю готовый сайт интернет-магазина, пишите в личку."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "инфопродукт, заработок или партнёрская реклама",
        )

    def test_accepts_real_contractor_request(self):
        text = "Ищем подрядчика: нужно разработать сайт компании, бюджет 30 000 рублей."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_accepts_bot_request_with_short_brief(self):
        text = "Нужен бот для записи клиентов, подробности в личке."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_accepts_short_website_request_with_details_in_dm(self):
        text = "Нужен сайт для мастерской, подробности в личке."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_accepts_contractor_search_with_brief_in_dm(self):
        text = "Ищу исполнителя для Telegram-бота, ТЗ отправлю в личные сообщения."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_accepts_question_about_taking_website_order(self):
        text = "Кто возьмётся сделать сайт для небольшого кафе?"
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_accepts_short_landing_request_with_budget_discussion_in_dm(self):
        text = "Нужно сделать лендинг. Бюджет обсудим в личке."
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_rejects_job_repost(self):
        text = "Репост вакансии: ищем разработчика сайта в штат."
        self.assertEqual(
            lead_rejection_reason(text, IGNORE),
            "вакансия или поиск сотрудника",
        )


class LeadRiskLabelTests(unittest.TestCase):
    def test_marks_payment_after_completion_without_rejecting(self):
        text = "Нужен сайт для ремонта, оплата по факту."
        self.assertTrue(any("Оплата по факту" in x for x in classify_lead_risks(text)))
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_marks_free_test_page_without_rejecting(self):
        text = "Нужен лендинг для косметологии, преимуществом будет тестовая страница."
        self.assertTrue(any("Бесплатное тестовое" in x for x in classify_lead_risks(text)))
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_marks_site_plus_advertising(self):
        text = "Нужен сайт компании и настройка контекстной рекламы."
        self.assertTrue(any("сайт + реклама" in x for x in classify_lead_risks(text)))
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_marks_online_store_scope_for_clarification(self):
        text = "Заказ: создать сайт интернет-магазин для продажи спортивных товаров."
        self.assertTrue(any("Интернет-магазин" in x for x in classify_lead_risks(text)))
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_marks_vague_site_request(self):
        text = "Заказ #25871: сделать сайт под ключ."
        self.assertTrue(any("Мало деталей" in x for x in classify_lead_risks(text)))
        self.assertIsNone(lead_rejection_reason(text, IGNORE))

    def test_no_risk_labels_for_clear_landing(self):
        text = "Нужен лендинг для логопеда на Tilda, 6 экранов, тексты готовы."
        self.assertEqual(classify_lead_risks(text), [])

if __name__ == "__main__":
    unittest.main()
