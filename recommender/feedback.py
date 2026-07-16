"""Feedback updates and session preference weights."""

from __future__ import annotations

from recommender.nutrition_scoring import clamp

WEIGHT_KEYS = ("cuisine_weights", "ingredient_weights", "protein_weights", "tag_weights")


def default_feedback_weights() -> dict[str, dict[str, float]]:
    """Return empty feedback weights."""

    return {key: {} for key in WEIGHT_KEYS}


def update_feedback_weights(
    weights: dict[str, dict[str, float]],
    recipe: dict,
    action: str,
    persistent: bool = True,
) -> dict[str, dict[str, float]]:
    """Update lightweight preference weights from selected or rejected recipes."""

    if not persistent:
        return weights
    delta = 0.08 if action == "selected" else -0.08
    updates = {
        "cuisine_weights": [recipe.get("cuisine", "")],
        "protein_weights": [recipe.get("primary_protein", "")],
        "ingredient_weights": recipe.get("ingredient_list", [])[:3],
        "tag_weights": recipe.get("tag_list", [])[:3],
    }
    for key, values in updates.items():
        weights.setdefault(key, {})
        for value in values:
            if not value:
                continue
            weights[key][value] = clamp(weights[key].get(value, 0.0) + delta, -1.0, 1.0)
    return weights

