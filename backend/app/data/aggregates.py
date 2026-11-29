from __future__ import annotations

import pandas as pd

from app.data.loader import SupplyChainData

SORTABLE_ORDER_COLUMNS = {
    "order_date": "order_date",
    "sales": "sales",
    "profit": "profit",
    "quantity": "quantity",
    "eta_days": "eta_days",
    "progress_pct": "progress_pct",
    "shipment_id": "shipment_id",
}


def pct_change(current: float, previous: float) -> float | None:
    if previous in (0, None) or pd.isna(previous):
        return None
    return round((current - previous) / abs(previous) * 100, 1)


def filter_orders(
    orders: pd.DataFrame,
    *,
    market: str | None = None,
    region: str | None = None,
    mode: str | None = None,
    segment: str | None = None,
    status: str | None = None,
    start: str | None = None,
    end: str | None = None,
    search: str | None = None,
) -> pd.DataFrame:
    frame = orders
    if market:
        frame = frame[frame["Market"] == market]
    if region:
        frame = frame[frame["Order Region"] == region]
    if mode:
        frame = frame[frame["Shipping Mode"] == mode]
    if segment:
        frame = frame[frame["Customer Segment"] == segment]
    if status:
        frame = frame[frame["status"] == status]
    if start:
        frame = frame[frame["order_date"] >= pd.Timestamp(start)]
    if end:
        frame = frame[frame["order_date"] <= pd.Timestamp(end) + pd.Timedelta(days=1)]
    if search:
        needle = search.strip().lower()
        if needle:
            haystack = (
                frame["shipment_id"].astype(str)
                + " "
                + frame["origin"].astype(str)
                + " "
                + frame["destination"].astype(str)
                + " "
                + frame["Shipping Mode"].astype(str)
                + " "
                + frame["status"].astype(str)
                + " "
                + frame["departments"].astype(str)
            ).str.lower()
            frame = frame[haystack.str.contains(needle, regex=False, na=False)]
    return frame


def window_orders(orders: pd.DataFrame, days: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    as_of = orders["order_date"].max()
    current_start = as_of - pd.Timedelta(days=days)
    previous_start = current_start - pd.Timedelta(days=days)
    current = orders[orders["order_date"] > current_start]
    previous = orders[(orders["order_date"] > previous_start) & (orders["order_date"] <= current_start)]
    return current, previous


def kpis(orders: pd.DataFrame, days: int = 30) -> dict:
    current, previous = window_orders(orders, days)
    delivered = current[~current["is_canceled"]]

    on_time_rate = float(delivered["is_on_time"].mean() * 100) if len(delivered) else 0.0
    prev_delivered = previous[~previous["is_canceled"]]
    prev_on_time = float(prev_delivered["is_on_time"].mean() * 100) if len(prev_delivered) else 0.0

    return {
        "window_days": days,
        "active_shipments": {
            "value": int(current["is_open"].sum()),
            "change_pct": pct_change(int(current["is_open"].sum()), int(previous["is_open"].sum())),
        },
        "on_time_rate": {
            "value": round(on_time_rate, 1),
            "change_pp": round(on_time_rate - prev_on_time, 1),
        },
        "order_value": {
            "value": round(float(current["sales"].sum()), 2),
            "change_pct": pct_change(float(current["sales"].sum()), float(previous["sales"].sum())),
        },
        "late_risk_orders": {
            "value": int(current["late_risk"].sum()),
            "change_pct": pct_change(int(current["late_risk"].sum()), int(previous["late_risk"].sum())),
        },
        "orders": int(len(current)),
        "revenue": round(float(current["sales"].sum()), 2),
        "profit": round(float(current["profit"].sum()), 2),
        "avg_order_value": round(float(current["sales"].mean()), 2) if len(current) else 0.0,
        "avg_transit_days": round(float(delivered["real_days"].mean()), 2) if len(delivered) else 0.0,
        "late_orders": int(current["is_late"].sum()),
        "canceled_orders": int(current["is_canceled"].sum()),
    }


def activity_series(orders: pd.DataFrame, granularity: str = "day", days: int | None = None) -> dict:
    frame = orders
    if days:
        cutoff = orders["order_date"].max() - pd.Timedelta(days=days)
        frame = orders[orders["order_date"] > cutoff]
    if frame.empty:
        return {"granularity": granularity, "points": []}

    freq = {"day": "D", "week": "W-MON", "month": "MS"}.get(granularity, "D")
    grouped = (
        frame.set_index("order_date")
        .resample(freq)
        .agg(orders=("order_id", "count"), sales=("sales", "sum"), late=("is_late", "sum"))
        .reset_index()
    )
    points = [
        {
            "date": row.order_date.strftime("%Y-%m-%d"),
            "orders": int(row.orders),
            "sales": round(float(row.sales), 2),
            "late": int(row.late),
        }
        for row in grouped.itertuples()
    ]
    return {"granularity": granularity, "points": points}


def mode_split(orders: pd.DataFrame) -> list[dict]:
    if orders.empty:
        return []
    counts = orders["Shipping Mode"].value_counts()
    total = int(counts.sum())
    return [
        {"mode": str(mode), "orders": int(count), "share": round(count / total * 100, 1)}
        for mode, count in counts.items()
    ]


def region_stats(orders: pd.DataFrame) -> list[dict]:
    if orders.empty:
        return []
    grouped = orders.groupby("Order Region").agg(
        orders=("order_id", "count"),
        sales=("sales", "sum"),
        profit=("profit", "sum"),
        on_time=("is_on_time", "mean"),
        late=("is_late", "mean"),
        transit=("real_days", "mean"),
    )
    grouped = grouped.sort_values("orders", ascending=False)
    return [
        {
            "region": str(region),
            "orders": int(row.orders),
            "sales": round(float(row.sales), 2),
            "profit": round(float(row.profit), 2),
            "on_time_rate": round(float(row.on_time) * 100, 1),
            "late_rate": round(float(row.late) * 100, 1),
            "avg_transit_days": round(float(row.transit), 2),
        }
        for region, row in grouped.iterrows()
    ]


def category_stats(data: SupplyChainData, orders: pd.DataFrame) -> list[dict]:
    if orders.empty:
        return []
    scoped = data.items[data.items["Order Id"].isin(orders["Order Id"])]
    if scoped.empty:
        return []
    grouped = scoped.groupby("Department Name").agg(
        orders=("Order Id", "nunique"),
        sales=("sales", "sum"),
        profit=("profit", "sum"),
        on_time=("is_on_time", "mean"),
    )
    grouped = grouped.sort_values("sales", ascending=False).head(12)
    return [
        {
            "department": str(department),
            "orders": int(row.orders),
            "sales": round(float(row.sales), 2),
            "profit": round(float(row.profit), 2),
            "margin_pct": round(float(row.profit / row.sales * 100), 1) if row.sales else 0.0,
            "on_time_rate": round(float(row.on_time) * 100, 1),
        }
        for department, row in grouped.iterrows()
    ]
