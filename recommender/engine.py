"""Top-level recommendation engine."""

from __future__ import annotations

import joblib
import pandas as pd

from recommender.config import DATA_PROCESSED_PATH, DEFAULT_CONFIG, VECTORIZER_PATH, ScoringConfig
from recommender.explanations import explain_recommendation
from recommender.filtering import ConstraintFilter
from recommender.nutrition_scoring import NutritionScorer, clamp
from recommender.preference_scoring import PreferenceScorer
from recommender.reranking import DiversityReranker
from recommender.schemas import MealSlot, NoRecommendationResult, RecommendationResult, Result, UserProfile


class RecommendationEngine:
    """NOM content-based recommendation engine."""

    def __init__(self, recipes: pd.DataFrame, config: ScoringConfig = DEFAULT_CONFIG):
        """Initialize scoring, filtering, vector search, and reranking helpers."""

        self.recipes = recipes.reset_index(drop=True).copy()
        if "catalogue_index" not in self.recipes:
            self.recipes["catalogue_index"] = self.recipes.index
        self.config = config
        self.constraint_filter = ConstraintFilter()
        self.nutrition_scorer = NutritionScorer(config)
        self.vectorizer = None
        self.recipe_matrix = None
        self._load_vectorizer()
        self.preference_scorer = PreferenceScorer(self.vectorizer, self.recipe_matrix)
        self.reranker = DiversityReranker(config, self.recipe_matrix)

    @classmethod
    def from_processed(cls, path: str = DATA_PROCESSED_PATH) -> "RecommendationEngine":
        """Load a processed recipe CSV and create a recommendation engine."""

        recipes = pd.read_csv(path)
        for column in ["ingredient_list", "allergen_list", "tag_list"]:
            recipes[column] = recipes[column].apply(_deserialize_list)
        return cls(recipes)

    def recommend(
        self,
        profile: UserProfile,
        target: dict[str, float],
        meal_type: str | None,
        slot: MealSlot | None = None,
        top_k: int = 1,
        existing: list[pd.Series] | None = None,
        used_recipe_counts: dict[str, int] | None = None,
        feedback_weights: dict[str, dict[str, float]] | None = None,
        responsible: bool = True,
    ) -> list[Result]:
        """Filter, score, rerank, and return recommendation results."""

        candidates, active = self.constraint_filter.filter(
            self.recipes,
            profile,
            meal_type=meal_type,
            slot=slot,
            used_recipe_counts=used_recipe_counts,
        )
        if candidates.empty:
            return [
                NoRecommendationResult(
                    reason="insufficient_candidates",
                    active_constraints=active,
                    suggestions=[
                        "Try another meal type.",
                        "Remove a soft preference or add more recipes to the catalogue.",
                        "Dietary restrictions and allergies were not relaxed.",
                    ],
                )
            ]

        scored = self._score_candidates(candidates, profile, target, feedback_weights or {})
        if responsible:
            ranked = self.reranker.rerank(scored, top_k=top_k, existing=existing)
        else:
            ranked = scored.sort_values("base_relevance_score", ascending=False).head(top_k).reset_index(drop=True)

        results: list[Result] = []
        for _, row in ranked.iterrows():
            scores = {
                "nutrition_score": float(row["nutrition_score"]),
                "preference_score": float(row["preference_score"]),
                "convenience_score": float(row["convenience_score"]),
                "base_relevance_score": float(row["base_relevance_score"]),
            }
            results.append(
                RecommendationResult(
                    recipe_id=str(row["recipe_id"]),
                    recipe=row.to_dict(),
                    scores=scores,
                    explanation=explain_recommendation(row, profile, target, scores),
                )
            )
        return results

    def _score_candidates(
        self,
        candidates: pd.DataFrame,
        profile: UserProfile,
        target: dict[str, float],
        feedback_weights: dict[str, dict[str, float]],
    ) -> pd.DataFrame:
        """Compute nutrition, preference, convenience, and base scores."""

        rows = []
        for _, recipe in candidates.iterrows():
            nutrition = self.nutrition_scorer.score(recipe, target, self.recipes)
            pref = self.preference_scorer.score(recipe, profile, int(recipe["catalogue_index"]), feedback_weights)
            convenience = self.preference_scorer.convenience_score(recipe, self.recipes)
            base = (
                self.config.nutrition_weight * nutrition["nutrition_score"]
                + self.config.preference_weight * pref
                + self.config.convenience_weight * convenience
            )
            row = recipe.to_dict()
            row.update(nutrition)
            row["preference_score"] = clamp(pref)
            row["convenience_score"] = clamp(convenience)
            row["base_relevance_score"] = clamp(base)
            rows.append(row)
        return pd.DataFrame(rows)

    def _load_vectorizer(self) -> None:
        """Load the saved TF-IDF vectorizer and recipe matrix when available."""

        try:
            self.vectorizer = joblib.load(VECTORIZER_PATH)
            self.recipe_matrix = self.vectorizer.transform(self.recipes["searchable_text"].fillna(""))
        except FileNotFoundError:
            self.vectorizer = None
            self.recipe_matrix = None


def _deserialize_list(value: object) -> list[str]:
    """Deserialize pipe-delimited CSV cells into lists."""

    if isinstance(value, list):
        return value
    if value is None or str(value).lower() == "nan" or str(value) == "":
        return []
    return [part for part in str(value).split("|") if part]
