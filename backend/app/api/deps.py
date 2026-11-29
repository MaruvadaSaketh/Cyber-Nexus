from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from fastapi import Depends, HTTPException, Query

from app.config import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE
from app.data.aggregates import filter_orders
from app.data.loader import DatasetUnavailableError, SupplyChainData, get_dataset


def dataset() -> SupplyChainData:
    try:
        return get_dataset()
    except DatasetUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@dataclass(frozen=True)
class Filters:
    market: str | None = None
    region: str | None = None
    mode: str | None = None
    segment: str | None = None
    status: str | None = None
    start: str | None = None
    end: str | None = None
    search: str | None = None
    days: int = 30


def filters(
    market: str | None = Query(default=None),
    region: str | None = Query(default=None),
    mode: str | None = Query(default=None),
    segment: str | None = Query(default=None),
    status: str | None = Query(default=None),
    start: str | None = Query(default=None, description="ISO date, inclusive"),
    end: str | None = Query(default=None, description="ISO date, inclusive"),
    search: str | None = Query(default=None),
    days: int = Query(default=30, ge=1, le=1095),
) -> Filters:
    return Filters(
        market=market,
        region=region,
        mode=mode,
        segment=segment,
        status=status,
        start=start,
        end=end,
        search=search,
        days=days,
    )


def scoped_orders(data: SupplyChainData, active: Filters) -> pd.DataFrame:
    return filter_orders(
        data.orders,
        market=active.market,
        region=active.region,
        mode=active.mode,
        segment=active.segment,
        status=active.status,
        start=active.start,
        end=active.end,
        search=active.search,
    )


def paginate(frame: pd.DataFrame, page: int, page_size: int) -> tuple[pd.DataFrame, int, int]:
    total = int(len(frame))
    pages = max(1, -(-total // page_size))
    if page > pages:
        page = pages
    start = (page - 1) * page_size
    return frame.iloc[start : start + page_size], total, pages


def page_params(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
) -> tuple[int, int]:
    return page, page_size


DatasetDep = Depends(dataset)
FiltersDep = Depends(filters)
PageDep = Depends(page_params)
