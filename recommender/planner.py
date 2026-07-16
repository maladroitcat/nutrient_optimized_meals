"""Greedy day and week planners."""

from __future__ import annotations

from collections import Counter

import pandas as pd

from recommender.config import MEAL_SLOTS
from recommender.engine import RecommendationEngine
from recommender.schemas import MealSlot, NoRecommendationResult, RecommendationResult, UserProfile
from recommender.targets import empty_totals, profile_targets, residual_targets, totals_for_recipe_rows


def build_slots(meals_per_day: int, day_index: int | None = None) -> list[MealSlot]:
    """Create meal slots for a day."""

    return [MealSlot(slot_id=slot_id, display_name=label, day_index=day_index) for slot_id, label in MEAL_SLOTS[meals_per_day]]


def plan_day(
    engine: RecommendationEngine,
    profile: UserProfile,
    locked: dict[str, str] | None = None,
    rejected_by_slot: dict[str, set[str]] | None = None,
    day_index: int | None = None,
    feedback_weights: dict[str, dict[str, float]] | None = None,
) -> tuple[list[MealSlot], dict[str, RecommendationResult | NoRecommendationResult], dict[str, float]]:
    """Greedily build one day of meals."""

    locked = locked or {}
    rejected_by_slot = rejected_by_slot or {}
    slots = build_slots(profile.meals_per_day, day_index)
    for slot in slots:
        slot.rejected_recipe_ids = set(rejected_by_slot.get(slot.slot_id, set()))
    results: dict[str, RecommendationResult | NoRecommendationResult] = {}
    selected_rows: list[pd.Series] = []
    used_counts: Counter[str] = Counter()

    for slot in slots:
        if slot.slot_id in locked:
            recipe_id = locked[slot.slot_id]
            slot.selected_recipe_id = recipe_id
            slot.locked = True
            row = engine.recipes[engine.recipes["recipe_id"] == recipe_id]
            if not row.empty:
                selected_rows.append(row.iloc[0])
                used_counts[recipe_id] += 1

    for slot in slots:
        if slot.locked:
            continue
        remaining_open = max(sum(1 for candidate in slots if not candidate.locked and candidate.slot_id not in results), 1)
        selected_totals = totals_for_recipe_rows(selected_rows)
        daily_target = profile_targets(profile)
        residual = residual_targets(daily_target, selected_totals, remaining_open)
        recs = engine.recommend(
            profile,
            residual,
            slot.display_name,
            slot=slot,
            top_k=1,
            existing=selected_rows,
            used_recipe_counts=used_counts,
            feedback_weights=feedback_weights,
        )
        result = recs[0]
        results[slot.slot_id] = result
        if isinstance(result, RecommendationResult):
            slot.selected_recipe_id = result.recipe_id
            row = engine.recipes[engine.recipes["recipe_id"] == result.recipe_id].iloc[0]
            selected_rows.append(row)
            used_counts[result.recipe_id] += 1

    totals = totals_for_recipe_rows(selected_rows) if selected_rows else empty_totals()
    return slots, results, totals


def plan_week(
    engine: RecommendationEngine,
    profile: UserProfile,
    rejected_by_slot: dict[str, set[str]] | None = None,
    feedback_weights: dict[str, dict[str, float]] | None = None,
) -> tuple[list[list[MealSlot]], dict[str, RecommendationResult | NoRecommendationResult], list[dict[str, float]]]:
    """Build a seven-day greedy meal plan."""

    week_slots: list[list[MealSlot]] = []
    all_results: dict[str, RecommendationResult | NoRecommendationResult] = {}
    daily_totals: list[dict[str, float]] = []
    weekly_counts: Counter[str] = Counter()
    rejected_by_slot = rejected_by_slot or {}

    for day in range(7):
        slots = build_slots(profile.meals_per_day, day)
        for slot in slots:
            slot.rejected_recipe_ids = set(rejected_by_slot.get(f"day_{day}_{slot.slot_id}", set()))
        selected_rows: list[pd.Series] = []
        for slot in slots:
            remaining_open = max(sum(1 for candidate in slots if candidate.slot_id not in all_results), 1)
            selected_totals = totals_for_recipe_rows(selected_rows)
            daily_target = profile_targets(profile)
            residual = residual_targets(daily_target, selected_totals, remaining_open)
            recs = engine.recommend(
                profile,
                residual,
                slot.display_name,
                slot=slot,
                top_k=1,
                existing=selected_rows,
                used_recipe_counts=weekly_counts,
                feedback_weights=feedback_weights,
            )
            result = recs[0]
            key = f"day_{day}_{slot.slot_id}"
            all_results[key] = result
            if isinstance(result, RecommendationResult):
                slot.selected_recipe_id = result.recipe_id
                row = engine.recipes[engine.recipes["recipe_id"] == result.recipe_id].iloc[0]
                selected_rows.append(row)
                weekly_counts[result.recipe_id] += 1
        week_slots.append(slots)
        daily_totals.append(totals_for_recipe_rows(selected_rows))
    return week_slots, all_results, daily_totals
