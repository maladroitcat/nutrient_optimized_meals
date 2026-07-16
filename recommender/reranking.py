"""Diversity-aware reranking."""

from __future__ import annotations

import pandas as pd

from recommender.config import DEFAULT_CONFIG, ScoringConfig
from recommender.similarity import recipe_similarity


class DiversityReranker:
    """Greedy MMR reranker."""

    def __init__(self, config: ScoringConfig = DEFAULT_CONFIG, recipe_matrix=None):
        """Store reranking settings and optional recipe text matrix."""

        self.config = config
        self.recipe_matrix = recipe_matrix

    def rerank(self, scored: pd.DataFrame, top_k: int = 5, existing: list[pd.Series] | None = None) -> pd.DataFrame:
        """Select top recipes using relevance penalized by similarity."""

        if scored.empty:
            return scored
        selected_rows: list[pd.Series] = list(existing or [])
        chosen_indices: list[int] = []
        candidates = list(scored.index)

        while candidates and len(chosen_indices) < top_k:
            best_index = None
            best_score = -10.0
            for idx in candidates:
                candidate = scored.loc[idx]
                max_similarity = 0.0
                for selected in selected_rows:
                    sim = recipe_similarity(
                        candidate,
                        selected,
                        self.recipe_matrix,
                        int(candidate.get("catalogue_index", -1)),
                        int(selected.get("catalogue_index", -1)) if "catalogue_index" in selected else None,
                    )
                    max_similarity = max(max_similarity, sim)
                mmr = self.config.mmr_lambda * candidate["base_relevance_score"] - (
                    1 - self.config.mmr_lambda
                ) * max_similarity
                if mmr > best_score:
                    best_score = mmr
                    best_index = idx
            if best_index is None:
                break
            chosen_indices.append(best_index)
            selected_rows.append(scored.loc[best_index])
            candidates.remove(best_index)

        result = scored.loc[chosen_indices].copy()
        result["reranked_position"] = range(1, len(result) + 1)
        return result.reset_index(drop=True)
