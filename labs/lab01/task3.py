"""Завдання 3: хешування, CSV-база та JSON-логування (варіант 3)."""

import csv
import functools
import hashlib
import hmac
import json
from datetime import datetime
from pathlib import Path

from shared.student import STUDENT_NAME, VARIANT_NUMBER

HASH_ALGORITHM = "sha1"
MIN_PASSWORD_LENGTH = 8
SALT = str(VARIANT_NUMBER).zfill(5)

DATA_DIR = Path(__file__).parent / "data"
USERS_FILE = DATA_DIR / "users.csv"
LOG_FILE = DATA_DIR / "log.json"

users_to_register = (
    ("alice", "Alice#2024"),
    ("bob", "B0b!Secure"),
    ("carol", "Carol_Pass9"),
    ("dave", "D4ve@Home"),
    ("eve", "Ev3!Strong"),
    ("frank", "Fr@nk2024"),
    ("grace", "Gr@ce#Key7"),
    ("heidi", "Heidi$Pass1"),
    ("ivan", "Iv@n_Secure3"),
    ("judy", "Judy#Login5"),
)

users_db: list[tuple[str, str]] = []


class ValidationError(Exception):
    """Пароль не відповідає вимогам."""


def generate_hash(password: str, salt: str = "00000") -> str:
    """Повертає шістнадцятковий хеш від password + salt."""
    if not password or not salt:
        raise ValueError("Пароль і сіль не можуть бути порожніми")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(
            f"Пароль коротший за {MIN_PASSWORD_LENGTH} символів"
        )
    data = (password + salt).encode("utf-8")
    return hashlib.new(HASH_ALGORITHM, data).hexdigest()


def create_user(username, password):
    """Повертає кортеж (логін, хеш пароля)."""
    return username, generate_hash(password, SALT)


def create_users(users_list):
    """Створює users.csv із хешами паролів."""
    rows = []
    for username, password in users_list:
        try:
            rows.append(create_user(username, password))
        except (ValueError, ValidationError) as error:
            print(f"Користувача {username} пропущено: {error}")
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(USERS_FILE, "w", newline="", encoding="utf-8") as file:
            csv.writer(file).writerows(rows)
    except PermissionError:
        print("Немає прав на запис у файл бази користувачів")
    except OSError as error:
        print(f"Помилка запису бази користувачів: {error}")


def read_users_db():
    """Зчитує users.csv у список users_db."""
    try:
        with open(USERS_FILE, newline="", encoding="utf-8") as file:
            rows = [(row[0], row[1]) for row in csv.reader(file) if row]
    except FileNotFoundError:
        print("Файл бази користувачів не знайдено")
        rows = []
    except PermissionError:
        print("Немає прав на читання файлу бази користувачів")
        rows = []
    except OSError as error:
        print(f"Помилка читання бази користувачів: {error}")
        rows = []
    users_db[:] = rows
    return users_db


def print_users_table(users):
    """Виводить базу користувачів у вигляді таблиці."""
    print(f"{'№':<4}{'Логін':<10}Хеш")
    print("-" * 55)
    for number, (username, password_hash) in enumerate(users, start=1):
        print(f"{number:<4}{username:<10}{password_hash}")


def write_log(record):
    """Додає запис у log.json."""
    try:
        with open(LOG_FILE, encoding="utf-8") as file:
            records = json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        records = []
    except PermissionError:
        print("Немає прав на читання журналу")
        return
    records.append(record)
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with open(LOG_FILE, "w", encoding="utf-8") as file:
            json.dump(records, file, ensure_ascii=False, indent=4)
    except PermissionError:
        print("Немає прав на запис журналу")
    except OSError as error:
        print(f"Помилка запису журналу: {error}")


def log_event(func):
    """Декоратор: записує кожну спробу входу у log.json."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        username = args[0] if args else kwargs.get("username", "")
        result = "failure"
        try:
            success = func(*args, **kwargs)
            if success:
                result = "success"
            return success
        finally:
            # Аргументи не записуємо, бо серед них є пароль.
            write_log(
                {
                    "event": "login",
                    "user": username,
                    "result": result,
                    "timestamp": datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                    "args": [],
                    "kwargs": {},
                }
            )

    return wrapper


@log_event
def login(username: str, password: str) -> bool:
    """Перевіряє логін і пароль за базою users_db."""
    if not username or not password:
        raise ValueError("Логін і пароль не можуть бути порожніми")
    try:
        password_hash = generate_hash(password, SALT)
    except ValidationError:
        return False
    for stored_name, stored_hash in users_db:
        if stored_name == username:
            return hmac.compare_digest(stored_hash, password_hash)
    return False


def main():
    """Головна функція завдання 3."""
    print(f"Завдання 3. {STUDENT_NAME}, варіант {VARIANT_NUMBER}")
    create_users(users_to_register)
    print_users_table(read_users_db())

    attempts = (
        ("alice", "Alice#2024"),
        ("alice", "WrongPass1!"),
        ("bob", "short"),
        ("nobody", "Alice#2024"),
        ("", "Alice#2024"),
    )
    for username, password in attempts:
        try:
            result = login(username, password)
            print(f"login({username!r}) -> {result}")
        except ValueError as error:
            print(f"login({username!r}) -> помилка: {error}")
        except ValidationError as error:
            print(f"login({username!r}) -> помилка: {error}")


if __name__ == "__main__":
    main()