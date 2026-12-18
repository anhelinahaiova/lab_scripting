"""Маршрути записів."""

from typing import Annotated

from fastapi import APIRouter, Body, HTTPException, Path, Query, Response
from fastapi import status as http_status

from labs.lab03 import config, repository
from labs.lab03.routers import http_error
from labs.lab03.schemas import (
    RecordCreate,
    RecordRead,
    RecordReplace,
    RecordStatus,
)

router = APIRouter(prefix="/records", tags=["records"])

NOT_FOUND = {404: {"description": "Запис або категорію не знайдено"}}
CONFLICT = {409: {"description": "Запис із таким code вже існує"}}

RecordId = Annotated[int, Path(gt=0, description="Додатний id запису")]


@router.get(
    "",
    response_model=list[RecordRead],
    summary="Список записів із фільтрами",
    operation_id="list_records",
)
def list_records(
    category_id: Annotated[
        int | None, Query(gt=0, description="Лише записи цієї категорії")
    ] = None,
    status: Annotated[
        RecordStatus | None, Query(description="Лише записи з цим статусом")
    ] = None,
    min_value: Annotated[
        float | None,
        Query(
            ge=config.VALUE_MIN,
            le=config.VALUE_MAX,
            description=(
                "Мінімальна оцінка (value >= min_value); поріг високої "
                f"небезпеки {config.THRESHOLD}"
            ),
        ),
    ] = None,
    q: Annotated[
        str | None,
        Query(
            min_length=1,
            max_length=120,
            description="Буквальний підрядок у title (з урахуванням регістру)",
        ),
    ] = None,
    limit: Annotated[
        int,
        Query(ge=1, le=config.MAX_LIMIT, description="Максимум записів"),
    ] = config.DEFAULT_LIMIT,
    offset: Annotated[int, Query(ge=0, description="Скільки записів пропустити")] = 0,
) -> list[dict]:
    """Фільтри поєднуються через AND, сортування за id."""
    return repository.list_records(
        category_id=category_id,
        status=status,
        min_value=min_value,
        q=q,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/bulk",
    response_model=list[RecordRead],
    status_code=http_status.HTTP_201_CREATED,
    summary="Пакетне створення записів",
    operation_id="create_records_bulk",
    responses={**NOT_FOUND, **CONFLICT},
)
def create_records_bulk(
    payload: Annotated[
        list[RecordCreate],
        Body(min_length=1, max_length=config.MAX_BATCH_SIZE),
    ],
) -> list[dict]:
    """Зберегти весь пакет в одній транзакції або нічого."""
    if not 1 <= len(payload) <= config.MAX_BATCH_SIZE:
        raise HTTPException(
            http_status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Пакет: від 1 до {config.MAX_BATCH_SIZE} елементів",
        )
    try:
        return repository.create_records_bulk([item.model_dump() for item in payload])
    except repository.RepositoryError as error:
        raise http_error(error) from error


@router.get(
    "/{record_id}",
    response_model=RecordRead,
    summary="Один запис",
    operation_id="get_record",
    responses=NOT_FOUND,
)
def get_record(record_id: RecordId) -> dict:
    """Повернути запис за id."""
    try:
        return repository.get_record(record_id)
    except repository.RepositoryError as error:
        raise http_error(error) from error


@router.post(
    "",
    response_model=RecordRead,
    status_code=http_status.HTTP_201_CREATED,
    summary="Створити запис",
    operation_id="create_record",
    responses={**NOT_FOUND, **CONFLICT},
)
def create_record(payload: RecordCreate) -> dict:
    """Створити запис; id призначає база."""
    try:
        return repository.create_record(payload.model_dump())
    except repository.RepositoryError as error:
        raise http_error(error) from error


@router.put(
    "/{record_id}",
    response_model=RecordRead,
    summary="Повна заміна запису",
    operation_id="replace_record",
    responses={**NOT_FOUND, **CONFLICT},
)
def replace_record(record_id: RecordId, payload: RecordReplace) -> dict:
    """Замінити всі змінювані поля; id залишається незмінним."""
    try:
        return repository.replace_record(record_id, payload.model_dump())
    except repository.RepositoryError as error:
        raise http_error(error) from error


@router.delete(
    "/{record_id}",
    status_code=http_status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Видалити запис",
    operation_id="delete_record",
    responses=NOT_FOUND,
)
def delete_record(record_id: RecordId) -> Response:
    """Видалити запис за id."""
    try:
        repository.delete_record(record_id)
    except repository.RepositoryError as error:
        raise http_error(error) from error
    return Response(status_code=http_status.HTTP_204_NO_CONTENT)
