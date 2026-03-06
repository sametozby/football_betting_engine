def evaluate_risk(sample_size: int, confidence: float, best_prob: float, value_ev: float, disagreement: float = 0.0):
    flags = []
    if sample_size < 10:
        flags.append('düşük sample size')
    if disagreement > 18:
        flags.append('model disagreement')
    if value_ev < 0:
        flags.append('fake value')
    if confidence < 55:
        flags.append('düşük güven')
    if 45 <= best_prob <= 55:
        flags.append('trap odds riski')
    level = 'Düşük' if not flags else ('Orta' if len(flags) <= 2 else 'Yüksek')
    return {'risk_level': level, 'flags': flags}
