from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import models  # noqa: F401  (imports every ORM model so relationship() string refs resolve)
from app.api.routers import (
    agri,
    agri_admin,
    agri_watchlist,
    areas,
    auth,
    categories,
    favorites,
    health,
    price_sources,
    prices,
    products,
    shopping_lists,
)
from app.core.config import get_settings
from app.services.exceptions import (
    AuthenticationError,
    AuthorizationError,
    ConflictError,
    NotFoundError,
    ValidationError,
)

settings = get_settings()

if not settings.jwt_secret_key:
    raise RuntimeError(
        "JWT_SECRET_KEY is not set. Add it to backend/.env (generate one with: "
        "python -c \"import secrets; print(secrets.token_urlsafe(32))\")."
    )

app = FastAPI(title="Grocery Price Intelligence Platform API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(NotFoundError)
def handle_not_found(request: Request, exc: NotFoundError) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(ValidationError)
def handle_validation_error(request: Request, exc: ValidationError) -> JSONResponse:
    return JSONResponse(status_code=400, content={"detail": str(exc)})


@app.exception_handler(ConflictError)
def handle_conflict_error(request: Request, exc: ConflictError) -> JSONResponse:
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(AuthenticationError)
def handle_authentication_error(request: Request, exc: AuthenticationError) -> JSONResponse:
    return JSONResponse(
        status_code=401,
        content={"detail": str(exc)},
        headers={"WWW-Authenticate": "Bearer"},
    )


@app.exception_handler(AuthorizationError)
def handle_authorization_error(request: Request, exc: AuthorizationError) -> JSONResponse:
    return JSONResponse(status_code=403, content={"detail": str(exc)})


app.include_router(health.router)
app.include_router(auth.router)
app.include_router(categories.router)
app.include_router(areas.router)
app.include_router(price_sources.router)
app.include_router(products.router)
app.include_router(prices.router)
app.include_router(favorites.router)
app.include_router(shopping_lists.router)
app.include_router(agri_admin.router)
app.include_router(agri.router)
app.include_router(agri_watchlist.router)
