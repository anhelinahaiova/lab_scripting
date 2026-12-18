"""FastAPI-застосунок: реєстр вразливостей робочих станцій (варіант 3)."""

import logging
import sqlite3
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from labs.lab03 import config
from labs.lab03.database import initialize_database
from labs.lab03.routers import categories, records
from labs.lab03.schemas import StudentRead
from shared.student import GROUP_NAME, STUDENT_NAME, VARIANT_NUMBER

logger = logging.getLogger("lab03")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Створити відсутні таблиці під час запуску (дані не чіпаємо)."""
    initialize_database()
    yield


app = FastAPI(
    title=config.DOMAIN_TITLE,
    description=config.DOMAIN_DESCRIPTION,
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(categories.router)
app.include_router(records.router)


@app.exception_handler(sqlite3.Error)
async def database_error_handler(
    request: Request, error: sqlite3.Error
) -> JSONResponse:
    """Технічні помилки SQLite: деталі в лог, клієнту загальне повідомлення."""
    logger.error(
        "Помилка SQLite: %s %s",
        request.method,
        request.url.path,
        exc_info=error,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Помилка роботи з базою даних"},
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, error: Exception) -> JSONResponse:
    """Неочікувані помилки: без трасування у відповіді."""
    logger.error(
        "Неочікувана помилка: %s %s",
        request.method,
        request.url.path,
        exc_info=error,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Внутрішня помилка сервера"},
    )


@app.get("/ping", tags=["service"], summary="Перевірка доступності")
def ping() -> dict[str, str]:
    """Повернути {"status": "ok"}."""
    return {"status": "ok"}


@app.get(
    "/student",
    response_model=StudentRead,
    tags=["service"],
    summary="Дані студента",
)
def student() -> dict:
    """Повернути дані з shared/student.py."""
    return {
        "student_name": STUDENT_NAME,
        "group_name": GROUP_NAME,
        "variant_number": VARIANT_NUMBER,
    }
