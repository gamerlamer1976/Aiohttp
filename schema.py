import json
from typing import Any, Dict, Optional, Type

from aiohttp import web
from pydantic import BaseModel, EmailStr, Field, ValidationError


class CreateUserSchema(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=100)


class UpdateUserSchema(BaseModel):
    email: Optional[EmailStr] = None
    password: Optional[str] = Field(default=None, min_length=6, max_length=100)


class LoginSchema(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=100)


class CreateAdvertisementSchema(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    description: str = Field(..., min_length=1, max_length=1000)


class UpdateAdvertisementSchema(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=100)
    description: Optional[str] = Field(
        default=None, min_length=1, max_length=1000
    )


def validate_json(
    schema_cls: Type[BaseModel], json_data: Any
) -> Dict[str, Any]:
    if not isinstance(json_data, dict):
        raise web.HTTPBadRequest(
            text=json.dumps(
                {"error": "Тело запроса должно быть JSON-объектом"},
                ensure_ascii=False,
            ),
            content_type="application/json",
        )
    try:
        validated = schema_cls(**json_data)
        return validated.model_dump(exclude_none=True)
    except ValidationError as err:
        errors = err.errors(include_url=False, include_context=False)
        raise web.HTTPBadRequest(
            text=json.dumps({"error": errors}, ensure_ascii=False),
            content_type="application/json",
        )
