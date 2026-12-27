from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from contextlib import asynccontextmanager

from app.api.genie import router as genie_router
from app.mcp.server import mcp
from app.api.orders import router as order_router
from app.api.cart import router as cart_router
from app.api.restaurants import router as restaurant_router
from app.core.config import settings
from app.core.database import Base, engine
from app import models
from app.api.auth import router as auth_router


Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():
        yield

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(auth_router)
app.include_router(restaurant_router)
app.include_router(cart_router)
app.include_router(order_router)
app.include_router(genie_router)


@app.get("/")
def root():
    return {
        "message": "Welcome to Twiggy Genie API",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }

app.mount(
    "/ui",
    StaticFiles(
        directory=Path(__file__).resolve().parent.parent / "frontend",
        html=True
    ),
    name="frontend"
)

app.mount("/", mcp.streamable_http_app())
