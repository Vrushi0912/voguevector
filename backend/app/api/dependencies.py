from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from app.core.database import get_db
from app.core.config import settings
from app.models.user import TokenData
from bson import ObjectId

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")

async def get_database():
    """
    Dependency that returns the DB handle and surfaces a clean 503 if
    the database is unavailable instead of crashing with TypeError.
    """
    try:
        return await get_db()
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Database unavailable: {str(e)}",
        )

async def get_current_user(
    db=Depends(get_database),
    token: str = Depends(oauth2_scheme),
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=["HS256"]
        )
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
        token_data = TokenData(email=email)
    except JWTError:
        raise credentials_exception

    user = await db["users"].find_one({"email": token_data.email})
    if user is None:
        raise credentials_exception
    return user


async def get_current_user_optional(
    token: str = Depends(
        OAuth2PasswordBearer(
            tokenUrl=f"{settings.API_V1_STR}/auth/login",
            auto_error=False,
        )
    ),
):
    """
    Non-throwing version — returns None if no valid token is present.
    Useful for endpoints that work both authenticated and unauthenticated.
    """
    if not token:
        return None
    try:
        payload = jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=["HS256"]
        )
        email: str = payload.get("sub")
        return email
    except JWTError:
        return None
