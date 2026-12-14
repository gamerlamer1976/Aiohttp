# REST API сервиса объявлений на Aiohttp

Асинхронный REST API сервис для размещения и управления объявлениями, реализованный на базе `aiohttp`, `SQLAlchemy 2.0 (asyncio)` и `PostgreSQL`.

## Технологический стек

* **Web-фреймворк:** `aiohttp` (`web.View`, `cleanup_ctx`, `middleware`)
* **База данных и ORM:** `PostgreSQL 16`, `SQLAlchemy 2.0 (asyncio)`, драйвер `asyncpg`
* **Безопасность и валидация:** `bcrypt` (хеширование паролей), `PyJWT` (аутентификация по `Bearer`-токену), `Pydantic v2` (валидация входящих JSON-данных)
* **Контейнеризация:** `Docker` и `Docker Compose`

## Структура проекта

* `main.py` — точка входа приложения, настройка маршрутов, `cleanup_ctx` и `session_middleware`
* `models.py` — асинхронные ORM-модели `User` и `Advertisement`, инициализация подключения к БД
* `views.py` — обработчики HTTP-запросов (`LoginView`, `UserView`, `AdvertisementView`)
* `auth.py` — хеширование паролей через `bcrypt`, генерация и проверка JWT-токенов
* `schema.py` — Pydantic-схемы валидации входящих данных
* `client.py` — асинхронный тестовый клиент на `aiohttp.ClientSession` (12 проверок всех сценариев API)
* `Dockerfile` и `docker-compose.yml` — сборка и оркестрация контейнеров приложения и PostgreSQL
* `.env.example` — шаблон переменных окружения

## Эндпоинты API

### Пользователи и аутентификация

| Метод | URL | Описание | Доступ | Статус ответа |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/users` | Регистрация нового пользователя | Публичный | `201 Created` |
| `POST` | `/login` | Получение JWT-токена по `email` и `password` | Публичный | `200 OK` |
| `GET` | `/users/{user_id}` | Получение данных пользователя | Публичный | `200 OK` |
| `PATCH` | `/users/{user_id}` | Изменение данных своего профиля | Владелец (`Bearer`) | `200 OK` |
| `DELETE` | `/users/{user_id}` | Удаление своего профиля | Владелец (`Bearer`) | `204 No Content` |

### Объявления

| Метод | URL | Описание | Доступ | Статус ответа |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/advertisements` | Получение списка всех объявлений | Публичный | `200 OK` |
| `POST` | `/advertisements` | Создание нового объявления | Авторизованный (`Bearer`) | `201 Created` |
| `GET` | `/advertisements/{ad_id}` | Получение объявления по ID | Публичный | `200 OK` |
| `PATCH` | `/advertisements/{ad_id}` | Редактирование своего объявления | Владелец (`Bearer`) | `200 OK` |
| `DELETE` | `/advertisements/{ad_id}` | Удаление своего объявления | Владелец (`Bearer`) | `204 No Content` |

## Запуск в Docker (Задание 2)

1. Клонировать репозиторий и перейти в директорию проекта:
   ```bash
   git clone [https://github.com/gamerlamer1976/Aiohttp.git](https://github.com/gamerlamer1976/Aiohttp.git)
   cd Aiohttp
   ```

2. Создать файл `.env` на основе шаблона (при необходимости изменить пароли и `JWT_SECRET`):
   ```bash
   cp .env.example .env
   ```

3. Собрать образ и запустить контейнеры (`db` и `app`):
   ```bash
   docker compose up -d --build
   ```

4. Проверить работу роутов с помощью встроенного тестового клиента (внутри контейнера или локально при установленных зависимостях):
   ```bash
   docker compose exec app python client.py [http://127.0.0.1:8080](http://127.0.0.1:8080)
   ```

## Локальный запуск без Docker

1. Создать виртуальное окружение и установить зависимости:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # для Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. Скопировать `.env.example` в `.env`, указать параметры локального PostgreSQL (`POSTGRES_HOST=127.0.0.1`) и запустить сервер:
   ```bash
   python main.py
   ```

3. Во втором терминале запустить проверку сценариев:
   ```bash
   python client.py
   ```
