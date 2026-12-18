"""Pydantic-моделі запитів і відповідей (Pydantic 2)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from labs.lab03 import config

RecordStatus = Literal["new", "in_progress", "done"]


class CategoryCreate(BaseModel):
    """Створення категорії."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    name: str = Field(min_length=2, max_length=40, description="Назва")


class CategoryRead(CategoryCreate):
    """Категорія у відповіді."""

    id: int


class RecordCreate(BaseModel):
    """Створення запису. Поле id клієнт не задає."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    code: str = Field(min_length=3, max_length=40, description="Унікальний код")
    title: str = Field(min_length=3, max_length=120, description="Назва")
    category_id: int = Field(gt=0, description="id наявної категорії")
    value: float = Field(
        ge=config.VALUE_MIN,
        le=config.VALUE_MAX,
        allow_inf_nan=False,
        description="Оцінка небезпеки (score) від 0 до 10",
    )
    status: RecordStatus = Field(description="Стан опрацювання")


class RecordReplace(RecordCreate):
    """Повна заміна: усі змінювані поля обов'язкові."""


class RecordRead(RecordCreate):
    """Запис у відповіді."""

    id: int
    category_name: str


class StudentRead(BaseModel):
    """Дані зі shared/student.py."""

    student_name: str
    group_name: str
    variant_number: int
