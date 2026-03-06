import pandas as pd


def build_features(df):

    df = df.copy()

    df["tempo_index"] = df["HS"] + df["AS"]

    df["shot_diff"] = df["HS"] - df["AS"]

    df["sot_diff"] = df["HST"] - df["AST"]

    df["home_shot_accuracy"] = df["HST"] / (df["HS"] + 1)
    df["away_shot_accuracy"] = df["AST"] / (df["AS"] + 1)

    df["home_attack_rating"] = (
        df["home_attack"] +
        df["home_shot_accuracy"]
    )

    df["away_attack_rating"] = (
        df["away_attack"] +
        df["away_shot_accuracy"]
    )

    df["attack_vs_defense"] = (
        df["home_attack_rating"] -
        df["away_defense"]
    )

    return df