from fastapi import Depends, Header
from sqlalchemy.orm import Session

from app.core.i18n import preferred_language
from app.db.session import get_db


def get_db_session(db: Session = Depends(get_db)) -> Session:
    return db


def get_request_language(accept_language: str | None = Header(default=None)) -> str:
    return preferred_language(accept_language)
