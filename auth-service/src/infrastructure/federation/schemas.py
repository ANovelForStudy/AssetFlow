"""Validate untrusted OAuth provider responses."""

from pydantic import BaseModel, EmailStr


class ProviderToken(BaseModel):
    access_token: str
    id_token: str | None = None


class GithubUser(BaseModel):
    id: int


class GithubEmail(BaseModel):
    email: EmailStr
    primary: bool
    verified: bool


class GoogleIdentity(BaseModel):
    sub: str
    email: EmailStr
    email_verified: bool
    nonce: str


class Transaction(BaseModel):
    provider: str
    verifier: str
    nonce: str
