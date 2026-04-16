const recipesEl = document.querySelector("#recipes");
const form = document.querySelector("#recipe-form");
const statusEl = document.querySelector("#form-status");
const countEl = document.querySelector("#count");
const searchEl = document.querySelector("#search");
const categoryEl = document.querySelector("#category");
const refreshBtn = document.querySelector("#refresh");
const API_BASE =
  window.location.port === "8080" ? "http://localhost:8000" : "/api";

const images = [
  "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?auto=format&fit=crop&w=900&q=80",
  "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=900&q=80",
  "https://images.unsplash.com/photo-1547592180-85f173990554?auto=format&fit=crop&w=900&q=80"
];

function imageFor(recipe) {
  return images[recipe.id % images.length];
}

function recipeTemplate(recipe) {
  const badges = recipe.insight.badges.map((badge) => `<span>${badge}</span>`).join("");
  const ingredients = recipe.ingredients.slice(0, 5).join(", ");

  return `
    <article class="recipe">
      <img src="${imageFor(recipe)}" alt="${recipe.title}" loading="lazy" />
      <div>
        <h3>${recipe.title}</h3>
        <p>${ingredients}</p>
      </div>
      <div class="meta">
        <span>${recipe.category}</span>
        <span>${recipe.prep_minutes + recipe.cook_minutes} min</span>
        <span>${recipe.average_rating.toFixed(1)} stars (${recipe.rating_count})</span>
      </div>
      <p>${recipe.insight.summary}</p>
      <div class="badges">${badges}</div>
      <div class="rating-row" aria-label="Rate ${recipe.title}">
        ${[1, 2, 3, 4, 5].map((rating) => `<button data-id="${recipe.id}" data-rating="${rating}">${rating}</button>`).join("")}
      </div>
    </article>
  `;
}

async function loadRecipes() {
  const params = new URLSearchParams();
  if (searchEl.value.trim()) params.set("q", searchEl.value.trim());
  if (categoryEl.value.trim()) params.set("category", categoryEl.value.trim());

  const response = await fetch(`${API_BASE}/recipes?${params}`);
  if (!response.ok) throw new Error("Could not load recipes");
  const recipes = await response.json();
  countEl.textContent = `${recipes.length} saved`;
  recipesEl.innerHTML = recipes.length
    ? recipes.map(recipeTemplate).join("")
    : "<p>No recipes yet. Save the first one.</p>";
}

async function submitRecipe(event) {
  event.preventDefault();
  const data = new FormData(form);
  const payload = {
    title: data.get("title"),
    category: data.get("category"),
    ingredients: data.get("ingredients").split(",").map((item) => item.trim()),
    instructions: data.get("instructions"),
    prep_minutes: Number(data.get("prep_minutes")),
    cook_minutes: Number(data.get("cook_minutes")),
    cost_band: data.get("cost_band"),
    owner: "student-demo"
  };

  statusEl.textContent = "Saving...";
  const response = await fetch(`${API_BASE}/recipes`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  if (!response.ok) {
    statusEl.textContent = "Save failed. Check the API logs.";
    return;
  }
  statusEl.textContent = "Saved.";
  await loadRecipes();
}

async function rateRecipe(event) {
  const button = event.target.closest("button[data-rating]");
  if (!button) return;

  await fetch(`${API_BASE}/recipes/${button.dataset.id}/ratings`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rating: Number(button.dataset.rating) })
  });
  await loadRecipes();
}

form.addEventListener("submit", submitRecipe);
recipesEl.addEventListener("click", rateRecipe);
refreshBtn.addEventListener("click", loadRecipes);
searchEl.addEventListener("input", () => window.clearTimeout(window.recipeSearchTimer));
searchEl.addEventListener("keyup", () => {
  window.clearTimeout(window.recipeSearchTimer);
  window.recipeSearchTimer = window.setTimeout(loadRecipes, 250);
});

loadRecipes().catch(() => {
  recipesEl.innerHTML = "<p>The API is warming up. Try Refresh in a moment.</p>";
});
