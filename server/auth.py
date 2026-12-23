from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient

from .config import Settings


class AuthConfigurationError(RuntimeError):
    pass


class InvalidTokenError(ValueError):
    pass


@dataclass(frozen=True)
class AuthenticatedUser:
    id: str
    email: str | None
    claims: dict[str, Any]


class SupabaseTokenVerifier:
    """Verify Supabase Auth JWTs using a legacy secret or the project JWKS."""

    def __init__(self, settings: Settings):
        self.audience = settings.supabase_jwt_audience
        self.issuer = f"{settings.supabase_url.rstrip('/')}/auth/v1" if settings.supabase_url else None
        self.jwt_secret = settings.supabase_jwt_secret
        self.jwks_url = settings.supabase_jwks_url or (f"{self.issuer}/.well-known/jwks.json" if self.issuer else None)
        self._jwks_client = PyJWKClient(self.jwks_url) if self.jwks_url and not self.jwt_secret else None

    def verify(self, token: str) -> AuthenticatedUser:
        if not self.jwt_secret and not self._jwks_client:
            raise AuthConfigurationError("Configure SUPABASE_URL with JWKS or SUPABASE_JWT_SECRET")
        try:
            header = jwt.get_unverified_header(token)
            algorithm = header.get("alg")
            if algorithm == "HS256" and self.jwt_secret:
                key: Any = self.jwt_secret
            elif self._jwks_client:
                key = self._jwks_client.get_signing_key_from_jwt(token).key
            else:
                raise InvalidTokenError("Unsupported token signing configuration")
            claims = jwt.decode(
                token,
                key,
                algorithms=[algorithm],
                audience=self.audience,
                issuer=self.issuer,
                options={"require": ["sub", "exp", "aud"]},
            )
        except (jwt.PyJWTError, InvalidTokenError) as exc:
            raise InvalidTokenError("Invalid or expired access token") from exc
        return AuthenticatedUser(id=str(claims["sub"]), email=claims.get("email"), claims=claims)


def current_user_dependency(verifier: SupabaseTokenVerifier):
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
