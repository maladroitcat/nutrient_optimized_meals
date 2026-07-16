# Nutrient Optimized Meals (NOM)

NOM is a Streamlit prototype for content-based meal recommendations. It recommends a next meal, full day, or weekly meal plan from a synthetic recipe catalogue using nutrition goals, dietary constraints, allergies, preferences, current-day intake, explicit feedback, and diversity-aware reranking.

## Run Locally

```bash
python setup.py
streamlit run main.py
```

## Approach

NOM uses a simple recommender pipeline: hard filtering, nutrition scoring, preference scoring, convenience scoring, and Maximum Marginal Relevance reranking. This is appropriate for a cold-start setting because new users can provide onboarding preferences and new recipes can be recommended from metadata without collaborative interaction history.

## Data And Limitations

The app uses `data/raw/NOM_dummy_recipes.csv`, a synthetic 58-recipe catalogue. Nutrition and allergen fields are prototype estimates and may be incomplete. NOM is an educational recommendation prototype and not medical or nutritional advice.

## Evaluation Outputs

The setup script generates evaluation outputs comparing a relevance-only baseline with the responsible diversity-aware recommender using synthetic profiles. Outputs are saved in `data/outputs/`.

## Deployment

Deploy on Streamlit Community Cloud with `main.py` as the entry point. No API keys or external services are required.

## AI Use

Code was developed with AI assistance. No external code was copied without attribution.
