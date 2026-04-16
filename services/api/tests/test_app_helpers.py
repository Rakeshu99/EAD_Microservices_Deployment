from app import fallback_insight, normalise_ingredients


def test_normalise_ingredients_removes_blanks_and_trims():
    assert normalise_ingredients([" tomato ", "", " basil"]) == ["tomato", "basil"]


def test_fallback_insight_is_explicit_about_dependency_failure():
    insight = fallback_insight({"cost_band": "low"})

    assert insight["sustainability_score"] == 50
    assert "insight-offline" in insight["badges"]
