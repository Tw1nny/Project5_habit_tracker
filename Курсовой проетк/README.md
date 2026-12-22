# Habit Tracker API

Backend SPA-приложения для отслеживания полезных привычек. Проект реализован на Django и Django REST Framework, использует JWT-авторизацию, Celery и Telegram Bot API.

## Возможности

- регистрация и JWT-авторизация пользователей;
- CRUD собственных привычек;
- просмотр публичных привычек всех пользователей без права изменения;
- приятные и связанные привычки, вознаграждения;
- проверка времени выполнения и периодичности;
- limit/offset-пагинация по 5 записей;
- напоминания в Telegram через Celery Beat;
- Swagger и ReDoc;
- настройка CORS и параметров через `.env`.

## Быстрый запуск

Требуются Python 3.10+ и Poetry 2.0+.

Установка зависимостей и запуск:

```bash
poetry config virtualenvs.in-project true --local
poetry install
cp .env.template .env
poetry run python manage.py migrate
poetry run python manage.py createsuperuser
poetry run python manage.py runserver
```

В Windows при отсутствии `cp` скопируйте `.env.template` в `.env` вручную. Окружение создаётся внутри проекта: в PyCharm выберите интерпретатор `.venv\Scripts\python.exe`.

Перед публикацией проекта замените `SECRET_KEY`, настройте `ALLOWED_HOSTS`, БД и отключите `DEBUG`.

По умолчанию используется SQLite. Для PostgreSQL укажите в `.env`:

```dotenv
DB_ENGINE=django.db.backends.postgresql
DB_NAME=habit_tracker
DB_USER=postgres
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=5432
```

## API

| Метод | URL | Описание |
|---|---|---|
| POST | `/api/users/register/` | Регистрация |
| GET, PATCH | `/api/users/me/` | Профиль и Telegram Chat ID |
| POST | `/api/token/` | Получение access и refresh токенов |
| POST | `/api/token/refresh/` | Обновление access токена |
| GET, POST | `/api/habits/` | Список своих привычек и создание |
| GET, PUT, PATCH, DELETE | `/api/habits/{id}/` | Работа с собственной привычкой |
| GET | `/api/habits/public/` | Публичные привычки |
| GET | `/api/schema/` | Схема OpenAPI |
| GET | `/api/docs/` | Swagger UI |
| GET | `/api/docs/redoc/` | ReDoc |

Для защищённых эндпоинтов передайте заголовок:

```text
Authorization: Bearer <access-token>
```

Пример создания полезной привычки:

```json
{
  "place": "Дома",
  "time": "08:00:00",
  "action": "Выпить стакан воды",
  "is_pleasant": false,
  "periodicity": 1,
  "reward": "Чашка кофе",
  "duration": 60,
  "is_public": false
}
```

Чтобы вместо текстового вознаграждения использовать приятную привычку, передайте её идентификатор в `related_habit`, а `reward` оставьте `null`.

Пагинация:

```text
GET /api/habits/?limit=5&offset=0
```

Ответ содержит `count`, `next`, `previous` и `results`.

## Правила валидации

- нельзя одновременно указать `reward` и `related_habit`;
- длительность выполнения — от 1 до 120 секунд;
- связанной может быть только привычка с `is_pleasant=true`;
- у приятной привычки не может быть вознаграждения или связанной привычки;
- периодичность — от 1 до 7 дней.

## Telegram и Celery

1. Создайте бота через [@BotFather](https://t.me/BotFather) и укажите токен в `.env`:

   ```dotenv
   TELEGRAM_BOT_TOKEN=your-bot-token
   ```

2. Запустите Redis. При установленном Docker:

   ```bash
   docker compose up -d redis
   ```

3. Начните диалог с созданным ботом и узнайте Chat ID через `getUpdates`. Сохраните его при регистрации или запросом `PATCH /api/users/me/`:

   ```json
   {"telegram_chat_id": "123456789"}
   ```

4. Запустите worker и планировщик в отдельных терминалах с активированным окружением:

   ```bash
   poetry run celery -A config worker -l INFO --pool=solo
   poetry run celery -A config beat -l INFO
   ```

   На Linux/macOS параметр `--pool=solo` можно не указывать.

Celery Beat каждую минуту ищет привычки, время которых наступило, и ставит отправку напоминаний в очередь. Повторная отправка учитывает периодичность привычки.

## Тесты и качество кода

```bash
poetry run python manage.py test
poetry run coverage run manage.py test
poetry run coverage report -m
poetry run flake8
```

Тесты используют отдельную временную БД и моки Telegram API, поэтому реальные сообщения не отправляются.
