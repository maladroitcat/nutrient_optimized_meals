"""Streamlit session-state helpers."""

from __future__ import annotations

import json
from dataclasses import asdict

import streamlit as st

from recommender.feedback import default_feedback_weights
from recommender.schemas import DailyNutritionState, UserProfile


def init_session_state() -> None:
    """Initialize Streamlit session state."""

    st.session_state.setdefault("profile", UserProfile())
    st.session_state.setdefault("daily_state", DailyNutritionState())
    st.session_state.setdefault("feedback_weights", default_feedback_weights())
    st.session_state.setdefault("next_meal_slot_rejections", set())
    st.session_state.setdefault("daily_plan", None)
    st.session_state.setdefault("weekly_plan", None)
    st.session_state.setdefault("profile_complete", False)
    st.session_state.setdefault("onboarding_step", 0)
    st.session_state.setdefault("onboarding_answers", {})


def profile_to_json(profile: UserProfile) -> str:
    """Serialize a profile for export."""

    data = asdict(profile)
    for key, value in data.items():
        if isinstance(value, set):
            data[key] = sorted(value)
    return json.dumps(data, indent=2)


def profile_from_dict(data: dict) -> UserProfile:
    """Create a profile from imported data."""

    set_fields = ["allergies", "other_allergies", "favorite_foods", "disliked_foods", "excluded_foods"]
    for field in set_fields:
        data[field] = set(data.get(field, []))
    return UserProfile(**data)
