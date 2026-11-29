from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import Filters, dataset, filters, scoped_orders
from app.data.aggregates import activity_series, category_stats, kpis, mode_split, region_stats
from app.data.loader import SupplyChainData
from app.schemas import AnalyticsResponse

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


def _distribution(orders, column: str) -> list[dict]:
    if orders.empty:
        return []
    counts = orders[column].value_counts()
    total = int(counts.sum())
    return [
        {"label": str(label), "orders": int(count), "share": round(count / total * 100, 1)}
        for label, count in counts.items()
    ]


@router.get("/summary", response_model=AnalyticsResponse)
def get_summary(
    data: SupplyChainData = Depends(dataset),
    active: Filters = Depends(filters),
    granularity: str = Query(default="day", pattern="^(day|week|month)$"),
):
    orders = scoped_orders(data, active)
    return AnalyticsResponse(
        as_of=data.as_of.strftime("%Y-%m-%d"),
        kpis=kpis(orders, days=active.days),
        activity=activity_series(orders, granularity=granularity, days=active.days),
        mode_split=mode_split(orders),
        regions=region_stats(orders),
        departments=category_stats(data, orders),
        delivery_status=_distribution(orders, "Delivery Status"),
        order_status=_distribution(orders, "Order Status"),
    )


@router.get("/timeseries")
def get_timeseries(
    data: SupplyChainData = Depends(dataset),
    active: Filters = Depends(filters),
    granularity: str = Query(default="day", pattern="^(day|week|month)$"),
):
    return activity_series(scoped_orders(data, active), granularity=granularity, days=active.days)


@router.get("/regions")
def get_regions(
    data: SupplyChainData = Depends(dataset),
    active: Filters = Depends(filters),
):
    return region_stats(scoped_orders(data, active))


@router.get("/departments")
def get_departments(
    data: SupplyChainData = Depends(dataset),
    active: Filters = Depends(filters),
):
    return category_stats(data, scoped_orders(data, active))
