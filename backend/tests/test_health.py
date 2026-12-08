def test_health_check_endpoint(client):
    """
    Test that the GET /api/health endpoint returns 200 OK and expected JSON structure.
    """
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.is_json

    data = response.get_json()
    assert data["status"] == "healthy"
    assert data["service"] == "Clinical Documentation & ICD-10 Coding Assistant"
    assert "timestamp" in data
    assert "environment" in data
    assert "version" in data
