"""
Parola hashleme ve JWT üretim/doğrulama yardımcıları.

Auth akışı: register (parola bcrypt ile hashlenir) -> login (parola doğrulanır,
JWT üretilir) -> korumalı endpoint'ler `Authorization: Bearer <token>` header'ı
ile `app.api.deps.get_current_user` üzerinden doğrulanır.
"""
import uuid
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings

settings = get_settings()

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT "sub" (subject) claim'i kullanıcı id'sini taşır.
_SUBJECT_CLAIM = "sub"


def hash_password(plain_password: str) -> str:
    return _pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return _pwd_context.verify(plain_password, hashed_password)


def create_access_token(user_id: uuid.UUID) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {_SUBJECT_CLAIM: str(user_id), "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> uuid.UUID | None:
    """Token geçersiz/süresi dolmuşsa None döner (exception fırlatmaz)."""
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError:
        return None

    subject = payload.get(_SUBJECT_CLAIM)
    if subject is None:
        return None
    try:
        return uuid.UUID(subject)
    except ValueError:
        return None
