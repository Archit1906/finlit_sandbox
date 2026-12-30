import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.api.catalogue import router as catalogue_router
from app.api.profiles import router as profiles_router
from app.api.account import router as account_router
from app.api.health import router
from app.api.education import router as education_router
from app.api.life import router as life_router
from app.api.ledger import router as ledger_router
from app.api.wallets import router as wallets_router
from app.api.simulations import router as simulations_router
from app.api.markets import router as market_router
from app.core.database import make_engine
from app.api.planning import router as planning_router
from app.core.settings import Settings

logger = logging.getLogger("finlit")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    logging.basicConfig(format="%(levelname)s %(name)s %(message)s")
    logger.setLevel(settings.log_level)
    development = settings.environment != "production"
    api = FastAPI(title="FinLit Sandbox", version="0.1.0",
                  openapi_url="/openapi.json" if development else None, redoc_url=None)
    api.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                       allow_methods=["GET"], allow_credentials=False)
    if not development and (any(not o.startswith("https://") for o in settings.cors_origins)
                            or settings.auth_enabled and not settings.app_origin.startswith("https://")):
        raise ValueError("Production requires HTTPS")
    api.state.settings = settings
    api.state.secure = not development or settings.app_origin.startswith("https://")

    @api.middleware("http")
    async def browser_boundary(request: Request, call_next):
        origin = request.headers.get("origin")
        account = request.url.path.startswith("/api/v1/account")
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            allowed = {settings.app_origin}
            if settings.environment == "test":
                allowed.update({"http://127.0.0.1:3100", "http://127.0.0.1:3101"})
            if ((origin is not None and origin not in allowed)
                    or (not origin and (account or settings.auth_enabled or not development))
                    or request.headers.get("sec-fetch-site") == "cross-site"
                    or request.headers.get("content-type", "").split(";")[0] != "application/json"):
                return JSONResponse({"error": {"code": "forbidden", "message": "Request denied."}},
                                    status_code=403)
        response = await call_next(request)
        if account:
            response.headers["Cache-Control"] = "private, no-store"
        return response

    api.include_router(profiles_router, prefix="/api/v1")
    api.include_router(account_router, prefix="/api/v1")
    api.include_router(router, prefix="/api/v1")
    api.include_router(education_router, prefix="/api/v1")
    api.state.engine = make_engine(settings)
    api.state.production = not development
    api.include_router(life_router, prefix="/api/v1")
    api.include_router(ledger_router, prefix="/api/v1")
    api.include_router(wallets_router, prefix="/api/v1")
    api.include_router(simulations_router, prefix="/api/v1")
    api.include_router(catalogue_router, prefix="/api/v1")
    api.include_router(market_router, prefix="/api/v1")
    api.include_router(planning_router, prefix="/api/v1")

    @api.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        return JSONResponse({"error": {"code": f"http_{exc.status_code}", "message": str(exc.detail)}},
                            status_code=exc.status_code, headers=exc.headers)

    @api.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        return JSONResponse({"error": {"code": "invalid_request", "message": "Request validation failed."}},
                            status_code=422)

    @api.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception):
        logger.error("Unhandled request error of type %s", type(exc).__name__)
        return JSONResponse({"error": {"code": "internal_error", "message": "Internal server error."}},
                            status_code=500)

    return api


app = create_app()
