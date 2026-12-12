import asyncio
import os

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database import async_session, init_db
from app.models import Permission, Product, Role, User
from app.routers.auth import pwd_context


ROLE_PERMISSIONS = {
    "admin": ("users:read", "users:write", "products:read", "products:write", "products:delete"),
    "manager": ("products:read", "products:write", "products:delete"),
    "user": ("products:read",),
}


async def seed_database(admin_password: str | None = None):
    await init_db()
    async with async_session.begin() as session:
        permissions = {p.name: p for p in await session.scalars(select(Permission))}
        roles = {r.name: r for r in await session.scalars(select(Role))}
        for name, grants in ROLE_PERMISSIONS.items():
            if name in roles:
                continue
            for grant in grants:
                if grant not in permissions:
                    permissions[grant] = Permission(name=grant)
            roles[name] = Role(name=name, permissions=[permissions[grant] for grant in grants])
            session.add(roles[name])

        if admin_password:
            email = "admin@example.com"
            admin = await session.scalar(
                select(User).where(User.email == email).options(selectinload(User.roles))
            )
            if admin is None:
                session.add(User(email=email, first_name="Admin", last_name="Demo",
                                 password_hash=pwd_context.hash(admin_password), roles=[roles["admin"]]))
            elif roles["admin"] not in admin.roles:
                raise ValueError(f"{email} уже принадлежит обычному пользователю")

        names = set(await session.scalars(select(Product.name)))
        for name, price, in_stock in [("Ноутбук", 1200, True), ("Мышь", 25, True), ("Клавиатура", 80, False)]:
            if name not in names:
                session.add(Product(name=name, price=price, in_stock=in_stock))


if __name__ == "__main__":
    asyncio.run(seed_database(os.getenv("DEMO_ADMIN_PASSWORD")))
