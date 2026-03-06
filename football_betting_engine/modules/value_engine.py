import pandas as pd


def implied_probability(odds):
    try:
        odds = float(odds)
        if odds <= 0:
            return 0.0
        return 1 / odds
    except Exception:
        return 0.0


def expected_value(prob_percent, odds):
    try:
        p = float(prob_percent) / 100.0
        odds = float(odds)
        return (p * odds) - 1
    except Exception:
        return 0.0


def value_label(ev):
    if ev >= 0.08:
        return "Güçlü Value"
    elif ev >= 0.03:
        return "Orta Value"
    elif ev >= 0:
        return "Zayıf Value"
    return "Value Yok"


def market_value_table(probs: dict, odds_map: dict) -> pd.DataFrame:
    rows = []

    for market, prob in probs.items():
        if market not in odds_map:
            continue

        odds = odds_map[market]
        book_prob = implied_probability(odds) * 100
        ev = expected_value(prob, odds)

        rows.append({
            "Market": market,
            "Model %": round(prob, 2),
            "Oran": odds,
            "Bookmaker %": round(book_prob, 2),
            "EV %": round(ev * 100, 2),
            "Durum": value_label(ev)
        })

    out = pd.DataFrame(rows)

    if not out.empty:
        out = out.sort_values("EV %", ascending=False).reset_index(drop=True)

    return out