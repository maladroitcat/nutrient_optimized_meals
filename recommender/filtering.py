"""Hard constraint filtering for NOM."""

from __future__ import annotations

import pandas as pd

from recommender.normalization import normalize_text
from recommender.schemas import MealSlot, UserProfile


class ConstraintFilter:
    """Apply deterministic hard filters before scoring."""

    def filter(
        self,
        recipes: pd.DataFrame,
        profile: UserProfile,
        meal_type: str | None = None,
        slot: MealSlot | None = None,
        used_recipe_counts: dict[str, int] | None = None,
        max_weekly_repeats: int = 2,
        exclude_recipe_ids: set[str] | None = None,
    ) -> tuple[pd.DataFrame, list[str]]:
        """Apply hard constraints and return remaining recipes plus labels."""

        filtered = recipes.copy()
        active: list[str] = []

        if meal_type:
            filtered = filtered[filtered["meal_type"].str.lower() == meal_type.lower()]
            active.append(f"meal type: {meal_type}")

        filtered = self._filter_dietary(filtered, profile.dietary_pattern)
        if profile.dietary_pattern != "None":
            active.append(f"dietary pattern: {profile.dietary_pattern}")

        if profile.allergies:
            filtered = filtered[
                ~filtered["allergen_list"].apply(lambda values: bool(profile.allergies.intersection(set(values))))
            ]
            active.append("selected allergies")

        if profile.excluded_foods:
            filtered = filtered[
                ~filtered["ingredient_list"].apply(lambda values: bool(profile.excluded_foods.intersection(set(values))))
            ]
            active.append("never recommend foods")

        rejected = set(slot.rejected_recipe_ids) if slot else set()
        if rejected:
            filtered = filtered[~filtered["recipe_id"].isin(rejected)]
            active.append("current slot rejections")

        if exclude_recipe_ids:
            filtered = filtered[~filtered["recipe_id"].isin(exclude_recipe_ids)]
            active.append("already selected nearby meals")

        if used_recipe_counts:
            blocked = {recipe_id for recipe_id, count in used_recipe_counts.items() if count >= max_weekly_repeats}
            if blocked:
                filtered = filtered[~filtered["recipe_id"].isin(blocked)]
                active.append("weekly repeat limit")

        return filtered.reset_index(drop=True), active

    @staticmethod
    def _filter_dietary(recipes: pd.DataFrame, dietary_pattern: str) -> pd.DataFrame:
        """Keep only recipes compatible with the selected dietary pattern."""

        pattern = dietary_pattern or "None"
        if pattern == "None":
            return recipes
        allowed = {
            "Vegan": {"Vegan"},
            "Vegetarian": {"Vegan", "Vegetarian"},
            "Pescatarian": {"Vegan", "Vegetarian", "Pescatarian"},
        }.get(pattern, set())
        if not allowed:
            return recipes
        return recipes[recipes["dietary_pattern"].fillna("None").isin(allowed)]


def contains_food(recipe: pd.Series, food: str) -> bool:
    """Return whether a normalized food appears in exact recipe features."""

    token = normalize_text(food)
    fields = set(recipe.get("ingredient_list", []))
    fields.add(normalize_text(recipe.get("primary_protein", "")))
    fields.add(normalize_text(recipe.get("cuisine", "")))
    fields.update(recipe.get("tag_list", []))
    fields.update(normalize_text(recipe.get("recipe_name", "")).split())
    return token in fields
