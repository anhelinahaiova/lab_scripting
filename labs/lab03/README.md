# Лабораторна робота №3: Web API на FastAPI та SQLite

**Студентка:** Гайова Ангеліна, група КБ-22з
**Варіант 3:** Реєстр вразливостей робочих станцій.

## Предметна область

Навчальний сервіс обліку знахідок перевірки робочих станцій.

- **Категорії** (`categories`): тип програмного забезпечення: `os`,
  `browser`, `office`.
- **Записи** (`records`): знахідки. Поле `value` це навчальна оцінка
  небезпеки (одиниця `score`, від 0 до 10 включно). Поріг високої
  небезпеки: 8.0. Поле `status` (`new`, `in_progress`, `done`) показує
  стан опрацювання.
- Зв'язок «один до багатьох»: одна категорія містить багато записів.

## Встановлення

З кореня репозиторію, в активованому `.venv`:

```
pip install fastapi uvicorn pydantic ruff
pip freeze > requirements.txt
```

## Структура

```
labs/lab03/
├── __init__.py
├── main.py          # FastAPI-застосунок, /ping, /student
├── database.py      # з'єднання та виконання schema.sql
├── schema.sql       # готова схема (варіанти 1-3)
├── repository.py    # параметризовані SQL-запити, транзакції
├── schemas.py       # Pydantic-моделі
├── config.py        # одиниця виміру, поріг, обмеження варіанта
├── seed.py          # початкове заповнення з JSON
├── routers/
│   ├── __init__.py  # перетворення помилок бази на HTTP-помилки
│   ├── categories.py
│   └── records.py
└── data/
    ├── seed.json    # навчальні дані варіанта 3 (у Git)
    └── lab3.sqlite3 # створюється програмою (НЕ в Git)
```

## Запуск

```
python -m labs.lab03.database
python -m labs.lab03.seed
uvicorn labs.lab03.main:app --reload --host 127.0.0.1 --port 8000
```

- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI-схема: http://127.0.0.1:8000/openapi.json

Повторний `python -m labs.lab03.seed` нічого не змінює: база вже містить
дані.

## Маршрути

| Метод і маршрут | Призначення | Успіх |
|-----------------|-------------|-------|
| GET /ping | перевірка доступності | 200 |
| GET /student | дані студента | 200 |
| GET /categories | список категорій | 200 |
| POST /categories | створити категорію | 201 |
| DELETE /categories/{category_id} | видалити порожню категорію | 204 |
| GET /records | список із фільтрами | 200 |
| GET /records/{record_id} | один запис | 200 |
| POST /records | створити запис | 201 |
| PUT /records/{record_id} | повна заміна полів | 200 |
| DELETE /records/{record_id} | видалити запис | 204 |
| POST /records/bulk | пакет у одній транзакції | 201 |

Помилки: 404 (запис або категорія не існує), 409 (дубль `code`, дубль
назви категорії, непорожня категорія), 422 (некоректні дані).

Параметри `GET /records`: `category_id`, `status`, `min_value`, `q`
(буквальний підрядок у `title`), `limit` (1-100, типово 20), `offset`.

## Приклади запитів

Створення запису:

```
curl -i -X POST "http://127.0.0.1:8000/records" \
  -H "Content-Type: application/json" \
  -d '{"code":"V03-TEST","title":"Навчальна знахідка","category_id":1,"value":7.5,"status":"new"}'
```

Пакет, який має відкотитися (код `V03-01` вже є в базі):

```
curl -i -X POST "http://127.0.0.1:8000/records/bulk" \
  -H "Content-Type: application/json" \
  -d '[{"code":"V03-ROLLBACK","title":"Перший елемент","category_id":1,"value":4.0,"status":"new"},{"code":"V03-01","title":"Дублікат коду","category_id":2,"value":5.0,"status":"new"}]'
```

Очікувано: 409, запис `V03-ROLLBACK` не збережено.

У Windows ті самі запити зручно виконувати через Swagger UI.
