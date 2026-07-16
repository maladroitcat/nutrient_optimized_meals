"""Dataclasses used by NOM."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class UserProfile:
    """User setup values used for filtering, scoring, and planning."""

    daily_calories: float = 2000
    protein_g: float | None = None
    carbs_g: float | None = None
    fat_g: float | None = None
    fiber_g: float | None = None
    sodium_max_mg: float | None = None
    dietary_pattern: str = "None"
    allergies: set[str] = field(default_factory=set)
    other_allergies: set[str] = field(default_factory=set)
    favorite_foods: set[str] = field(default_factory=set)
    disliked_foods: set[str] = field(default_factory=set)
    excluded_foods: set[str] = field(default_factory=set)
    meals_per_day: int = 3


@dataclass
class DailyNutritionState:
    """Nutrition already consumed during the current day."""

    calories_consumed: float = 0
    protein_consumed_g: float = 0
    carbs_consumed_g: float = 0
    fat_consumed_g: float = 0
    fiber_consumed_g: float = 0
    sodium_consumed_mg: float = 0
    meals_consumed: int = 0


@dataclass
class FeedbackEvent:
    """Structured record of a user feedback action."""

    user_id: str
    recipe_id: str
    meal_slot_id: str
    action: str
    reason: str | None = None
    scope: str = "session"
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class MealSlot:
    """One planned meal position in a day or week."""

    slot_id: str
    display_name: str
    day_index: int | None = None
    selected_recipe_id: str | None = None
    locked: bool = False
    rejected_recipe_ids: set[str] = field(default_factory=set)


@dataclass
class MealPlan:
    """Container for a planned set of meal slots and nutrition totals."""

    mode: str
    slots: list[MealSlot]
    nutrition_totals: dict[str, float] = field(default_factory=dict)


@dataclass
class RecommendationResult:
    """Successful recommendation with recipe data, scores, and explanation."""

    recipe_id: str
    recipe: dict[str, Any]
    scores: dict[str, float]
    explanation: list[str]


@dataclass
class NoRecommendationResult:
    """Fallback result returned when no recipe satisfies the active constraints."""

    reason: str
    active_constraints: list[str]
    suggestions: list[str]


Result = RecommendationResult | NoRecommendationResult
