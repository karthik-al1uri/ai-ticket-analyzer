import pytest

from bedrock import TicketAnalysisError
from main import create_app

RESULT = {"summary": "s", "urgency": "High", "category": "Billing", "sentiment": "Negative",
          "recommended_action": "a"}


@pytest.fixture
def client():
    return create_app(analyzer=lambda t, d: RESULT).test_client()


def test_health(client):
    assert client.get("/health").get_json() == {"status": "ok"}


def test_form_renders_result(client):
    html = client.post("/", data={"title": "t", "description": "d"}).get_data(as_text=True)
    assert "AI Analysis" in html and "High" in html


def test_form_requires_fields(client):
    html = client.post("/", data={"title": " ", "description": ""}).get_data(as_text=True)
    assert "required" in html


def test_api_ok(client):
    assert client.post("/api/analyze", json={"title": "t", "description": "d"}).get_json() == RESULT


def test_api_validation(client):
    assert client.post("/api/analyze", json={"title": "t"}).status_code == 400


def test_api_upstream_error():
    def boom(t, d):
        raise TicketAnalysisError("down")
    c = create_app(analyzer=boom).test_client()
    assert c.post("/api/analyze", json={"title": "t", "description": "d"}).status_code == 502


def test_legacy_endpoint(client):
    assert client.post("/analyze-ticket", json={"title": "t", "description": "d"}).get_json() == RESULT


def test_batch(client):
    body = {"tickets": [{"title": "t", "description": "d"}, {"title": "", "description": "d"}, "junk"]}
    data = client.post("/api/analyze/batch", json=body).get_json()
    assert data["summary"] == {"total": 3, "High": 1, "Medium": 0, "Low": 0, "failed": 2}
    assert data["results"][0] == RESULT and "error" in data["results"][1]


def test_batch_limits(client):
    assert client.post("/api/analyze/batch", json={"tickets": []}).status_code == 400
    too_many = {"tickets": [{"title": "t", "description": "d"}] * 21}
    assert client.post("/api/analyze/batch", json=too_many).status_code == 400
