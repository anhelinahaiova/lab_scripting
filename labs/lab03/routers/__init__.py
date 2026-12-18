"""Маршрути API та перетворення помилок бази на HTTP-помилки."""

from fastapi import HTTPException, status

from labs.lab03 import repository


def http_error(error: repository.RepositoryError) -> HTTPException:
    """Перетворити помилку шару даних на HTTPException."""
    if isinstance(
        error,
        (repository.RecordNotFoundError, repository.CategoryNotFoundError),
    ):
        return HTTPException(status.HTTP_404_NOT_FOUND, detail=str(error))
    if isinstance(error, (repository.DuplicateError, repository.CategoryNotEmptyError)):
        return HTTPException(status.HTTP_409_CONFLICT, detail=str(error))
    return HTTPException(
        status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Внутрішня помилка"
    )
