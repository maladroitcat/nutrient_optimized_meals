"""Preference and convenience scoring."""

from __future__ import annotations

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from recommender.filtering import contains_food
from recommender.normalization import normalize_text
from recommender.nutrition_scoring import clamp
from recommender.schemas import UserProfile


class PreferenceScorer:
    """Score candidates against explicit and learned preferences."""

    def __init__(self, vectorizer: TfidfVectorizer | None = None, recipe_matrix=None):
        """Store optional vector search artifacts for preference matching."""

        self.vectorizer = vectorizer
        self.recipe_matrix = recipe_matrix

    def score(
        self,
        recipe: pd.Series,
        profile: UserProfile,
        recipe_index: int | None = None,
        feedback_weights: dict[str, dict[str, float]] | None = None,
    ) -> float:
        """Score one recipe against explicit, text, and learned preferences."""

        favorite_score = self._favorite_score(recipe, profile)
        dislike_penalty = self._dislike_penalty(recipe, profile)
        text_score = self._text_similarity(profile, recipe_index)
        learned_score = self._learned_score(recipe, feedback_weights or {})
        return clamp(0.35 * favorite_score + 0.35 * text_score + 0.30 * learned_score - dislike_penalty)

    def convenience_score(self, recipe: pd.Series, catalogue: pd.DataFrame) -> float:
        """Score a recipe by prep time and difficulty."""

        max_prep = max(float(catalogue["prep_minutes"].max()), 1)
        prep_score = 1.0 - (float(recipe["prep_minutes"]) / max_prep)
        difficulty_score = 1.0 - ((float(recipe["difficulty_1_to_3"]) - 1.0) / 2.0)
        return clamp(0.65 * prep_score + 0.35 * difficulty_score)

    def _favorite_score(self, recipe: pd.Series, profile: UserProfile) -> float:
        """Measure overlap between recipe features and favorite foods."""

        if not profile.favorite_foods:
            return 0.5
        hits = sum(1 for food in profile.favorite_foods if contains_food(recipe, food))
        return clamp(hits / max(len(profile.favorite_foods), 1))

    def _dislike_penalty(self, recipe: pd.Series, profile: UserProfile) -> float:
        """Calculate a soft penalty for disliked foods."""

        if not profile.disliked_foods:
            return 0.0
        hits = sum(1 for food in profile.disliked_foods if contains_food(recipe, food))
        return min(0.35, 0.15 * hits)

    def _text_similarity(self, profile: UserProfile, recipe_index: int | None) -> float:
        """Compare user preference text to recipe searchable text."""

        if self.vectorizer is None or self.recipe_matrix is None or recipe_index is None:
            return 0.5
        parts = list(profile.favorite_foods)
        if profile.dietary_pattern and profile.dietary_pattern != "None":
            parts.append(profile.dietary_pattern)
        if not parts:
            return 0.5
        user_vector = self.vectorizer.transform([" ".join(sorted(parts))])
        return clamp(float(cosine_similarity(user_vector, self.recipe_matrix[recipe_index])[0][0]))

    def _learned_score(self, recipe: pd.Series, weights: dict[str, dict[str, float]]) -> float:
        """Score a recipe from session feedback-derived feature weights."""

        if not weights:
            return 0.5
        values: list[float] = []
        values.append(weights.get("cuisine_weights", {}).get(normalize_text(recipe.get("cuisine", "")), 0.0))
        values.append(weights.get("protein_weights", {}).get(normalize_text(recipe.get("primary_protein", "")), 0.0))
        for ingredient in recipe.get("ingredient_list", [])[:4]:
            values.append(weights.get("ingredient_weights", {}).get(ingredient, 0.0))
        for tag in recipe.get("tag_list", []):
            values.append(weights.get("tag_weights", {}).get(tag, 0.0))
        if not values:
            return 0.5
        return clamp(0.5 + (sum(values) / max(len(values), 1)) / 2.0)
