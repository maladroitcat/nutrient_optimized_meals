"""Recipe similarity functions for diversity reranking."""

from __future__ import annotations

import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

from recommender.nutrition_scoring import clamp


def jaccard(left: list[str], right: list[str]) -> float:
    """Calculate Jaccard similarity for two lists."""

    left_set = set(left)
    right_set = set(right)
    if not left_set and not right_set:
        return 0.0
    return len(left_set.intersection(right_set)) / len(left_set.union(right_set))


def recipe_similarity(
    left: pd.Series,
    right: pd.Series,
    recipe_matrix=None,
    left_index: int | None = None,
    right_index: int | None = None,
) -> float:
    """Composite item similarity used by MMR."""

    text_cosine = 0.0
    if recipe_matrix is not None and left_index is not None and right_index is not None:
        text_cosine = float(cosine_similarity(recipe_matrix[left_index], recipe_matrix[right_index])[0][0])
    ingredient_score = jaccard(left.get("ingredient_list", []), right.get("ingredient_list", []))
    protein_score = float(left.get("primary_protein") == right.get("primary_protein"))
    cuisine_score = float(left.get("cuisine") == right.get("cuisine"))
    tag_score = jaccard(left.get("tag_list", []), right.get("tag_list", []))
    return clamp(
        0.45 * text_cosine
        + 0.20 * ingredient_score
        + 0.15 * protein_score
        + 0.10 * cuisine_score
        + 0.10 * tag_score
    )

