from __future__ import annotations

import pandas as pd

from app.data.loader import SupplyChainData

MARGIN_HEALTHY = 0.12
MARGIN_LOW = 0.08


def _top_value(series: pd.Series) -> str:
    counts = series.dropna().value_counts()
    return str(counts.index[0]) if len(counts) else "Unknown"


def shipment_row(order: pd.Series) -> dict:
    return {
        "shipment_id": order["shipment_id"],
        "order_id": int(order["order_id"]),
        "origin": order["origin"],
        "destination": order["destination"],
        "mode": str(order["Shipping Mode"]),
        "status": str(order["status"]),
        "order_status": str(order["Order Status"]),
        "delivery_status": str(order["Delivery Status"]),
        "eta_days": int(order["eta_days"]),
        "progress_pct": int(order["progress_pct"]),
        "delay_days": int(order["delay_days"]),
        "sales": round(float(order["sales"]), 2),
        "profit": round(float(order["profit"]), 2),
        "quantity": int(order["quantity"]),
        "items": int(order["items"]),
        "late_risk": bool(order["late_risk"]),
        "market": str(order["Market"]),
        "region": str(order["Order Region"]),
        "segment": str(order["Customer Segment"]),
        "departments": order["departments"],
        "order_date": order["order_date"].isoformat(),
        "shipping_date": order["shipping_date"].isoformat() if pd.notna(order["shipping_date"]) else None,
    }


def shipment_rows(orders: pd.DataFrame, limit: int | None = None) -> list[dict]:
    frame = orders if limit is None else orders.head(limit)
    return [shipment_row(row) for _, row in frame.iterrows()]


def supplier_stats(data: SupplyChainData, orders: pd.DataFrame) -> list[dict]:
    if orders.empty:
        return []
    items = data.items
    scoped = items[items["Order Id"].isin(orders["Order Id"])]
    if scoped.empty:
        return []

    grouped = scoped.groupby("Department Name")
    rows = []
    for department, group in grouped:
        order_ids = group["Order Id"].unique()
        order_slice = orders[orders["Order Id"].isin(order_ids)]
        on_time = float(group["is_on_time"].mean())
        rows.append(
            {
                "supplier": str(department),
                "region": _top_value(order_slice["Market"]),
                "reliability": round(on_time * 100, 1),
                "lead_time_days": round(float(group["real_days"].mean()), 2),
                "open_orders": int(order_slice["is_open"].sum()),
                "orders": int(len(order_slice)),
                "units": int(group["quantity"].sum()),
                "sales": round(float(group["sales"].sum()), 2),
                "profit": round(float(group["profit"].sum()), 2),
                "late_rate": round(float(group["is_late"].mean()) * 100, 1),
                "status": "Monitor",
            }
        )

    ranked = sorted(rows, key=lambda row: row["reliability"], reverse=True)
    third = max(1, len(ranked) // 3)
    for index, row in enumerate(ranked):
        if index < third:
            row["status"] = "Preferred"
        elif index >= len(ranked) - third:
            row["status"] = "At risk"

    return sorted(rows, key=lambda row: row["sales"], reverse=True)


def product_stats(data: SupplyChainData, orders: pd.DataFrame) -> list[dict]:
    items = data.items
    scoped = items[items["Order Id"].isin(orders["Order Id"])] if not orders.empty else items
    if scoped.empty:
        return []

    rows = []
    for card_id, group in scoped.groupby("Product Card Id"):
        revenue = float(group["sales"].sum())
        profit = float(group["profit"].sum())
        margin = profit / revenue if revenue else 0.0
        if margin >= MARGIN_HEALTHY:
            status = "Healthy"
        elif margin >= MARGIN_LOW:
            status = "Low"
        else:
            status = "Critical"
        rows.append(
            {
                "sku": f"SKU-{int(card_id)}",
                "name": _top_value(group["Product Name"]),
                "department": _top_value(group["Department Name"]),
                "category": _top_value(group["Category Name"]),
                "hub": _top_value(group["Order Region"]),
                "units_sold": int(group["quantity"].sum()),
                "orders": int(group["Order Id"].nunique()),
                "revenue": round(revenue, 2),
                "profit": round(profit, 2),
                "margin_pct": round(margin * 100, 1),
                "avg_discount_pct": round(float(group["discount_rate"].mean()) * 100, 1),
                "status": status,
            }
        )
    return sorted(rows, key=lambda row: row["revenue"], reverse=True)
