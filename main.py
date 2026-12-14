import os
from typing import AsyncIterator, Awaitable, Callable

from aiohttp import web
from dotenv import load_dotenv

from models import Session, close_orm, init_orm
from views import AdvertisementView, LoginView, UserView

load_dotenv()

APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = int(os.getenv("APP_PORT", "8080"))


async def orm_context(_app: web.Application) -> AsyncIterator[None]:
    await init_orm()
    yield
    await close_orm()


@web.middleware
async def session_middleware(
    request: web.Request,
    handler: Callable[[web.Request], Awaitable[web.StreamResponse]],
) -> web.StreamResponse:
    async with Session() as session:
        request["session"] = session
        return await handler(request)


def create_app() -> web.Application:
    app = web.Application(middlewares=[session_middleware])
    app.cleanup_ctx.append(orm_context)
    app.add_routes(
        [
            web.post("/login", LoginView),
            web.post("/users", UserView),
            web.get(r"/users/{user_id:\d+}", UserView),
            web.patch(r"/users/{user_id:\d+}", UserView),
            web.delete(r"/users/{user_id:\d+}", UserView),
            web.get("/advertisements", AdvertisementView),
            web.post("/advertisements", AdvertisementView),
            web.get(r"/advertisements/{ad_id:\d+}", AdvertisementView),
            web.patch(r"/advertisements/{ad_id:\d+}", AdvertisementView),
            web.delete(r"/advertisements/{ad_id:\d+}", AdvertisementView),
        ]
    )
    return app


if __name__ == "__main__":
    application = create_app()
    web.run_app(application, host=APP_HOST, port=APP_PORT)
