"""Traduction des exceptions métier en réponses HTTP.

Le service ne connaît pas HTTP : c'est ici, et seulement ici, qu'on décide
qu'une exception métier devient un 404 ou un 422.
"""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.exceptions import AccountNotFoundError, BusinessRuleError, FraudServiceUnavailableError


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AccountNotFoundError)
    async def account_not_found(_: Request, exc: AccountNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})

    @app.exception_handler(BusinessRuleError)
    async def business_rule(_: Request, exc: BusinessRuleError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, content={"detail": str(exc)}
        )

    @app.exception_handler(FraudServiceUnavailableError)
    async def fraud_unavailable(_: Request, exc: FraudServiceUnavailableError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content={"detail": str(exc)}
        )
