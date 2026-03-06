import pandas as pd


def build_form_features(df, window=5):

    df = df.sort_values("Date")

    history = {}

    rows = []

    for _, row in df.iterrows():

        home = row["HomeTeam"]
        away = row["AwayTeam"]

        if home not in history:
            history[home] = []

        if away not in history:
            history[away] = []

        home_hist = history[home][-window:]
        away_hist = history[away][-window:]

        def stats(hist):

            if len(hist) == 0:
                return 0, 0, 0

            gf = sum(x["gf"] for x in hist) / len(hist)
            ga = sum(x["ga"] for x in hist) / len(hist)
            pts = sum(x["pts"] for x in hist) / len(hist)

            return gf, ga, pts

        home_gf, home_ga, home_pts = stats(home_hist)
        away_gf, away_ga, away_pts = stats(away_hist)

        rows.append({

            "home_form_gf": home_gf,
            "home_form_ga": home_ga,
            "home_form_pts": home_pts,

            "away_form_gf": away_gf,
            "away_form_ga": away_ga,
            "away_form_pts": away_pts,

            "form_pts_diff": home_pts - away_pts
        })

        hg = row["FTHG"]
        ag = row["FTAG"]

        home_pts_val = 3 if hg > ag else (1 if hg == ag else 0)
        away_pts_val = 3 if ag > hg else (1 if hg == ag else 0)

        history[home].append({
            "gf": hg,
            "ga": ag,
            "pts": home_pts_val
        })

        history[away].append({
            "gf": ag,
            "ga": hg,
            "pts": away_pts_val
        })

    return pd.DataFrame(rows)