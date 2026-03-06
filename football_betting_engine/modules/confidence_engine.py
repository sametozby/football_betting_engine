def clamp(v, a=0, b=100):
    return max(a, min(v, b))


def agreement_score(ai, mc, sim):
    vals = [v for v in [ai, mc, sim] if v is not None]

    if len(vals) <= 1:
        return 50.0

    avg = sum(vals) / len(vals)
    spread = sum(abs(v - avg) for v in vals) / len(vals)

    score = 100 - (spread * 3)
    return round(clamp(score), 2)


def sample_score(n):
    if n <= 0:
        return 0.0
    if n >= 50:
        return 100.0
    return round((n / 50) * 100, 2)


def probability_score(p):
    if p < 40:
        return 20.0
    if p > 75:
        return 100.0
    return round(20 + ((p - 40) / 35) * 80, 2)


def value_score(ev):
    if ev <= 0:
        return 30.0
    if ev >= 12:
        return 100.0
    return round(30 + (ev / 12) * 70, 2)


def build_confidence(best_market, final_probs, ai_val, mc_val, sim_val, sample_n, ev_percent):
    best_prob = float(final_probs.get(best_market, 0))

    agree = agreement_score(ai_val, mc_val, sim_val)
    sample = sample_score(sample_n)
    power = probability_score(best_prob)
    val = value_score(ev_percent)

    conf = (
        agree * 0.30 +
        sample * 0.25 +
        power * 0.30 +
        val * 0.15
    )

    detail = {
        "Model Uyum": round(agree, 2),
        "Örneklem": round(sample, 2),
        "Olasılık Gücü": round(power, 2),
        "Value Desteği": round(val, 2),
        "Genel Güven": round(clamp(conf), 2)
    }

    return round(clamp(conf), 2), detail