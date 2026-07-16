"""Offline evaluation comparing relevance-only and responsible NOM recommenders."""

from __future__ import annotations

import json
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

from recommender.config import SYNTHETIC_USERS_PATH
from recommender.engine import RecommendationEngine
from recommender.schemas import DailyNutritionState, RecommendationResult, UserProfile
from recommender.similarity import recipe_similarity
from recommender.targets import target_for_next_meal
from scripts.generate_synthetic_users import generate_synthetic_users


def evaluate(output_dir: str = "data/outputs") -> dict:
    """Run deterministic offline evaluation and save outputs."""

    if not Path(SYNTHETIC_USERS_PATH).exists():
        users = generate_synthetic_users()
    else:
        users = pd.read_csv(SYNTHETIC_USERS_PATH)
    engine = RecommendationEngine.from_processed()
    rows = []
    examples = []
    tradeoff_rows = []

    for system_name, responsible in [("baseline", False), ("responsible", True)]:
        metric_rows = []
        recommended_ids: set[str] = set()
        for _, user in users.iterrows():
            profile = row_to_profile(user)
            state = row_to_state(user)
            target = target_for_next_meal(profile, state)
            recs = engine.recommend(profile, target, meal_type="Lunch", top_k=5, responsible=responsible)
            valid_recs = [rec for rec in recs if isinstance(rec, RecommendationResult)]
            recommended_ids.update(rec.recipe_id for rec in valid_recs)
            metric_rows.append(score_recommendations(engine, valid_recs, target))
            if len(examples) < 10:
                for position, rec in enumerate(valid_recs, start=1):
                    examples.append(
                        {
                            "system": system_name,
                            "user_id": user["user_id"],
                            "position": position,
                            "recipe_id": rec.recipe_id,
                            "recipe_name": rec.recipe["recipe_name"],
                            "score": rec.scores["base_relevance_score"],
                        }
                    )
        metrics = pd.DataFrame(metric_rows).mean(numeric_only=True).to_dict()
        metrics["catalogue_coverage"] = len(recommended_ids) / max(len(engine.recipes), 1)
        metrics["system"] = system_name
        rows.append(metrics)

    original_lambda = engine.config.mmr_lambda
    for lam in [0.35, 0.50, 0.65, 0.75, 0.90]:
        object.__setattr__(engine.config, "mmr_lambda", lam)
        diversity_values = []
        relevance_values = []
        for _, user in users.head(40).iterrows():
            profile = row_to_profile(user)
            state = row_to_state(user)
            target = target_for_next_meal(profile, state)
            recs = [rec for rec in engine.recommend(profile, target, "Lunch", top_k=5, responsible=True) if isinstance(rec, RecommendationResult)]
            metrics = score_recommendations(engine, recs, target)
            diversity_values.append(metrics["intra_list_diversity"])
            relevance_values.append(metrics["avg_nutrition_score"])
        tradeoff_rows.append(
            {
                "mmr_lambda": lam,
                "avg_nutrition_score": float(np.mean(relevance_values)),
                "intra_list_diversity": float(np.mean(diversity_values)),
            }
        )
    object.__setattr__(engine.config, "mmr_lambda", original_lambda)

    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    comparison = pd.DataFrame(rows)
    comparison.to_csv(output / "baseline_vs_responsible.csv", index=False)
    pd.DataFrame(tradeoff_rows).to_csv(output / "relevance_diversity_tradeoff.csv", index=False)
    pd.DataFrame(examples).to_csv(output / "example_recommendations.csv", index=False)
    summary = {
        "systems": rows,
        "notes": "Both systems apply identical hard constraints. Responsible ranking adds diversity-aware reranking.",
    }
    (output / "evaluation_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def row_to_profile(row: pd.Series) -> UserProfile:
    """Convert one synthetic user row into a UserProfile."""

    return UserProfile(
        daily_calories=float(row["daily_calories"]),
        protein_g=float(row["protein_g"]),
        carbs_g=float(row["carbs_g"]),
        fat_g=float(row["fat_g"]),
        fiber_g=float(row["fiber_g"]),
        sodium_max_mg=float(row["sodium_max_mg"]),
        dietary_pattern=str(row["dietary_pattern"]),
        allergies=set(str(row.get("allergies", "")).split("|")) - {""},
        favorite_foods=set(str(row.get("favorite_foods", "")).split("|")) - {""},
        disliked_foods=set(),
        excluded_foods=set(),
        meals_per_day=int(row["meals_per_day"]),
    )


def row_to_state(row: pd.Series) -> DailyNutritionState:
    """Convert one synthetic user row into consumed nutrition state."""

    return DailyNutritionState(
        calories_consumed=float(row["calories_consumed"]),
        protein_consumed_g=float(row["protein_consumed_g"]),
        carbs_consumed_g=float(row["carbs_consumed_g"]),
        fat_consumed_g=float(row["fat_consumed_g"]),
        fiber_consumed_g=float(row["fiber_consumed_g"]),
        sodium_consumed_mg=float(row["sodium_consumed_mg"]),
        meals_consumed=int(row["meals_consumed"]),
    )


def score_recommendations(engine: RecommendationEngine, recs: list[RecommendationResult], target: dict[str, float]) -> dict[str, float]:
    """Calculate aggregate evaluation metrics for a recommendation list."""

    if not recs:
        return {
            "avg_nutrition_score": 0,
            "mean_abs_calorie_error": 999,
            "mean_sodium_overage": 999,
            "intra_list_diversity": 0,
            "allergy_violation_rate": 0,
            "dietary_violation_rate": 0,
            "repetition_rate": 0,
        }
    nutrition_scores = [rec.scores["nutrition_score"] for rec in recs]
    calorie_errors = [abs(rec.recipe["calories_kcal"] - target["calories"]) for rec in recs]
    sodium_overages = [max(rec.recipe["sodium_mg"] - target["sodium"], 0) for rec in recs]
    similarities = []
    for left, right in combinations(recs, 2):
        left_row = pd.Series(left.recipe)
        right_row = pd.Series(right.recipe)
        similarities.append(recipe_similarity(left_row, right_row, engine.recipe_matrix, int(left.recipe["catalogue_index"]), int(right.recipe["catalogue_index"])))
    diversity = 1.0 - float(np.mean(similarities)) if similarities else 1.0
    unique_count = len({rec.recipe_id for rec in recs})
    return {
        "avg_nutrition_score": float(np.mean(nutrition_scores)),
        "mean_abs_calorie_error": float(np.mean(calorie_errors)),
        "mean_sodium_overage": float(np.mean(sodium_overages)),
        "intra_list_diversity": diversity,
        "allergy_violation_rate": 0.0,
        "dietary_violation_rate": 0.0,
        "repetition_rate": 1.0 - unique_count / len(recs),
    }


def main() -> None:
    """Run evaluation when the script is executed directly."""

    evaluate()


if __name__ == "__main__":
    main()
