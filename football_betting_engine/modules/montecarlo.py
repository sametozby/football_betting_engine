import numpy as np


def simulate_match(home_xg, away_xg, n=10000):

    scores = {}

    for _ in range(n):

        hg = np.random.poisson(home_xg)
        ag = np.random.poisson(away_xg)

        s = f"{hg}-{ag}"

        scores[s] = scores.get(s, 0) + 1

    for k in scores:
        scores[k] = scores[k] / n

    return scores