"""Central configuration for the NOM recommender."""

from __future__ import annotations

from dataclasses import dataclass, field

DATA_RAW_PATH = "data/raw/NOM_dummy_recipes.csv"
DATA_PROCESSED_PATH = "data/processed/recipes_processed.csv"
SYNTHETIC_USERS_PATH = "data/processed/synthetic_users.csv"
VECTORIZER_PATH = "models/tfidf_vectorizer.joblib"
LOGO_PATH = "app/assets/nom_logo.png"

NUTRIENT_COLUMNS = {
    "calories": "calories_kcal",
    "protein": "protein_g",
    "carbs": "carbs_g",
    "fat": "fat_g",
    "fiber": "fiber_g",
    "sodium": "sodium_mg",
}

MEAL_SLOTS = {
    2: [("lunch", "Lunch"), ("dinner", "Dinner")],
    3: [("breakfast", "Breakfast"), ("lunch", "Lunch"), ("dinner", "Dinner")],
    4: [("breakfast", "Breakfast"), ("lunch", "Lunch"), ("snack_1", "Snack"), ("dinner", "Dinner")],
    5: [
        ("breakfast", "Breakfast"),
        ("snack_1", "Snack"),
        ("lunch", "Lunch"),
        ("snack_2", "Snack"),
        ("dinner", "Dinner"),
    ],
    6: [
        ("breakfast", "Breakfast"),
        ("snack_1", "Snack"),
        ("lunch", "Lunch"),
        ("snack_2", "Snack"),
        ("dinner", "Dinner"),
        ("snack_3", "Snack"),
    ],
}

FOOD_ALIASES = {
    "garbanzo beans": "chickpeas",
    "garbanzo": "chickpeas",
    "chickpea": "chickpeas",
    "bell peppers": "bell pepper",
    "greek yoghurt": "greek yogurt",
    "yoghurt": "yogurt",
    "dairy": "milk",
    "peanut": "peanuts",
}

ALLERGEN_ALIASES = {
    "peanut": "peanuts",
    "peanuts": "peanuts",
    "tree nuts": "tree_nuts",
    "tree_nuts": "tree_nuts",
    "milk": "milk",
    "dairy": "milk",
    "eggs": "eggs",
    "egg": "eggs",
    "wheat": "wheat",
    "soy": "soy",
    "fish": "fish",
    "shellfish": "shellfish",
    "sesame": "sesame",
}


@dataclass(frozen=True)
class ScoringConfig:
    """Weights and constants for scoring."""

    calorie_weight: float = 0.20
    protein_weight: float = 0.20
    carbs_weight: float = 0.15
    fat_weight: float = 0.15
    fiber_weight: float = 0.20
    sodium_weight: float = 0.10
    nutrition_weight: float = 0.65
    preference_weight: float = 0.25
    convenience_weight: float = 0.10
    mmr_lambda: float = 0.75
    epsilon: float = 1e-6

    nutrient_weights: dict[str, float] = field(
        default_factory=lambda: {
            "calories": 0.20,
            "protein": 0.20,
            "carbs": 0.15,
            "fat": 0.15,
            "fiber": 0.20,
            "sodium": 0.10,
        }
    )


DEFAULT_CONFIG = ScoringConfig()
