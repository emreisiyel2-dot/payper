from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from core.db import get_db
from core.security import get_current_merchant
from domains.venue.schemas import TableCreate, TableRead, VenueCreate, VenueRead
from domains.venue.service import VenueService

router = APIRouter(tags=["venues"])


def get_service(db: AsyncSession = Depends(get_db)) -> VenueService:
    return VenueService(db)


@router.post("/admin/venues", response_model=VenueRead, status_code=201)
async def create_venue(
    data: VenueCreate,
    service: VenueService = Depends(get_service),
    merchant: dict = Depends(get_current_merchant),
):
    return await service.create_venue(data, merchant_id=merchant["sub"])


@router.get("/admin/venues/{venue_id}", response_model=VenueRead)
async def get_venue(
    venue_id: str,
    service: VenueService = Depends(get_service),
    _=Depends(get_current_merchant),
):
    return await service.get_venue_by_id(venue_id)


@router.post("/admin/venues/{venue_id}/tables", response_model=TableRead, status_code=201)
async def create_table(
    venue_id: str,
    data: TableCreate,
    service: VenueService = Depends(get_service),
    _=Depends(get_current_merchant),
):
    return await service.create_table(venue_id, data)


@router.get("/admin/venues/{venue_id}/tables", response_model=list[TableRead])
async def list_tables(
    venue_id: str,
    service: VenueService = Depends(get_service),
    _=Depends(get_current_merchant),
):
    return await service.get_tables_for_venue(venue_id)
