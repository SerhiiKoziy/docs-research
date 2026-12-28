# Аудит репозиторіїв AI Delivery Planner: готовність до гранту Bizkaia (2027)

Дата аудиту: 2026-12-28. Аудит лише на читання, у репозиторіях нічого не змінено.
Погляд оцінювача: DFB "Proyectos empresariales innovadores" / "Nuevas empresas innovadoras" і кваліфікація I+D+i від BEAZ.

> Важливо: локальний backend-checkout зараз на гілці `docs`. Вона **не містить** quantum/territory-коду, ролей і скидання пароля. Актуальний продуктовий код лежить у `main` (40 комітів). Усі висновки нижче стосуються `main` (`git archive main`).

---

## 1. Що є насправді

### 1.1 Історія та авторство

| | Backend | Frontend |
|---|---|---|
| Комітів | 59 у всіх гілках (40 у `main`) | 27 |
| Перший / останній коміт | 2026-07-18 / 2026-12-24 | 2026-07-17 / 2026-11-09 |
| Автори | лише власник, 3 git-ідентичності (дві адреси пошти + GitHub noreply) | те саме |
| Видимість на GitHub | **PUBLIC**, файлу LICENSE немає | **PUBLIC**, **MIT** (`LICENSE`, "Copyright (c) 2026 <owner>") |
| Розподіл комітів (backend) | 07: 4 · 08: 1 · 09: 7 · 10: 7 · 11: 9 · 12: 2 (більшість змін у вересні припадає на docs) | |

Авторство чисте: усі коміти від однієї людини. Сторонніх контриб'юторів немає.

Слабке місце: майже весь продукт (auth, routes, AI, orgs, quotas) з'явився у 4 комітах за 2026-07-17..21 з повідомленнями на кшталт "Added organization". Історія не показує ітеративних досліджень. Quantum увійшов одним великим комітом 2026-10-21 (PR #2).

### 1.2 Архітектура (backend `main`)

- FastAPI + async SQLAlchemy + Alembic, 13 міграцій у `app/db/migrations/versions/`. Шари: `app/api/*` → `app/services/*` → `app/repositories/*` → PostgreSQL. Є Celery і Redis (`app/workers/`).
- Обсяг: близько 14.6k LOC Python (без docs) і близько 6.8k LOC TS/TSX у frontend.
- Деплой backend: `Dockerfile`, `fly.toml` (Fly.io, регіон `fra`, `release_command = alembic upgrade head`, healthcheck `/health`). CI: `.github/workflows/ci.yml` запускає ruff + pytest і на push у main автоматично деплоїть на Fly.
- Деплой frontend: Vercel (`vercel.json`), live demo https://ai-planning-assistant.vercel.app. CI (`.github/workflows/ci.yml`) запускає лише lint і build. **Vitest у CI не запускається.**
- Документація API: лише автоматичний FastAPI `/docs`. Згенерованої або закоміченої OpenAPI-специфікації немає.
- Модель даних: Organization, User (role, is_verified), Delivery, DeliveryNote, Driver, Vehicle, Depot, Route, RouteStop, ChatMessage, TerritoryPlan, QuantumRun, QuantumJobLedger. Квоти за планами є в `app/core/plans.py` (trial: 50 маршрутів, 500 геокодувань, 20 AI-викликів).

### 1.3 Модулі та їхня зрілість

| Модуль | Докази | Класифікація |
|---|---|---|
| VRP-оптимізація маршрутів | `app/services/route_optimizer/{solver,constraints,builder,mapper,service}.py`. **Google OR-Tools**: PATH_CHEAPEST_ARC + GUIDED_LOCAL_SEARCH, фіксований ліміт 5 с; м'які часові вікна (`SetCumulVarSoftUpperBound`), 2 виміри місткості (вага й об'єм), робочі години водія. Відстані рахуються **лише за haversine** (`distance.py`), матриці реальних доріг немає. Солвер винесено в потік. Тести: `test_route_optimizer_unit.py` (287 LOC), `_api.py` | **Робочий прототип / майже production.** Сама оптимізація є стандартним використанням OR-Tools і не є новизною |
| LLM-парсинг замовлень | `app/services/ai/parser.py`: batch-парсинг нотаток через OpenAI зі structured `json_schema`. `planner.py`: очищення адрес і виявлення дублікатів. `replanner.py`: запит природною мовою → diff зупинок. `explainer.py`, `chat.py`. Модель `gpt-4.1-mini`. Тести з моками: `test_ai_*` | **Робочий прототип.** Немає оцінки точності: ні eval-набору, ні метрик точності парсингу |
| Імпорт Excel/CSV | `app/services/importers/*`, `mapping.py` | Робочий |
| Геокодування | `app/services/geocoding/client.py` (Google Geocoding) | Робочий |
| Territory planning + QUBO/QAOA | `app/services/territory/{problem,qaoa,providers,service,metrics}.py`. Рекурсивна бісекція на мікрозони (k-means), Ising-гамільтоніан (розріз + штраф за баланс). QAOA реалізовано **власним NumPy statevector-симулятором** із власним Nelder–Mead (`qaoa.py`). Окремо є справжній шлях через Qiskit: transpile під `FakeBrisbane` (шумний емулятор) і **реальний IBM QPU** через `qiskit-ibm-runtime` SamplerV2 з бюджетом QPU-секунд (`providers.py`). На кожному кроці рахується точний класичний brute force як baseline, обчислюється approximation ratio, а при збої відбувається fallback на класичний розв'язок (`service.py`). Ліміт `QUANTUM_MAX_QUBITS = 12` | **Справжній код і робочий прототип**, не заглушка. Але масштаб іграшковий (≤12 кубітів, brute force 2^12 тривіальний), тому квантової переваги немає за побудовою |
| Quantum ledger | `app/quantum_ledger/{ibm,analysis,service,api,models}.py`: зберігає логічну й транспільовану QASM, калібрування, per-shot memory. Сторінка `app/web/quantum_lab.html` і frontend `QuantumLabPage.tsx` + `src/features/quantum/*` | Робочий прототип (лише для admin) |
| Auth / ролі | JWT access+refresh, верифікація email, скидання пароля, ролі admin/user (`app/core/security.py`, `roles.py`, `scripts/set_user_role.py`) | Production-ish |
| Multi-tenancy | `OrgScopedRepository` у `app/repositories/base.py` фільтрує за `organization_id`. `test_multi_tenancy.py` (353 LOC) | Production-ish на рівні застосунку. RLS у Postgres немає |
| Rate limiting / квоти | `app/core/rate_limiting.py`, `plans.py`, тести квот | Робочий |
| Білінг / платежі | Є лише зміна плану (`ChangePlanModal`). Stripe немає | Заплановано |
| Dashboard / метрики використання | `app/services/dashboard/service.py`, frontend `UsageChart` | Робочий (метрики використання, а не бізнес-KPI на кшталт км чи хвилин, які вдалося заощадити) |
| Landing page | `src/pages/LandingPage.tsx` (268 LOC), before/after webp, hero | Є, англійською. Немає ES/EU, ціни, CTA для пілоту |

### 1.4 Тести та якість

- Backend: 33 тест-файли, **189 функцій `test_`** (sqlite/aiosqlite, моки для OpenAI). Coverage не вимірюється: `pytest-cov` у deps немає, бейджа немає.
- Frontend: 6 тест-файлів, близько 17 тест-кейсів, і **CI їх не запускає**.
- `MANUAL_TEST_PLAYBOOK.md` написаний українською.
- Бенчмарків, датасетів (Solomon, Gehring-Homberger, CVRPLIB), журналів експериментів, ADR і results-звітів **немає взагалі** (grep `benchmark|solomon|cvrplib|dataset` дає 0 збігів).

### 1.5 README

- Backend `README.md` **застарів і шкодить**: там досі написано "This is currently a **scaffold**: stub signatures and docstrings, not working business logic". Він посилається на репозиторій `ai-delivery-planner-infra`, якого локально немає. Розділ про Quantum є лише в `main`.
- Frontend `README.md` хороший: проблема, цінність, стек і live demo.

### 1.6 Секрети

- `.env` є в `.gitignore`, у git не відстежується. Пошук по всій історії обох репозиторіїв (`sk-…`, `AIza…`, токени) реальних ключів не знайшов. Секрети на Fly задаються через `fly secrets`.
- `app/core/config.py` має дефолт `JWT_SECRET = "change-me"`. Застосунок не падає при старті, якщо це значення лишилося в production.
- Локальний `.env` містить реальні `OPENAI_API_KEY`, `GOOGLE_MAPS_API_KEY`, `GMAIL_APP_PASSWORD`, `IBM_QUANTUM_TOKEN` (значення не читалися). Це нормально, але не можна випадково закомітити.

---

## 2. Ризики для заявки

1. **Новизна.** VRP на OR-Tools і LLM-парсинг через OpenAI оцінювач вважатиме "інтеграцією готових інструментів", а не I+D. Твердження про новизну має спиратися на (а) гібридний конвеєр LLM→constraint solver з вимірюваною якістю на брудних даних малого бізнесу, (б) quantum/QUBO territory planning. Але
2. **Quantum-модуль на ≤12 кубітах має квантову перевагу нуль за побудовою**: точний brute force поруч обчислюється за мілісекунди. Якщо подати його як "квантову оптимізацію для клієнтів", технічний експерт це розвалить. Чесне формулювання таке: "дослідницька лінія з невизначеністю: чи дає QAOA або parameter transfer якість ≥ класичної на декомпозованих підзадачах; гібридний fallback гарантує, що результат не гірший за baseline". Це правильно оформлена технологічна невизначеність, і її треба задокументувати.
3. **Немає жодного числа.** Немає бенчмарку проти baseline, немає вимірювань "км, які вдалося заощадити", немає точності LLM. Для I+D-кваліфікації (BEAZ) це критично.
4. **Haversine замість дорожніх відстаней.** Результати на реальних маршрутах Біскаї (гори, ріка Нервіон, мости) будуть неточні. Варто зробити OSRM чи Google Distance Matrix пунктом роботи для гранту.
5. **Ліцензія та IP.** Обидва репозиторії публічні, frontend під MIT, backend без ліцензії (за замовчуванням "all rights reserved", але код публічний). MIT означає, що будь-хто може законно взяти frontend. Для гранту, який фінансує "власну технологію", це послаблює IP-позицію і ускладнює твердження про ексклюзивність. Крім того, роботу виконано до реєстрації autónomo, тому потрібен документ про внесення IP у діяльність.
6. **Таймінг робіт.** DFB зазвичай фінансує витрати, понесені *після* подачі заявки або в межах вікна програми. Те, що вже зроблено (07–12.2026), є "фоновою технологією" (background), а не фінансованими витратами. План має описувати *нову* роботу у 2027.
7. **Змішування з навчальним контентом.** У backend-репозиторії лежить великий публічний `docs/` tutorial-сайт (Python, JS, interview-ai, quantum-doc), а в робочій копії є невідстежувані `interview-prep-*.html`. Для оцінювача це шум, який виглядає як "навчальний проєкт". Згідно з нотаткою в memory, docs мають бути анонімізовані щодо коду роботодавця, тож слід перевірити, що там немає чужого коду.
8. **Застарілий README** прямо каже "scaffold / not working business logic". Його треба виправити до того, як хтось відкриє репозиторій.
9. **Залежність від OpenAI / Google / IBM.** Потрібні аргументи щодо GDPR (адреси клієнтів ідуть в OpenAI). Немає DPA, privacy policy і data-flow документа.
10. **Frontend CI не запускає тести.** Покриття не вимірюється. Дрібниці, але їх легко помітити.

---

## 3. Що КРИТИЧНО додати до ~10.02.2027 (за пріоритетом)

Оцінки дано в днях роботи одного розробника.

| # | Пункт | Чому це важливо оцінювачу | Що створити | Днів |
|---|---|---|---|---|
| 1 | **Відтворюваний бенчмарк VRP** проти baselines на публічних датасетах | Вимірюваний результат проти baseline — головний доказ для I+D | `benchmarks/vrp/` з `datasets/` (скрипт завантаження Solomon C1/R1/RC1 100 вузлів, Gehring-Homberger 200–400, CVRPLIB X-set), `run_benchmark.py` (наш конвеєр проти OR-Tools default, проти nearest-neighbour/"ручного" baseline, проти best-known solution), `results/*.csv`, `Makefile`/`just bench`; gap % до BKS, час, порушення часових вікон | 4–5 |
| 2 | **Звіт за результатами** (PDF/MD із графіками) | Іде в memoria técnica як додаток | `docs/rd/results/2027-01_vrp_benchmark.md` + PNG-графіки; одна сторінка в стилі "executive" | 1–2 |
| 3 | **Eval LLM-парсингу** (точність на брудних даних ES/EU) | Без цього LLM-частина виглядає як просто виклик API, а з цим стає вимірюваною новизною | `benchmarks/llm_parsing/dataset.jsonl` (200–300 синтетичних, але реалістичних рядків іспанською/баскською/англійською з помилками в адресах, часових вікнах і пріоритетах) + `eval.py` (precision/recall по полях, доля геокодованих адрес до й після очищення, вартість на 100 замовлень) | 3–4 |
| 4 | **Документ про технологічну невизначеність і стан мистецтва** | Ядро кваліфікації I+D (BEAZ/Manual de Frascati): гіпотеза, невизначеність, чому не можна просто купити готове | `docs/rd/technical_uncertainty.md`: гіпотези H1–H4 (LLM→solver на брудних даних; territory decomposition QUBO; quantum parameter transfer; road-matrix у Біскаї), що відомо зі стану мистецтва, що невідомо, критерії успіху | 2 |
| 5 | **R&D dossier: ADR + журнал експериментів** | Показує систематичну роботу, а не "просто код" | `docs/rd/adr/0001-ortools-vs-llm-routing.md`, `0002-haversine-temporary.md`, `0003-qubo-territory-bisection.md`, `0004-numpy-statevector-vs-qiskit.md`, `0005-classical-fallback.md`, `0006-multi-tenancy-app-level.md`; `docs/rd/experiment_log.md` (дата, гіпотеза, налаштування, результат, рішення). Частину заднім числом можна відновити з історії комітів, позначивши це чесно | 2 |
| 6 | **Quantum-експеримент із чесною постановкою** | Перетворює "іграшку" на валідний дослідницький результат | `benchmarks/territory/`: approximation ratio QAOA (sim / FakeBrisbane / 1–2 реальні IBM-запуски) проти brute force, проти k-means, проти spectral partitioning на 8/10/12 кубітах, p=1..3; таблиця з QPU-секундами. Висновок без перебільшень | 3 |
| 7 | **IP, авторство та ліцензії** | Оцінювач і BEAZ перевіряють, що технологія належить заявнику і що немає копілефт-конфліктів | `LICENSE` (proprietary, "All rights reserved") у backend; рішення по frontend (див. п. 8); `docs/legal/ip_statement.md` (автор один, дати, перелік репозиторіїв, хеш першого коміту, сторонні сервіси); `docs/legal/third_party_licenses.md`, згенерований через `pip-licenses --format=markdown` і `npx license-checker --summary`. OR-Tools: Apache-2.0; Qiskit: Apache-2.0; перевірити, чи немає GPL/AGPL | 1 |
| 8 | **Рішення щодо ліцензії та видимості** | MIT на frontend і публічний backend послаблюють заяву про ексклюзивну технологію | Рекомендовано: зробити обидва репозиторії **private** (або перевести frontend на proprietary новим комітом; MIT на старих версіях відкликати не можна, тож це треба згадати). Для оцінювача надати доступ до приватного репозиторію або архів чи відео | 0.5 |
| 9 | **Оновити README backend і створити root-overview** | Перше, що відкриває технічний експерт | Прибрати "scaffold"; додати архітектурну схему, стан модулів (таблиця з п. 1.3), quick-start, посилання на бенчмарки та R&D dossier; винести `docs/` tutorial-сайт в окремий репозиторій або гілку | 1 |
| 10 | **Demo-середовище + seed-дані Біскаї** | Оцінювач чи консультант BEAZ має побачити роботу за 5 хвилин | `app/scripts/seed_demo.py` (організація "Demo Bilbao", 3 депо, 6 водіїв, 120 доставок по Bilbao/Getxo/Barakaldo з часовими вікнами та "брудними" нотатками), demo-акаунт тільки для читання, 3-хвилинне відео (`docs/demo/demo_script.md`) | 2 |
| 11 | **Дорожня матриця (OSRM / Google Distance Matrix) за feature-flag** | Знімає найочевиднішу технічну критику і дає метрику "haversine проти реальних доріг" для звіту | `app/services/route_optimizer/distance_osrm.py` + конфіг; або залишити це як перший work package гранту, але описати | 2–3 (або перенести в план) |
| 12 | **Безпека в production** | Professional engineering | Відмовлятися від старту, якщо `JWT_SECRET == "change-me"` і ENVIRONMENT=production; `SECURITY.md`; Dependabot; `pip-audit` і `npm audit` у CI; `docs/legal/data_flow_gdpr.md` (які поля йдуть в OpenAI, анонімізація, DPA) | 1.5 |
| 13 | **Покриття тестами і frontend-тести в CI** | Дешевий сигнал зрілості | Додати `pytest-cov` + `--cov-report` у CI і бейдж; у frontend CI додати `npm test` | 0.5 |
| 14 | **Бізнес-KPI в продукті** | Оцінювач хоче бачити вимірюваний вплив для клієнта | Розрахунок і показ "км / хвилини, які вдалося заощадити, порівняно з порядком введення" на кожен маршрут (`dashboard/service.py` + картка в UI) | 1.5 |
| 15 | **Валідація ринку і готовність до пілоту** | Для "Nuevas empresas innovadoras" це обов'язково | 3–5 листів про наміри (LOI) від місцевих бізнесів (флористи, пекарні, дистрибутори в Біскаї); landing ES/EU з формою заявки на пілот; `docs/business/pilot_offer.md` | 1 (dev) + бізнес-робота |

**Разом за критичними пунктами:** приблизно 25–30 днів роботи. Реалістично до 10.02 встигнути пункти 1–10, 12, 13 (близько 20 днів), а 11 і 14 описати як WP1 у плані гранту.

### Nice to have

- Підписаний OpenAPI-спек `docs/api/openapi.json`, згенерований у CI (0.5 д).
- Postgres RLS як другий шар ізоляції тенантів (2 д).
- Stripe-білінг (2–3 д). Для гранту не обов'язково.
- i18n UI ES/EU (2 д). Плюс для регіональної програми.
- Observability: Sentry, структуровані логи, `/metrics` Prometheus (1 д).
- Celery-воркер для асинхронних оптимізацій великих задач у production (1–2 д).
- Нормалізувати git-ідентичність (`.mailmap`) (0.1 д).
- `CHANGELOG.md` + семантичні теги релізів (v0.1 = MVP 07.2026, v0.2 = quantum 10.2026). Дає видиму хронологію I+D (0.3 д).
- Окремий репозиторій `ai-delivery-planner-infra`, на який посилається README, або прибрати посилання.

---

## 4. Як формулювати новизну в заявці (рекомендація)

1. **Основна лінія:** гібридний конвеєр "LLM-нормалізація брудних даних малого бізнесу (ES/EU/EN) → constraint solver → LLM-пояснення та перепланування природною мовою", з вимірюваною якістю (eval) і вимірюваною економією (бенчмарк). Невизначеність полягає в надійності LLM-витягу і в тому, як помилки витягу впливають на допустимість маршрутів.
2. **Дослідницька лінія (ризикова, з невизначеним результатом):** декомпозиція territory planning у QUBO і гібридний класично-квантовий солвер з гарантованим fallback. Справжнє виконання на IBM QPU з ledger для відтворюваності. Подавати як exploratory I+D з чесною метрикою approximation ratio, без заяв про перевагу.
3. **Технічний план 2027:** дорожня матриця, масштабування понад 12 кубітів через декомпозицію, динамічне перепланування в реальному часі, пілоти в Біскаї.

## 5. Ключові файли-докази

- VRP: `app/services/route_optimizer/solver.py`, `constraints.py`, `distance.py` (гілка `main`)
- LLM: `app/services/ai/parser.py`, `planner.py`, `replanner.py`
- Quantum: `app/services/territory/qaoa.py`, `providers.py`, `problem.py`, `service.py`; `app/quantum_ledger/`
- Multi-tenancy: `app/repositories/base.py`, `app/tests/test_multi_tenancy.py`
- Деплой/CI: `fly.toml`, `Dockerfile`, `.github/workflows/ci.yml` (обидва репозиторії), `vercel.json`
- Ліцензія: `ai-delivery-planner-frontend/LICENSE` (MIT); у backend відсутня
- Застарілий README: `ai-delivery-planner-backend/README.md` (рядок "This is currently a scaffold")
