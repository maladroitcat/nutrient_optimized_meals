"""Reusable profile onboarding flow."""

from __future__ import annotations

import streamlit as st

from recommender.normalization import normalize_allergen, parse_csv_terms
from recommender.schemas import UserProfile

ALLERGY_OPTIONS = ["peanuts", "tree_nuts", "milk", "eggs", "wheat", "soy", "fish", "shellfish", "sesame"]

QUESTION_STEPS = [
    {
        "key": "daily_calories",
        "title": "First up: what is your daily calorie goal?",
        "help": "Nutrient Optimized Meals will use this as the main target when building meals.",
        "kind": "number",
        "required": True,
        "min": 800,
        "max": 5000,
        "step": 50,
        "default": 1600,
        "unit": "calories/day",
    },
    {
        "key": "protein_g",
        "title": "Do you have a protein goal?",
        "help": "Skip this if you are not tracking protein.",
        "kind": "optional_number",
        "required": False,
        "min": 0,
        "max": 350,
        "step": 5,
        "default": 120,
        "unit": "g/day",
    },
    {
        "key": "carbs_g",
        "title": "Any carb target?",
        "help": "Totally fine to skip. Nutrient Optimized Meals will ignore carbs if you do.",
        "kind": "optional_number",
        "required": False,
        "min": 0,
        "max": 700,
        "step": 5,
        "default": 220,
        "unit": "g/day",
    },
    {
        "key": "fat_g",
        "title": "Any fat target?",
        "help": "Skip this if fat is not something you are tracking.",
        "kind": "optional_number",
        "required": False,
        "min": 0,
        "max": 250,
        "step": 5,
        "default": 70,
        "unit": "g/day",
    },
    {
        "key": "fiber_g",
        "title": "Want Nutrient Optimized Meals to aim for fiber?",
        "help": "Optional, but useful if fiber is part of your goal.",
        "kind": "optional_number",
        "required": False,
        "min": 0,
        "max": 100,
        "step": 1,
        "default": 28,
        "unit": "g/day",
    },
    {
        "key": "sodium_max_mg",
        "title": "Any sodium limit?",
        "help": "Skip this if you are not watching sodium.",
        "kind": "optional_number",
        "required": False,
        "min": 200,
        "max": 6000,
        "step": 50,
        "default": 2300,
        "unit": "mg/day",
    },
    {
        "key": "dietary_pattern",
        "title": "Any eating style Nutrient Optimized Meals should follow?",
        "help": "Optional. Choose one only if it matters for your meals.",
        "kind": "optional_select",
        "required": False,
        "options": ["Vegan", "Vegetarian", "Pescatarian", "Kosher-compatible", "Halal-compatible"],
        "default": None,
    },
    {
        "key": "allergies",
        "title": "Any allergies Nutrient Optimized Meals should avoid?",
        "help": "Please answer this one. Pick allergies or choose “No allergies.”",
        "kind": "allergies",
        "required": True,
        "options": ALLERGY_OPTIONS,
    },
    {
        "key": "other_allergies",
        "title": "Any other allergies?",
        "help": "Optional. Nutrient Optimized Meals can only filter allergy tags that exist in the recipe list.",
        "kind": "text",
        "required": False,
    },
    {
        "key": "favorite_foods",
        "title": "Any foods you love?",
        "help": "Optional. Add a few favorites, comma-separated.",
        "kind": "text",
        "required": False,
    },
    {
        "key": "disliked_foods",
        "title": "Anything you are not wild about?",
        "help": "Optional. Nutrient Optimized Meals will treat these as gentle dislikes, not strict bans.",
        "kind": "text",
        "required": False,
    },
    {
        "key": "excluded_foods",
        "title": "Anything Nutrient Optimized Meals should never suggest?",
        "help": "Optional. These are foods Nutrient Optimized Meals will skip entirely.",
        "kind": "text",
        "required": False,
    },
    {
        "key": "meals_per_day",
        "title": "How many meals do you want each day?",
        "help": "Nutrient Optimized Meals uses this to split your daily goal into meal-sized targets.",
        "kind": "slider",
        "required": True,
        "min": 2,
        "max": 6,
        "default": 3,
    },
]


def render_onboarding_wizard() -> bool:
    """Render one onboarding question at a time."""

    _ensure_draft_answers()
    step_index = st.session_state.onboarding_step
    total_steps = len(QUESTION_STEPS) + 1
    st.progress((step_index + 1) / total_steps)
    st.caption(f"Question {step_index + 1} of {total_steps}")

    if step_index < len(QUESTION_STEPS):
        return _render_question_step(QUESTION_STEPS[step_index])
    return _render_review_step()


def render_profile_summary(profile: UserProfile) -> None:
    """Show a friendly profile summary without raw JSON."""

    st.markdown("#### Your Nutrient Optimized Meals setup")
    left, right = st.columns(2)
    with left:
        st.metric("Calories", f"{profile.daily_calories:.0f}/day")
        st.write(_goal_line("Protein", profile.protein_g, "g/day"))
        st.write(_goal_line("Carbs", profile.carbs_g, "g/day"))
        st.write(_goal_line("Fat", profile.fat_g, "g/day"))
        st.write(_goal_line("Fiber", profile.fiber_g, "g/day"))
        st.write(_goal_line("Sodium", profile.sodium_max_mg, "mg/day", prefix="under "))
    with right:
        st.metric("Meals", f"{profile.meals_per_day}/day")
        st.write(f"**Eating style:** {profile.dietary_pattern if profile.dietary_pattern != 'None' else 'No special style'}")
        st.write(f"**Allergies:** {_format_terms(profile.allergies, empty='No allergies')}")
        st.write(f"**Favorites:** {_format_terms(profile.favorite_foods)}")
        st.write(f"**Gentle dislikes:** {_format_terms(profile.disliked_foods)}")
        st.write(f"**Never suggest:** {_format_terms(profile.excluded_foods)}")


def _ensure_draft_answers() -> None:
    """Seed onboarding draft answers from the current saved profile."""

    profile: UserProfile = st.session_state.profile
    defaults = {
        "daily_calories": int(profile.daily_calories),
        "protein_g": profile.protein_g,
        "carbs_g": profile.carbs_g,
        "fat_g": profile.fat_g,
        "fiber_g": profile.fiber_g,
        "sodium_max_mg": profile.sodium_max_mg,
        "dietary_pattern": None if profile.dietary_pattern == "None" else profile.dietary_pattern,
        "allergies": sorted(profile.allergies),
        "no_allergies": not bool(profile.allergies),
        "other_allergies": ", ".join(sorted(profile.other_allergies)),
        "favorite_foods": ", ".join(sorted(profile.favorite_foods)),
        "disliked_foods": ", ".join(sorted(profile.disliked_foods)),
        "excluded_foods": ", ".join(sorted(profile.excluded_foods)),
        "meals_per_day": int(profile.meals_per_day),
    }
    answers = st.session_state.onboarding_answers
    for key, value in defaults.items():
        answers.setdefault(key, value)


def _render_question_step(step: dict) -> bool:
    """Render one wizard question and handle back/next navigation."""

    answers = st.session_state.onboarding_answers
    key = step["key"]

    st.markdown(f"### {step['title']}")
    st.write(step["help"])

    value = _render_input(step, answers.get(key), answers)
    cols = st.columns([1, 1, 4])
    back = cols[0].button("Back", disabled=st.session_state.onboarding_step == 0, key=f"back_{key}")
    next_clicked = cols[1].button("Next", type="primary", key=f"next_{key}")

    if back:
        _save_answer(step, value)
        st.session_state.onboarding_step = max(st.session_state.onboarding_step - 1, 0)
        st.rerun()

    if next_clicked:
        _save_answer(step, value)
        if _answer_is_valid(step):
            st.session_state.onboarding_step = min(st.session_state.onboarding_step + 1, len(QUESTION_STEPS))
            st.rerun()
        st.warning("This one needs an answer before Nutrient Optimized Meals can keep going.")

    _render_answer_chips()
    return False


def _render_input(step: dict, current_value, answers: dict):
    """Render the Streamlit input widget for a question definition."""

    kind = step["kind"]
    key = step["key"]
    widget_key = f"input_{key}"
    if kind == "number":
        return st.number_input(
            "Your answer",
            min_value=step["min"],
            max_value=step["max"],
            value=int(current_value or step["default"]),
            step=step["step"],
            key=widget_key,
        )
    if kind == "optional_number":
        no_preference = st.checkbox("No preference", value=current_value is None, key=f"{widget_key}_skip")
        if no_preference:
            st.caption("Easy. Nutrient Optimized Meals will ignore this when matching meals.")
            return None
        return st.number_input(
            "Your answer",
            min_value=step["min"],
            max_value=step["max"],
            value=int(current_value or step["default"]),
            step=step["step"],
            key=widget_key,
        )
    if kind == "optional_select":
        options = ["No preference", *step["options"]]
        selected = current_value if current_value else "No preference"
        return st.selectbox("Your answer", options, index=options.index(selected), key=widget_key)
    if kind == "allergies":
        no_allergies = st.checkbox("No allergies", value=bool(answers.get("no_allergies", False)), key=f"{widget_key}_none")
        selected = st.multiselect(
            "Pick any that apply",
            step["options"],
            default=list(current_value or []),
            disabled=no_allergies,
            key=widget_key,
        )
        return {"selected": [] if no_allergies else selected, "no_allergies": no_allergies}
    if kind == "slider":
        return st.slider("Your answer", step["min"], step["max"], int(current_value or step["default"]), key=widget_key)
    return st.text_input("Your answer", value=str(current_value or ""), key=widget_key)


def _save_answer(step: dict, value) -> None:
    """Persist the current question answer into session draft state."""

    answers = st.session_state.onboarding_answers
    if step["kind"] == "allergies":
        answers["allergies"] = value["selected"]
        answers["no_allergies"] = value["no_allergies"]
        return
    if step["kind"] == "optional_select":
        answers[step["key"]] = None if value == "No preference" else value
        return
    answers[step["key"]] = value


def _answer_is_valid(step: dict) -> bool:
    """Return whether the current answer satisfies required setup rules."""

    if step["key"] == "allergies":
        answers = st.session_state.onboarding_answers
        return bool(answers.get("no_allergies")) or bool(answers.get("allergies"))
    return True


def _render_answer_chips() -> None:
    """Show a compact summary of important answers collected so far."""

    answers = st.session_state.onboarding_answers
    chips = []
    if answers.get("daily_calories"):
        chips.append(f"Calories: {answers['daily_calories']}")
    if answers.get("protein_g") is not None:
        chips.append(f"Protein: {answers['protein_g']}g")
    if answers.get("allergies") or answers.get("no_allergies"):
        chips.append("Allergies: none" if answers.get("no_allergies") else f"Allergies: {', '.join(answers.get('allergies', []))}")
    if answers.get("meals_per_day"):
        chips.append(f"Meals: {answers['meals_per_day']}/day")
    if chips:
        st.caption("So far: " + "  •  ".join(chips))


def _render_review_step() -> bool:
    """Render the final review screen and save the completed profile."""

    st.markdown("### Looks good?")
    answers = st.session_state.onboarding_answers
    _render_macro_warning(answers)
    render_profile_summary(_profile_from_answers(answers))

    cols = st.columns([1, 1, 4])
    if cols[0].button("Back"):
        st.session_state.onboarding_step = len(QUESTION_STEPS) - 1
        st.rerun()

    if cols[1].button("Save profile", type="primary"):
        st.session_state.profile = _profile_from_answers(answers)
        st.session_state.profile_complete = True
        st.session_state.onboarding_step = 0
        st.session_state.onboarding_answers = {}
        st.success("Profile saved. Let’s find something tasty.")
        return True

    return False


def _render_macro_warning(answers: dict) -> None:
    """Warn when macro targets imply calories far from the calorie goal."""

    macro_values = [answers.get("protein_g"), answers.get("carbs_g"), answers.get("fat_g")]
    if any(value is None for value in macro_values):
        return
    implied_calories = int(answers["protein_g"]) * 4 + int(answers["carbs_g"]) * 4 + int(answers["fat_g"]) * 9
    daily_calories = int(answers["daily_calories"])
    if abs(implied_calories - daily_calories) / max(daily_calories, 1) > 0.15:
        st.info(
            "Tiny heads-up: your macro goals do not line up perfectly with your calorie goal. "
            "Nutrient Optimized Meals will keep your answers as-is."
        )


def _profile_from_answers(answers: dict) -> UserProfile:
    """Convert wizard draft answers into a normalized user profile."""

    normalized_other = {normalize_allergen(value) for value in parse_csv_terms(str(answers.get("other_allergies", "")))}
    normalized_allergies = {normalize_allergen(value) for value in answers.get("allergies", [])}.union(normalized_other)
    dietary_pattern = answers.get("dietary_pattern") or "None"
    saved_dietary_pattern = dietary_pattern if dietary_pattern in {"None", "Vegan", "Vegetarian", "Pescatarian"} else "None"
    return UserProfile(
        daily_calories=float(answers["daily_calories"]),
        protein_g=_optional_float(answers.get("protein_g")),
        carbs_g=_optional_float(answers.get("carbs_g")),
        fat_g=_optional_float(answers.get("fat_g")),
        fiber_g=_optional_float(answers.get("fiber_g")),
        sodium_max_mg=_optional_float(answers.get("sodium_max_mg")),
        dietary_pattern=saved_dietary_pattern,
        allergies=normalized_allergies,
        other_allergies=normalized_other,
        favorite_foods=parse_csv_terms(str(answers.get("favorite_foods", ""))),
        disliked_foods=parse_csv_terms(str(answers.get("disliked_foods", ""))),
        excluded_foods=parse_csv_terms(str(answers.get("excluded_foods", ""))),
        meals_per_day=int(answers["meals_per_day"]),
    )


def _optional_float(value) -> float | None:
    """Convert optional numeric input to float while preserving skipped values."""

    if value in (None, ""):
        return None
    return float(value)


def _goal_line(label: str, value: float | None, unit: str, prefix: str = "") -> str:
    """Format one nutrition goal for the profile summary."""

    if value is None:
        return f"**{label}:** no target"
    return f"**{label}:** {prefix}{value:.0f} {unit}"


def _format_terms(values: set[str], empty: str = "No preference") -> str:
    """Format a set of user-entered terms for display."""

    if not values:
        return empty
    return ", ".join(sorted(values))
