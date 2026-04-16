from fastapi.testclient import TestClient

from app import app, calculate_sustainability_score, describe_effort


client = TestClient(app)


def test_calculates_higher_score_for_plant_forward_recipe():
    lentils = calculate_sustainability_score(["lentils", "tomato", "spinach"], "low")
    beef = calculate_sustainability_score(["beef", "butter", "cream"], "high")

    assert lentils > beef


def test_effort_bands_are_stable():
    assert describe_effort(15) == "quick"
    assert describe_effort(35) == "weeknight"
    assert describe_effort(75) == "slow-cook"


def test_insight_endpoint_returns_badges():
    response = client.post(
        "/insights",
        json={
            "title": "Lentil Bowl",
            "ingredients": ["lentils", "rice", "spinach"],
            "prep_minutes": 10,
            "cook_minutes": 20,
            "cost_band": "low",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["sustainability_score"] >= 80
    assert "planet-friendly" in body["badges"]
