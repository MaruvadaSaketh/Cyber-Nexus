import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_meta_reports_dataset_shape(client):
    body = client.get("/api/meta").json()
    assert body["dataset"]["rows"] == 180519
    assert body["dataset"]["orders"] == 65752
    assert body["dataset"]["products"] == 118
    assert body["dataset"]["date_min"] == "2015-01-01"
    assert body["dataset"]["date_max"] == "2018-01-31"
    assert "Standard Class" in body["filters"]["shipping_modes"]
    assert len(body["filters"]["markets"]) == 5


def test_overview_returns_kpis_and_activity(client):
    body = client.get("/api/overview").json()
    assert body["kpis"]["orders"] > 0
    assert 0 <= body["kpis"]["on_time_rate"]["value"] <= 100
    assert len(body["activity"]["points"]) > 0
    assert len(body["recent_shipments"]) == 5
    assert body["recent_shipments"][0]["shipment_id"].startswith("SHIP-")


def test_shipments_pagination_and_filters(client):
    first = client.get("/api/shipments", params={"page_size": 5}).json()
    assert first["total"] == 65752
    assert len(first["items"]) == 5
    assert first["pages"] == 65752 // 5 + (1 if 65752 % 5 else 0)

    second = client.get("/api/shipments", params={"page_size": 5, "page": 2}).json()
    assert second["items"][0]["shipment_id"] != first["items"][0]["shipment_id"]

    delayed = client.get("/api/shipments", params={"status": "Delayed", "page_size": 5}).json()
    assert all(item["status"] == "Delayed" for item in delayed["items"])
    assert delayed["total"] == delayed["kpis"]["delayed"]
    assert delayed["total"] < first["kpis"]["delayed"]


def test_shipments_search_matches_route(client):
    body = client.get("/api/shipments", params={"search": "Rotterdam", "page_size": 5}).json()
    assert body["total"] > 0
    assert all(
        "rotterdam" in (item["origin"] + item["destination"]).lower() for item in body["items"]
    )


def test_shipment_detail_has_line_items(client):
    listing = client.get("/api/shipments", params={"page_size": 1}).json()
    shipment_id = listing["items"][0]["shipment_id"]
    detail = client.get(f"/api/shipments/{shipment_id}").json()
    assert detail["shipment_id"] == shipment_id
    assert len(detail["line_items"]) == detail["items"]
    assert detail["line_items"][0]["product"]


def test_shipment_detail_unknown_id_is_404(client):
    assert client.get("/api/shipments/SHIP-99999999").status_code == 404
    assert client.get("/api/shipments/not-a-number").status_code == 422


def test_inventory_rollup(client):
    body = client.get("/api/inventory", params={"page_size": 10}).json()
    assert body["total"] == 118
    assert len(body["items"]) == 10
    assert body["kpis"]["tracked_skus"] == 118
    assert body["kpis"]["healthy"] + body["kpis"]["low"] + body["kpis"]["critical"] == 118
    assert body["items"][0]["sku"].startswith("SKU-")


def test_inventory_status_filter(client):
    body = client.get("/api/inventory", params={"status": "Critical", "page_size": 100}).json()
    assert body["total"] > 0
    assert all(item["status"] == "Critical" for item in body["items"])


def test_suppliers_scorecard(client):
    body = client.get("/api/suppliers").json()
    assert body["total"] == 11
    assert body["kpis"]["preferred"] > 0
    assert body["kpis"]["at_risk"] > 0
    assert body["kpis"]["open_orders"] <= 65752
    assert all(0 <= item["reliability"] <= 100 for item in body["items"])


def test_analytics_summary(client):
    body = client.get("/api/analytics/summary").json()
    assert len(body["mode_split"]) == 4
    assert len(body["regions"]) == 23
    assert len(body["departments"]) == 11
    assert sum(item["share"] for item in body["mode_split"]) == pytest.approx(100, abs=0.5)


def test_analytics_timeseries_granularity(client):
    weekly = client.get("/api/analytics/timeseries", params={"granularity": "week"}).json()
    assert weekly["granularity"] == "week"
    assert len(weekly["points"]) < 60


def test_filters_narrow_the_dataset(client):
    scoped = client.get("/api/shipments", params={"market": "Europe", "page_size": 1}).json()
    assert 0 < scoped["total"] < 65752
    assert scoped["items"][0]["market"] == "Europe"


def test_invalid_sort_is_rejected(client):
    assert client.get("/api/shipments", params={"sort": "password"}).status_code == 422
