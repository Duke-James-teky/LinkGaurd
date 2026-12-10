"""Readiness endpoint safety tests."""

def test_readiness_does_not_expose_database_connection_errors(client, monkeypatch):
    import app.main as main

    def unavailable_session():
        raise RuntimeError("postgresql://private-user:private-password@db.internal/private-db")

    monkeypatch.setattr(main, "SessionLocal", unavailable_session)
    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json()["status"] == "degraded"
    assert response.json()["detail"] == "database_unavailable"
    assert "private-password" not in response.text
    assert "db.internal" not in response.text
