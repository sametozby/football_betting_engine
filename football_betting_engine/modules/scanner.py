import pandas as pd


def scanner_top10(df, predict_func):

    rows = []

    for _, row in df.iterrows():

        pred = predict_func(row)

        if not pred:
            continue

        odds_map = {
            "MS1": row.get("B365CH"),
            "MS0": row.get("B365CD"),
            "MS2": row.get("B365CA"),
        }

        for market, prob in pred.items():

            odds = odds_map.get(market)

            if odds is None or odds == 0:
                continue

            ev = (prob / 100 * odds) - 1

            rows.append({
                "Maç": f"{row['HomeTeam']} - {row['AwayTeam']}",
                "Market": market,
                "Model %": round(prob, 2),
                "Oran": odds,
                "EV %": round(ev * 100, 2)
            })

    out = pd.DataFrame(rows)

    if out.empty:
        return out

    out = out.sort_values("EV %", ascending=False)

    return out.head(10)