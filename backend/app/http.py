from collections.abc import Mapping
from typing import NoReturn

from fastapi import HTTPException


def fail(
    status: int,
    code: str,
    message: str,
    fields: Mapping[str, str] | None = None,
) -> NoReturn:
    detail: dict[str, object] = {"code": code, "message": message}
    if fields:
        detail["fields"] = dict(fields)
    raise HTTPException(status_code=status, detail=detail)
