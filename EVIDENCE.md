# Индекс свидетельств ЭК3

## Проверенный кандидат

Прогоны от 10 декабря 2026 года выполнены на
[`ace9e20692f346501cb76c00155f5b56dbf72912`](https://github.com/SnailCode1/ava-rbpo-project/commit/ace9e20692f346501cb76c00155f5b56dbf72912).
Compose, S11 и S12 используют [Dockerfile продукта](./product/Dockerfile) и
собирают отдельные образы. Сдаваемый снимок включает последующее обновление
Markdown с результатами. Код, тесты, Dockerfile, Compose и workflow совпадают
с проверенным коммитом. [Решение о выпуске](./RELEASE_DECISION.md)

| Проверка | Результат и идентификатор | Первичные материалы |
| --- | --- | --- |
| Сборка, pytest и Compose | 46 тестов прошли без пропусков, включая PostgreSQL и расширенный тест SR-03. Liveness и readiness вернули HTTP 200. Образ `sha256:947f38ab1d1dd650543fd0f7889735a2714a565f87ad2aec735fcf69d9a7a172`. | [Прогон](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48523413582), [артефакт](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48523413582/artifacts/16392337912) с `checked_commit.txt`, `pytest.xml`, `app-image.txt` и HTTP-ответами |
| S09. SAST и поиск секретов | Bandit выдал 2 предупреждения B105. Gitleaks зафиксировал 74 совпадения в файлах и 91 в истории. Значения замаскированы. | [Прогон](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48523475835), [артефакт](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48523475835/artifacts/16393382086) с `run-info.json`, `bandit.json`, `gitleaks-files.json` и `gitleaks-history.json), [разбор](./FINDINGS.md#результаты-на-кандидате-ace9e20) |
| S11. SBOM, SCA и сканирование образа | В SCA Python-зависимостей 0 записей. Сканирование образа выявило 341 системную запись и 3 сигнала о setuptools. Проверка SBOM содержит 31 системную запись. В образе прошли 46 тестов с PostgreSQL. Образ `sha256:5dc950d732090aefee2857cbcd7df8cf67ca594c342725efa7975bb77f3d0c53`. | [Прогон](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48523413737), [артефакт](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48523413737/artifacts/16393965744) с `run-info.json`, `image.cdx.json`, `sca.json`, `image-scan.json`, `sbom-sca.json` и `tests.xml`, [разбор](./FINDINGS.md#результаты-на-кандидате-ace9e20) |
| S12. Пассивный DAST | Шесть GET-маршрутов проверены анонимно, под клиентом, сотрудником и администратором. Во всех 26 записанных ответах есть `nosniff`. Четыре отчёта ZAP содержат 0 предупреждений. Образ `sha256:5232ec6f0b44c4bb5fc46308a6145582af8f4ce3e15c1be1e1c5665291b4757d`. | [Прогон](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48523413657), [артефакт](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48523413657/artifacts/16393832165) с `run-info.json`, `http.json` и четырьмя отчётами ZAP |

Срок хранения артефактов S09, S11 и S12 истекает 9 января 2027 года.
Артефакт сборки доступен до 10 марта 2027 года. Маршрут воспроизведения
проверок указан в [решении о выпуске](./RELEASE_DECISION.md#воспроизведение).

## Исторический прогон на 4574b19

Проверена версия продукта [`4574b194015bdbdb43e84c9bc660fe567dd712a4`](https://github.com/SnailCode1/ava-rbpo-project/commit/4574b194015bdbdb43e84c9bc660fe567dd712a4).
На этой версии подготовили черновик индекса перед выбором кандидата. Запуски GitHub Actions от 10 декабря
2026 года используют один коммит и [один Dockerfile](./product/Dockerfile). Каждый
запуск собирает свой образ. ID ниже позволяют связать выводы с конкретной сборкой.

| Проверка | Результат и границы | Первичные материалы |
| --- | --- | --- |
| Сборка, pytest и запуск Compose | 46 тестов прошли, включая проверки PostgreSQL. `/api/v1/health/live` и `/api/v1/health/ready` вернули HTTP 200. Стенд Compose использовал образ `sha256:e4386c59d895bba047b809b41fc07edd8c1f222523b790fca10bdb2606848d8d`. | [Запуск](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48504588294), [артефакт](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48504588294/artifacts/16382716460) с `checked_commit.txt`, `pytest.xml`, `app-image.txt` и HTTP-ответами |
| S11. SBOM, SCA и сканирование образа | В SCA Python-зависимостей 0 записей. В отчёте Trivy по образу 341 системная запись и 3 записи для setuptools. В отдельной проверке SBOM 31 системная запись. В самом образе прошли 46 тестов. Образ `sha256:a7f7c927ca16a740b04d6545fd847b97ec4c38db37d65989b462f209b6c2ca12`. | [Запуск](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48504588253), [артефакт](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48504588253/artifacts/16381274299) с `run-info.json`, `image.cdx.json`, `sca.json`, `image-scan.json`, `sbom-sca.json` и `tests.xml`, [решения по находкам](./FINDINGS.md#результаты-на-версии-4574b19) |
| S12. Пассивный DAST | Шесть GET-маршрутов проверены без входа и с ролями клиента, сотрудника и администратора. ZAP не выдал предупреждений в четырёх проходах. `nosniff` есть во всех 26 записанных HTTP-ответах. Образ `sha256:15a4b34dea219e5457dd45a85b7634e8833618c1f764816dc764f87a8bb8a21e`. | [Запуск](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48504588311), [артефакт](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48504588311/artifacts/16383970219) с `run-info.json`, `http.json` и четырьмя отчётами ZAP, [F-S12-01](./FINDINGS.md#f-s12-01-отсутствовал-nosniff-у-приложения-клуба) |
| SAST и поиск секретов | Последние сохранённые результаты относятся к прежней проверке S12 на базе `8ab623b`. В её области Bandit выдал два сигнала B105, Gitleaks не нашёл совпадений. Для `4574b19` повтор этих проверок не зафиксирован. | [Версия и команды](./security/s12/evidence/integrated/run-info.json), [Bandit](./security/s12/evidence/integrated/bandit.json), [Gitleaks по файлам](./security/s12/evidence/integrated/secrets-files.json) и [истории](./security/s12/evidence/integrated/secrets-history.json), [решения S09](./FINDINGS.md#f-s09-01-ключ-для-локальной-разработки) |

Ссылки на артефакты S11 и S12 действуют до 9 января 2027 года.
Область доказательств соответствует указанному коммиту и идентификаторам образов.
При оформлении решения о выпуске нужно привязать результаты к фактической версии
кандидата и сохранить отчёты, необходимые для проверки решения.

## Приоритетные угрозы и проверки

Идентификаторы соответствуют [модели угроз](./THREAT_MODEL.md),
[требованиям](./SECURITY_REQUIREMENTS.md) и [решениям](./SECURITY_SOLUTIONS.md).
Тесты ниже входят в прогон pytest на `ace9e20`. Первичная ручная
проверка S07 и локальный повтор SR-03 приведены с исходными SHA.

| Угроза, требование, решение | Проверенный сценарий | Свидетельство |
| --- | --- | --- |
| T-02, SR-03, D-02 | Расширенный API-тест проверяет точный ID визита в личной истории каждого из двух клиентов. Клиент A получает 403 без записей из истории B, а сотрудник на том же маршруте получает визит B. Локальный прогон `pytest -ra tests/test_visits.py` из `product/` на SQLite дал `7 passed`. | [Изменение теста на `15eac97`](https://github.com/SnailCode1/ava-rbpo-project/commit/15eac9776a50f6ad820046d1b36467d71d8e31e4), [ручная проверка S07 на `1c1c8b1`](#s07-контроль-доступа-к-истории-посещений) |
| T-03, SR-02, D-01 | API отклоняет операции без нужной роли. В S12 дополнительно проверены коды 401, 403 и 200 на выбранных маршрутах. | [test_plans_memberships.py](./product/tests/test_plans_memberships.py), [HTTP-ответы S12](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48504588311/artifacts/16383970219) |
| T-04, SR-06 и SR-09, D-03 | Сервис отклоняет недопустимые периоды заморозки. Конкурентные заморозки в PostgreSQL вместе не расходуют больше оставшегося лимита. Попытки задать защищаемые поля выдачи отдельно проверены в S06. | [test_freezes.py](./product/tests/test_freezes.py), [тест конкурентных заморозок](./product/tests/test_postgresql_integration.py), [ручная проверка S06 на `6488385`](#s06-цепочка-подтверждения-свойства-безопасности) |
| T-05, SR-10, D-03 | Повтор с тем же ключом не создаёт второй визит. Два конкурентных запроса не списывают последнее посещение дважды. | [test_visits.py](./product/tests/test_visits.py), [тесты PostgreSQL](./product/tests/test_postgresql_integration.py) |
| T-06, SR-08, D-03 и D-04 | При ошибке PostgreSQL после flush API возвращает 503, запись о визите не сохраняется и остаток посещений не меняется. | [Тест отката на PostgreSQL](./product/tests/test_postgresql_integration.py) |

# S06. Цепочка подтверждения свойства безопасности

## Свойство и механизм

- Требуемое свойство. При выдаче абонемента сотрудник передаёт только `user_id` и `plan_id`. Срок действия, остаток посещений и статус задаёт сервер. Связанные материалы - [SR-09](./SECURITY_REQUIREMENTS.md), [T-04](./THREAT_MODEL.md), [D-03](./SECURITY_SOLUTIONS.md).
- Обеспечивающий механизм. [Маршрут выдачи](./product/src/club_service/api/routes/memberships.py) принимает тело через модель [MembershipCreate](./product/src/club_service/schemas/memberships.py). В модели задано `extra="forbid"`, поэтому поля вне схемы отклоняются при валидации. При штатном запросе [сервис выдачи](./product/src/club_service/services/memberships.py) рассчитывает срок по тарифу, берёт из него лимит посещений и ставит статус `ACTIVE`.
- Версия и условия. Проверен коммит [648838526518ad42caf5c03991319e2a547345b8](https://github.com/SnailCode1/ava-rbpo-project/commit/648838526518ad42caf5c03991319e2a547345b8). Запуск 09.12.2026 в 17:51 по Москве. Запросы прошли через FastAPI и HTTPX `ASGITransport` внутри процесса. База - SQLite 3.53.1 в памяти, сессия подключена через тестовую зависимость `get_session`. Использовались Python 3.12.16, FastAPI 0.115.14, Pydantic 2.14.3, SQLAlchemy 2.0.41 и HTTPX 0.28.1. В базе были сотрудник с ролью `EMPLOYEE`, клиент `user_id=2` без абонемента и тариф `plan_id=1` на 30 дней и 12 посещений.

## Проверки и результаты

- Позитивная проверка. Сотрудник отправил `POST /api/v1/memberships` с `user_id=2` и `plan_id=1`. Ожидались `201` и одна запись с условиями тарифа. API вернул `201`. В базе появилась одна запись со сроком 30 дней, остатком 12 посещений и статусом `ACTIVE`. Данные в ответе и в базе совпали.
- Негативная проверка. Тот же сотрудник отправил три запроса на выдачу, добавляя по одному полю: `expires_at`, `remaining_visits` и `status`. Для каждого запроса ожидались `422` и отсутствие записи об абонементе. Во всех трёх случаях API вернул `422` с ошибкой `extra_forbidden` для добавленного поля. После каждого запроса в базе осталось 0 абонементов клиента.
- Команда, условия выполнения и результат. Проверку запустили через `python -` с исходниками из `product/src`. Для повтора нужно создать таблицы проекта в чистой базе, добавить сотрудника, клиента и тариф с указанными параметрами. Войти сотрудником через `POST /api/v1/auth/login`. Сначала отправить три негативных запроса, затем штатный. После каждого ответа проверить записи в `memberships` для клиента. Точные тела запросов, ответы API и результаты чтения базы есть в [выводе запуска](./S06_SR09_RUN.txt).

## Вывод и границы

На проверенном коммите API выдачи отклоняет все три серверных поля и не создаёт абонемент при отказе. Штатный запрос создаёт одну запись с данными тарифа. Для подтверждения `SR-09` изменения кода не понадобились. Проверка касается выдачи абонемента на тестовой SQLite. PostgreSQL, продление и заморозку в этом запуске не проверяли.

# S07. Контроль доступа к истории посещений

## Свойство и механизм

- Требуемое свойство. Клиент может читать историю только своих посещений. История по ID клиента доступна через служебный маршрут. Связанные материалы - [SR-03](./SECURITY_REQUIREMENTS.md), [T-02](./THREAT_MODEL.md), [D-02](./SECURITY_SOLUTIONS.md).
- Обеспечивающий механизм. [Маршрут `/visits/me`](./product/src/club_service/api/routes/visits.py) берёт ID из текущего пользователя. [Запрос к базе](./product/src/club_service/repositories/visits.py) выбирает посещения по владельцу абонемента. Маршрут `/users/{user_id}/visits` принимает ID из пути, поэтому перед чтением срабатывает [проверка `require_employee`](./product/src/club_service/api/dependencies/auth.py). Она пропускает сотрудника или администратора и возвращает `403` клиенту.
- Версия и условия. Проверен коммит [1c1c8b125d427919a2a3c85d7e9cdb7eaa70b9ec](https://github.com/SnailCode1/ava-rbpo-project/commit/1c1c8b125d427919a2a3c85d7e9cdb7eaa70b9ec). Запуск 09.12.2026 в 18:08 по Москве. Запросы прошли через FastAPI и HTTPX `ASGITransport` на SQLite в памяти. Сотрудник вошёл с ролью `EMPLOYEE`, оба клиента вошли с ролью `CLIENT`. Сотрудник выдал клиентам абонементы и зарегистрировал по одному визиту. В базе визит `1` принадлежал клиенту A (`user_id=2`), визит `2` - клиенту B (`user_id=3`).

## Проверки и результаты

- Позитивная проверка. Клиенты A и B по очереди запросили `GET /api/v1/visits/me`. Ожидались `200` и одна своя запись в каждом ответе. A получил только визит `1`, B получил только визит `2`. Сотрудник запросил `GET /api/v1/users/3/visits` и получил `200` с визитом клиента B, как и ожидалось.
- Негативная проверка. Клиент A запросил `GET /api/v1/users/3/visits`. Ожидался `403` без истории клиента B. API вернул `403` и только сообщение `Employee role is required`. Тем же маршрутом сотрудник получил историю B, поэтому проверяли доступ к существующим данным.
- Команда, условия выполнения и результат. Проверку запустили через `python -` с исходниками из `product/src`. Для повтора нужно создать на тестовой базе сотрудника, двух клиентов и тариф, войти через `/api/v1/auth/login`, выдать каждому клиенту абонемент и зарегистрировать по визиту. Затем запросить историю от имени обоих клиентов и сотрудника. Тем же запуском прогнали штатные тесты из `product/tests` с `pytest`. [Вывод запуска](./S07_SR03_RUN.txt) содержит ответы API, владельцев визитов из базы и итог тестов.

## Вывод и границы

Клиенты получают только свои посещения. Клиент A не получил историю B через служебный маршрут, а сотрудник прочитал её по тому же ID. Проверка подтверждает `SR-03` для двух маршрутов истории посещений. Она не охватывает все маршруты с данными клиентов и работу на PostgreSQL.

# S08. Сборка, тесты и стенд проверок

## Версия и запуск

- Проверен [коммит 32b9d23](https://github.com/SnailCode1/ava-rbpo-project/commit/32b9d236ac8551e3469bb05e16230bd53901f64a).
- В [Dockerfile](./product/Dockerfile) используется Python 3.12. При запуске контейнера выполняется `alembic upgrade head`, затем запускается `uvicorn club_service.main:app`. В [Compose](./product/compose.yaml) используются сервисы `app` и `db` (PostgreSQL 18). Команда запуска из `product/` - `docker compose up --build --wait`. Она описана в [README продукта](./product/README.md#запуск-через-docker-compose).
- [Build and tests](./.github/workflows/verification.yml) собирает и устанавливает пакет на Python 3.12.16, запускает тесты из `product/tests` с отдельной базой PostgreSQL и поднимает стенд через Compose. В артефакт прогона входят `checked_commit.txt`, отчёт pytest, ID образа и ответы `/api/v1/health/live` и `/api/v1/health/ready`.

## Результаты

- Локально на Windows собран и установлен `ava_club_service-0.1.0-py3-none-any.whl`. Тесты запущены на установленном пакете с Python 3.12.16, pytest 8.4.2 и SQLite 3.53.1. Результат - `38 passed, 7 skipped`. Пропущены тесты PostgreSQL, так как `TEST_DATABASE_URL` локально не задан.
- Локальный запуск на Windows из `product/`. Команда `docker compose up --build --wait` собрала образ `product-app:latest`. Контейнеры `product-db-1` и `product-app-1` перешли в состояние `Healthy`. SHA-256 списка манифестов образа - `45d35bc71d65d300b941ec38d75dd4383fff888f5a321a450b2cb4e35d31be93`.
- Проверки API на `127.0.0.1:8000`. `GET /api/v1/health/live` вернул `{"status":"ok"}`. `GET /api/v1/health/ready` вернул `{"status":"ready","database":"ok"}`.
- Другие участники успешно повторили локальный запуск Compose на коммите `32b9d23`.
- Успешный прогон [GitHub Actions](https://github.com/SnailCode1/ava-rbpo-project/actions/runs/48355189454). SHA-256: a7b174289eba661fc9356f366d76491967599c2923fb05eb40eff66bef789763.
