"""Profile onboarding page."""

from __future__ import annotations

import streamlit as st

from app.components import apply_nom_theme, render_disclaimer
from app.profile_form import render_onboarding_wizard, render_profile_summary
from app.state import init_session_state


def main() -> None:
    """Render profile review and restart controls."""

    apply_nom_theme()
    init_session_state()
    st.title("Your Nutrient Optimized Meals Setup")
    if st.button("Restart profile setup"):
        st.session_state.profile_complete = False
        st.session_state.onboarding_step = 0
        st.session_state.onboarding_answers = {}
        st.rerun()
    if st.session_state.profile_complete:
        st.success("Your setup is ready. Restart anytime if your goals change.")
        render_profile_summary(st.session_state.profile)
    else:
        st.write("Answer each setup question one at a time. Skip what does not matter.")
        if render_onboarding_wizard():
            st.rerun()
    render_disclaimer()


if __name__ == "__main__":
    main()
