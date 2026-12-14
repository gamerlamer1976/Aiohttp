import asyncio
import os
import sys
import time
from typing import Any

import aiohttp

BASE_URL = (
    sys.argv[1]
    if len(sys.argv) > 1
    else os.getenv("BASE_URL", "http://127.0.0.1:8080")
).rstrip("/")


async def parse_body(response: aiohttp.ClientResponse) -> Any:
    if response.status == 204:
        return ""
    content_type = response.headers.get("Content-Type", "")
    if "application/json" in content_type:
        return await response.json()
    return await response.text()


def print_result(step: str, status: int, body: Any) -> None:
    print(f"\n--- {step} ---")
    print(f"Статус: {status} | Ответ: {body!r}")


async def main() -> None:
    ts = int(time.time())
    user1_email = f"owner_{ts}@mail.com"
    user2_email = f"intruder_{ts}@mail.com"
    password = "secret_password_123"

    async with aiohttp.ClientSession() as session:
        # 1. Регистрация пользователя 1 (Владелец)
        async with session.post(
            f"{BASE_URL}/users",
            json={"email": user1_email, "password": password},
        ) as resp:
            body = await parse_body(resp)
            print_result("1. Регистрация пользователя 1 (Владелец)", resp.status, body)
            assert resp.status == 201, f"Ожидался статус 201, получен {resp.status}"
            user1_id = body["id"]

        # 2. Регистрация пользователя 2 (Злоумышленник)
        async with session.post(
            f"{BASE_URL}/users",
            json={"email": user2_email, "password": password},
        ) as resp:
            body = await parse_body(resp)
            print_result("2. Регистрация пользователя 2 (Злоумышленник)", resp.status, body)
            assert resp.status == 201, f"Ожидался статус 201, получен {resp.status}"

        # 3. Авторизация пользователя 1 (получение JWT)
        async with session.post(
            f"{BASE_URL}/login",
            json={"email": user1_email, "password": password},
        ) as resp:
            body = await parse_body(resp)
            print_result("3. Авторизация пользователя 1 (/login)", resp.status, body)
            assert resp.status == 200, f"Ожидался статус 200, получен {resp.status}"
            token1 = body["token"]

        # 4. Авторизация пользователя 2 (получение JWT)
        async with session.post(
            f"{BASE_URL}/login",
            json={"email": user2_email, "password": password},
        ) as resp:
            body = await parse_body(resp)
            print_result("4. Авторизация пользователя 2 (/login)", resp.status, body)
            assert resp.status == 200, f"Ожидался статус 200, получен {resp.status}"
            token2 = body["token"]

        headers_user1 = {"Authorization": f"Bearer {token1}"}
        headers_user2 = {"Authorization": f"Bearer {token2}"}

        # 5. Попытка создать объявление без токена (должен быть 401)
        async with session.post(
            f"{BASE_URL}/advertisements",
            json={"title": "Без токена", "description": "Не должно создаться"},
        ) as resp:
            body = await parse_body(resp)
            print_result("5. Создание объявления без авторизации", resp.status, body)
            assert resp.status == 401, f"Ожидался статус 401, получен {resp.status}"

        # 6. Создание объявления от имени пользователя 1
        async with session.post(
            f"{BASE_URL}/advertisements",
            json={"title": "Продам гараж", "description": "Срочно, недорого!"},
            headers=headers_user1,
        ) as resp:
            body = await parse_body(resp)
            print_result("6. Создание объявления (пользователь 1)", resp.status, body)
            assert resp.status == 201, f"Ожидался статус 201, получен {resp.status}"
            ad_id = body["id"]
            assert body["owner_id"] == user1_id

        # 7. Получение объявления по ID (публичный доступ, без токена)
        async with session.get(f"{BASE_URL}/advertisements/{ad_id}") as resp:
            body = await parse_body(resp)
            print_result("7. Получение объявления по ID (публично)", resp.status, body)
            assert resp.status == 200, f"Ожидался статус 200, получен {resp.status}"

        # 8. Попытка изменить чужое объявление (пользователь 2 -> 403)
        async with session.patch(
            f"{BASE_URL}/advertisements/{ad_id}",
            json={"title": "Взломанный гараж"},
            headers=headers_user2,
        ) as resp:
            body = await parse_body(resp)
            print_result("8. Попытка обновить чужое объявление (пользователь 2)", resp.status, body)
            assert resp.status == 403, f"Ожидался статус 403, получен {resp.status}"

        # 9. Успешное обновление своего объявления (пользователь 1 -> 200)
        async with session.patch(
            f"{BASE_URL}/advertisements/{ad_id}",
            json={"title": "Продам большой гараж"},
            headers=headers_user1,
        ) as resp:
            body = await parse_body(resp)
            print_result("9. Обновление своего объявления (пользователь 1)", resp.status, body)
            assert resp.status == 200, f"Ожидался статус 200, получен {resp.status}"
            assert body["title"] == "Продам большой гараж"

        # 10. Попытка удалить чужое объявление (пользователь 2 -> 403)
        async with session.delete(
            f"{BASE_URL}/advertisements/{ad_id}",
            headers=headers_user2,
        ) as resp:
            body = await parse_body(resp)
            print_result("10. Попытка удалить чужое объявление (пользователь 2)", resp.status, body)
            assert resp.status == 403, f"Ожидался статус 403, получен {resp.status}"

        # 11. Удаление своего объявления (пользователь 1 -> 204 No Content, пустое тело)
        async with session.delete(
            f"{BASE_URL}/advertisements/{ad_id}",
            headers=headers_user1,
        ) as resp:
            body = await parse_body(resp)
            print_result("11. Удаление своего объявления (пользователь 1)", resp.status, body)
            assert resp.status == 204, f"Ожидался статус 204, получен {resp.status}"
            assert body == "", "При статусе 204 тело ответа должно быть пустым"

        # 12. Проверка, что удаленное объявление больше не существует (404)
        async with session.get(f"{BASE_URL}/advertisements/{ad_id}") as resp:
            body = await parse_body(resp)
            print_result("12. Попытка получить удаленное объявление", resp.status, body)
            assert resp.status == 404, f"Ожидался статус 404, получен {resp.status}"

    print("\n=== ВСЕ 12 ПРОВЕРОК ПРОЙДЕНЫ УСПЕШНО ===")


if __name__ == "__main__":
    asyncio.run(main())
