from typing import NoReturn

from flask import abort


def fail(status: int, message: str) -> NoReturn:
    abort(status, description=message)
