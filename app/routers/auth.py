from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from starlette.concurrency import run_in_threadpool
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload
from app.schemas import UserRegister, UserLogin
from app.dependencies import SessionDep, get_current_user, security, token_digest
from app.models import RevokedToken, Role, User, UserRole
from passlib.context import CryptContext
from app.config import settings
import jwt
from sqlalchemy import delete, select


router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def access_token(user: User, role: str) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": str(user.id), "email": user.email, "role": role, "exp": expires, "jti": uuid4().hex},
                      settings.SECRET_KEY, algorithm=settings.ALGORITHM)


@router.post('/register')
async def register(data: UserRegister, session: SessionDep):
    if data.password != data.password_confirmation:
        raise HTTPException(status_code=400, detail='Passwords do not match')

    result = await session.execute(select(User).where(User.email == data.email))
    existing_user = result.scalar_one_or_none()
    if existing_user:
        if not existing_user.is_active:
            raise HTTPException(status_code=400, detail='User was deleted')
        raise HTTPException(status_code=400, detail='Email are already registered')

    password = await run_in_threadpool(pwd_context.hash, data.password)
    new_user = User(first_name=data.first_name, last_name=data.last_name,
                    email=data.email, patronymic=data.patronymic,
                    is_active=True, password_hash=password)
    session.add(new_user)
    try:
        await session.flush()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(400, 'Email are already registered') from None
    role = await session.scalar(select(Role).where(Role.name == "user"))
    if role is None:
        raise HTTPException(503, "Default role is missing. Run app.seed first.")
    session.add(UserRole(user_id=new_user.id, role_id=role.id))
    await session.commit()
    return {"access_token": access_token(new_user, role.name)}


@router.post('/login')
async def login(data: UserLogin, session: SessionDep):
    result = await session.execute(
        select(User)
        .where(User.email == data.email)
        .options(selectinload(User.roles))
    )
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=400, detail="Email not found")

    if not await run_in_threadpool(pwd_context.verify, data.password, user.password_hash):
        raise HTTPException(status_code=400, detail="Wrong password")

    role_name = user.roles[0].name if user.roles else "user"

    if not user.is_active:
        raise HTTPException(401, "Account is inactive")
    return {"access_token": access_token(user, role_name)}


@router.post('/logout')
async def logout(
    session: SessionDep,
    user: User = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    # Authentication above already verifies the signature and expiry.
    claims = jwt.decode(credentials.credentials, settings.SECRET_KEY,
                        algorithms=[settings.ALGORITHM], options={"verify_exp": False})
    digest = token_digest(credentials.credentials)
    await session.execute(delete(RevokedToken).where(
        RevokedToken.expires_at <= int(datetime.now(timezone.utc).timestamp())
    ))
    session.add(RevokedToken(digest=digest, expires_at=int(claims["exp"])))
    try:
        await session.commit()
    except IntegrityError:
        # Concurrent logout of the same session may have inserted the digest first.
        await session.rollback()
        if await session.get(RevokedToken, digest) is None:
            raise
    return {"message": "Logged out successfully"}
