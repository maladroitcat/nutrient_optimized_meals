"""Nutrition scoring for candidate recipes."""

from __future__ import annotations

import pandas as pd

from recommender.config import DEFAULT_CONFIG, ScoringConfig


class NutritionScorer:
    """Score nutrition fit against a meal target."""

    def __init__(self, config: ScoringConfig = DEFAULT_CONFIG):
        """Store scoring weights and numeric constants."""

        self.config = config

    def score(self, recipe: pd.Series, target: dict[str, float | None], catalogue: pd.DataFrame) -> dict[str, float]:
        """Score one recipe against the active nutrition target."""

        scores = {
            "calories": self._bounded(recipe["calories_kcal"], target.get("calories", 0)),
            "protein": self._minimum(recipe["protein_g"], target.get("protein", 0)),
            "carbs": self._bounded(recipe["carbs_g"], target.get("carbs", 0)),
            "fat": self._bounded(recipe["fat_g"], target.get("fat", 0)),
            "fiber": self._minimum(recipe["fiber_g"], target.get("fiber", 0)),
            "sodium": self._sodium(recipe["sodium_mg"], target.get("sodium", 0), catalogue),
        }
        active_keys = [key for key, value in target.items() if key in scores and value is not None]
        active_weight_sum = sum(self.config.nutrient_weights[key] for key in active_keys) or 1.0
        overall = sum(scores[key] * (self.config.nutrient_weights[key] / active_weight_sum) for key in active_keys)
        scores["nutrition_score"] = clamp(overall)
        return {key: clamp(value) for key, value in scores.items()}

    def _bounded(self, value: float, target: float | None) -> float:
        """Score nutrients that should land close to a target value."""

        if target is None or target <= self.config.epsilon:
            return 1.0
        relative_error = abs(value - target) / max(target, self.config.epsilon)
        score = max(0.0, 1.0 - relative_error)
        if value > target * 1.25:
            score *= 0.85
        return score

    def _minimum(self, value: float, target: float | None) -> float:
        """Score nutrients where meeting at least the target is preferred."""

        if target is None or target <= self.config.epsilon:
            return 1.0
        if value <= target:
            return value / target
        overshoot_ratio = (value - target) / target
        return max(0.75, 1.0 - 0.20 * overshoot_ratio)

    def _sodium(self, value: float, allowance: float | None, catalogue: pd.DataFrame) -> float:
        """Score sodium against an allowance or relative catalogue level."""

        if allowance is None:
            return 1.0
        if allowance > self.config.epsilon:
            if value <= allowance:
                return 1.0
            return max(0.0, 1.0 - (value - allowance) / max(allowance, self.config.epsilon))
        min_sodium = float(catalogue["sodium_mg"].min())
        max_sodium = float(catalogue["sodium_mg"].max())
        if max_sodium <= min_sodium:
            return 1.0
        return 1.0 - ((value - min_sodium) / (max_sodium - min_sodium))


def clamp(value: float, lower: float = 0.0, upper: float = 1.0) -> float:
    """Clamp a score."""

    return max(lower, min(upper, float(value)))
