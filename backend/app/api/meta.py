from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import dataset
from app.config import DATASET_PATH
from app.data.loader import SupplyChainData
from app.schemas import DatasetInfo, MetaResponse

router = APIRouter(prefix="/api/meta", tags=["Metadata"])


def _options(series) -> list[str]:
    return sorted({str(value) for value in series.dropna().unique()})


@router.get("", response_model=MetaResponse)
def get_meta(data: SupplyChainData = Depends(dataset)):
    orders = data.orders
    items = data.items
    return MetaResponse(
        dataset=DatasetInfo(
            rows=int(len(items)),
            orders=int(len(orders)),
            products=int(items["Product Card Id"].nunique()),
            customers=int(items["Customer Id"].nunique()),
            date_min=data.date_min.strftime("%Y-%m-%d"),
            date_max=data.date_max.strftime("%Y-%m-%d"),
            source=DATASET_PATH.name,
        ),
        filters={
            "markets": _options(orders["Market"]),
            "regions": _options(orders["Order Region"]),
            "shipping_modes": _options(orders["Shipping Mode"]),
            "segments": _options(orders["Customer Segment"]),
            "statuses": ["In transit", "Delayed", "On schedule", "Canceled"],
            "departments": _options(items["Department Name"]),
            "categories": _options(items["Category Name"]),
            "order_statuses": _options(orders["Order Status"]),
            "delivery_statuses": _options(orders["Delivery Status"]),
        },
        notes={
            "shipments": "One shipment per Order Id, aggregated from its line items.",
            "suppliers": "The dataset has no supplier table; each Department Name is reported as a supplier group.",
            "inventory": "The dataset has no stock levels; each Product Card Id is reported with units sold, revenue and margin.",
            "progress": "progress_pct is the share of the scheduled transit window consumed.",
            "eta": "eta_days is remaining scheduled days for open orders, or scheduled minus real days for delivered orders.",
            "supplier_status": "Ranked by on-time rate: top third Preferred, bottom third At risk, the rest Monitor.",
            "inventory_status": "Healthy at 12%+ margin, Low at 8-12%, Critical below 8%.",
        },
    )
