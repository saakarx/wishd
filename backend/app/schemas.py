import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from .currencies import CURRENCIES

HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
COUNTRY = re.compile(r"^[A-Za-z]{2}$")


def _http(url: str | None) -> str | None:
    if url is None or url == "":
        return None
    if not re.match(r"^https?://", url, re.I):
        raise ValueError("must be an http(s) link")
    return url


class Money(BaseModel):
    amount: float = Field(ge=0, lt=1e9)
    currency: str

    @field_validator("currency")
    @classmethod
    def _cur(cls, v: str) -> str:
        v = v.upper()
        if v not in CURRENCIES:
            raise ValueError("unsupported currency")
        return v


class ImageIn(BaseModel):
    url: str = Field(max_length=2048)
    public_id: str | None = Field(None, max_length=300)

    @field_validator("url")
    @classmethod
    def _u(cls, v: str) -> str:
        return _http(v) or ""


Priority = Literal["must", "want", "maybe"]


class ItemCreate(BaseModel):
    board_id: str
    title: str = Field(min_length=1, max_length=200)
    price: Money | None = None
    url: str | None = Field(None, max_length=2048)
    description: str | None = Field(None, max_length=1000)
    images: list[ImageIn] = Field(default_factory=list, max_length=8)
    priority: Priority = "want"
    notes: str | None = Field(None, max_length=1000)

    @field_validator("url")
    @classmethod
    def _check_url(cls, v):
        return _http(v)


class ItemPatch(BaseModel):
    board_id: str | None = None
    title: str | None = Field(None, min_length=1, max_length=200)
    price: Money | None = None
    url: str | None = Field(None, max_length=2048)
    description: str | None = Field(None, max_length=1000)
    images: list[ImageIn] | None = Field(None, max_length=8)
    priority: Priority | None = None
    notes: str | None = Field(None, max_length=1000)

    @field_validator("url")
    @classmethod
    def _check_url(cls, v):
        return _http(v)


class BoughtIn(BaseModel):
    bought: bool = True


class ReorderIn(BaseModel):
    ids: list[str] = Field(max_length=2000)


class BoardCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    emoji: str | None = Field(None, max_length=8)


class BoardPatch(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=60)
    emoji: str | None = Field(None, max_length=8)
    public: bool | None = None
    gift_mode: bool | None = None


class MePatch(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=80)
    country: str | None = None
    currency: str | None = None
    theme: Literal["light", "dark", "system"] | None = None
    accent: str | None = None

    @field_validator("country")
    @classmethod
    def _country(cls, v):
        if v is not None and not COUNTRY.match(v):
            raise ValueError("country must be a 2-letter code")
        return v.upper() if v else v

    @field_validator("currency")
    @classmethod
    def _currency(cls, v):
        if v is not None and v.upper() not in CURRENCIES:
            raise ValueError("unsupported currency")
        return v.upper() if v else v

    @field_validator("accent")
    @classmethod
    def _accent(cls, v):
        if v is not None and not HEX.match(v):
            raise ValueError("accent must be a #RRGGBB colour")
        return v


class GoogleIn(BaseModel):
    id_token: str
    country: str | None = None


class AppleIn(BaseModel):
    identity_token: str
    name: str | None = Field(None, max_length=80)
    country: str | None = None
    nonce: str | None = None


class RefreshIn(BaseModel):
    refresh_token: str


class LinkIn(BaseModel):
    url: str = Field(max_length=2048)


class ReserveIn(BaseModel):
    token: str | None = None
