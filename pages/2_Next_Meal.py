"""Next meal recommendation page."""

from __future__ import annotations

import streamlit as st

from app.components import apply_nom_theme, render_disclaimer, render_recipe_card
from app.state import init_session_state
from main import load_engine, load_recipes, profile_compatible_recipes
from recommender.feedback import update_feedback_weights
from recommender.schemas import DailyNutritionState, MealSlot, RecommendationResult
from recommender.targets import remaining_daily_targets, target_for_next_meal


def main() -> None:
    """Render the next-meal recommender workflow."""

    apply_nom_theme()
    init_session_state()
    if not st.session_state.profile_complete:
        st.warning("A quick setup comes first, then NOM can start matching meals.")
        st.page_link("main.py", label="Start setup", icon=":material/arrow_back:")
        st.stop()
    engine = load_engine()
    recipes = profile_compatible_recipes(load_recipes())
    profile = st.session_state.profile
    state: DailyNutritionState = st.session_state.daily_state

    st.title("Find my next meal")

    with st.expander("What have you already eaten today?", expanded=True):
        cols = st.columns(3)
        state.calories_consumed = cols[0].number_input("Calories consumed", 0.0, 10000.0, float(state.calories_consumed), 50.0)
        state.protein_consumed_g = cols[1].number_input("Protein consumed (g)", 0.0, 500.0, float(state.protein_consumed_g), 5.0)
        state.carbs_consumed_g = cols[2].number_input("Carbs consumed (g)", 0.0, 1000.0, float(state.carbs_consumed_g), 5.0)
        cols = st.columns(3)
        state.fat_consumed_g = cols[0].number_input("Fat consumed (g)", 0.0, 500.0, float(state.fat_consumed_g), 5.0)
        state.fiber_consumed_g = cols[1].number_input("Fiber consumed (g)", 0.0, 200.0, float(state.fiber_consumed_g), 1.0)
        state.sodium_consumed_mg = cols[2].number_input("Sodium consumed (mg)", 0.0, 10000.0, float(state.sodium_consumed_mg), 50.0)
        state.meals_consumed = st.number_input("Meals consumed today", 0, 6, int(state.meals_consumed), 1)
        st.session_state.daily_state = state

        selected_recipe = st.selectbox(
            "Or add a meal from Nutrient Optimized Meals",
            [""] + recipes["recipe_name"].tolist(),
        )
        if st.button("Add selected recipe to consumed totals") and selected_recipe:
            row = recipes[recipes["recipe_name"] == selected_recipe].iloc[0]
            state.calories_consumed += float(row["calories_kcal"])
            state.protein_consumed_g += float(row["protein_g"])
            state.carbs_consumed_g += float(row["carbs_g"])
            state.fat_consumed_g += float(row["fat_g"])
            state.fiber_consumed_g += float(row["fiber_g"])
            state.sodium_consumed_mg += float(row["sodium_mg"])
            state.meals_consumed += 1
            st.rerun()

    st.subheader("What is left for today")
    remaining = remaining_daily_targets(profile, state)
    cols = st.columns(6)
    for col, (label, key) in zip(cols, [("Calories", "calories"), ("Protein", "protein"), ("Carbs", "carbs"), ("Fat", "fat"), ("Fiber", "fiber"), ("Sodium allowance", "sodium")], strict=False):
        value = remaining[key]
        col.metric(label, "no target" if value is None else f"{value:.0f}")

    meal_type = st.selectbox("What kind of meal are you looking for?", ["Breakfast", "Lunch", "Dinner", "Snack"])
    slot = MealSlot("next_meal", meal_type, rejected_recipe_ids=st.session_state.next_meal_slot_rejections)
    target = target_for_next_meal(profile, state)
    result = engine.recommend(profile, target, meal_type, slot=slot, feedback_weights=st.session_state.feedback_weights)[0]
    render_recipe_card(result, "next")

    if isinstance(result, RecommendationResult):
        cols = st.columns(2)
        if cols[0].button("Looks good"):
            update_feedback_weights(st.session_state.feedback_weights, result.recipe, "selected", persistent=True)
            st.success("Saved. NOM will remember what you liked for this session.")
        if cols[1].button("Show me another"):
            reason = st.selectbox(
                "Reason",
                [
                    "Just show me another option",
                    "I do not like this meal",
                    "Too much preparation",
                    "Too many calories",
                    "Too much sodium",
                    "I recently ate something similar",
                    "Not in the mood for this",
                ],
            )
            st.session_state.next_meal_slot_rejections.add(result.recipe_id)
            if reason != "Just show me another option":
                update_feedback_weights(st.session_state.feedback_weights, result.recipe, "rejected", persistent=False)
            st.rerun()

    if st.button("Clear skipped meals"):
        st.session_state.next_meal_slot_rejections = set()
        st.rerun()
    render_disclaimer()


if __name__ == "__main__":
    main()
