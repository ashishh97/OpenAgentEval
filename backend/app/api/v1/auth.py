from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    decode_access_token,
    generate_api_key,
    hash_api_key,
    hash_password,
    verify_password,
)
from app.db.engine import get_db
from app.models.user import APIKey, User
from app.schemas.user import APIKeyCreate, APIKeyCreated, APIKeyResponse, TokenResponse, UserCreate, UserLogin, UserResponse

router = APIRouter(prefix="/auth", tags=["auth"])
bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    token = credentials.credentials

    # Try JWT first
    subject = decode_access_token(token)
    if subject:
        user = (await db.scalars(select(User).where(User.email == subject))).first()
        if user and user.is_active:
            return user

    # Try API key
    key_hash = hash_api_key(token)
    api_key = (await db.scalars(
        select(APIKey).where(APIKey.key_hash == key_hash, APIKey.is_active == True)
    )).first()
    if api_key:
        now = datetime.now(UTC)
        if api_key.expires_at and api_key.expires_at < now:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="API key expired")
        await db.execute(
            update(APIKey).where(APIKey.id == api_key.id).values(last_used_at=now)
        )
        user = await db.get(User, api_key.user_id)
        if user and user.is_active:
            return user

    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")


CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate, db: Annotated[AsyncSession, Depends(get_db)]) -> TokenResponse:
    existing = (await db.scalars(select(User).where(User.email == payload.email))).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(
        email=payload.email,
        username=payload.username,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name,
    )
    db.add(user)
    await db.flush()

    token = create_access_token(subject=user.email)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/login", response_model=TokenResponse)
async def login(payload: UserLogin, db: Annotated[AsyncSession, Depends(get_db)]) -> TokenResponse:
    user = (await db.scalars(select(User).where(User.email == payload.email))).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account disabled")

    token = create_access_token(subject=user.email)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.get("/me", response_model=UserResponse)
async def me(current_user: CurrentUser) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.post("/api-keys", response_model=APIKeyCreated, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    payload: APIKeyCreate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> APIKeyCreated:
    raw_key, key_hash = generate_api_key()
    api_key = APIKey(
        user_id=current_user.id,
        name=payload.name,
        key_hash=key_hash,
        key_prefix=raw_key[:10],
        scopes=payload.scopes,
    )
    db.add(api_key)
    await db.flush()

    response = APIKeyCreated.model_validate(api_key)
    response.raw_key = raw_key
    return response


@router.get("/api-keys", response_model=list[APIKeyResponse])
async def list_api_keys(current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]) -> list[APIKeyResponse]:
    keys = (await db.scalars(select(APIKey).where(APIKey.user_id == current_user.id))).all()
    return [APIKeyResponse.model_validate(k) for k in keys]


@router.delete("/api-keys/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(key_id: str, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]) -> None:
    import uuid
    key = await db.get(APIKey, uuid.UUID(key_id))
    if not key or key.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="API key not found")
    await db.delete(key)
