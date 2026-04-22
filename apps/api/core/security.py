from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt

from core.config import settings
from core.exceptions import UnauthorizedError

bearer_scheme = HTTPBearer()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def create_access_token(data: dict) -> str:
    payload = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload["exp"] = expire
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        raise UnauthorizedError("Invalid or expired token")


async def get_current_merchant(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict:
    return decode_token(credentials.credentials)


def require_venue_access(venue_id_param: str = "venue_id"):
    """Merchant endpoint'lerde venue ownership doğrulayan FastAPI dependency factory.

    Kullanım:
        @router.get("/merchant/venues/{venue_id}/...")
        async def handler(venue_id: str, _=Depends(require_venue_access())):
            ...
    """
    async def _check(
        venue_id: str,
        merchant: dict = Depends(get_current_merchant),
    ) -> dict:
        from core.db import async_session_maker
        from domains.merchant.repository import MerchantVenueAccessRepository

        merchant_id = merchant.get("sub")
        async with async_session_maker() as db:
            repo = MerchantVenueAccessRepository(db)
            if not await repo.has_access(merchant_id, venue_id):
                raise UnauthorizedError("You do not have access to this venue")
        return merchant

    return _check
