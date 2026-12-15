"""Завдання 1: комплексний аналізатор надійності паролів (варіант 3)."""

import random
import string
from collections import Counter

from shared.student import STUDENT_NAME, VARIANT_NUMBER

PASSWORDS = [
    "UserPass1!",
    "temp",
    "Cyber$ecur1ty",
    "guest",
    "P0w3rful@Pass",
    "login",
    "Defens3#2023",
    "abc123",
    "Elit3@Secur",
    "demo",
]
CRITERIA = {
    "min_length": 9,
    "require_digits": True,
    "require_upper": True,
    "require_special": True,
}
FORBIDDEN_PASSWORDS = {"temp", "guest", "login", "demo", "abc123", "user"}

LEVEL_FORBIDDEN = "Заборонений"
LEVEL_WEAK = "Слабкий"
LEVEL_MEDIUM = "Середній"
LEVEL_STRONG = "Сильний"
LEVEL_VERY_STRONG = "Дуже сильний"


def add_duplicates(passwords, count=3):
    """Додає в кінець списку дублікати паролів з випадкових індексів."""
    result = list(passwords)
    indexes = random.sample(range(len(passwords)), count)
    for index in indexes:
        result.append(passwords[index])
    return result


def analyze_password(password, criteria, forbidden, counts):
    """Повертає рівень надійності пароля."""
    min_length = criteria["min_length"]

    if password.lower() in forbidden or len(password) < min_length:
        return LEVEL_FORBIDDEN

    has_lower = any(char.islower() for char in password)
    has_upper = any(char.isupper() for char in password)
    has_digit = any(char.isdigit() for char in password)
    has_special = any(char in string.punctuation for char in password)

    meets_all = (
        (not criteria["require_digits"] or has_digit)
        and (not criteria["require_upper"] or has_upper)
        and (not criteria["require_special"] or has_special)
    )
    if meets_all:
        if len(password) >= min_length + 4 and counts[password] == 1:
            return LEVEL_VERY_STRONG
        return LEVEL_STRONG

    groups = sum([has_lower, has_upper, has_digit, has_special])
    if groups >= 2:
        return LEVEL_MEDIUM
    return LEVEL_WEAK


def print_table(passwords, criteria, forbidden):
    """Виводить результати аналізу у вигляді таблиці."""
    counts = Counter(passwords)
    print(f"{'№':<4}{'Пароль':<20}{'Довжина':<10}Рівень")
    print("-" * 50)
    for number, password in enumerate(passwords, start=1):
        level = analyze_password(password, criteria, forbidden, counts)
        print(f"{number:<4}{password:<20}{len(password):<10}{level}")


def run():
    """Запускає завдання 1."""
    print(f"Завдання 1. {STUDENT_NAME}, варіант {VARIANT_NUMBER}")
    passwords = add_duplicates(PASSWORDS)
    print_table(passwords, CRITERIA, FORBIDDEN_PASSWORDS)


if __name__ == "__main__":
    run()
