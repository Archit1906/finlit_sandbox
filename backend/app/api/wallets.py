from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.exc import SQLAlchemyError

from app.api.ledger import window
from app.engines.wallets import practice
from app.schemas.markets import Market
from app.schemas.wallets import Create, Kind, Manage, Movement, Open, Overview, Practice, Receipt, Reference, Transfer, Wallet
from app.services import ledger_adapters, wallets
from app.services.access import Credentials


def storage():
    try:
        yield
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Wallet storage unavailable.") from exc


router = APIRouter(prefix="/account/wallets", tags=["virtual accounts"], dependencies=[Depends(storage)])


@router.get("")
def index(request: Request, response: Response) -> list[Reference]:
    return wallets.read(request, response)


@router.post("")
def open_wallet(request: Request, response: Response, command: Open) -> Receipt:
    return wallets.mutate(request, response, command)


@router.get("/practice/{market}")
def independent(request: Request, response: Response, market: Market, page=Depends(window)) -> Practice:
    view = ledger_adapters.read(request.app.state.engine, Credentials(request, response),
                                market=market, include_marks=True, **page)
    return practice(view)


@router.get("/overview/{profile}")
def overview(request: Request, response: Response, profile: UUID,
             version: int = Query(ge=1, le=2147483647)) -> Overview:
    return wallets.overview(request, response, profile, version)


@router.get("/{book}")
def view(request: Request, response: Response, book: UUID, kind: Kind | None = None,
         archived: bool | None = None) -> Wallet:
    return wallets.read(request, response, book, kind, archived)


@router.get("/{book}/accounts/{account}/history")
def history(request: Request, response: Response, book: UUID, account: UUID,
            after: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=500)) -> list[Movement]:
    return wallets.history(request, response, book, account, after, limit)


@router.post("/{book}")
def change(request: Request, response: Response, book: UUID, command: Create | Manage | Transfer) -> Receipt:
    return wallets.mutate(request, response, command, book)
