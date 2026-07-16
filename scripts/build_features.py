"""Prepare NOM recipe data and TF-IDF features."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer

from recommender.config import DATA_PROCESSED_PATH, DATA_RAW_PATH, VECTORIZER_PATH
from recommender.normalization import normalize_allergen, normalize_text, split_pipe

REQUIRED_COLUMNS = {
    "recipe_id",
    "recipe_name",
    "meal_type",
    "cuisine",
    "dietary_pattern",
    "primary_protein",
    "served",
    "ingredients",
    "allergens",
    "calories_kcal",
    "protein_g",
    "carbs_g",
    "fat_g",
    "fiber_g",
    "sodium_mg",
    "estimated_cost_usd",
    "prep_minutes",
    "difficulty_1_to_3",
    "tags",
}


def build_features(raw_path: str = DATA_RAW_PATH, output_path: str = DATA_PROCESSED_PATH) -> pd.DataFrame:
    """Validate, normalize, and save the processed recipe catalogue."""

    recipes = pd.read_csv(raw_path)
    missing = sorted(REQUIRED_COLUMNS - set(recipes.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    recipes = recipes.drop_duplicates("recipe_id").copy()
    recipes["dietary_pattern"] = recipes["dietary_pattern"].fillna("None").replace("", "None")
    for column in ["meal_type", "cuisine", "dietary_pattern", "served"]:
        recipes[column] = recipes[column].fillna("None").astype(str).str.strip()

    recipes["ingredient_list"] = recipes["ingredients"].apply(split_pipe)
    recipes["allergen_list"] = recipes["allergens"].apply(lambda value: [normalize_allergen(part) for part in split_pipe(value)])
    recipes["tag_list"] = recipes["tags"].apply(split_pipe)
    recipes["primary_protein"] = recipes["primary_protein"].apply(normalize_text)
    recipes["catalogue_index"] = range(len(recipes))

    recipes["is_vegan"] = recipes["dietary_pattern"].eq("Vegan")
    recipes["is_vegetarian"] = recipes["dietary_pattern"].isin(["Vegan", "Vegetarian"])
    recipes["is_pescatarian"] = recipes["dietary_pattern"].isin(["Vegan", "Vegetarian", "Pescatarian"])
    recipes["ingredient_count"] = recipes["ingredient_list"].apply(len)
    recipes["allergen_count"] = recipes["allergen_list"].apply(len)
    recipes["searchable_text"] = recipes.apply(make_searchable_text, axis=1)

    serializable = recipes.copy()
    for column in ["ingredient_list", "allergen_list", "tag_list"]:
        serializable[column] = serializable[column].apply(lambda values: "|".join(values))

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    serializable.to_csv(output_path, index=False)

    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=1)
    vectorizer.fit(recipes["searchable_text"].fillna(""))
    Path(VECTORIZER_PATH).parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(vectorizer, VECTORIZER_PATH)

    write_validation_summary(recipes)
    return recipes


def make_searchable_text(recipe: pd.Series) -> str:
    """Build a searchable text field from structured recipe metadata."""

    parts = [
        normalize_text(recipe["recipe_name"]),
        normalize_text(recipe["cuisine"]),
        normalize_text(recipe["primary_protein"]),
        normalize_text(recipe["meal_type"]),
        normalize_text(recipe["dietary_pattern"]),
        normalize_text(recipe["served"]),
        " ".join(recipe["ingredient_list"]),
        " ".join(recipe["tag_list"]),
    ]
    return " ".join(part for part in parts if part)


def write_validation_summary(recipes: pd.DataFrame) -> None:
    """Write a lightweight data validation summary."""

    summary = {
        "recipe_count": int(len(recipes)),
        "meal_type_counts": recipes["meal_type"].value_counts().to_dict(),
        "dietary_counts": recipes["dietary_pattern"].value_counts().to_dict(),
        "allergen_tags": sorted({tag for values in recipes["allergen_list"] for tag in values}),
        "synthetic_warning": "Nutrition and allergen data are synthetic prototype estimates.",
    }
    output = Path("data/outputs/data_validation_summary.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(summary, indent=2), encoding="utf-8")


def main() -> None:
    """Build recipe features when the script is executed directly."""

    build_features()


if __name__ == "__main__":
    main()
