import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"

def test_sample_queries_endpoint():
    response = client.get("/api/sample-queries")
    assert response.status_code == 200
    data = response.json()
    assert "pipeline" in data
    assert "revenue" in data
    assert "operations" in data

def test_chat_pipeline_query():
    response = client.post("/api/chat", json={
        "message": "How is our pipeline looking this quarter?"
    })
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "pipeline" in data["answer"].lower()
    assert data["sources"]["deals_used"] > 0

def test_chat_revenue_query():
    response = client.post("/api/chat", json={
        "message": "How much revenue have we generated?"
    })
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert len(data["insights"]) > 0

def test_chat_delays_query():
    response = client.post("/api/chat", json={
        "message": "Are there delayed work orders?"
    })
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data

def test_leadership_update_endpoint():
    response = client.get("/api/leadership-update")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert "headline" in data["summary"]
    assert len(data["summary"]["key_insights"]) >= 3

def test_data_status_endpoint():
    response = client.get("/api/data-status")
    assert response.status_code == 200
    data = response.json()
    assert data["deals_count"] > 0
    assert data["work_orders_count"] > 0
    assert "data_quality_report" in data
