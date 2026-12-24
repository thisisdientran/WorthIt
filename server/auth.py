from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit, urlunsplit

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from .config import Settings


class AuthConfigurationError(RuntimeError):
    pass


class InvalidTokenError(ValueError):
    pass


def auth_issuer_from_base_url(base_url: str) -> str:
    """Return Neon Auth's issuer origin from its database-scoped Auth URL."""
    parsed = urlsplit(base_url)
    if not parsed.scheme or not parsed.netloc:
        raise AuthConfigurationError("NEON_AUTH_BASE_URL must be an absolute URL")
    return urlunsplit((parsed.scheme, parsed.netloc, "", "", ""))


@dataclass(frozen=True)
class AuthenticatedUser:
    id: str
    email: str | None
    issuer: str
    claims: dict[str, Any]


class NeonTokenVerifier:
    """Verify Neon Managed Better Auth JWTs using the branch JWKS endpoint."""

    def __init__(self, settings: Settings):
        self.issuer = settings.neon_auth_issuer or (auth_issuer_from_base_url(settings.neon_auth_base_url) if settings.neon_auth_base_url else None)
        self.audience = settings.neon_auth_audience or self.issuer
        self.jwks_url = settings.neon_auth_jwks_url
        self._jwks_client = PyJWKClient(self.jwks_url) if self.jwks_url else None

    def verify(self, token: str) -> AuthenticatedUser:
        if not self.issuer or not self._jwks_client:
            raise AuthConfigurationError("Configure NEON_AUTH_ISSUER or NEON_AUTH_BASE_URL and NEON_AUTH_JWKS_URL")
        try:
            header = jwt.get_unverified_header(token)
            algorithm = header.get("alg")
            if algorithm != "EdDSA":
                raise InvalidTokenError("Unsupported token signing algorithm")
            key: Any = self._jwks_client.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token,
                key,
                algorithms=[algorithm],
                audience=self.audience if self.audience else None,
                issuer=self.issuer,
                options={"require": ["sub", "exp", "iss"], "verify_aud": self.audience is not None},
            )
        except (jwt.PyJWTError, InvalidTokenError) as exc:
            raise InvalidTokenError("Invalid or expired access token") from exc
        return AuthenticatedUser(id=str(claims["sub"]), email=claims.get("email"), issuer=self.issuer, claims=claims)


def current_user_dependency(verifier: NeonTokenVerifier):
    bearer = HTTPBearer(auto_error=False)

    async def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> AuthenticatedUser:
        if credentials is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required", headers={"WWW-Authenticate": "Bearer"})
        try:
            return verifier.verify(credentials.credentials)
        except AuthConfigurationError as exc:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
        except InvalidTokenError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc), headers={"WWW-Authenticate": "Bearer"}) from exc

    return get_current_user
