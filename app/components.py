"""Reusable Streamlit UI components."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from recommender.schemas import NoRecommendationResult, Result, UserProfile
from recommender.targets import profile_targets

DISCLAIMER = (
    "NOM is a class project, not medical advice. Please double-check ingredients and labels for allergies."
)


def apply_nom_theme() -> None:
    """Apply lightweight NOM styling."""

    st.markdown(
        """
        <style>
        :root {
            --nom-green: #2f8f46;
            --nom-lime: #8bc53f;
            --nom-deep: #214532;
            --nom-coral: #f47b5f;
            --nom-cream: #fffdf5;
            --nom-card: #f6faef;
        }
        .stApp {
            background: linear-gradient(180deg, #fffdf7 0%, #f7fbef 100%);
            color: var(--nom-deep);
        }
        h1, h2, h3 {
            color: var(--nom-deep);
        }
        div[data-testid="stMetric"] {
            background: rgba(255, 255, 255, 0.72);
            border: 1px solid rgba(139, 197, 63, 0.25);
            border-radius: 12px;
            padding: 0.75rem;
        }
        .nom-card {
            background: rgba(255, 255, 255, 0.78);
            border: 1px solid rgba(47, 143, 70, 0.18);
            border-radius: 16px;
            padding: 1rem;
            box-shadow: 0 8px 24px rgba(33, 69, 50, 0.07);
        }
        .nom-chip {
            display: inline-block;
            background: #e8f5d8;
            border: 1px solid rgba(47, 143, 70, 0.2);
            border-radius: 999px;
            padding: 0.25rem 0.65rem;
            margin: 0.15rem;
            color: var(--nom-deep);
            font-size: 0.9rem;
        }
        .nom-coral {
            color: var(--nom-coral);
            font-weight: 700;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_disclaimer() -> None:
    """Render the app-wide educational-use disclaimer."""

    st.caption(DISCLAIMER)


def render_recipe_card(result: Result, key_prefix: str = "recipe") -> None:
    """Render a recommendation or empty state."""

    if isinstance(result, NoRecommendationResult):
        st.warning("NOM could not find a meal that fits everything you picked.")
        st.write("What NOM kept in mind:", ", ".join(result.active_constraints) or "your setup")
        for suggestion in result.suggestions:
            st.write(f"- {suggestion}")
        return

    recipe = result.recipe
    st.subheader(recipe["recipe_name"])
    st.caption(f"{recipe['meal_type']} • {recipe['cuisine']} • {recipe['dietary_pattern']} • {recipe['prep_minutes']} min")
    cols = st.columns(6)
    metrics = [
        ("Calories", recipe["calories_kcal"]),
        ("Protein", f"{recipe['protein_g']} g"),
        ("Carbs", f"{recipe['carbs_g']} g"),
        ("Fat", f"{recipe['fat_g']} g"),
        ("Fiber", f"{recipe['fiber_g']} g"),
        ("Sodium", f"{recipe['sodium_mg']} mg"),
    ]
    for col, (label, value) in zip(cols, metrics, strict=False):
        col.metric(label, value)
    st.write("**Why this fits:**")
    for reason in result.explanation:
        st.write(f"- {reason}")
    with st.expander("Ingredients and allergy notes"):
        st.write("Ingredients:", ", ".join(recipe.get("ingredient_list", [])))
        allergens = recipe.get("allergen_list", [])
        st.write("Allergy tags:", ", ".join(allergens) if allergens else "None listed")
        st.write("No listed allergy conflicts were found in NOM’s recipe list.")
        st.write(
            f"Meal match: {result.scores['base_relevance_score'] * 100:.0f}% "
            f"(nutrition {result.scores['nutrition_score'] * 100:.0f}%, taste {result.scores['preference_score'] * 100:.0f}%)."
        )


def render_totals(totals: dict[str, float], profile: UserProfile) -> None:
    """Render planned totals against profile targets."""

    targets = profile_targets(profile)
    cols = st.columns(6)
    labels = [
        ("Calories", "calories", "kcal"),
        ("Protein", "protein", "g"),
        ("Carbs", "carbs", "g"),
        ("Fat", "fat", "g"),
        ("Fiber", "fiber", "g"),
        ("Sodium", "sodium", "mg"),
    ]
    for col, (label, key, unit) in zip(cols, labels, strict=False):
        target = targets[key]
        delta = "no target" if target is None else f"target {target:.0f}"
        col.metric(label, f"{totals.get(key, 0):.0f} {unit}", delta)


def recipe_lookup(recipes: pd.DataFrame, recipe_id: str) -> dict | None:
    """Return one recipe record by ID, or None when it is missing."""

    match = recipes[recipes["recipe_id"] == recipe_id]
    if match.empty:
        return None
    return match.iloc[0].to_dict()
