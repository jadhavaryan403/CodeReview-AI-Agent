from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app import config, models  # noqa: F401  (registers tables)
from app.database import Base, engine
from app.routes import analysis, auth, extras, github, reviews, workspace
from app.services.github_service import GitHubError


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title=config.APP_NAME, lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[config.FRONTEND_URL],
                   allow_methods=["GET", "POST", "DELETE"],
                   allow_headers=["Content-Type", "Authorization"])
private = [Depends(auth.current_user)]
app.include_router(auth.router)
app.include_router(workspace.router, dependencies=private)
app.include_router(github.router, dependencies=private)
app.include_router(reviews.router, dependencies=private)
app.include_router(analysis.router, dependencies=private)
app.include_router(extras.router, dependencies=private)


def error(status: int, message: str) -> JSONResponse:
    return JSONResponse({"detail": message}, status_code=status)


@app.exception_handler(GitHubError)
async def github_error(_: Request, exc: GitHubError):
    return error(exc.status_code, str(exc))


@app.exception_handler(ValueError)
async def value_error(_: Request, exc: ValueError):
    return error(422, str(exc))


@app.exception_handler(SQLAlchemyError)
async def database_error(_: Request, exc: SQLAlchemyError):
    return error(500, "Database operation failed")
