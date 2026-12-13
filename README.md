# Auth

Учебный сервис на FastAPI. Роли и разрешения хранятся в SQLite. Обычный пользователь может читать каталог, менеджер — менять товары, администратор — назначать роли. Изменение прав применяется уже к следующему запросу.

## Запуск

Из корня репозитория, в виртуальном окружении Python 3.12:

```bash
python -m pip install -r requirements.txt
python -c "import secrets; print('SECRET_KEY=' + secrets.token_urlsafe(48))" > app/.env
python -m app.seed
python -m uvicorn app.main:app --reload
```

Открой [интерфейс](http://localhost:8000/) или [Swagger](http://localhost:8000/docs). Команда `app.seed` создаёт роли и примеры товаров. Её можно запускать повторно. Для создания демонстрационного администратора перед первым запуском seed задай `DEMO_ADMIN_PASSWORD` в окружении. Логин — `admin@example.com`.

Обычный срок жизни JWT — 30 минут. Его можно поменять через `ACCESS_TOKEN_EXPIRE_MINUTES`. Путь подключения к базе задаёт `DATABASE_URL`.

## Docker

```bash
docker build -t auth-demo .
docker volume create auth-data
docker run --rm --env-file app/.env -e DATABASE_URL=sqlite+aiosqlite:////data/app.db -v auth-data:/data auth-demo python -m app.seed
docker run --rm --env-file app/.env -e DATABASE_URL=sqlite+aiosqlite:////data/app.db -v auth-data:/data -p 8000:8000 auth-demo
```

## Проверка

`python -m pytest` создаёт отдельную временную базу. Тесты проходят регистрацию, вход, работу с профилем и доступ к каталогу от разных ролей.

`POST /auth/logout` отзывает текущий Bearer-токен на сервере до истечения его срока жизни. Другие сессии того же пользователя остаются активными. В базе хранится SHA-256 отпечаток токена, а не сам токен; истёкшие записи удаляются при следующем выходе. Таблица создаётся при запуске или через `python -m app.seed`.

Для публичного сервиса ещё понадобятся rate limiting, миграции схемы и безопасное хранение токенов на клиенте.


### Быстрое демо через Compose

Скопируй `.env.example` в `.env`, задай случайный SECRET_KEY (не менее 32 символов) и при необходимости DEMO_ADMIN_PASSWORD. Затем `docker compose up --build`. Открой http://localhost:8000 или /docs. Без пароля демо-администратор не создаётся. Health-check: /health.

CI проверяет вход, профиль и серверный отзыв токена в отдельном контейнере.
