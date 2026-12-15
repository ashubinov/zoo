import httpx


def test_p02():
    with httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False) as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json() == {"database": "zoo_test"}
        page = client.get("/")
        assert page.status_code == 200
        assert "/assets/" in page.text
