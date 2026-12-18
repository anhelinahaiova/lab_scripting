"""Параметризовані SQL-запити. Модуль не залежить від FastAPI."""

import sqlite3
from contextlib import closing
from typing import Any

from labs.lab03.database import get_connection

RECORD_SELECT = """
SELECT r.id, r.code, r.title, r.category_id, r.value, r.status,
       c.name AS category_name
FROM records AS r
JOIN categories AS c ON c.id = r.category_id
"""

INSERT_RECORD = (
    "INSERT INTO records (code, title, category_id, value, status) "
    "VALUES (?, ?, ?, ?, ?)"
)


class RepositoryError(Exception):
    """Базова помилка шару доступу до даних."""


class CategoryNotFoundError(RepositoryError):
    """Категорії з таким id немає."""


class RecordNotFoundError(RepositoryError):
    """Запису з таким id немає."""


class DuplicateError(RepositoryError):
    """Порушено унікальність code або назви категорії."""


class CategoryNotEmptyError(RepositoryError):
    """Категорія містить записи й не може бути видалена."""


def _open() -> sqlite3.Connection:
    connection = get_connection()
    connection.row_factory = sqlite3.Row
    return connection


def _begin(connection: sqlite3.Connection) -> None:
    """Почати транзакцію, щоб перевірки й запис були атомарними."""
    connection.execute("BEGIN IMMEDIATE")


def _is_unique_violation(error: sqlite3.IntegrityError) -> bool:
    return "UNIQUE constraint failed" in str(error)


def _category_exists(connection: sqlite3.Connection, category_id: int) -> bool:
    row = connection.execute(
        "SELECT 1 FROM categories WHERE id = ?", (category_id,)
    ).fetchone()
    return row is not None


def _fetch_record(
    connection: sqlite3.Connection, record_id: int
) -> dict[str, Any] | None:
    row = connection.execute(RECORD_SELECT + " WHERE r.id = ?", (record_id,)).fetchone()
    return dict(row) if row is not None else None


def _insert_record(connection: sqlite3.Connection, data: dict[str, Any]) -> int:
    values = (
        data["code"],
        data["title"],
        data["category_id"],
        data["value"],
        data["status"],
    )
    try:
        cursor = connection.execute(INSERT_RECORD, values)
    except sqlite3.IntegrityError as error:
        if _is_unique_violation(error):
            raise DuplicateError("Запис із таким code вже існує") from error
        raise
    return int(cursor.lastrowid)


# ---------- Категорії ----------


def create_category(name: str) -> dict[str, Any]:
    """Створити категорію."""
    with closing(_open()) as connection:
        try:
            with connection:
                cursor = connection.execute(
                    "INSERT INTO categories (name) VALUES (?)", (name,)
                )
        except sqlite3.IntegrityError as error:
            if _is_unique_violation(error):
                raise DuplicateError("Категорія з такою назвою вже існує") from error
            raise
        return {"id": cursor.lastrowid, "name": name}


def list_categories() -> list[dict[str, Any]]:
    """Повернути категорії за зростанням id."""
    with closing(_open()) as connection:
        rows = connection.execute(
            "SELECT id, name FROM categories ORDER BY id"
        ).fetchall()
    return [dict(row) for row in rows]


def delete_category(category_id: int) -> None:
    """Видалити порожню категорію."""
    with closing(_open()) as connection, connection:
        _begin(connection)
        if not _category_exists(connection, category_id):
            raise CategoryNotFoundError("Категорію не знайдено")
        used = connection.execute(
            "SELECT COUNT(*) FROM records WHERE category_id = ?",
            (category_id,),
        ).fetchone()[0]
        if used:
            raise CategoryNotEmptyError("Категорія містить записи")
        connection.execute("DELETE FROM categories WHERE id = ?", (category_id,))


# ---------- Записи ----------


def create_record(data: dict[str, Any]) -> dict[str, Any]:
    """Додати запис і повернути його разом із category_name."""
    with closing(_open()) as connection, connection:
        _begin(connection)
        if not _category_exists(connection, data["category_id"]):
            raise CategoryNotFoundError("Категорію не знайдено")
        record_id = _insert_record(connection, data)
        return _fetch_record(connection, record_id)


def get_record(record_id: int) -> dict[str, Any]:
    """Повернути запис за id."""
    with closing(_open()) as connection:
        record = _fetch_record(connection, record_id)
    if record is None:
        raise RecordNotFoundError("Запис не знайдено")
    return record


def list_records(
    category_id: int | None = None,
    status: str | None = None,
    min_value: float | None = None,
    q: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[dict[str, Any]]:
    """Список записів із фільтрами (AND) і поділом на сторінки."""
    conditions: list[str] = []
    params: list[Any] = []
    if category_id is not None:
        conditions.append("r.category_id = ?")
        params.append(category_id)
    if status is not None:
        conditions.append("r.status = ?")
        params.append(status)
    if min_value is not None:
        conditions.append("r.value >= ?")
        params.append(min_value)
    if q is not None:
        conditions.append("instr(r.title, ?) > 0")
        params.append(q)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    query = RECORD_SELECT + where + " ORDER BY r.id LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    with closing(_open()) as connection:
        rows = connection.execute(query, params).fetchall()
    return [dict(row) for row in rows]


def replace_record(record_id: int, data: dict[str, Any]) -> dict[str, Any]:
    """Повністю замінити змінювані поля запису (id не змінюється)."""
    with closing(_open()) as connection, connection:
        _begin(connection)
        if _fetch_record(connection, record_id) is None:
            raise RecordNotFoundError("Запис не знайдено")
        if not _category_exists(connection, data["category_id"]):
            raise CategoryNotFoundError("Категорію не знайдено")
        try:
            connection.execute(
                "UPDATE records SET code = ?, title = ?, category_id = ?, "
                "value = ?, status = ? WHERE id = ?",
                (
                    data["code"],
                    data["title"],
                    data["category_id"],
                    data["value"],
                    data["status"],
                    record_id,
                ),
            )
        except sqlite3.IntegrityError as error:
            if _is_unique_violation(error):
                raise DuplicateError("Запис із таким code вже існує") from error
            raise
        return _fetch_record(connection, record_id)


def delete_record(record_id: int) -> None:
    """Видалити запис за id."""
    with closing(_open()) as connection, connection:
        cursor = connection.execute("DELETE FROM records WHERE id = ?", (record_id,))
        if cursor.rowcount == 0:
            raise RecordNotFoundError("Запис не знайдено")


def create_records_bulk(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Додати пакет записів в одній транзакції (все або нічого)."""
    with closing(_open()) as connection, connection:
        _begin(connection)
        for category_id in sorted({item["category_id"] for item in items}):
            if not _category_exists(connection, category_id):
                raise CategoryNotFoundError("Категорію не знайдено")
        codes = [item["code"] for item in items]
        if len(codes) != len(set(codes)):
            raise DuplicateError("У пакеті повторюється code")
        record_ids = [_insert_record(connection, item) for item in items]
        return [_fetch_record(connection, rid) for rid in record_ids]


# ---------- Службові ----------


def count_records() -> int:
    """Кількість записів у таблиці records."""
    with closing(_open()) as connection:
        return connection.execute("SELECT COUNT(*) FROM records").fetchone()[0]


def seed_database(
    categories: list[dict[str, Any]], records: list[dict[str, Any]]
) -> bool:
    """Заповнити порожню базу в одній транзакції.

    Повертає False (без змін), якщо в таблицях уже є дані.
    Будь-яка помилка скасовує всі зміни й передається далі.
    """
    with closing(_open()) as connection, connection:
        _begin(connection)
        existing = connection.execute(
            "SELECT (SELECT COUNT(*) FROM categories) + (SELECT COUNT(*) FROM records)"
        ).fetchone()[0]
        if existing:
            return False
        connection.executemany(
            "INSERT INTO categories (id, name) VALUES (?, ?)",
            [(item["id"], item["name"]) for item in categories],
        )
        for item in records:
            connection.execute(
                INSERT_RECORD,
                (
                    item["code"],
                    item["title"],
                    item["category_id"],
                    item["value"],
                    item["status"],
                ),
            )
        return True
