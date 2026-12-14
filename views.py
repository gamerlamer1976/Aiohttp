import json
from typing import Any, Type

from aiohttp import web
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from auth import (
    check_password,
    create_jwt_token,
    get_user_id_from_request,
    hash_password,
)
from models import Advertisement, User
from schema import (
    CreateAdvertisementSchema,
    CreateUserSchema,
    LoginSchema,
    UpdateAdvertisementSchema,
    UpdateUserSchema,
    validate_json,
)


def get_http_error(
    error_cls: Type[web.HTTPClientError], message: str
) -> web.HTTPClientError:
    return error_cls(
        text=json.dumps({"error": message}, ensure_ascii=False),
        content_type="application/json",
    )


async def read_json_body(request: web.Request) -> Any:
    try:
        return await request.json()
    except (json.JSONDecodeError, ValueError):
        raise get_http_error(
            web.HTTPBadRequest, "Некорректный формат JSON в теле запроса"
        )


async def get_user_by_id(session: AsyncSession, user_id: int) -> User:
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise get_http_error(web.HTTPNotFound, "Пользователь не найден")
    return user


async def get_ad_by_id(session: AsyncSession, ad_id: int) -> Advertisement:
    result = await session.execute(
        select(Advertisement).where(Advertisement.id == ad_id)
    )
    ad = result.scalar_one_or_none()
    if ad is None:
        raise get_http_error(web.HTTPNotFound, "Объявление не найдено")
    return ad


class BaseView(web.View):
    @property
    def session(self) -> AsyncSession:
        return self.request["session"]


class LoginView(BaseView):
    async def post(self) -> web.Response:
        raw_data = await read_json_body(self.request)
        data = validate_json(LoginSchema, raw_data)

        result = await self.session.execute(
            select(User).where(User.email == data["email"])
        )
        user = result.scalar_one_or_none()

        if user is None or not check_password(data["password"], user.password):
            raise get_http_error(
                web.HTTPUnauthorized, "Неверный email или пароль"
            )

        token = create_jwt_token(user.id)
        return web.json_response({"token": token})


class UserView(BaseView):
    @property
    def user_id(self) -> int:
        return int(self.request.match_info["user_id"])

    async def get(self) -> web.Response:
        user = await get_user_by_id(self.session, self.user_id)
        return web.json_response(user.dict)

    async def post(self) -> web.Response:
        raw_data = await read_json_body(self.request)
        data = validate_json(CreateUserSchema, raw_data)
        data["password"] = hash_password(data["password"])

        user = User(**data)
        self.session.add(user)
        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise get_http_error(
                web.HTTPConflict,
                "Пользователь с таким email уже существует",
            )
        return web.json_response(user.dict, status=201)

    async def patch(self) -> web.Response:
        current_user_id = get_user_id_from_request(self.request)
        if current_user_id != self.user_id:
            raise get_http_error(
                web.HTTPForbidden,
                "Нет прав на изменение чужого профиля",
            )

        raw_data = await read_json_body(self.request)
        data = validate_json(UpdateUserSchema, raw_data)
        if "password" in data:
            data["password"] = hash_password(data["password"])

        user = await get_user_by_id(self.session, self.user_id)
        for field, value in data.items():
            setattr(user, field, value)

        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise get_http_error(
                web.HTTPConflict,
                "Пользователь с таким email уже существует",
            )
        return web.json_response(user.dict)

    async def delete(self) -> web.Response:
        current_user_id = get_user_id_from_request(self.request)
        if current_user_id != self.user_id:
            raise get_http_error(
                web.HTTPForbidden,
                "Нет прав на удаление чужого профиля",
            )

        user = await get_user_by_id(self.session, self.user_id)
        await self.session.delete(user)
        await self.session.commit()
        return web.Response(status=204)


class AdvertisementView(BaseView):
    @property
    def ad_id(self) -> int:
        return int(self.request.match_info["ad_id"])

    async def get(self) -> web.Response:
        if "ad_id" in self.request.match_info:
            ad = await get_ad_by_id(self.session, self.ad_id)
            return web.json_response(ad.dict)

        result = await self.session.execute(
            select(Advertisement).order_by(Advertisement.id)
        )
        ads = result.scalars().all()
        return web.json_response([ad.dict for ad in ads])

    async def post(self) -> web.Response:
        current_user_id = get_user_id_from_request(self.request)
        await get_user_by_id(self.session, current_user_id)

        raw_data = await read_json_body(self.request)
        data = validate_json(CreateAdvertisementSchema, raw_data)

        ad = Advertisement(**data, owner_id=current_user_id)
        self.session.add(ad)
        await self.session.commit()
        return web.json_response(ad.dict, status=201)

    async def patch(self) -> web.Response:
        current_user_id = get_user_id_from_request(self.request)
        ad = await get_ad_by_id(self.session, self.ad_id)

        if ad.owner_id != current_user_id:
            raise get_http_error(
                web.HTTPForbidden,
                "Нет прав на изменение чужого объявления",
            )

        raw_data = await read_json_body(self.request)
        data = validate_json(UpdateAdvertisementSchema, raw_data)
        for field, value in data.items():
            setattr(ad, field, value)

        await self.session.commit()
        return web.json_response(ad.dict)

    async def delete(self) -> web.Response:
        current_user_id = get_user_id_from_request(self.request)
        ad = await get_ad_by_id(self.session, self.ad_id)

        if ad.owner_id != current_user_id:
            raise get_http_error(
                web.HTTPForbidden,
                "Нет прав на удаление чужого объявления",
            )

        await self.session.delete(ad)
        await self.session.commit()
        return web.Response(status=204)
