import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.seed_data import ARCHITECTURES, CRITERIA, PRESETS


@pytest.fixture
def client():
    with TestClient(create_app("sqlite://")) as c:
        yield c


BODY = {
    "title": "University course registration",
    "context": "Traffic spikes heavily on registration day.",
    "options": ["monolithic", "microservices"],
    "weights": {"performance": 5, "scalability": 5, "maintainability": 5, "complexity": 5},
    "overrides": [],
}


def test_seed_data_is_complete():
    crit = {c["key"] for c in CRITERIA}
    for a in ARCHITECTURES:
        assert set(a["ratings"]) == crit, a["key"]
        assert all(1 <= s <= 5 for s, _ in a["ratings"].values())
    for p in PRESETS:
        assert set(p["weights"]) <= crit


def test_library_endpoints(client):
    archs = client.get("/api/architectures").json()
    assert {"monolithic", "microservices", "layered"} <= {a["key"] for a in archs}
    assert len(archs[0]["ratings"]) == len(CRITERIA)
    crit = client.get("/api/criteria").json()
    assert next(c for c in crit if c["key"] == "complexity")["higher_is_better"] is False
    assert len(client.get("/api/presets").json()) == len(PRESETS)


def test_evaluate_preview(client):
    r = client.post("/api/evaluate", json=BODY)
    assert r.status_code == 200
    data = r.json()
    assert data["winner"] in BODY["options"]
    assert len(data["ranking"]) == 2
    assert data["summary"]


def test_scalability_heavy_weights_favor_microservices(client):
    body = {**BODY, "weights": {"scalability": 10, "fault_tolerance": 8, "complexity": 2}}
    assert client.post("/api/evaluate", json=body).json()["winner"] == "microservices"


def test_override_changes_result(client):
    base = client.post("/api/evaluate", json={**BODY, "weights": {"scalability": 1}}).json()
    assert base["winner"] == "microservices"
    body = {
        **BODY,
        "weights": {"scalability": 1},
        "overrides": [{"architecture": "monolithic", "criterion": "scalability", "score": 5}],
    }
    r = client.post("/api/evaluate", json=body).json()
    mono = next(x for x in r["ranking"] if x["key"] == "monolithic")
    assert mono["total"] == 5.0


@pytest.mark.parametrize(
    "patch",
    [
        {"options": ["monolithic"]},
        {"options": ["monolithic", "nope"]},
        {"options": ["monolithic", "monolithic"]},
        {"weights": {"performance": 0}},
        {"weights": {"speed": 3}},
        {"weights": {"performance": 11}},
        {"overrides": [{"architecture": "layered", "criterion": "performance", "score": 3}]},
        {"overrides": [{"architecture": "monolithic", "criterion": "performance", "score": 9}]},
    ],
)
def test_evaluate_rejects_bad_input(client, patch):
    assert client.post("/api/evaluate", json={**BODY, **patch}).status_code == 422


def test_analysis_crud_and_decision(client):
    r = client.post("/api/analyses", json=BODY)
    assert r.status_code == 201
    a = r.json()
    assert a["status"] == "draft" and a["options"] == BODY["options"]

    listing = client.get("/api/analyses").json()
    assert [x["id"] for x in listing] == [a["id"]]

    # Update: add an option and an override (same keys again must not conflict).
    upd = {
        **BODY,
        "options": ["monolithic", "microservices", "modular_monolith"],
        "overrides": [{"architecture": "monolithic", "criterion": "scalability",
                       "score": 3, "rationale": "Read-heavy; caching helps"}],
    }
    r = client.put(f"/api/analyses/{a['id']}", json=upd)
    assert r.status_code == 200, r.text
    assert len(r.json()["options"]) == 3
    assert client.put(f"/api/analyses/{a['id']}", json=upd).status_code == 200

    result = client.get(f"/api/analyses/{a['id']}/result").json()
    assert len(result["ranking"]) == 3

    bad = client.put(f"/api/analyses/{a['id']}/decision", json={"chosen_architecture": "serverless"})
    assert bad.status_code == 422
    r = client.put(
        f"/api/analyses/{a['id']}/decision",
        json={"chosen_architecture": "modular_monolith", "decision_notes": "Small team."},
    )
    assert r.json()["status"] == "decided"

    # Removing the chosen option clears the decision.
    r = client.put(f"/api/analyses/{a['id']}", json=BODY)
    assert r.json()["chosen_architecture"] is None

    assert client.delete(f"/api/analyses/{a['id']}").status_code == 204
    assert client.get(f"/api/analyses/{a['id']}").status_code == 404


def test_adr_export(client):
    a = client.post("/api/analyses", json=BODY).json()
    client.put(
        f"/api/analyses/{a['id']}/decision",
        json={"chosen_architecture": "monolithic", "decision_notes": "Team of three."},
    )
    r = client.get(f"/api/analyses/{a['id']}/adr")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/markdown")
    assert "adr-001-university-course-registration.md" in r.headers["content-disposition"]
    md = r.text
    assert md.startswith(f"# ADR-{a['id']:03d}: University course registration")
    for section in ("## Context", "## Considered options", "## Evaluation", "## Decision", "## Consequences"):
        assert section in md
    assert "**Status:** Accepted" in md
    assert "Team of three." in md
