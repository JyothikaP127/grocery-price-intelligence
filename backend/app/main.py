from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import models  # noqa: F401  (imports every ORM model so relationship() string refs resolve)
from app.api.routers import areas, categories, health, price_sources, prices, products
from app.core.config import get_settings
from app.services.exceptions import NotFoundError, ValidationError

settings = get_settings()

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


app.include_router(health.router)
app.include_router(categories.router)
app.include_router(areas.router)
app.include_router(price_sources.router)
app.include_router(products.router)
app.include_router(prices.router)
