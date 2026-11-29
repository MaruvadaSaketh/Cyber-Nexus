from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import Filters, dataset, filters, scoped_orders
from app.data.aggregates import activity_series, kpis, mode_split
from app.data.loader import SupplyChainData
from app.data.scorecards import shipment_rows
from app.schemas import OverviewResponse

router = APIRouter(prefix="/api/overview", tags=["Overview"])


@router.get("", response_model=OverviewResponse)
def get_overview(
    data: SupplyChainData = Depends(dataset),
    active: Filters = Depends(filters),
):
    orders = scoped_orders(data, active)
    return OverviewResponse(
        as_of=data.as_of.strftime("%Y-%m-%d"),
        kpis=kpis(orders, days=active.days),
        activity=activity_series(orders, granularity="day", days=active.days),
        mode_split=mode_split(orders),
        recent_shipments=shipment_rows(orders, limit=5),
    )
