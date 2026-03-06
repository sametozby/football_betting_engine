import pandas as pd


def performance_summary(df):

    if df.empty:
        return {}

    total = len(df)

    correct = df["Correct"].sum()

    accuracy = correct / total * 100

    return {
        "Total Predictions": total,
        "Correct": int(correct),
        "Accuracy %": round(accuracy, 2)
    }