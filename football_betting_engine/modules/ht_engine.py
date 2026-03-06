import numpy as np
import pandas as pd


def simulate_first_half(xg_home, xg_away, n=10000):

    scores = {}

    for _ in range(n):

        hg = np.random.poisson(xg_home * 0.45)
        ag = np.random.poisson(xg_away * 0.45)

        s = f"{hg}-{ag}"

        scores[s] = scores.get(s, 0) + 1

    for k in scores:
        scores[k] = scores[k] / n

    return scores


def ht_market_probs(ht_scores):

    ht1 = ht0 = ht2 = 0

    rows = []

    for score, p in ht_scores.items():

        h, a = map(int, score.split("-"))

        if h > a:
            ht1 += p
        elif h == a:
            ht0 += p
        else:
            ht2 += p

        rows.append({
            "İY Skor": score,
            "Olasılık %": p * 100
        })

    df = pd.DataFrame(rows).sort_values(
        "Olasılık %", ascending=False
    )

    result = {
        "İY1": ht1 * 100,
        "İY0": ht0 * 100,
        "İY2": ht2 * 100
    }

    return result, df