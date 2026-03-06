import pandas as pd


def _round_key(o1, ox, o2, step=0.1):
    return (round(float(o1) / step) * step, round(float(ox) / step) * step, round(float(o2) / step) * step)


def odds_cluster(df: pd.DataFrame, step: float = 0.1):
    clusters = {}
    use = df.dropna(subset=['B365CH', 'B365CD', 'B365CA', 'FTHG', 'FTAG']).copy()
    for _, row in use.iterrows():
        key = _round_key(row['B365CH'], row['B365CD'], row['B365CA'], step)
        clusters.setdefault(key, []).append(row)
    return clusters


def odds_pattern_summary(cluster_rows):
    if not cluster_rows:
        return {}
    df = pd.DataFrame(cluster_rows)
    total = len(df)
    res = {
        'MS1': ((df['FTHG'] > df['FTAG']).mean() * 100),
        'MS0': ((df['FTHG'] == df['FTAG']).mean() * 100),
        'MS2': ((df['FTHG'] < df['FTAG']).mean() * 100),
        'KG Var': (((df['FTHG'] > 0) & (df['FTAG'] > 0)).mean() * 100),
        'KG Yok': (((df['FTHG'] == 0) | (df['FTAG'] == 0)).mean() * 100),
        '2.5 Üst': (((df['FTHG'] + df['FTAG']) > 2.5).mean() * 100),
        '2.5 Alt': (((df['FTHG'] + df['FTAG']) <= 2.5).mean() * 100),
        'sample_size': total,
    }
    return {k: round(v, 2) if isinstance(v, (float, int)) else v for k, v in res.items()}


def nearest_pattern(df: pd.DataFrame, ms1: float, ms0: float, ms2: float, tolerance: float = 0.15):
    use = df.dropna(subset=['B365CH', 'B365CD', 'B365CA', 'FTHG', 'FTAG']).copy()
    cond = (
        use['B365CH'].between(ms1 - tolerance, ms1 + tolerance) &
        use['B365CD'].between(ms0 - tolerance, ms0 + tolerance) &
        use['B365CA'].between(ms2 - tolerance, ms2 + tolerance)
    )
    sample = use[cond]
    if sample.empty:
        d = ((use['B365CH'] - ms1).abs() + (use['B365CD'] - ms0).abs() + (use['B365CA'] - ms2).abs())
        sample = use.loc[d.nsmallest(min(250, len(use))).index]
    return odds_pattern_summary(sample.to_dict('records'))
