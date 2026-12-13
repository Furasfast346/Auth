from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text
from app.dependencies import SessionDep
from app.routers import auth, users, admin, products
from app.database import init_db
import uvicorn
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

@asynccontextmanager
async def lifespan(_app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Auth System", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(users.router, prefix="/users", tags=["users"])
app.include_router(admin.router)
app.include_router(products.router, prefix="/products", tags=["products"])

@app.get("/health", tags=["service"])
async def health(session: SessionDep):
    await session.execute(text("SELECT 1"))
    return {"status": "ok"}


app.mount("/", StaticFiles(directory="static", html=True), name="static")


if __name__ == "__main__":
    uvicorn.run('app.main:app', host="0.0.0.0", port=8000, reload=True)
