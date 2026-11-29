from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from app.config import DATASET_ENCODING, DATASET_PATH

ON_TIME_STATUSES = ("Shipping on time", "Advance shipping")
LATE_STATUS = "Late delivery"
CANCELED_STATUS = "Shipping canceled"
OPEN_ORDER_STATUSES = (
    "PENDING",
    "PENDING_PAYMENT",
    "PROCESSING",
    "ON_HOLD",
    "PAYMENT_REVIEW",
    "SUSPECTED_FRAUD",
)

TEXT_COLUMNS = (
    "Type",
    "Delivery Status",
    "Category Name",
    "Customer City",
    "Customer Country",
    "Customer Segment",
    "Department Name",
    "Market",
    "Order City",
    "Order Country",
    "Order Region",
    "Order State",
    "Order Status",
    "Product Name",
    "Shipping Mode",
)

USECOLS = (
    "Type",
    "Days for shipping (real)",
    "Days for shipment (scheduled)",
    "Delivery Status",
    "Late_delivery_risk",
    "Category Name",
    "Customer City",
    "Customer Country",
    "Customer Segment",
    "Customer Id",
    "Department Name",
    "Market",
    "Order City",
    "Order Country",
    "order date (DateOrders)",
    "Order Id",
    "Order Item Discount Rate",
    "Order Item Id",
    "Order Item Quantity",
    "Sales",
    "Order Profit Per Order",
    "Order Region",
    "Order State",
    "Order Status",
    "Product Card Id",
    "Product Name",
    "shipping date (DateOrders)",
    "Shipping Mode",
)


class DatasetUnavailableError(RuntimeError):
    pass


@dataclass(frozen=True)
class SupplyChainData:
    items: pd.DataFrame
    orders: pd.DataFrame
    as_of: pd.Timestamp

    @property
    def date_min(self) -> pd.Timestamp:
        return self.orders["order_date"].min()

    @property
    def date_max(self) -> pd.Timestamp:
        return self.orders["order_date"].max()


def _read_csv(path) -> pd.DataFrame:
    if not path.exists():
        raise DatasetUnavailableError(f"Dataset not found at {path}")
    return pd.read_csv(
        path,
        encoding=DATASET_ENCODING,
        usecols=list(USECOLS),
        low_memory=False,
    )


def _normalize_items(raw: pd.DataFrame) -> pd.DataFrame:
    items = raw.copy()
    for column in TEXT_COLUMNS:
        items[column] = items[column].astype("string").str.strip()

    items["order_date"] = pd.to_datetime(items["order date (DateOrders)"], errors="coerce")
    items["shipping_date"] = pd.to_datetime(items["shipping date (DateOrders)"], errors="coerce")
    items["real_days"] = pd.to_numeric(items["Days for shipping (real)"], errors="coerce").fillna(0).astype(int)
    items["scheduled_days"] = pd.to_numeric(items["Days for shipment (scheduled)"], errors="coerce").fillna(0).astype(int)
    items["sales"] = pd.to_numeric(items["Sales"], errors="coerce").fillna(0.0)
    items["profit"] = pd.to_numeric(items["Order Profit Per Order"], errors="coerce").fillna(0.0)
    items["quantity"] = pd.to_numeric(items["Order Item Quantity"], errors="coerce").fillna(0).astype(int)
    items["discount_rate"] = pd.to_numeric(items["Order Item Discount Rate"], errors="coerce").fillna(0.0)
    items["late_risk"] = pd.to_numeric(items["Late_delivery_risk"], errors="coerce").fillna(0).astype(int).astype(bool)

    items["is_on_time"] = items["Delivery Status"].isin(ON_TIME_STATUSES)
    items["is_late"] = items["Delivery Status"].eq(LATE_STATUS)
    items["is_canceled"] = items["Delivery Status"].eq(CANCELED_STATUS)
    items["is_open"] = items["Order Status"].isin(OPEN_ORDER_STATUSES)
    return items


def _build_orders(items: pd.DataFrame) -> pd.DataFrame:
    carried = (
        "Shipping Mode",
        "Market",
        "Order Region",
        "Order State",
        "Order City",
        "Order Country",
        "Customer City",
        "Customer Country",
        "Customer Segment",
        "Customer Id",
        "Order Status",
        "Delivery Status",
        "Type",
        "real_days",
        "scheduled_days",
        "late_risk",
        "is_on_time",
        "is_late",
        "is_canceled",
        "is_open",
    )

    grouped = items.groupby("Order Id", sort=False)
    orders = grouped.agg(
        order_date=("order_date", "min"),
        shipping_date=("shipping_date", "max"),
        sales=("sales", "sum"),
        profit=("profit", "sum"),
        quantity=("quantity", "sum"),
        items=("Order Item Id", "count"),
        discount_rate=("discount_rate", "mean"),
        **{column: (column, "first") for column in carried},
    )

    labels = items[["Order Id", "Department Name", "Category Name"]].drop_duplicates()
    orders["departments"] = labels.groupby("Order Id", sort=False)["Department Name"].agg(",".join)
    orders["categories"] = labels.groupby("Order Id", sort=False)["Category Name"].agg(",".join)

    orders = orders.reset_index()
    orders["order_id"] = orders["Order Id"].astype(int)
    orders["shipment_id"] = "SHIP-" + orders["order_id"].astype(str)
    orders["origin"] = orders["Order City"].fillna("Unknown") + ", " + orders["Order Country"].fillna("Unknown")
    orders["destination"] = orders["Customer City"].fillna("Unknown") + ", " + orders["Customer Country"].fillna("Unknown")

    as_of = orders["order_date"].max()
    scheduled = orders["scheduled_days"].clip(lower=1)
    elapsed = (as_of - orders["order_date"]).dt.days.clip(lower=0)
    open_progress = (elapsed / scheduled * 100).clip(0, 95)
    done_progress = (orders["real_days"] / scheduled * 100).clip(0, 100)
    orders["progress_pct"] = np.where(orders["is_open"], open_progress, done_progress).round().astype(int)
    orders["eta_days"] = np.where(
        orders["is_open"],
        (scheduled - elapsed).clip(lower=0),
        (scheduled - orders["real_days"]).clip(lower=0),
    ).astype(int)
    orders["delay_days"] = (orders["real_days"] - orders["scheduled_days"]).clip(lower=0).astype(int)
    orders["status"] = np.select(
        [orders["is_open"], orders["is_late"], orders["is_canceled"]],
        ["In transit", "Delayed", "Canceled"],
        default="On schedule",
    )

    return orders.sort_values("order_date", ascending=False).reset_index(drop=True)


_DATASET_CACHE: dict[str, tuple[tuple[str, int, int] | None, SupplyChainData]] = {}


def _dataset_signature(path) -> tuple[str, int, int] | None:
    try:
        stat = path.stat()
    except OSError:
        return None
    return (str(path), int(stat.st_mtime_ns), int(stat.st_size))


def get_dataset() -> SupplyChainData:
    signature = _dataset_signature(DATASET_PATH)
    cached = _DATASET_CACHE.get("dataset")
    if cached is not None and cached[0] == signature:
        return cached[1]

    raw = _read_csv(DATASET_PATH)
    items = _normalize_items(raw)
    orders = _build_orders(items)
    data = SupplyChainData(items=items, orders=orders, as_of=orders["order_date"].max())
    _DATASET_CACHE["dataset"] = (signature, data)
    return data
