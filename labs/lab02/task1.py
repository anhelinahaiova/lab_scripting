"""Завдання 1: модель користувача, сеансу та журналу аудиту."""

import hashlib
import hmac
import os
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import ClassVar

PBKDF2_ITERATIONS = 200_000
SALT_SIZE = 16
SESSION_TIMEOUT_SEC = 900
MIN_PASSWORD_LENGTH = 8
EMAIL_PATTERN = re.compile(
    r"[A-Za-z][A-Za-z0-9_]{2,63}@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+"
)


def utc_now() -> datetime:
    """Повертає поточний час UTC з часовим поясом."""
    return datetime.now(UTC)


class User:
    """Користувач із безпечним зберіганням пароля."""

    def __init__(
        self,
        username: str,
        email: str,
        role: str,
        password: str,
        active: bool = True,
    ) -> None:
        if not username:
            raise ValueError("Ім'я користувача не може бути порожнім")
        self.username = username
        self.email = email
        self.role = role
        self.active = active
        self.__password_hash = b""
        self.__password_salt = b""
        self.set_password(password)

    @property
    def email(self) -> str:
        """Електронна адреса користувача."""
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        if not isinstance(value, str) or not EMAIL_PATTERN.fullmatch(value):
            raise ValueError(f"Некоректна адреса електронної пошти: {value!r}")
        self._email = value

    def _derive_hash(self, password: str, salt: bytes) -> bytes:
        return hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
        )

    def set_password(self, password: str) -> None:
        """Зберігає хеш пароля з новою випадковою сіллю."""
        if not isinstance(password, str) or len(password) < MIN_PASSWORD_LENGTH:
            raise ValueError(
                f"Пароль має містити щонайменше {MIN_PASSWORD_LENGTH} символів"
            )
        self.__password_salt = os.urandom(SALT_SIZE)
        self.__password_hash = self._derive_hash(password, self.__password_salt)

    def check_password(self, password: str) -> bool:
        """Перевіряє пароль у сталий час."""
        if not isinstance(password, str):
            return False
        candidate = self._derive_hash(password, self.__password_salt)
        return hmac.compare_digest(candidate, self.__password_hash)

    def deactivate(self) -> None:
        """Вимикає обліковий запис."""
        self.active = False

    def __str__(self) -> str:
        state = "active" if self.active else "inactive"
        return f"User {self.username} <{self.email}> role={self.role} [{state}]"


class Admin(User):
    """Адміністратор: користувач із набором дозволів (наслідування)."""

    def __init__(
        self,
        username: str,
        email: str,
        password: str,
        permissions: set[str] | None = None,
        active: bool = True,
    ) -> None:
        super().__init__(username, email, "admin", password, active)
        self.permissions: set[str] = set(permissions or ())

    def grant_permission(self, permission: str) -> None:
        """Додає дозвіл."""
        if not permission:
            raise ValueError("Дозвіл не може бути порожнім")
        self.permissions.add(permission)

    def revoke_permission(self, permission: str) -> None:
        """Забирає дозвіл, якщо він був."""
        self.permissions.discard(permission)

    def has_permission(self, permission: str) -> bool:
        """Перевіряє наявність дозволу."""
        return permission in self.permissions

    def __str__(self) -> str:
        rights = ", ".join(sorted(self.permissions)) or "-"
        return f"{super().__str__()} permissions=[{rights}]"


@dataclass
class Session:
    """Сеанс користувача."""

    ip: str
    login_time: datetime = field(default_factory=utc_now)
    last_activity: datetime = field(default_factory=utc_now)

    def touch(self) -> None:
        """Оновлює час останньої активності."""
        self.last_activity = utc_now()

    def is_active(self, timeout_sec: int) -> bool:
        """Перевіряє, чи не минув час дії сеансу."""
        if timeout_sec <= 0:
            raise ValueError("timeout_sec має бути додатним")
        idle = utc_now() - self.last_activity
        return idle <= timedelta(seconds=timeout_sec)


@dataclass(frozen=True)
class AuditRecord:
    """Один запис журналу аудиту."""

    timestamp: datetime
    username: str
    action: str


class AuditLog:
    """Журнал аудиту без паролів."""

    ALLOWED_ACTIONS: ClassVar[frozenset[str]] = frozenset(
        {"login_success", "login_failure", "logout", "session_expired"}
    )

    def __init__(self) -> None:
        self._records: list[AuditRecord] = []

    @property
    def records(self) -> tuple[AuditRecord, ...]:
        """Копія записів лише для читання."""
        return tuple(self._records)

    def add_log(self, username: str, action: str) -> None:
        """Додає запис (час UTC, користувач, дія)."""
        if action not in self.ALLOWED_ACTIONS:
            raise ValueError(f"Невідома дія: {action!r}")
        self._records.append(AuditRecord(utc_now(), username, action))

    def show_all(self) -> None:
        """Виводить усі записи."""
        if not self._records:
            print("(журнал порожній)")
        for record in self._records:
            stamp = record.timestamp.strftime("%Y-%m-%d %H:%M:%S UTC")
            print(f"{stamp} | {record.username:<12} | {record.action}")


class UserAccount:
    """Композиція User, Session та AuditLog."""

    _KEY_TYPES: ClassVar[dict[str, tuple[type, ...]]] = {
        "user": (User,),
        "session": (Session, type(None)),
        "audit_log": (AuditLog,),
    }

    def __init__(
        self,
        user: User,
        session: Session | None = None,
        audit_log: AuditLog | None = None,
    ) -> None:
        self._user = user
        self._session = session
        self._audit_log = audit_log if audit_log is not None else AuditLog()

    def login(self, username: str, password: str, ip: str) -> bool:
        """Створює сеанс лише після успішної перевірки пароля."""
        user = self._user
        valid = (
            username == user.username and user.active and user.check_password(password)
        )
        if not valid:
            self._audit_log.add_log(username, "login_failure")
            return False
        self._session = Session(ip=ip)
        self._session.touch()
        self._audit_log.add_log(username, "login_success")
        return True

    def is_authenticated(self) -> bool:
        """Перевіряє наявність і чинність сеансу."""
        if self._session is None:
            return False
        if not self._session.is_active(SESSION_TIMEOUT_SEC):
            self._audit_log.add_log(self._user.username, "session_expired")
            self._session = None
            return False
        self._session.touch()
        return True

    def logout(self) -> bool:
        """Завершує сеанс і записує подію."""
        if self._session is None:
            return False
        self._audit_log.add_log(self._user.username, "logout")
        self._session = None
        return True

    def __getitem__(self, key: str):
        if key not in self._KEY_TYPES:
            raise KeyError(key)
        return getattr(self, f"_{key}")

    def __setitem__(self, key: str, value) -> None:
        if key not in self._KEY_TYPES:
            raise KeyError(key)
        if not isinstance(value, self._KEY_TYPES[key]):
            raise TypeError(f"Неправильний тип значення для {key!r}")
        setattr(self, f"_{key}", value)


def run_demo() -> None:
    """Демонстрація класів із завдання 1."""
    print("=== Завдання 1: демонстрація ООП ===")
    admin = Admin("alice_admin", "alice_admin@example.com", "S3cure!Pass", {"read"})
    account = UserAccount(admin)
    print(admin)

    print("\n-- Вхід --")
    print("Невдалий вхід:", account.login("alice_admin", "wrong", "10.0.0.5"))
    print(
        "Успішний вхід:",
        account.login("alice_admin", "S3cure!Pass", "10.0.0.5"),
    )
    print("Автентифіковано:", account.is_authenticated())

    print("\n-- Зміна email з валідацією --")
    try:
        admin.email = "1bad@x"
    except ValueError as error:
        print("Помилка:", error)
    admin.email = "alice_root@example.org"
    print("Новий email:", admin.email)

    print("\n-- Права адміністратора --")
    admin.grant_permission("manage_users")
    print("manage_users:", admin.has_permission("manage_users"))
    admin.revoke_permission("read")
    print(admin)

    print("\n-- Захист ключів UserAccount --")
    for key in ("password_hash", "user"):
        try:
            print(f"account[{key!r}] ->", type(account[key]).__name__)
        except KeyError:
            print(f"account[{key!r}] -> KeyError")
    try:
        account["session"] = "not a session"
    except TypeError as error:
        print("TypeError:", error)

    print("\n-- Завершення сеансу за таймаутом --")
    session = account["session"]
    session.last_activity -= timedelta(seconds=SESSION_TIMEOUT_SEC + 100)
    print("Автентифіковано після простою:", account.is_authenticated())

    print("\n-- Вихід із системи --")
    account.login("alice_admin", "S3cure!Pass", "10.0.0.5")
    print("Вихід:", account.logout())

    print("\n-- Журнал аудиту --")
    account["audit_log"].show_all()


if __name__ == "__main__":
    run_demo()
