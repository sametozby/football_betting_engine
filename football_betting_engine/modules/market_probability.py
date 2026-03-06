import pandas as pd


def market_probabilities(score_dict):

    ms1 = ms0 = ms2 = 0

    btts_yes = btts_no = 0

    over25 = under25 = 0

    rows = []

    for score, p in score_dict.items():

        h, a = map(int, score.split("-"))

        total = h + a

        if h > a:
            ms1 += p
        elif h == a:
            ms0 += p
        else:
            ms2 += p

        if h > 0 and a > 0:
            btts_yes += p
        else:
            btts_no += p

        if total > 2.5:
            over25 += p
        else:
            under25 += p

        rows.append({
            "Skor": score,
            "Olasılık %": p * 100
        })

    score_df = pd.DataFrame(rows).sort_values(
        "Olasılık %", ascending=False
    )

    result = {
        "MS1": ms1 * 100,
        "MS0": ms0 * 100,
        "MS2": ms2 * 100,
        "KG Var": btts_yes * 100,
        "KG Yok": btts_no * 100,
        "2.5 Üst": over25 * 100,
        "2.5 Alt": under25 * 100
    }

    return result, score_df