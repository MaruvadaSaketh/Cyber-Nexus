from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import Filters, dataset, filters, page_params, paginate, scoped_orders
from app.data.aggregates import SORTABLE_ORDER_COLUMNS
from app.data.loader import SupplyChainData
from app.data.scorecards import shipment_row, shipment_rows
from app.schemas import ShipmentDetail, ShipmentLineItem, ShipmentPage

router = APIRouter(prefix="/api/shipments", tags=["Shipments"])


@router.get("", response_model=ShipmentPage)
def list_shipments(
    data: SupplyChainData = Depends(dataset),
    active: Filters = Depends(filters),
    paging: tuple[int, int] = Depends(page_params),
    sort: str = Query(default="order_date"),
    order: str = Query(default="desc", pattern="^(asc|desc)$"),
):
    page, page_size = paging
    orders = scoped_orders(data, active)

    column = SORTABLE_ORDER_COLUMNS.get(sort)
    if column is None:
        raise HTTPException(status_code=422, detail=f"Unsupported sort field: {sort}")
    orders = orders.sort_values(column, ascending=order == "asc")

    window, total, pages = paginate(orders, page, page_size)
    return ShipmentPage(
        total=total,
        page=page,
        page_size=page_size,
        pages=pages,
        kpis={
            "matching": total,
            "in_transit": int(orders["is_open"].sum()),
            "delayed": int(orders["is_late"].sum()),
            "on_schedule": int((orders["status"] == "On schedule").sum()),
            "canceled": int(orders["is_canceled"].sum()),
        },
        items=shipment_rows(window),
    )


@router.get("/{shipment_id}", response_model=ShipmentDetail)
def get_shipment(shipment_id: str, data: SupplyChainData = Depends(dataset)):
    key = shipment_id.upper()
    if key.startswith("SHIP-"):
        key = key[5:]
    if not key.isdigit():
        raise HTTPException(status_code=422, detail="shipment_id must look like SHIP-77202 or 77202")

    order_id = int(key)
    matches = data.orders[data.orders["order_id"] == order_id]
    if matches.empty:
        raise HTTPException(status_code=404, detail=f"Shipment {shipment_id} not found")

    order = matches.iloc[0]
    lines = data.items[data.items["Order Id"] == order_id]
    line_items = [
        ShipmentLineItem(
            product=str(row["Product Name"]).strip(),
            department=str(row["Department Name"]),
            category=str(row["Category Name"]),
            quantity=int(row["quantity"]),
            sales=round(float(row["sales"]), 2),
            profit=round(float(row["profit"]), 2),
            discount_pct=round(float(row["discount_rate"]) * 100, 1),
        )
        for _, row in lines.iterrows()
    ]

    payload = shipment_row(order)
    return ShipmentDetail(
        **payload,
        customer_segment=str(order["Customer Segment"]),
        payment_type=str(order["Type"]),
        line_items=line_items,
    )
