# Gemini Lab

Веб-приложение для работы с Google Gemini API: мультимодальные диалоги (текст + изображения), история чатов, редактирование сообщений с перегенерацией ответа и личный кабинет пользователя.

## Стек

- **Backend:** FastAPI, SQLAlchemy (async), PostgreSQL (`psycopg`), Alembic, Pydantic
- **AI:** `google-genai`
- **Auth & Security:** JWT (`PyJWT`), хеширование паролей через Argon2 (`pwdlib`)
- **Frontend:** Vanilla JS, HTML, CSS, `markdown-it`
- **Tests:** `pytest`, `pytest-asyncio`, `httpx`
- Docker, Docker Compose, Nginx.

## Основные возможности

- Регистрация, вход и профиль пользователя со счётчиком запросов
- Создание, переименование, просмотр и удаление чатов
- Отправка текстовых сообщений и нескольких изображений (`JPEG`, `PNG`, `WebP`)
- Хранение вложений и сгенерированных изображений на диске с проверкой прав доступа
- Редактирование отправленного сообщения с удалением последующей ветки и перегенерацией ответа Gemini (изменения в БД применяются только после успешного ответа модели)

## Структура проекта

```text
├── ai_interaction/   # Клиент и сборка запросов к Gemini API
├── alembic/          # Миграции базы данных
├── depends/          # Зависимости FastAPI (сессия БД, текущий пользователь)
├── errors/           # Кастомные исключения
├── files/            # Валидация и настройки загрузки файлов
├── frontend/         # Клиентская часть (HTML / CSS / JS)
├── models/           # ORM-модели SQLAlchemy
├── repos/            # Слой работы с БД
├── routers/          # HTTP-роуты (users, chats, files)
├── schemas/          # Pydantic-схемы и dataclass-модели
├── security/         # JWT-токены и хеширование паролей
├── services/         # Бизнес-логика, транзакции, оркестрация (Supervisor)
├── tests/            # Интеграционные тесты API
├── main.py           # Точка входа FastAPI и глобальные обработчики ошибок
├── config.py         # Конфигурация через .env
├──Dockerfile         # Инструкция по сборке контейнера
├──docker-compose.yml # Инструкция по запуску нескольких контейнеров
└──nginx.conf         # Настройки обработки запросов фронтенда
```


## 1. Клонирование и виртуальное окружение
```bash
git clone <url-репозитория>
cd "gemini lab"
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## 2. Настройка переменных окружения
cp .env.example .env

Переменная	Описание
GEMINI_API_KEY	API-ключ Google AI Studio
GEMINI_MODEL	Модель Gemini (например, gemini-2.5-flash)
BASE_URL	Строка подключения к PostgreSQL (для запуска через docker хостом указывается db (...@db:5432/...),локальный хост (postgresql+psycopg:///...))
TEST_BASE_URL	Строка подключения к тестовой БД для pytest
SECRET_KEY	Секретный ключ для подписи JWT
ALGORITHM	Алгоритм JWT (например, HS256)
POSTGRES_USER  Пользователь базы данных
POSTGRES_PASSWORD  Пароль от базы данных
POSTGRES_DB   Имя базы данных

## 3. Миграции и запуск(Запуск без docker)
alembic upgrade head
uvicorn main:app --reload

- Выполнить в консоли браузера:
localStorage.setItem('gemini_api_url', 'http://127.0.0.1:8000')

- Для фронтенда в отдельном терминале:
```bash
python -m http.server 5500 --directory frontend

```

## 4. Запуск через Docker

Для запуска через Docker достаточно клонировать репозиторий и создать .env (пункты 1 без venv и 2), 
затем выполнить docker compose up -d --build — миграции применятся автоматически, 
приложение откроется на http://127.0.0.1:5500

```bash
docker compose up -d --build
```


## Тестирование
В тестах используется отдельная база (TEST_BASE_URL) и мок для gemini_agent.send_request, поэтому реальные запросы в Google API не отправляются.
pytest -v

## Основные эндпоинты

| Метод | Путь | Описание | Авторизация |
| :--- | :--- | :--- | :---: |
| `GET` | `/health` | Проверка доступности сервиса | — |
| `POST` | `/users` | Регистрация пользователя | — |
| `POST` | `/users/login` | Вход и получение JWT-токена | — |
| `GET` | `/users` | Данные профиля и счётчик запросов | JWT |
| `POST` | `/chats` | Создание нового чата | JWT |
| `GET` | `/chats` | Список чатов пользователя | JWT |
| `GET` | `/chats/{chat_id}` | Информация о конкретном чате | JWT |
| `PATCH` | `/chats/{chat_id}` | Переименование чата | JWT |
| `DELETE` | `/chats/{chat_id}` | Удаление чата | JWT |
| `GET` | `/chats/{chat_id}/messages` | История сообщений чата | JWT |
| `POST` | `/chats/messages` | Отправка сообщения/файлов и генерация ответа Gemini | JWT |
| `PATCH` | `/chats/messages/{message_id}` | Редактирование сообщения и перегенерация ответа | JWT |
| `GET` | `/files/{file_id}` | Получение вложения по правам владельца | JWT |