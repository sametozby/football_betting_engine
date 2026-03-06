import pandas as pd


def match_predictions(predictions, results):

    merged = predictions.merge(
        results,
        on="MatchID",
        how="left"
    )

    merged["Correct"] = merged.apply(
        lambda x: 1 if x["Prediction"] == x["Result"] else 0,
        axis=1
    )

    return merged