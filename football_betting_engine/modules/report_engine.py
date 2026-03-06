import pandas as pd


def build_daily_report(scanner_df=None,
                       value_df=None,
                       market_probs=None,
                       score_df=None,
                       ht_probs=None,
                       ht_score_df=None,
                       combo_df=None,
                       match_name=""):

    sheets = {}

    if scanner_df is not None and not scanner_df.empty:
        sheets["Scanner"] = scanner_df

    if value_df is not None and not value_df.empty:
        sheets["Value Bets"] = value_df

    if market_probs:

        sheets["Market Probabilities"] = pd.DataFrame([
            {"Market": k, "Probability %": v}
            for k, v in market_probs.items()
        ])

    if score_df is not None and not score_df.empty:
        sheets["Score Distribution"] = score_df

    if ht_probs:

        sheets["HT Markets"] = pd.DataFrame([
            {"Market": k, "Probability %": v}
            for k, v in ht_probs.items()
        ])

    if ht_score_df is not None and not ht_score_df.empty:
        sheets["HT Scores"] = ht_score_df

    if combo_df is not None and not combo_df.empty:
        sheets["HT/FT Combos"] = combo_df

    if match_name:

        sheets["Match Info"] = pd.DataFrame([{
            "Match": match_name
        }])

    return sheets