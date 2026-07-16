"""Weekly meal planning page."""

from __future__ import annotations

from collections import Counter

import streamlit as st

from app.components import apply_nom_theme, render_disclaimer, render_recipe_card, render_totals
from app.state import init_session_state
from main import load_engine
from recommender.planner import plan_week
from recommender.schemas import RecommendationResult


def main() -> None:
    """Render the seven-day meal planner and weekly repeat summary."""

    apply_nom_theme()
    init_session_state()
    if not st.session_state.profile_complete:
        st.warning("A quick setup comes first, then NOM can plan your week.")
        st.page_link("main.py", label="Start setup", icon=":material/arrow_back:")
        st.stop()
    engine = load_engine()
    profile = st.session_state.profile
    st.session_state.setdefault("weekly_rejections", {})
    st.title("Plan the week")

    if st.button("Build my week") or st.session_state.weekly_plan is None:
        st.session_state.weekly_rejections = {}
        with st.spinner("Filling the fridge calendar..."):
            st.session_state.weekly_plan = plan_week(engine, profile, feedback_weights=st.session_state.feedback_weights)

    week_slots, results, daily_totals = st.session_state.weekly_plan
    repeated_meals = [
        str(result.recipe["recipe_name"])
        for result in results.values()
        if isinstance(result, RecommendationResult)
    ]
    counts = Counter(repeated_meals)
    st.write("Repeats this week:", ", ".join(f"{meal}: {count}" for meal, count in counts.items()) or "none")

    tabs = st.tabs([f"Day {idx + 1}" for idx in range(7)])
    for day_idx, tab in enumerate(tabs):
        with tab:
            render_totals(daily_totals[day_idx], profile)
            for slot in week_slots[day_idx]:
                key = f"day_{day_idx}_{slot.slot_id}"
                result = results.get(key)
                with st.container(border=True):
                    st.markdown(f"### {slot.display_name}")
                    if result:
                        render_recipe_card(result, key)
                    if isinstance(result, RecommendationResult) and st.button("Swap this", key=f"week_regen_{key}"):
                        st.session_state.weekly_rejections.setdefault(key, set()).add(result.recipe_id)
                        st.session_state.weekly_plan = plan_week(
                            engine,
                            profile,
                            rejected_by_slot=st.session_state.weekly_rejections,
                            feedback_weights=st.session_state.feedback_weights,
                        )
                        st.rerun()
    cols = st.columns(2)
    if cols[0].button("Refresh the week"):
        st.session_state.weekly_rejections = {}
        st.session_state.weekly_plan = plan_week(engine, profile, feedback_weights=st.session_state.feedback_weights)
        st.rerun()
    if cols[1].button("Start fresh"):
        st.session_state.weekly_rejections = {}
        st.session_state.weekly_plan = None
        st.rerun()
    render_disclaimer()


if __name__ == "__main__":
    main()
