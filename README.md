# Nutrient Optimized Meals (NOM)

Nutrient Optimized Meals is a Streamlit application that recommends meals from a recipe catalogue based on a user's calorie target, allergies, meal schedule, nutrition goals, food preferences, and dietary pattern. The app can recommend one next meal, build a full day of meals, or create a seven-day meal plan.

The recommender is designed for a cold-start setting: a new user can receive useful recommendations from onboarding answers and recipe metadata without needing historical ratings from other users.

## Project Structure

```text
.
|-- app/                         # Streamlit UI helpers, profile form, state, components
|-- app/assets/                  # Logo and visual assets
|-- data/raw/                    # Source recipe catalogue
|-- data/processed/              # Generated processed data
|-- data/outputs/                # Generated evaluation outputs
|-- models/                      # Generated TF-IDF vectorizer
|-- pages/                       # Streamlit multipage app pages
|-- recommender/                 # Recommendation logic
|-- scripts/                     # Data preparation and evaluation scripts
|-- main.py                      # Streamlit entry point
|-- setup.py                     # Builds data artifacts and evaluation outputs
`-- requirements.txt             # Python dependencies
```

## Requirements

- Python 3.12 is recommended.
- A terminal or command prompt.
- No API keys are required.
- No external database is required.

The app uses local files only:

- Raw recipes: `data/raw/NOM_dummy_recipes.csv`
- Processed recipes: `data/processed/recipes_processed.csv`
- TF-IDF model: `models/tfidf_vectorizer.joblib`
- Evaluation outputs: `data/outputs/`

## Run Locally

From the project root, create and activate a virtual environment.

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Build Local Data Artifacts

Run the setup script before starting the app:

```bash
python setup.py
```

This performs three local steps:

1. Builds processed recipe features from `data/raw/NOM_dummy_recipes.csv`.
2. Generates synthetic user profiles for evaluation.
3. Runs the recommender evaluation and writes outputs to `data/outputs/`.

The Streamlit app can also rebuild processed recipe features if they are missing, but running `python setup.py` first gives the most complete local environment.

## Start The Streamlit App

```bash
streamlit run main.py
```

Streamlit will print a local URL, usually:

```text
http://localhost:8501
```

Open that URL in a browser. If port `8501` is already in use, Streamlit may choose another port or you can specify one:

```bash
streamlit run main.py --server.port 8502
```

## How To Use The App

When the app first opens, the onboarding wizard asks one setup question at a time. Only calories, allergies, and meals per day are required. Other nutrition goals and preferences can be skipped.

After setup, the app unlocks:

- **Home**: shows profile summary and compatible recipes.
- **Edit setup**: lets the user restart or review setup.
- **Next meal**: recommends one meal based on what the user has already eaten today.
- **Plan today**: builds a full daily plan.
- **Plan week**: builds a seven-day meal plan with repeat tracking.

## Recommendation System Overview

The recommendation system has four major stages:

1. Hard filtering
2. Candidate scoring
3. Diversity-aware reranking
4. Greedy meal planning

The main recommendation entry point is `RecommendationEngine.recommend()` in `recommender/engine.py`.

## 1. Hard Filtering

Hard filters remove recipes that should not be recommended at all. This happens before scoring in `recommender/filtering.py`.

The filter considers:

- Meal type, such as Breakfast, Lunch, Dinner, or Snack.
- Dietary pattern.
- Allergies.
- Foods the user said should never be recommended.
- Recipes the user already skipped for a slot.
- Weekly repeat limits.

Dietary pattern is treated as a hard rule. For example, a pescatarian user can receive recipes marked:

```text
Vegan
Vegetarian
Pescatarian
```

Recipes marked `None`, such as turkey or chicken meals, are removed before scoring for pescatarian users.

Allergies are also hard constraints. If the user selects an allergy and a recipe has that allergy tag, the recipe is removed from the candidate set.

## 2. Candidate Scoring

After hard filtering, each remaining recipe receives three scores:

- `nutrition_score`
- `preference_score`
- `convenience_score`

These are combined into one base relevance score:

```text
base_relevance_score =
    0.65 * nutrition_score
  + 0.25 * preference_score
  + 0.10 * convenience_score
```

The scoring weights are defined in `recommender/config.py`.

### Nutrition Score

Nutrition scoring happens in `recommender/nutrition_scoring.py`.

The scorer compares a recipe against the current meal target. Calories are always considered because calorie target is required. Optional targets are only considered if the user provided them.

For example, if a user only cares about calories and protein, then carbs, fat, fiber, and sodium do not affect the nutrition score.

The nutrition scorer handles nutrients differently:

- Calories, carbs, and fat are bounded targets. The score is highest when the recipe is close to the target.
- Protein and fiber are minimum-style targets. Meeting or exceeding the target is generally good.
- Sodium is treated as an allowance. Lower is better once the allowance has been reached.

Skipped nutrition goals are stored as `None`, and the scorer ignores those fields when calculating the final nutrition score.

### Preference Score

Preference scoring happens in `recommender/preference_scoring.py`.

The preference score uses:

- Favorite foods.
- Disliked foods.
- Dietary pattern text.
- Recipe searchable text.
- Session feedback from meals the user liked.

Favorite foods are soft boosts. Disliked foods are soft penalties. They do not fully remove a recipe unless the user listed the food under foods to never recommend.

The app also uses TF-IDF text similarity. During feature building, recipe metadata is combined into searchable text. The app compares user preference text to recipe text to estimate whether a recipe matches the user's stated tastes.

### Convenience Score

Convenience scoring is also in `recommender/preference_scoring.py`.

It uses:

- Prep time.
- Difficulty level.

Faster, easier recipes receive higher convenience scores.

### Feedback Weights

When the user clicks that a meal looks good, `recommender/feedback.py` updates lightweight session weights for:

- Cuisine.
- Primary protein.
- Ingredients.
- Tags.

Those weights slightly influence later preference scores during the same session.

## 3. Diversity-Aware Reranking

After candidate scoring, the app reranks results using a Maximum Marginal Relevance style method in `recommender/reranking.py`.

The goal is to balance relevance with variety. A meal should fit the user well, but the app should avoid recommending meals that are too similar to meals already selected.

The reranking formula is:

```text
mmr_score =
    0.75 * base_relevance_score
  - 0.25 * max_similarity_to_selected_meals
```

The `0.75` value comes from `mmr_lambda` in `recommender/config.py`.

Similarity is calculated in `recommender/similarity.py` using:

```text
0.45 * TF-IDF text similarity
0.20 * ingredient overlap
0.15 * same primary protein
0.10 * same cuisine
0.10 * tag overlap
```

This means two meals with similar ingredients, the same protein, the same cuisine, and similar tags will be considered more similar. The reranker subtracts a penalty for that similarity.

In practical terms:

- A high-scoring meal can still win even if it is somewhat similar.
- A nearly identical meal is more likely to be pushed down.
- The app favors variety without ignoring nutrition and preference fit.

## 4. Greedy Meal Planning

Daily and weekly plans are built in `recommender/planner.py`.

The planner is greedy, meaning it fills one meal slot at a time and commits to each selected meal before choosing the next one.

For a three-meal day, the app creates these slots:

```text
Breakfast
Lunch
Dinner
```

For each slot, the planner:

1. Calculates what nutrition has already been selected.
2. Calculates what remains from the user's daily target.
3. Divides the remaining target across the remaining open meal slots.
4. Recommends the best meal for the current slot.
5. Adds that meal to the selected meals.
6. Moves to the next slot and recalculates the remaining target.

The residual target calculation is in `recommender/targets.py`.

Example with a 1,800 calorie target and 3 meals:

```text
Before breakfast: 1,800 calories left / 3 meals = 600 calorie target
After 500 calorie breakfast: 1,300 calories left / 2 meals = 650 calorie target
After 700 calorie lunch: 600 calories left / 1 meal = 600 calorie target
```

This is why later meals adapt to earlier choices.

### Daily Swaps And Locks

On the daily planning page, the user can click:

- **Keep this**: locks a meal in place.
- **Swap this**: rejects that recipe for that slot and replans the day.
- **Start fresh**: clears the daily plan and starts over.

When a user swaps a meal, the app reruns the greedy daily planner. Locked meals stay fixed. Unlocked meals may change because the system is rebalancing the whole day after removing one option.

### Weekly Planning

The weekly planner fills seven days. Within each day, it uses the same greedy residual-target logic as the daily planner.

Across the week, it tracks how often each recipe has been used. The current repeat limit is two uses per recipe per week. Once a recipe reaches that limit, the hard filter removes it from later weekly slots.

The weekly page also displays a repeat summary using recipe names so the user can see which meals appear more than once.

## Data And Limitations

The app uses a synthetic recipe catalogue for a course project. Nutrition, allergy, and ingredient fields are prototype data and may be incomplete.

This app is not medical advice. Users should verify ingredients, nutrition labels, and allergens before relying on a recommendation.

The recommender is content-based and does not use collaborative filtering. It does not learn from other users. Session feedback affects recommendations only during the active app session.

## Evaluation Outputs

Running `python setup.py` creates evaluation artifacts in `data/outputs/`.

The evaluation compares:

- A relevance-only baseline.
- The responsible recommender with filtering, nutrition fit, preferences, diversity-aware reranking, and repeat control.

Evaluation files include summary metrics and baseline comparison outputs.

## Application

The application can be viewed at https://nomnomnomnomnom.streamlit.app/

## AI Use Disclosure

AI was used to assist in the development of this codebase and documentation.