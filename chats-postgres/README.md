# Chats PostgreSQL Service

Сервис управления чатами и сообщениями на базе PostgreSQL.

## Структура

- `app/` - Python FastAPI приложение
  - `main.py` - точка входа приложения
  - `connections.py` - управление подключением к PostgreSQL
  - `chats_routes/` - REST API маршруты для чатов
  - `ws_routes/` - WebSocket маршруты для real-time обновлений
  - `cloud_api.py` - интеграция с S3 для аватаров чатов
- `initdb/` - инициализация БД
  - `init-postgres.sql` - SQL скрипт создания таблиц и триггеров
- `Dockerfile-api` - Docker образ для FastAPI приложения
- `Dockerfile-postgres` - Docker образ для PostgreSQL
- `docker-compose.yml` - оркестрация контейнеров
- `requirements.txt` - Python зависимости

## Запуск

### С Docker Compose

```bash
docker-compose up -d
```

### Локально (требуется PostgreSQL 15+)

```bash
# Установка зависимостей
pip install -r requirements.txt

# Создание переменных окружения
cp .env.example .env

# Инициализация БД
psql -h localhost -U postgres -d chats_db -f initdb/init-postgres.sql

# Запуск приложения
cd app
python main.py
```

## Переменные окружения

- `PORT` - порт приложения (по умолчанию 8000)
- `DB_HOST` - хост PostgreSQL (по умолчанию localhost)
- `DB_PORT` - порт PostgreSQL (по умолчанию 5432)
- `DB_NAME` - имя БД (по умолчанию chats_db)
- `DB_USER` - пользователь БД (по умолчанию postgres)
- `DB_PASSWORD` - пароль БД
- `REDIS_HOST` - хост Redis (опционально)
- `REDIS_PORT` - порт Redis (опционально)
- `DB_HOST` (API) - хост API сервиса БД для нотификаций
- `CLOUD_HOST` - endpoint S3
- `CLOUD_ID` - AWS Access Key ID
- `CLOUD_KEY` - AWS Secret Access Key

## API Endpoints

### Чаты

- `POST /api/chats/` - создать чат
- `PUT /api/chats/` - обновить чат
- `DELETE /api/chats/{email}/{chat_id}` - удалить чат

### WebSocket

- `GET /ws/chats` - подписка на обновления списка чатов
- `GET /ws/chat` - подписка на обновления конкретного чата и сообщений

## Миграция с MongoDB

Проект полностью перенесен с MongoDB на PostgreSQL:

- Коллекции MongoDB → Таблицы PostgreSQL
- ObjectId → UUID
- Индексы MongoDB → Индексы PostgreSQL
- Change Streams → PostgreSQL LISTEN/NOTIFY
- Документы → Нормализованные строки

## Schema

### Таблица chats
- `id` (UUID) - первичный ключ
- `name` (VARCHAR) - имя чата
- `description` (TEXT) - описание
- `avatar` (VARCHAR) - URL аватара
- `members` (TEXT[]) - массив email членов
- `created_at` (BIGINT) - timestamp создания
- `updated_at` (BIGINT) - timestamp обновления
- `last_updated_message_id` (UUID) - ID последнего сообщения

### Таблица messages
- `id` (UUID) - первичный ключ
- `chat_id` (UUID) - foreign key к chats
- `sender` (VARCHAR) - email отправителя
- `content` (TEXT) - содержимое сообщения
- `time` (BIGINT) - timestamp сообщения
- `read_by` (TEXT[]) - массив email, прочитавших сообщение
- `created_at` (BIGINT) - timestamp создания
- `updated_at` (BIGINT) - timestamp обновления

### Таблица unread_counts
- `chat_id` (UUID) - foreign key к chats
- `user_email` (VARCHAR) - email пользователя
- `count` (INT) - количество непрочитанных сообщений
