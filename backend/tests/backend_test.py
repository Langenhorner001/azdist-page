"""
Backend API tests for AZ Distribution
Covers: health, products (list+filter), contact, admin (login+stats+products CRUD)
"""
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://azdist-preview.preview.emergentagent.com").rstrip("/")
ADMIN_PASSWORD = "azdist2026"
EXPECTED_CATEGORIES = {"chocolates", "confectionery", "lava-shak", "juices"}


@pytest.fixture(scope="session")
def api_client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


@pytest.fixture(scope="session")
def admin_token(api_client):
    r = api_client.post(f"{BASE_URL}/api/admin/login", json={"password": ADMIN_PASSWORD})
    if r.status_code != 200:
        pytest.skip(f"Admin login failed: {r.status_code} {r.text}")
    return r.json().get("token")


# ── Health ──
class TestHealth:
    def test_health_ok(self, api_client):
        r = api_client.get(f"{BASE_URL}/api/health")
        assert r.status_code == 200
        data = r.json()
        assert data.get("status") == "ok"
        assert "service" in data


# ── Products ──
class TestProducts:
    def test_get_all_products(self, api_client):
        r = api_client.get(f"{BASE_URL}/api/products")
        assert r.status_code == 200
        products = r.json()
        assert isinstance(products, list)
        assert len(products) == 20, f"Expected 20 products, got {len(products)}"
        cats = {p["category"] for p in products}
        assert cats == EXPECTED_CATEGORIES, f"Categories mismatch: {cats}"
        # ensure required fields
        sample = products[0]
        for f in ("id", "product_name", "category", "image_url", "description", "stock_status"):
            assert f in sample

    def test_filter_chocolates(self, api_client):
        r = api_client.get(f"{BASE_URL}/api/products", params={"category": "chocolates"})
        assert r.status_code == 200
        prods = r.json()
        assert len(prods) > 0
        assert all(p["category"] == "chocolates" for p in prods)

    def test_filter_juices(self, api_client):
        r = api_client.get(f"{BASE_URL}/api/products", params={"category": "juices"})
        assert r.status_code == 200
        prods = r.json()
        assert len(prods) > 0
        assert all(p["category"] == "juices" for p in prods)

    def test_filter_all_returns_all(self, api_client):
        r = api_client.get(f"{BASE_URL}/api/products", params={"category": "all"})
        assert r.status_code == 200
        assert len(r.json()) == 20


# ── Contact ──
class TestContact:
    def test_submit_contact(self, api_client):
        payload = {
            "full_name": "TEST_Ali Khan",
            "business_name": "TEST_Khan Mart",
            "phone": "+92-300-1234567",
            "email": "test_ali@example.com",
            "message": "Wholesale inquiry test",
        }
        r = api_client.post(f"{BASE_URL}/api/contact", json=payload)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "id" in data and isinstance(data["id"], str) and len(data["id"]) > 0
        assert data["full_name"] == payload["full_name"]
        assert data["business_name"] == payload["business_name"]
        assert data["phone"] == payload["phone"]
        assert "timestamp" in data and data["timestamp"]

    def test_submit_contact_minimal(self, api_client):
        # email/message optional
        payload = {"full_name": "TEST_Min User", "business_name": "TEST_Min Biz", "phone": "+92-318-0000000"}
        r = api_client.post(f"{BASE_URL}/api/contact", json=payload)
        assert r.status_code == 200, r.text
        assert r.json()["full_name"] == "TEST_Min User"

    def test_submit_contact_missing_required(self, api_client):
        r = api_client.post(f"{BASE_URL}/api/contact", json={"full_name": "x"})
        assert r.status_code == 422


# ── Admin ──
class TestAdmin:
    def test_login_success(self, api_client):
        r = api_client.post(f"{BASE_URL}/api/admin/login", json={"password": ADMIN_PASSWORD})
        assert r.status_code == 200
        d = r.json()
        assert "token" in d and isinstance(d["token"], str) and len(d["token"]) > 20

    def test_login_wrong_password(self, api_client):
        r = api_client.post(f"{BASE_URL}/api/admin/login", json={"password": "wrong"})
        assert r.status_code == 401

    def test_stats_no_token(self, api_client):
        r = requests.get(f"{BASE_URL}/api/admin/stats")
        assert r.status_code == 401

    def test_stats_invalid_token(self, api_client):
        r = requests.get(f"{BASE_URL}/api/admin/stats", headers={"Authorization": "Bearer not-a-real-token"})
        assert r.status_code == 401

    def test_stats_valid_token(self, api_client, admin_token):
        r = requests.get(f"{BASE_URL}/api/admin/stats", headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200, r.text
        data = r.json()
        assert "products_count" in data and data["products_count"] >= 20
        assert "inquiries_count" in data and isinstance(data["inquiries_count"], int)
        assert "recent_inquiries" in data and isinstance(data["recent_inquiries"], list)

    def test_admin_products_list(self, api_client, admin_token):
        r = requests.get(f"{BASE_URL}/api/admin/products", headers={"Authorization": f"Bearer {admin_token}"})
        assert r.status_code == 200
        assert len(r.json()) >= 20

    def test_admin_product_crud(self, api_client, admin_token):
        h = {"Authorization": f"Bearer {admin_token}", "Content-Type": "application/json"}
        new_prod = {
            "product_name": "TEST_Temp Product",
            "category": "chocolates",
            "description": "TEST product",
            "price": "Contact for pricing",
            "image_url": "https://example.com/x.jpg",
            "stock_status": "Available",
        }
        # create
        r = requests.post(f"{BASE_URL}/api/admin/products", json=new_prod, headers=h)
        assert r.status_code == 200, r.text
        created = r.json()
        pid = created["id"]
        assert created["product_name"] == "TEST_Temp Product"

        # update
        upd = {**new_prod, "product_name": "TEST_Temp Product Updated"}
        r = requests.put(f"{BASE_URL}/api/admin/products/{pid}", json=upd, headers=h)
        assert r.status_code == 200
        assert r.json()["product_name"] == "TEST_Temp Product Updated"

        # delete
        r = requests.delete(f"{BASE_URL}/api/admin/products/{pid}", headers=h)
        assert r.status_code == 200

        # delete again -> 404
        r = requests.delete(f"{BASE_URL}/api/admin/products/{pid}", headers=h)
        assert r.status_code == 404
