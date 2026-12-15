# Zoo · График кормления

В И1 работают вход, выход и управление сотрудниками. Зоотехник видит раздел «Сотрудники» и заголовок «График кормления». Смотритель видит «Мои кормления». Сами задания появятся в И4–И5.

## Запуск

Нужны Docker Desktop с Linux-контейнерами и Docker Compose 2.24.4 или новее. Выполняйте команды в PowerShell из корня проекта. При первом запуске создайте файл `.env` по [образцу](.env.example). Если он уже есть, сохраните текущий пароль БД и добавьте недостающие переменные.

- `POSTGRES_PASSWORD` — пароль PostgreSQL.
- `ZOO_ADMIN_LOGIN` — логин первого зоотехника, по умолчанию `admin`.
- `ZOO_ADMIN_PASSWORD` — отдельный непустой пароль первого зоотехника.
- `ZOO_PORT` — порт приложения, по умолчанию 8010.

```powershell
docker compose up --build -d
docker compose ps
Invoke-RestMethod http://127.0.0.1:8010/api/health
```

Дождитесь ответа `zoo`. Откройте [приложение](http://127.0.0.1:8010/) и войдите с данными из `.env`. Если поменяли порт, замените 8010 в адресах. Сборка устанавливает зависимости Python 3.12 и Node 20, запускает Vitest и собирает React через Vite. При старте сервер применяет миграции и создаёт первого сотрудника только в пустой таблице. Последующие изменения пароля в `.env` не переопределяют существующую запись.

PostgreSQL 16 хранит данные в томе `zoo_data`. Остановка через `docker compose stop app db`, повторный запуск через `docker compose up -d`. Не удаляйте том, если нужны данные.

## Проверка И1

1. Откройте «Сотрудники» → «Добавить сотрудника». Заполните ФИО, логин и пароль, выберите «Смотритель» и сохраните.
2. Измените логин через «Редактировать». При правке пароль остаётся прежним. У своей записи и у других зоотехников кнопок управления нет.
3. Нажмите «Выход». Войдите под новым логином и паролем смотрителя. Проверьте отсутствие раздела «Сотрудники». Выйдите и снова войдите зоотехником, чтобы проверить список.
4. У тестового смотрителя нажмите «Деактивировать» и подтвердите действие. Запись останется в списке без кнопок, все её сеансы завершатся. Вход и повторная активация через приложение недоступны.

## База и API

[Модели SQLAlchemy](backend/core/models/models.py) и [первая миграция](alembic/versions/c10648798c5d_create_employees_and_sessions.py) описывают таблицы employee и auth_session. [Вторая миграция](alembic/versions/8c695f48a550_add_employee_is_active.py) добавляет is_active со значением true для существующих записей. Проверка миграций на работающем стенде

```powershell
docker compose exec -T app alembic upgrade head
docker compose exec -T app alembic current
docker compose exec -T app alembic check
```

[Swagger UI](http://127.0.0.1:8010/docs) · [OpenAPI](http://127.0.0.1:8010/openapi.json)

| Метод | Путь | Результат |
|---|---|---|
| POST | /api/auth/login | По login и password возвращает сотрудника и устанавливает HttpOnly cookie zoo_session |
| GET | /api/auth/me | Текущий сотрудник |
| POST | /api/auth/logout | Завершение сеанса, 204 даже при повторе |
| GET | /api/employees | Список сотрудников |
| POST | /api/employees | Создание по full_name, login, role, password. Ответ 201 |
| PUT | /api/employees/{employee_id} | Правка full_name, login и role только у активного смотрителя. Ответ 200 |
| POST | /api/employees/{employee_id}/deactivate | Деактивация активного смотрителя без тела запроса. Ответ 200 с обновлённой записью |

Операции с сотрудниками доступны только зоотехнику. Роли в API — `zootechnician` и `keeper`. В ответе сотрудника только id, full_name, login, role и is_active. Ошибки содержат message и field. Коды 401, 403, 404, 409 и 422 означают соответственно ошибку входа или отсутствие сеанса, запрет, отсутствие сотрудника, конфликт (занятый логин или неактивная учётная запись) и неверные поля.

## Тесты

Отдельный проект Compose использует временную PostgreSQL `zoo_test` и порт 8011. Остановка тестовой БД очищает её. Не вводите на тестовом стенде реальные данные.

```powershell
docker compose -f docker-compose.yml -f compose.test.yml up --build -d
docker compose -f docker-compose.yml -f compose.test.yml exec -T app alembic check
docker compose -f docker-compose.yml -f compose.test.yml exec -T app python -m pytest -q tests
docker compose -f docker-compose.yml -f compose.test.yml down
```

Запускайте проверки после старта API. При изменениях клиента Docker выполняет `npm run test -- --run` и `npm run build`. Для разработки в существующем виртуальном окружении зависимости можно обновить командой `.\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt`. Сетевое имя БД `db` доступно внутри Compose.
