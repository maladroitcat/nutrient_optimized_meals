"""Set up NOM data artifacts."""

from __future__ import annotations

from scripts.build_features import build_features
from scripts.evaluate_recommender import evaluate
from scripts.generate_synthetic_users import generate_synthetic_users


def main() -> None:
    """Build all local data artifacts used by the app and evaluation."""

    build_features()
    generate_synthetic_users()
    evaluate()


if __name__ == "__main__":
    main()
