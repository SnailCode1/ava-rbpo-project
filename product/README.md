# AVA Club Service

Серверная часть системы клубного членства спортзала.

## Запуск через Docker Compose

Для локального запуска нужны Docker и Docker Compose. Из корня репозитория
перейдите в `product/` и поднимите сервисы.

```bash
cd product
docker compose up --build --wait
```

Compose поднимает PostgreSQL. После проверки его готовности контейнер приложения
применяет миграции и запускает API. Swagger UI доступен по адресу
[`http://127.0.0.1:8000/docs`](http://127.0.0.1:8000/docs).
Если порт занят, задайте `AVA_HTTP_PORT` в окружении или в `.env`.

Для проверки сквозных сценариев создайте сотрудника и администратора.

```bash
docker compose exec app python -m club_service.cli create-admin --email admin@example.com
docker compose exec app python -m club_service.cli create-employee --email employee@example.com
```

`docker compose down` останавливает сервисы. Данные PostgreSQL сохраняются в
именованном томе между запусками.

## Запуск с локальным PostgreSQL

Для этого способа нужны Python 3.12+ и PostgreSQL.

**macOS и Linux**

```bash
cd product
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
cp .env.example .env
python -m dotenv -f .env run -- alembic upgrade head
uvicorn club_service.main:app --reload --env-file .env
```

**Windows PowerShell**

```powershell
cd product
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
cp .env.example .env
python -m dotenv -f .env run -- alembic upgrade head
uvicorn club_service.main:app --reload --env-file .env
```

Перед запуском создайте базу `ava_club` в локальном PostgreSQL и при необходимости
измените `DATABASE_URL` в `.env`. Health-check не создаёт таблицы и не требует миграций.

После запуска доступны:

- `GET http://127.0.0.1:8000/api/v1/health/live` - проверка процесса приложения;
- `GET http://127.0.0.1:8000/api/v1/health/ready` - проверка соединения с PostgreSQL;
- `http://127.0.0.1:8000/docs` - Swagger UI;
- `http://127.0.0.1:8000/redoc` - ReDoc.


Приложение, миграции и CLI читают настройки из окружения процесса. Команды выше
загружают их из `.env`. Вне режима `APP_ENV=local` требуется собственный
`JWT_SECRET_KEY` длиной от 32 байт.

## Проверки

```powershell
pytest
ruff check .
ruff format --check .
```

Интеграционный тест PostgreSQL запускается только при наличии отдельной тестовой базы:

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://postgres:postgres@localhost:5432/ava_club_test"
pytest -m postgresql
```

## Первые служебные пользователи при запуске без Docker

После применения миграций создайте администратора и сотрудника:

```text
python -m dotenv -f .env run -- python -m club_service.cli create-admin --email admin@example.com
python -m dotenv -f .env run -- python -m club_service.cli create-employee --email employee@example.com
```

Обе команды безопасно запрашивают пароль без отображения в консоли.

## Проверка сценариев через Swagger UI

1. Администратор создаёт тариф через `POST /api/v1/membership-plans`. Через
   `GET /api/v1/admin/membership-plans` он видит и активные, и отключённые тарифы.
   `PATCH /api/v1/membership-plans/{plan_id}` меняет параметры или деактивирует тариф.
2. Клиент отправляет `POST /api/v1/membership-requests` с идентификатором тарифа
   и UUID в `idempotency_key`. Для повтора того же запроса используется тот же UUID.
   Свои заявки клиент видит через `GET /api/v1/membership-requests/me`.
3. Сотрудник находит заявку через `GET /api/v1/users/{user_id}/membership-requests`
   и после проверки оплаты подтверждает её через
   `POST /api/v1/membership-requests/{request_id}/confirm`. При продлении новый
   оплаченный период начинается после последнего действующего или запланированного.
4. Клиент просматривает действующий абонемент в `GET /api/v1/memberships/me`
   и может заморозить его через `POST /api/v1/memberships/me/freezes`. Укажите
   `starts_on` и `ends_on` в формате `YYYY-MM-DD` по UTC. Первый день входит
   в заморозку, последний указывает день возобновления посещений.
5. Сотрудник видит действующий абонемент через `GET /api/v1/users/{user_id}/membership`
   и регистрирует визит через `POST /api/v1/visits`. Во время заморозки сервис
   отклоняет операции регистрации новых посещений.

## Структура

```text
product/
├── src/club_service/
│   ├── api/              # HTTP-маршруты и зависимости FastAPI
│   ├── core/             # Конфигурация и общесистемный код
│   ├── domain/           # Доменные сущности и правила
│   ├── infrastructure/   # База данных и внешние интеграции
│   ├── repositories/     # Интерфейсы доступа к данным
│   ├── schemas/          # Входные и выходные DTO API
│   └── services/         # Прикладные сценарии
└── tests/                # Автоматические тесты
```
