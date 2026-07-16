"""Plotly charts for evaluation outputs."""

from __future__ import annotations

import pandas as pd
import plotly.express as px


def metric_bar_chart(comparison: pd.DataFrame):
    """Build a grouped bar chart comparing evaluation metrics by system."""

    metrics = [
        "avg_nutrition_score",
        "intra_list_diversity",
        "catalogue_coverage",
        "repetition_rate",
        "mean_sodium_overage",
    ]
    available = [metric for metric in metrics if metric in comparison.columns]
    long = comparison.melt(id_vars="system", value_vars=available, var_name="metric", value_name="value")
    return px.bar(long, x="metric", y="value", color="system", barmode="group", title="Baseline vs responsible recommender")


def tradeoff_chart(tradeoff: pd.DataFrame):
    """Build a relevance-diversity tradeoff chart across MMR settings."""

    return px.line(
        tradeoff,
        x="intra_list_diversity",
        y="avg_nutrition_score",
        text="mmr_lambda",
        markers=True,
        title="Relevance-diversity tradeoff by MMR lambda",
    )
