"""Generate synthetic profiles for offline evaluation."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from recommender.config import SYNTHETIC_USERS_PATH


def generate_synthetic_users(count: int = 120, seed: int = 42, output_path: str = SYNTHETIC_USERS_PATH) -> pd.DataFrame:
    """Create reproducible synthetic user profiles."""

    rng = np.random.default_rng(seed)
    dietary_options = ["None", "Vegan", "Vegetarian", "Pescatarian"]
    allergens = ["peanuts", "tree_nuts", "milk", "eggs", "wheat"]
    favorites = ["chickpeas", "salmon", "tofu", "chicken", "lentils", "oats", "turkey", "yogurt", "quinoa"]

    rows = []
    for idx in range(count):
        calories = int(rng.integers(1500, 2801))
        protein = int(rng.integers(70, 171))
        carbs = int(rng.integers(130, 331))
        fat = int(rng.integers(45, 101))
        fiber = int(rng.integers(20, 46))
        sodium = int(rng.integers(1500, 3001))
        allergy_count = int(rng.choice([0, 0, 1, 1, 2]))
        favorite_count = int(rng.choice([0, 1, 2, 3]))
        rows.append(
            {
                "user_id": f"synthetic_{idx:03d}",
                "daily_calories": calories,
                "protein_g": protein,
                "carbs_g": carbs,
                "fat_g": fat,
                "fiber_g": fiber,
                "sodium_max_mg": sodium,
                "dietary_pattern": str(rng.choice(dietary_options)),
                "allergies": "|".join(rng.choice(allergens, size=allergy_count, replace=False).tolist()),
                "favorite_foods": "|".join(rng.choice(favorites, size=favorite_count, replace=False).tolist()),
                "disliked_foods": "",
                "excluded_foods": "",
                "meals_per_day": int(rng.integers(3, 6)),
                "calories_consumed": int(rng.integers(0, 700)),
                "protein_consumed_g": int(rng.integers(0, 50)),
                "carbs_consumed_g": int(rng.integers(0, 90)),
                "fat_consumed_g": int(rng.integers(0, 35)),
                "fiber_consumed_g": int(rng.integers(0, 15)),
                "sodium_consumed_mg": int(rng.integers(0, 900)),
                "meals_consumed": int(rng.integers(0, 2)),
            }
        )

    users = pd.DataFrame(rows)
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    users.to_csv(output_path, index=False)
    return users


def main() -> None:
    """Generate synthetic users when the script is executed directly."""

    generate_synthetic_users()


if __name__ == "__main__":
    main()
