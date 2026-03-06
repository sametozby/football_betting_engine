def kelly_fraction(prob_percent, odds):
    p = max(0.0, min(1.0, prob_percent / 100.0))
    b = max(float(odds) - 1.0, 0.0)
    if b <= 0:
        return 0.0
    q = 1 - p
    frac = ((b * p) - q) / b
    return max(0.0, frac)


def suggested_stake(bankroll, prob_percent, odds, kelly_fraction_multiplier=0.5):
    frac = kelly_fraction(prob_percent, odds) * kelly_fraction_multiplier
    return round(bankroll * frac, 2), round(frac * 100, 2)
