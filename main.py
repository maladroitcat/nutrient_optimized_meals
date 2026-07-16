"""Streamlit entry point for Nutrient Optimized Meals."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from app.components import apply_nom_theme, render_disclaimer
from app.profile_form import render_onboarding_wizard, render_profile_summary
from app.state import init_session_state
from recommender.config import DATA_PROCESSED_PATH, LOGO_PATH
from recommender.engine import RecommendationEngine
from recommender.filtering import ConstraintFilter
from scripts.build_features import build_features


@st.cache_data
def load_recipes() -> pd.DataFrame:
    """Load processed recipes, building feature data first if needed."""

    if not Path(DATA_PROCESSED_PATH).exists():
        build_features()
    recipes = pd.read_csv(DATA_PROCESSED_PATH)
    for column in ["ingredient_list", "allergen_list", "tag_list"]:
        recipes[column] = recipes[column].fillna("").apply(lambda value: [part for part in str(value).split("|") if part])
    return recipes


@st.cache_resource
def load_engine() -> RecommendationEngine:
    """Create and cache the recommendation engine for the app session."""

    return RecommendationEngine(load_recipes())


def profile_compatible_recipes(recipes: pd.DataFrame) -> pd.DataFrame:
    """Return recipes that satisfy the active profile's hard constraints."""

    profile = st.session_state.profile
    filtered, _ = ConstraintFilter().filter(recipes, profile)
    return filtered


def setup_page() -> None:
    """Render the gated onboarding page shown before profile completion."""

    logo_col, title_col = st.columns([1, 3], vertical_alignment="center")
    logo_col.image(LOGO_PATH, width=180)
    title_col.title("Nutrient Optimized Meals")
    title_col.caption("Meal ideas that fit what matters to you.")

    st.markdown("### Let’s set up your meal match")
    st.write(
        "Answer the few things Nutrient Optimized Meals needs. "
        "If something does not matter to you, skip it and we will leave it out."
    )
    saved = render_onboarding_wizard()
    render_disclaimer()
    if saved:
        st.rerun()


def dashboard_page() -> None:
    """Render the post-onboarding home dashboard."""

    recipes = profile_compatible_recipes(load_recipes())

    st.success("You’re all set. What should Nutrient Optimized Meals help with first?")
    cols = st.columns(3, gap="large")
    with cols[0]:
        st.markdown('<div class="nom-card">', unsafe_allow_html=True)
        st.subheader("Find my next meal")
        st.write("A single meal that fits today.")
        st.page_link("pages/2_Next_Meal.py", label="Let’s eat", icon=":material/restaurant:")
        st.markdown("</div>", unsafe_allow_html=True)
    with cols[1]:
        st.markdown('<div class="nom-card">', unsafe_allow_html=True)
        st.subheader("Plan today")
        st.write("Breakfast, lunch, dinner, and snacks.")
        st.page_link("pages/3_Plan_My_Day.py", label="Build my day", icon=":material/calendar_today:")
        st.markdown("</div>", unsafe_allow_html=True)
    with cols[2]:
        st.markdown('<div class="nom-card">', unsafe_allow_html=True)
        st.subheader("Plan the week")
        st.write("Seven days with variety built in.")
        st.page_link("pages/4_Plan_My_Week.py", label="Map my week", icon=":material/date_range:")
        st.markdown("</div>", unsafe_allow_html=True)

    st.divider()
    render_profile_summary(st.session_state.profile)
    st.divider()
    st.subheader("What Nutrient Optimized Meals can pick from")
    st.write(f"{len(recipes)} recipes across breakfast, lunch, dinner, and snacks.")
    if recipes.empty:
        st.info("Nothing in the current recipe list matches your setup yet.")
    else:
        st.dataframe(
            recipes[
                ["recipe_name", "meal_type", "cuisine", "dietary_pattern", "calories_kcal", "protein_g", "sodium_mg"]
            ].head(12),
            width="stretch",
            hide_index=True,
        )
    render_disclaimer()


def main() -> None:
    """Configure Streamlit navigation and run the selected page."""

    st.set_page_config(page_title="Nutrient Optimized Meals", page_icon=LOGO_PATH, layout="wide")
    apply_nom_theme()
    init_session_state()

    if not st.session_state.profile_complete:
        page = st.navigation([st.Page(setup_page, title="Setup", icon=":material/restaurant_menu:")])
    else:
        page = st.navigation(
            [
                st.Page(dashboard_page, title="Home", icon=":material/home:"),
                st.Page("pages/1_Profile.py", title="Edit setup", icon=":material/tune:"),
                st.Page("pages/2_Next_Meal.py", title="Next meal", icon=":material/restaurant:"),
                st.Page("pages/3_Plan_My_Day.py", title="Plan today", icon=":material/calendar_today:"),
                st.Page("pages/4_Plan_My_Week.py", title="Plan week", icon=":material/date_range:"),
            ]
        )
    page.run()


if __name__ == "__main__":
    main()
