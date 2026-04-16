import os
import time
from typing import List

from fastapi import FastAPI
from pydantic import BaseModel, Field


APP_VERSION = os.getenv("APP_VERSION", "local")
STARTED_AT = time.time()


class InsightRequest(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    ingredients: List[str] = Field(default_factory=list)
    prep_minutes: int = Field(default=0, ge=0, le=600)
    cook_minutes: int = Field(default=0, ge=0, le=600)
    cost_band: str = Field(default="medium", pattern="^(low|medium|high)$")


class InsightResponse(BaseModel):
    sustainability_score: int
    effort: str
    cost_label: str
    badges: List[str]
    summary: str


app = FastAPI(
    title="RecipeOps Insights Service",
    version=APP_VERSION,
    description="Stateless service that scores recipes for sustainability, cost, and effort.",
)


def calculate_sustainability_score(ingredients: List[str], cost_band: str) -> int:
    joined = " ".join(ingredients).lower()
    heavy_ingredients = ["beef", "lamb", "pork", "bacon", "steak"]
    plant_proteins = ["lentil", "bean", "chickpea", "tofu", "pea", "mushroom"]

    score = 72
    score -= sum(14 for item in heavy_ingredients if item in joined)
    score += sum(5 for item in plant_proteins if item in joined)
    if cost_band == "low":
        score += 5
    if cost_band == "high":
        score -= 4
    return max(10, min(score, 100))


def describe_effort(total_minutes: int) -> str:
    if total_minutes <= 20:
        return "quick"
    if total_minutes <= 50:
        return "weeknight"
    return "slow-cook"


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "service": "insights", "version": APP_VERSION}


@app.get("/metrics")
def metrics() -> str:
    uptime = int(time.time() - STARTED_AT)
    return (
        "# HELP recipeops_insights_uptime_seconds Service uptime in seconds\n"
        "# TYPE recipeops_insights_uptime_seconds counter\n"
        f"recipeops_insights_uptime_seconds {uptime}\n"
    )


@app.post("/insights", response_model=InsightResponse)
def create_insight(payload: InsightRequest) -> InsightResponse:
    total_minutes = payload.prep_minutes + payload.cook_minutes
    score = calculate_sustainability_score(payload.ingredients, payload.cost_band)
    effort = describe_effort(total_minutes)
    cost_label = {"low": "budget", "medium": "balanced", "high": "premium"}[payload.cost_band]

    badges = [effort, cost_label]
    if score >= 80:
        badges.append("planet-friendly")
    if len(payload.ingredients) <= 6:
        badges.append("simple")

    return InsightResponse(
        sustainability_score=score,
        effort=effort,
        cost_label=cost_label,
        badges=badges,
        summary=f"{payload.title} is a {effort}, {cost_label} recipe with a sustainability score of {score}.",
    )
