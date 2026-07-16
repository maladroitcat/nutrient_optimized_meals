"""Nutrition target calculations."""

from __future__ import annotations

import pandas as pd

from recommender.schemas import DailyNutritionState, UserProfile


def remaining_daily_targets(profile: UserProfile, state: DailyNutritionState) -> dict[str, float | None]:
    """Calculate remaining daily nutrition targets."""

    return {
        "calories": max(profile.daily_calories - state.calories_consumed, 0),
        "protein": _remaining_optional(profile.protein_g, state.protein_consumed_g),
        "carbs": _remaining_optional(profile.carbs_g, state.carbs_consumed_g),
        "fat": _remaining_optional(profile.fat_g, state.fat_consumed_g),
        "fiber": _remaining_optional(profile.fiber_g, state.fiber_consumed_g),
        "sodium": None if profile.sodium_max_mg is None else profile.sodium_max_mg - state.sodium_consumed_mg,
    }


def target_for_next_meal(profile: UserProfile, state: DailyNutritionState) -> dict[str, float | None]:
    """Calculate per-meal targets from remaining daily targets."""

    remaining_meals = max(profile.meals_per_day - state.meals_consumed, 1)
    remaining = remaining_daily_targets(profile, state)
    target = {key: None if value is None else value / remaining_meals for key, value in remaining.items()}
    if target["sodium"] is not None:
        target["sodium"] = max(target["sodium"], 0)
    return target


def totals_for_recipe_rows(rows: list[pd.Series] | pd.DataFrame) -> dict[str, float]:
    """Sum nutrition values for selected recipes."""

    if isinstance(rows, list):
        if not rows:
            return empty_totals()
        frame = pd.DataFrame(rows)
    else:
        frame = rows
    if frame.empty:
        return empty_totals()
    return {
        "calories": float(frame["calories_kcal"].sum()),
        "protein": float(frame["protein_g"].sum()),
        "carbs": float(frame["carbs_g"].sum()),
        "fat": float(frame["fat_g"].sum()),
        "fiber": float(frame["fiber_g"].sum()),
        "sodium": float(frame["sodium_mg"].sum()),
    }


def empty_totals() -> dict[str, float]:
    """Return empty nutrition totals."""

    return {"calories": 0, "protein": 0, "carbs": 0, "fat": 0, "fiber": 0, "sodium": 0}


def profile_targets(profile: UserProfile) -> dict[str, float | None]:
    """Return profile daily targets as a dict."""

    return {
        "calories": profile.daily_calories,
        "protein": profile.protein_g,
        "carbs": profile.carbs_g,
        "fat": profile.fat_g,
        "fiber": profile.fiber_g,
        "sodium": profile.sodium_max_mg,
    }


def _remaining_optional(target: float | None, consumed: float) -> float | None:
    """Calculate remaining value while preserving skipped optional targets."""

    if target is None:
        return None
    return max(target - consumed, 0)


def residual_targets(
    daily_target: dict[str, float | None],
    selected_totals: dict[str, float],
    remaining_open: int,
) -> dict[str, float | None]:
    """Calculate residual per-slot targets while preserving skipped goals."""

    residual: dict[str, float | None] = {}
    for key in ["calories", "protein", "carbs", "fat", "fiber"]:
        target = daily_target.get(key)
        residual[key] = None if target is None else max(target - selected_totals[key], 0) / max(remaining_open, 1)
    sodium_target = daily_target.get("sodium")
    residual["sodium"] = None if sodium_target is None else max((sodium_target - selected_totals["sodium"]) / max(remaining_open, 1), 0)
    return residual
