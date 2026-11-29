from __future__ import annotations

from pydantic import BaseModel


class KpiValue(BaseModel):
    value: float
    change_pct: float | None = None
    change_pp: float | None = None


class KpiSet(BaseModel):
    window_days: int
    active_shipments: KpiValue
    on_time_rate: KpiValue
    order_value: KpiValue
    late_risk_orders: KpiValue
    orders: int
    revenue: float
    profit: float
    avg_order_value: float
    avg_transit_days: float
    late_orders: int
    canceled_orders: int


class ActivityPoint(BaseModel):
    date: str
    orders: int
    sales: float
    late: int


class ActivitySeries(BaseModel):
    granularity: str
    points: list[ActivityPoint]


class ModeShare(BaseModel):
    mode: str
    orders: int
    share: float


class ShipmentRow(BaseModel):
    shipment_id: str
    order_id: int
    origin: str
    destination: str
    mode: str
    status: str
    order_status: str
    delivery_status: str
    eta_days: int
    progress_pct: int
    delay_days: int
    sales: float
    profit: float
    quantity: int
    items: int
    late_risk: bool
    market: str
    region: str
    segment: str
    departments: str
    order_date: str
    shipping_date: str | None = None


class ShipmentLineItem(BaseModel):
    product: str
    department: str
    category: str
    quantity: int
    sales: float
    profit: float
    discount_pct: float


class ShipmentDetail(ShipmentRow):
    customer_segment: str
    payment_type: str
    line_items: list[ShipmentLineItem]


class ShipmentPage(BaseModel):
    total: int
    page: int
    page_size: int
    pages: int
    kpis: dict
    items: list[ShipmentRow]


class InventoryItem(BaseModel):
    sku: str
    name: str
    department: str
    category: str
    hub: str
    units_sold: int
    orders: int
    revenue: float
    profit: float
    margin_pct: float
    avg_discount_pct: float
    status: str


class InventoryPage(BaseModel):
    total: int
    page: int
    page_size: int
    pages: int
    kpis: dict
    items: list[InventoryItem]


class SupplierItem(BaseModel):
    supplier: str
    region: str
    reliability: float
    lead_time_days: float
    open_orders: int
    orders: int
    units: int
    sales: float
    profit: float
    late_rate: float
    status: str


class SupplierPage(BaseModel):
    total: int
    kpis: dict
    items: list[SupplierItem]


class RegionStat(BaseModel):
    region: str
    orders: int
    sales: float
    profit: float
    on_time_rate: float
    late_rate: float
    avg_transit_days: float


class DepartmentStat(BaseModel):
    department: str
    orders: int
    sales: float
    profit: float
    margin_pct: float
    on_time_rate: float


class OverviewResponse(BaseModel):
    as_of: str
    kpis: KpiSet
    activity: ActivitySeries
    mode_split: list[ModeShare]
    recent_shipments: list[ShipmentRow]


class AnalyticsResponse(BaseModel):
    as_of: str
    kpis: KpiSet
    activity: ActivitySeries
    mode_split: list[ModeShare]
    regions: list[RegionStat]
    departments: list[DepartmentStat]
    delivery_status: list[dict]
    order_status: list[dict]


class DatasetInfo(BaseModel):
    rows: int
    orders: int
    products: int
    customers: int
    date_min: str
    date_max: str
    source: str


class MetaResponse(BaseModel):
    dataset: DatasetInfo
    filters: dict
    notes: dict
