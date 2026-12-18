"""Початкове заповнення бази з data/seed.json."""

import logging
import sqlite3
import sys
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from labs.lab03 import repository
from labs.lab03.database import initialize_database
from labs.lab03.schemas import CategoryCreate, RecordCreate

SEED_PATH = Path(__file__).resolve().parent / "data" / "seed.json"

logger = logging.getLogger("lab03.seed")


class SeedCategory(CategoryCreate):
    """Категорія з JSON: id задається у файлі."""

    id: int = Field(gt=0)


class SeedData(BaseModel):
    """Структура seed.json."""

    model_config = ConfigDict(extra="forbid")

    categories: list[SeedCategory]
    records: list[RecordCreate]


def load_seed_data(path: Path = SEED_PATH) -> SeedData:
    """Прочитати й перевірити JSON."""
    return SeedData.model_validate_json(path.read_text(encoding="utf-8"))


def run() -> int:
    """Заповнити порожню базу. Повертає код завершення."""
    try:
        data = load_seed_data()
        initialize_database()
        added = repository.seed_database(
            [item.model_dump() for item in data.categories],
            [item.model_dump() for item in data.records],
        )
    except FileNotFoundError:
        print(f"Файл початкових даних не знайдено: {SEED_PATH.name}")
        return 1
    except ValidationError as error:
        logger.error("Некоректний seed.json: %s", error)
        print("Початкові дані некоректні, базу не змінено.")
        return 1
    except sqlite3.IntegrityError as error:
        logger.error("Порушення обмежень під час заповнення: %s", error)
        print("Дані порушують обмеження бази: усі зміни скасовано.")
        return 1
    except (sqlite3.Error, OSError) as error:
        logger.error("Помилка бази або файлу: %s", error)
        print("Не вдалося виконати заповнення: усі зміни скасовано.")
        return 1

    if added:
        print(
            f"Додано {len(data.categories)} категорії та {len(data.records)} записів."
        )
    else:
        print("База вже містить дані: заповнення пропущено, дублікатів немає.")
    return 0


if __name__ == "__main__":
    sys.exit(run())
