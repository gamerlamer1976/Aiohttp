import datetime
import json
import os

import bcrypt
import jwt
from aiohttp import web
from dotenv import load_dotenv

load_dotenv()

JWT_SECRET = os.getenv("JWT_SECRET", "change_me_to_random_secret")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_EXPIRE_HOURS = int(os.getenv("JWT_EXPIRE_HOURS", "24"))


def _unauthorized(message: str) -> web.HTTPUnauthorized:
    return web.HTTPUnauthorized(
        text=json.dumps({"error": message}, ensure_ascii=False),
        content_type="application/json",
    )


def hash_password(password: str) -> str:
    password_bytes = password.encode("utf-8")
    hashed_bytes = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
    return hashed_bytes.decode("utf-8")


def check_password(password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except ValueError:
        return False


def create_jwt_token(user_id: int) -> str:
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {
        "user_id": user_id,
        "iat": now,
        "exp": now + datetime.timedelta(hours=JWT_EXPIRE_HOURS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_jwt_token(token: str) -> int:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise _unauthorized("Срок действия токена истек")
    except jwt.InvalidTokenError:
        raise _unauthorized("Невалидный токен авторизации")

    user_id = payload.get("user_id")
    if not isinstance(user_id, int):
        raise _unauthorized("Некорректное содержимое токена")
    return user_id


def get_user_id_from_request(request: web.Request) -> int:
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        raise _unauthorized("Отсутствует заголовок Authorization")

    parts = auth_header.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise _unauthorized(
            "Неверный формат заголовка Authorization. Ожидается: Bearer <token>"
        )

    return decode_jwt_token(parts[1])
