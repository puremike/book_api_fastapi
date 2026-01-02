from fastapi import FastAPI
from src.books.routes import book_router
from src.middlewares import register_middlewares
from src.reviews.routes import review_router
from src.auth.routes import auth_router
from contextlib import asynccontextmanager
from src.db.main import init_db


@asynccontextmanager
async def life_span(app: FastAPI):
    print("Server is starting ...")
    await init_db()
    yield
    print("server has stopped ...")


version = "v1"

app = FastAPI(
    title="BookAPI",
    description="A REST API for a book review web service",
    version=version,
    lifespan=life_span,
    doc_url=f"/api/{version}/docs",
)

register_middlewares(app)

app.include_router(book_router)
app.include_router(auth_router)
app.include_router(review_router)
