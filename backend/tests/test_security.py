from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import settings
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


@pytest.fixture(autouse=True)
def isolated_signing_key(monkeypatch):
    monkeypatch.setattr(settings, "JWT_SECRET_KEY", "audit-local-key-" + "8c2a" * 20)


def signed(payload: dict, *, algorithm: str | None = None) -> str:
    return jwt.encode(
        payload, settings.JWT_SECRET_KEY, algorithm=algorithm or settings.JWT_ALGORITHM
    )


def claims() -> dict:
    now = int(datetime.now(UTC).timestamp())
    return {"sub": "9", "role": "USER", "iat": now, "exp": now + 300}


@pytest.mark.parametrize("missing", ["sub", "role", "iat", "exp"])
def test_decode_requires_every_access_token_claim(missing: str) -> None:
    payload = claims()
    del payload[missing]
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(signed(payload))


@pytest.mark.parametrize(
    ("field", "value"),
    [("sub", "0"), ("sub", "-1"), ("sub", "x"), ("role", "ROOT"),
     ("role", None), ("role", []), ("iat", True), ("exp", "9999999999")],
)
def test_decode_rejects_invalid_identity_role_and_claim_types(field: str, value: object) -> None:
    payload = claims()
    payload[field] = value
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(signed(payload))


def test_decode_rejects_expired_token() -> None:
    payload = claims()
    payload.update(iat=payload["iat"] - 600, exp=payload["iat"] - 1)
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(signed(payload))


def test_decode_rejects_other_signing_algorithm() -> None:
    other = "HS512" if settings.JWT_ALGORITHM != "HS512" else "HS256"
    with pytest.raises(jwt.InvalidAlgorithmError):
        decode_access_token(signed(claims(), algorithm=other))


def test_decode_rejects_expiry_before_issue_even_if_expiry_is_future() -> None:
    payload = claims()
    payload.update(iat=payload["iat"] + 120, exp=payload["iat"] + 60)
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(signed(payload))


@pytest.mark.parametrize("role", ["USER", "ADMIN"])
def test_create_and_decode_valid_token(role: str) -> None:
    payload = decode_access_token(create_access_token(9, role))
    assert payload["sub"] == "9"
    assert payload["role"] == role
    assert payload["exp"] > payload["iat"]


def test_zero_lifetime_does_not_fall_back_to_default_lifetime() -> None:
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(create_access_token(9, "USER", timedelta(0)))


def test_password_hash_is_salted_and_verifies_without_storing_plaintext() -> None:
    first, second = hash_password("audit-password"), hash_password("audit-password")
    assert first != second
    assert first.startswith("$argon2")
    assert verify_password("audit-password", first)
    assert not verify_password("wrong-password", first)
