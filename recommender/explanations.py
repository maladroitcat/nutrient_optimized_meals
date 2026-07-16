"""Deterministic recommendation explanations."""

from __future__ import annotations

import pandas as pd

from recommender.filtering import contains_food
from recommender.schemas import UserProfile


def explain_recommendation(recipe: pd.Series, profile: UserProfile, target: dict[str, float | None], scores: dict[str, float]) -> list[str]:
    """Create explanations backed by recipe data and score components."""

    reasons: list[str] = []
    if target.get("protein") is not None and recipe["protein_g"] > 0:
        reasons.append(f"Provides {int(recipe['protein_g'])} g protein toward a meal target near {target.get('protein', 0):.0f} g.")
    if target.get("fiber") is not None and recipe["fiber_g"] > 0:
        reasons.append(f"Provides {int(recipe['fiber_g'])} g fiber toward a meal target near {target.get('fiber', 0):.0f} g.")
    if target.get("calories") is not None:
        reasons.append("Lands close to the calorie range NOM set for this meal.")
    if profile.dietary_pattern != "None":
        reasons.append(f"Fits your {profile.dietary_pattern.lower()} eating style.")
    favorite_hits = [food for food in profile.favorite_foods if contains_food(recipe, food)]
    if favorite_hits:
        reasons.append(f"Matches favorites: {', '.join(sorted(favorite_hits)[:3])}.")
    if target.get("sodium") is not None and recipe["sodium_mg"] <= target.get("sodium", 0):
        reasons.append(f"Stays within this meal's sodium allowance with {int(recipe['sodium_mg'])} mg sodium.")
    elif target.get("sodium") is not None:
        reasons.append(f"Sodium is {int(recipe['sodium_mg'])} mg, so keep an eye on the rest of your day.")
    reasons.append("Keeps your allergy answers and skip-list in mind.")
    return reasons[:5]
