DEFAULT_WEIGHTS = {
    'mc': 0.40,
    'sim': 0.25,
    'ai': 0.25,
    'odds': 0.10,
}


def fuse_probabilities(mc_probs=None, sim_probs=None, ai_probs=None, odds_probs=None, weights=None):
    weights = weights or DEFAULT_WEIGHTS
    markets = set()
    for d in [mc_probs or {}, sim_probs or {}, ai_probs or {}, odds_probs or {}]:
        markets.update(d.keys())
    out = {}
    for market in markets:
        parts = []
        total_weight = 0.0
        for name, payload in [('mc', mc_probs or {}), ('sim', sim_probs or {}), ('ai', ai_probs or {}), ('odds', odds_probs or {})]:
            if market in payload and payload[market] is not None:
                parts.append(payload[market] * weights[name])
                total_weight += weights[name]
        out[market] = round(sum(parts) / total_weight, 2) if total_weight else 0.0
    return dict(sorted(out.items(), key=lambda x: x[1], reverse=True))
