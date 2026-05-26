"""
Tests for the POST /api/orders endpoint used by the Restocking tab.
"""
from datetime import datetime


def _rest_payload(quantity=150, unit_price=24.99):
    return {
        "customer": "Internal — Restocking",
        "items": [
            {
                "sku": "WDG-001",
                "name": "Industrial Widget Type A",
                "quantity": quantity,
                "unit_price": unit_price,
            }
        ],
        "status": "Processing",
        "warehouse": None,
        "category": None,
        "order_number_prefix": "REST",
        "lead_time_days": 14,
    }


class TestCreateOrderEndpoint:
    """Test suite for the POST /api/orders endpoint."""

    def test_create_rest_order_returns_201(self, client):
        """Test that a valid REST- order is created with status 201."""
        payload = _rest_payload(quantity=150, unit_price=24.99)
        response = client.post("/api/orders", json=payload)
        assert response.status_code == 201

        data = response.json()
        assert data["order_number"].startswith("REST-")
        assert data["customer"] == "Internal — Restocking"
        assert data["status"] == "Processing"
        # total_value should equal quantity * unit_price (rounded to 2dp)
        assert abs(data["total_value"] - round(150 * 24.99, 2)) < 0.01

    def test_created_order_appears_in_get_orders(self, client):
        """Test that a newly-created order shows up in GET /api/orders."""
        created = client.post("/api/orders", json=_rest_payload()).json()
        all_orders = client.get("/api/orders").json()
        assert any(o["order_number"] == created["order_number"] for o in all_orders)

    def test_create_order_rejects_empty_items(self, client):
        """Test that POST with empty items returns 400."""
        payload = _rest_payload()
        payload["items"] = []
        response = client.post("/api/orders", json=payload)
        assert response.status_code == 400

        data = response.json()
        assert "detail" in data
        assert "at least one item" in data["detail"].lower()

    def test_lead_time_default_is_14_days(self, client):
        """Test that expected_delivery defaults to 14 days after order_date."""
        payload = _rest_payload()
        payload.pop("lead_time_days")
        created = client.post("/api/orders", json=payload).json()

        start = datetime.fromisoformat(created["order_date"])
        end = datetime.fromisoformat(created["expected_delivery"])
        delta_days = round((end - start).total_seconds() / 86400)
        assert delta_days == 14

    def test_sequential_order_numbers(self, client):
        """Test that successive REST orders get monotonically increasing numbers."""
        first = client.post("/api/orders", json=_rest_payload()).json()
        second = client.post("/api/orders", json=_rest_payload()).json()
        # Both should share the REST-YYYY- prefix; suffix should increase.
        first_seq = int(first["order_number"].rsplit("-", 1)[-1])
        second_seq = int(second["order_number"].rsplit("-", 1)[-1])
        assert second_seq > first_seq

    def test_create_order_with_multiple_items(self, client):
        """Test that total_value sums correctly across multiple items."""
        payload = _rest_payload()
        payload["items"] = [
            {"sku": "WDG-001", "name": "Widget A", "quantity": 10, "unit_price": 5.0},
            {"sku": "WDG-002", "name": "Widget B", "quantity": 4, "unit_price": 12.5},
        ]
        created = client.post("/api/orders", json=payload).json()
        # 10*5 + 4*12.5 = 50 + 50 = 100
        assert abs(created["total_value"] - 100.0) < 0.01
        assert len(created["items"]) == 2

    def test_rest_orders_count_toward_processing_in_dashboard(self, client):
        """Test that submitted REST orders are reflected in dashboard pending_orders."""
        before = client.get("/api/dashboard/summary").json()["pending_orders"]
        client.post("/api/orders", json=_rest_payload())
        after = client.get("/api/dashboard/summary").json()["pending_orders"]
        assert after == before + 1
