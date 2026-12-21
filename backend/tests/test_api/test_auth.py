"""
Tests for authentication, access control, error handling, and CORS.
"""

import pytest

from app.config import settings
from tests.conftest import TEST_ADMIN_KEY


ADMIN_ENDPOINTS = [
    ("get", "/api/v1/api-keys/"),
    ("post", "/api/v1/api-keys/"),
    ("get", "/api/v1/api-keys/1"),
    ("delete", "/api/v1/api-keys/1"),
    ("get", "/api/v1/events/"),
    ("get", "/api/v1/events/1"),
    ("get", "/api/v1/sessions/"),
    ("get", "/api/v1/sessions/some-session-id"),
    ("get", "/api/v1/sessions/active/count"),
    ("get", "/api/v1/users/"),
    ("post", "/api/v1/users/"),
    ("get", "/api/v1/users/some-user-id"),
    ("get", "/api/v1/analytics/overview"),
    ("get", "/api/v1/analytics/events"),
    ("get", "/api/v1/analytics/sessions"),
    ("get", "/api/v1/analytics/events/by-type"),
    ("get", "/api/v1/analytics/events/timeline"),
    ("get", "/api/v1/analytics/pages/top"),
    ("get", "/api/v1/analytics/traffic/device"),
    ("get", "/api/v1/analytics/traffic/browser"),
    ("get", "/api/v1/analytics/traffic/location"),
    ("get", "/api/v1/analytics/sessions/bounce-rate"),
    ("get", "/api/v1/analytics/traffic/channel"),
    ("get", "/api/v1/analytics/pages/analytics"),
    ("get", "/api/v1/analytics/pages/entry"),
    ("get", "/api/v1/analytics/pages/exit"),
]

WRITE_ENDPOINTS = [
    ("post", "/api/v1/events/"),
    ("post", "/api/v1/sessions/"),
    ("post", "/api/v1/ingest/events"),
    ("put", "/api/v1/sessions/some-session-id/end"),
]


def _call(client, method, path, **kwargs):
    """Send a request to the given endpoint."""

    if method in ("post", "put"):
        kwargs.setdefault("json", {})
    return getattr(client, method)(path, **kwargs)


@pytest.fixture
def write_key_only(client):
    """Create a client with only the tracker API key."""

    del client.headers["Authorization"]
    return client


@pytest.fixture
def no_credentials(client):
    """Create a client without any API keys."""

    del client.headers["Authorization"]
    del client.headers["X-API-Key"]
    return client


# Admin endpoints

@pytest.mark.parametrize("method,path", ADMIN_ENDPOINTS)
def test_admin_endpoint_rejects_no_credentials(no_credentials, method, path):
    response = _call(no_credentials, method, path)
    assert response.status_code == 401
    assert response.headers.get("www-authenticate") == "Bearer"


@pytest.mark.parametrize("method,path", ADMIN_ENDPOINTS)
def test_admin_endpoint_rejects_tracker_write_key(write_key_only, method, path):
    """Check that the tracker key cannot access admin endpoints."""

    assert _call(write_key_only, method, path).status_code == 401


@pytest.mark.parametrize("method,path", ADMIN_ENDPOINTS)
def test_admin_endpoint_rejects_wrong_admin_key(write_key_only, method, path):
    response = _call(write_key_only, method, path, headers={"Authorization": "Bearer wrong-key"})
    assert response.status_code == 401


def test_admin_endpoint_rejects_write_key_sent_as_bearer(write_key_only):
    response = write_key_only.get(
        "/api/v1/analytics/overview", headers={"Authorization": "Bearer test-api-key-123"}
    )
    assert response.status_code == 401


def test_admin_key_grants_access(client):
    assert client.get("/api/v1/analytics/overview").status_code == 200
    assert client.get("/api/v1/api-keys/").status_code == 200


@pytest.mark.parametrize("configured", ["", "too-short"])
def test_admin_fails_closed_when_not_configured(client, monkeypatch, configured):
    """Check that admin access is blocked when the admin key is missing or too short."""

    monkeypatch.setattr(settings, "ADMIN_API_KEY", configured)
    response = client.get(
        "/api/v1/analytics/overview", headers={"Authorization": f"Bearer {configured}"}
    )
    assert response.status_code == 503


# Write-key endpoints

@pytest.mark.parametrize("method,path", WRITE_ENDPOINTS)
def test_write_endpoint_rejects_missing_key(no_credentials, method, path):
    assert _call(no_credentials, method, path).status_code == 401


@pytest.mark.parametrize("method,path", WRITE_ENDPOINTS)
def test_write_endpoint_rejects_invalid_key(no_credentials, method, path):
    response = _call(no_credentials, method, path, headers={"X-API-Key": "not-a-real-key"})
    assert response.status_code == 401


def test_write_key_still_works_for_tracker(write_key_only, sample_user_data, sample_session_data):
    """Check that the tracker can still create sessions and send events."""

    response = write_key_only.post("/api/v1/sessions/", json=sample_session_data)
    assert response.status_code == 201

    envelope = {
        "schema_version": "1",
        "events": [{
            "event_id": "evt-auth-1",
            "event_type": "pageview",
            "session_id": sample_session_data["session_id"],
            "url": "https://example.com/",
            "user_agent": "Mozilla/5.0",
        }],
    }
    response = write_key_only.post("/api/v1/ingest/events", json=envelope)
    assert response.status_code == 202
    assert response.json()["loaded"] == 1


def test_revoked_key_is_rejected(client):
    """Check that a revoked API key can no longer be used."""

    created = client.post("/api/v1/api-keys/", json={"name": "site"}).json()
    new_key = created["key"]

    session = {"session_id": "sess-revoke-test", "started_at": "2026-01-01T00:00:00Z"}
    assert client.post("/api/v1/sessions/", json=session, headers={"X-API-Key": new_key}).status_code == 201

    assert client.delete(f"/api/v1/api-keys/{created['id']}").status_code == 204

    session["session_id"] = "sess-revoke-test-2"
    response = client.post("/api/v1/sessions/", json=session, headers={"X-API-Key": new_key})
    assert response.status_code == 403


def test_end_session_missing_returns_404_not_500(client):
    """Check that a missing session returns 404 instead of 500."""

    response = client.put("/api/v1/sessions/does-not-exist/end")
    assert response.status_code == 404


# Error handling

def test_500_does_not_leak_exception_details(client, monkeypatch):
    from app.services.analytics_service import AnalyticsService

    def boom(*args, **kwargs):
        raise RuntimeError('relation "users" password=hunter2 does not exist')

    monkeypatch.setattr(AnalyticsService, "get_overview_stats", boom)
    response = client.get("/api/v1/analytics/overview")
    assert response.status_code == 500
    assert "hunter2" not in response.text
    assert "relation" not in response.text


def test_session_500_does_not_leak_traceback(client, monkeypatch):
    from app.services.session_service import SessionService

    def boom(*args, **kwargs):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(SessionService, "create_session", boom)
    response = client.post("/api/v1/sessions/", json={"session_id": "sess-leak-test"})
    assert response.status_code == 500
    assert "secret internal detail" not in response.text
    assert "Traceback" not in response.text


# CORS

def test_cors_never_allows_credentials(client):
    """Check that CORS does not allow browser credentials."""

    response = client.options(
        "/api/v1/ingest/events",
        headers={
            "Origin": "https://some-customer-site.com",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-api-key",
        },
    )
    assert response.status_code == 200
    assert "access-control-allow-credentials" not in response.headers
    assert response.headers["access-control-allow-origin"] == "*"
