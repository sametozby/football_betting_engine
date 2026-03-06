import itertools
import pandas as pd


def optimize_coupons(candidates: pd.DataFrame, sizes=(2,3), max_rows=3):
    if candidates is None or candidates.empty:
        return {}
    rows = []
    for size in sizes:
        for combo in itertools.combinations(candidates.to_dict('records'), size):
            prob = 1.0
            odds = 1.0
            desc = []
            for r in combo:
                prob *= float(r.get('Model %', 0)) / 100.0
                odds *= float(r.get('Oran', 1))
                desc.append(f"{r.get('Maç')} [{r.get('Market')}]")
            rows.append({'Boyut': size, 'Kupon': ' + '.join(desc), 'Kombine Olasılık %': round(prob * 100, 2), 'Kombine Oran': round(odds, 2)})
    out = pd.DataFrame(rows)
    result = {}
    if out.empty:
        return result
    for size in sizes:
        result[size] = out[out['Boyut'] == size].sort_values('Kombine Olasılık %', ascending=False).head(max_rows).reset_index(drop=True)
    return result
