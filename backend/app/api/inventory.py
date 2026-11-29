from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import Filters, dataset, filters, page_params, paginate, scoped_orders
from app.data.loader import SupplyChainData
from app.data.scorecards import product_stats
from app.schemas import InventoryPage

router = APIRouter(prefix="/api/inventory", tags=["Inventory"])


@router.get("", response_model=InventoryPage)
def list_inventory(
    data: SupplyChainData = Depends(dataset),
    active: Filters = Depends(filters),
    paging: tuple[int, int] = Depends(page_params),
    status: str | None = Query(default=None, description="Healthy, Low or Critical"),
    department: str | None = Query(default=None),
    search: str | None = Query(default=None),
):
    page, page_size = paging
    orders = scoped_orders(data, active)
    rows = product_stats(data, orders)

    if department:
        rows = [row for row in rows if row["department"] == department]
    if status:
        rows = [row for row in rows if row["status"].lower() == status.lower()]
    if search:
        needle = search.strip().lower()
        rows = [
            row
            for row in rows
            if needle
            in f"{row['sku']} {row['name']} {row['department']} {row['category']} {row['hub']}".lower()
        ]

    total = len(rows)
    pages = max(1, -(-total // page_size))
    page = min(page, pages)
    start = (page - 1) * page_size
    window = rows[start : start + page_size]

    return InventoryPage(
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
        kpis={
            "tracked_skus": total,
            "units_sold": sum(row["units_sold"] for row in rows),
            "revenue": round(sum(row["revenue"] for row in rows), 2),
            "healthy": sum(1 for row in rows if row["status"] == "Healthy"),
            "low": sum(1 for row in rows if row["status"] == "Low"),
            "critical": sum(1 for row in rows if row["status"] == "Critical"),
        },
        items=window,
    )
