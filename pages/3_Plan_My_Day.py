"""Daily meal planning page."""

from __future__ import annotations

import streamlit as st

from app.components import apply_nom_theme, render_disclaimer, render_recipe_card, render_totals
from app.state import init_session_state
from main import load_engine
from recommender.planner import plan_day
from recommender.schemas import RecommendationResult


def main() -> None:
    """Render the greedy daily meal planner."""

    apply_nom_theme()
    init_session_state()
    if not st.session_state.profile_complete:
        st.warning("A quick setup comes first, then Nutrient Optimized Meals can plan your day.")
        st.page_link("main.py", label="Start setup", icon=":material/arrow_back:")
        st.stop()
    engine = load_engine()
    profile = st.session_state.profile
    st.session_state.setdefault("daily_rejections", {})
    st.title("Plan today")

    if st.button("Build my day") or st.session_state.daily_plan is None:
        st.session_state.daily_rejections = {}
        st.session_state.daily_plan = plan_day(engine, profile, feedback_weights=st.session_state.feedback_weights)

    slots, results, totals = st.session_state.daily_plan
    render_totals(totals, profile)
    st.divider()
    for slot in slots:
        with st.container(border=True):
            st.markdown(f"### {slot.display_name}")
            result = results.get(slot.slot_id)
            if result:
                render_recipe_card(result, f"day_{slot.slot_id}")
            cols = st.columns(3)
            if isinstance(result, RecommendationResult):
                if cols[0].button("Keep this", key=f"lock_{slot.slot_id}"):
                    slot.locked = True
                    st.success("Kept.")
                if cols[1].button("Swap this", key=f"regen_{slot.slot_id}"):
                    st.session_state.daily_rejections.setdefault(slot.slot_id, set()).add(result.recipe_id)
                    locked = {
                        kept_slot.slot_id: kept_slot.selected_recipe_id
                        for kept_slot in slots
                        if kept_slot.locked and kept_slot.selected_recipe_id
                    }
                    st.session_state.daily_plan = plan_day(
                        engine,
                        profile,
                        locked=locked,
                        rejected_by_slot=st.session_state.daily_rejections,
                        feedback_weights=st.session_state.feedback_weights,
                    )
                    st.rerun()
            if cols[2].button("Start fresh", key=f"start_{slot.slot_id}"):
                st.session_state.daily_rejections = {}
                st.session_state.daily_plan = None
                st.rerun()
    render_disclaimer()


if __name__ == "__main__":
    main()
