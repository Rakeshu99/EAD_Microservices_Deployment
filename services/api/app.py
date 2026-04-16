import os
import time
from contextlib import contextmanager
from typing import Any, Generator, List, Optional

import httpx
import psycopg
from fastapi import FastAPI, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from psycopg.rows import dict_row
from pydantic import BaseModel, Field


APP_VERSION = os.getenv("APP_VERSION", "local")
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://recipeops:recipeops@postgres:5432/recipeops",
)
INSIGHTS_URL = os.getenv("INSIGHTS_URL", "http://insights:8001")
STARTED_AT = time.time()


class RecipeIn(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    category: str = Field(default="dinner", min_length=2, max_length=60)
    ingredients: List[str] = Field(min_length=1, max_length=30)
    instructions: str = Field(min_length=10, max_length=2500)
    prep_minutes: int = Field(default=10, ge=0, le=600)
    cook_minutes: int = Field(default=20, ge=0, le=600)
    cost_band: str = Field(default="medium", pattern="^(low|medium|high)$")
    owner: str = Field(default="demo", min_length=2, max_length=60)


class RatingIn(BaseModel):
    rating: int = Field(ge=1, le=5)


class RecipeOut(RecipeIn):
    id: int
    average_rating: float
    rating_count: int
    insight: dict[str, Any]


def fallback_insight(recipe: dict[str, Any]) -> dict[str, Any]:
    return {
        "sustainability_score": 50,
        "effort": "unknown",
        "cost_label": recipe.get("cost_band", "medium"),
        "badges": ["insight-offline"],
        "summary": "Insight service is unavailable; core recipe data is still available.",
    }


def normalise_ingredients(items: List[str]) -> List[str]:
    return [item.strip() for item in items if item.strip()]


@contextmanager
def connection() -> Generator[psycopg.Connection, None, None]:
    with psycopg.connect(DATABASE_URL, row_factory=dict_row) as conn:
        yield conn


def init_db() -> None:
    with connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS recipes (
                id SERIAL PRIMARY KEY,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                ingredients TEXT[] NOT NULL,
                instructions TEXT NOT NULL,
                prep_minutes INTEGER NOT NULL DEFAULT 0,
                cook_minutes INTEGER NOT NULL DEFAULT 0,
                cost_band TEXT NOT NULL DEFAULT 'medium',
                owner TEXT NOT NULL DEFAULT 'demo',
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            );
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS recipe_ratings (
                id SERIAL PRIMARY KEY,
                recipe_id INTEGER NOT NULL REFERENCES recipes(id) ON DELETE CASCADE,
                rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            );
            """
        )
        conn.commit()


app = FastAPI(
    title="RecipeOps Recipe API",
    version=APP_VERSION,
    description="REST API for recipe management backed by PostgreSQL and enriched by the insights service.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:8080",
        "http://127.0.0.1:8080",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    init_db()


@app.get("/healthz")
def healthz() -> dict[str, str]:
    return {"status": "ok", "service": "api", "version": APP_VERSION}


@app.get("/readyz")
def readyz() -> dict[str, str]:
    try:
        with connection() as conn:
            conn.execute("SELECT 1")
        httpx.get(f"{INSIGHTS_URL}/healthz", timeout=2.0).raise_for_status()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="dependency not ready") from exc
    return {"status": "ready"}


@app.get("/metrics")
def metrics(response: Response) -> str:
    response.media_type = "text/plain"
    uptime = int(time.time() - STARTED_AT)
    return (
        "# HELP recipeops_api_uptime_seconds Service uptime in seconds\n"
        "# TYPE recipeops_api_uptime_seconds counter\n"
        f"recipeops_api_uptime_seconds {uptime}\n"
    )


def insight_for(recipe: dict[str, Any]) -> dict[str, Any]:
    try:
        response = httpx.post(f"{INSIGHTS_URL}/insights", json=recipe, timeout=3.0)
        response.raise_for_status()
        return response.json()
    except Exception:
        return fallback_insight(recipe)


def hydrate_recipe(row: dict[str, Any]) -> RecipeOut:
    recipe = dict(row)
    recipe["ingredients"] = list(recipe["ingredients"])
    recipe["average_rating"] = float(recipe.get("average_rating") or 0)
    recipe["rating_count"] = int(recipe.get("rating_count") or 0)
    recipe["insight"] = insight_for(recipe)
    return RecipeOut(**recipe)


@app.get("/recipes", response_model=list[RecipeOut])
def list_recipes(
    q: Optional[str] = Query(default=None, max_length=80),
    category: Optional[str] = Query(default=None, max_length=60),
) -> list[RecipeOut]:
    clauses = []
    params: dict[str, Any] = {}
    if q:
        clauses.append("(title ILIKE %(q)s OR instructions ILIKE %(q)s OR %(q_plain)s = ANY(ingredients))")
        params["q"] = f"%{q}%"
        params["q_plain"] = q
    if category:
        clauses.append("category = %(category)s")
        params["category"] = category

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"""
        SELECT r.*,
               COALESCE(AVG(rr.rating), 0) AS average_rating,
               COUNT(rr.id) AS rating_count
        FROM recipes r
        LEFT JOIN recipe_ratings rr ON rr.recipe_id = r.id
        {where}
        GROUP BY r.id
        ORDER BY r.created_at DESC
        LIMIT 50;
    """

    with connection() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [hydrate_recipe(row) for row in rows]


@app.post("/recipes", response_model=RecipeOut, status_code=status.HTTP_201_CREATED)
def create_recipe(payload: RecipeIn) -> RecipeOut:
    ingredients = normalise_ingredients(payload.ingredients)
    if not ingredients:
        raise HTTPException(status_code=422, detail="At least one ingredient is required.")

    with connection() as conn:
        row = conn.execute(
            """
            INSERT INTO recipes (
                title, category, ingredients, instructions, prep_minutes, cook_minutes, cost_band, owner
            )
            VALUES (
                %(title)s, %(category)s, %(ingredients)s, %(instructions)s,
                %(prep_minutes)s, %(cook_minutes)s, %(cost_band)s, %(owner)s
            )
            RETURNING *, 0::float AS average_rating, 0::int AS rating_count;
            """,
            {**payload.model_dump(), "ingredients": ingredients},
        ).fetchone()
        conn.commit()
    return hydrate_recipe(row)


@app.get("/recipes/{recipe_id}", response_model=RecipeOut)
def get_recipe(recipe_id: int) -> RecipeOut:
    with connection() as conn:
        row = conn.execute(
            """
            SELECT r.*,
                   COALESCE(AVG(rr.rating), 0) AS average_rating,
                   COUNT(rr.id) AS rating_count
            FROM recipes r
            LEFT JOIN recipe_ratings rr ON rr.recipe_id = r.id
            WHERE r.id = %(recipe_id)s
            GROUP BY r.id;
            """,
            {"recipe_id": recipe_id},
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Recipe not found.")
    return hydrate_recipe(row)


@app.post("/recipes/{recipe_id}/ratings", response_model=RecipeOut)
def rate_recipe(recipe_id: int, payload: RatingIn) -> RecipeOut:
    with connection() as conn:
        exists = conn.execute("SELECT id FROM recipes WHERE id = %(id)s", {"id": recipe_id}).fetchone()
        if not exists:
            raise HTTPException(status_code=404, detail="Recipe not found.")
        conn.execute(
            "INSERT INTO recipe_ratings (recipe_id, rating) VALUES (%(recipe_id)s, %(rating)s)",
            {"recipe_id": recipe_id, "rating": payload.rating},
        )
        conn.commit()
    return get_recipe(recipe_id)
