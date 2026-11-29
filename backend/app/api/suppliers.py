from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.api.deps import Filters, dataset, filters, scoped_orders
from app.data.loader import SupplyChainData
from app.data.scorecards import supplier_stats
from app.schemas import SupplierPage

router = APIRouter(prefix="/api/suppliers", tags=["Suppliers"])


@router.get("", response_model=SupplierPage)
def list_suppliers(
    data: SupplyChainData = Depends(dataset),
    active: Filters = Depends(filters),
    status: str | None = Query(default=None, description="Preferred, Monitor or At risk"),
    search: str | None = Query(default=None),
):
    orders = scoped_orders(data, active)
    rows = supplier_stats(data, orders)

    if status:
        rows = [row for row in rows if row["status"].lower() == status.lower()]
    if search:
        needle = search.strip().lower()
        rows = [row for row in rows if needle in row["supplier"].lower()]

    reliability = [row["reliability"] for row in rows]
    return SupplierPage(
        total=len(rows),
        kpis={
            "suppliers": len(rows),
            "avg_reliability": round(sum(reliability) / len(reliability), 1) if reliability else 0.0,
            "preferred": sum(1 for row in rows if row["status"] == "Preferred"),
            "monitor": sum(1 for row in rows if row["status"] == "Monitor"),
            "at_risk": sum(1 for row in rows if row["status"] == "At risk"),
            "open_orders": int(orders["is_open"].sum()),
            "sales": round(sum(row["sales"] for row in rows), 2),
        },
        items=rows,
    )
