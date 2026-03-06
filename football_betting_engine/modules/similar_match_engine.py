import pandas as pd


def similarity_score(row, target):
    score = 0.0

    # Odds farkı
    score += abs(float(row.get("B365CH", 0)) - float(target.get("B365CH", 0))) * 2.0
    score += abs(float(row.get("B365CD", 0)) - float(target.get("B365CD", 0))) * 1.5
    score += abs(float(row.get("B365CA", 0)) - float(target.get("B365CA", 0))) * 2.0

    # Güç farkı
    score += abs(float(row.get("strength_diff", 0)) - float(target.get("strength_diff", 0))) * 2.0

    # Form farkı
    score += abs(float(row.get("form_pts_diff", 0)) - float(target.get("form_pts_diff", 0))) * 1.5

    # Şut farkı
    score += abs(float(row.get("shot_diff", 0)) - float(target.get("shot_diff", 0))) * 0.3

    return round(score, 4)


def find_similar_matches(df: pd.DataFrame, target: dict, top_n: int = 20) -> pd.DataFrame:
    temp = df.copy()

    sims = []
    for _, row in temp.iterrows():
        sims.append(similarity_score(row, target))

    temp["similarity"] = sims
    temp = temp.sort_values("similarity").reset_index(drop=True)

    return temp.head(top_n)


def summarize_similar_matches(df: pd.DataFrame):
    if df.empty:
        return {}, pd.DataFrame()

    temp = df.copy()

    temp["MS"] = temp.apply(
        lambda x: "MS1" if x["FTHG"] > x["FTAG"] else ("MS0" if x["FTHG"] == x["FTAG"] else "MS2"),
        axis=1
    )

    temp["TotalGoals"] = temp["FTHG"] + temp["FTAG"]

    temp["KG"] = temp.apply(
        lambda x: "KG Var" if (x["FTHG"] > 0 and x["FTAG"] > 0) else "KG Yok",
        axis=1
    )

    temp["O25"] = temp["TotalGoals"].apply(lambda x: "2.5 Üst" if x > 2.5 else "2.5 Alt")
    temp["O35"] = temp["TotalGoals"].apply(lambda x: "3.5 Üst" if x > 3.5 else "3.5 Alt")

    summary = {
        "MS1": round((temp["MS"] == "MS1").mean() * 100, 2),
        "MS0": round((temp["MS"] == "MS0").mean() * 100, 2),
        "MS2": round((temp["MS"] == "MS2").mean() * 100, 2),
        "KG Var": round((temp["KG"] == "KG Var").mean() * 100, 2),
        "KG Yok": round((temp["KG"] == "KG Yok").mean() * 100, 2),
        "2.5 Üst": round((temp["O25"] == "2.5 Üst").mean() * 100, 2),
        "2.5 Alt": round((temp["O25"] == "2.5 Alt").mean() * 100, 2),
        "3.5 Üst": round((temp["O35"] == "3.5 Üst").mean() * 100, 2),
        "3.5 Alt": round((temp["O35"] == "3.5 Alt").mean() * 100, 2),
    }

    temp["Skor"] = temp["FTHG"].astype(int).astype(str) + "-" + temp["FTAG"].astype(int).astype(str)

    score_df = (
        temp["Skor"]
        .value_counts(normalize=True)
        .mul(100)
        .round(2)
        .reset_index()
    )
    score_df.columns = ["Skor", "Olasılık %"]

    return summary, score_df