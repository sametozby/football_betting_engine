import pandas as pd


def build_league_table(df: pd.DataFrame) -> pd.DataFrame:
    use = df.dropna(subset=['Div', 'FTHG', 'FTAG']).copy()
    if use.empty:
        return pd.DataFrame()
    rows = []
    for div, g in use.groupby('Div'):
        total_goals = g['FTHG'] + g['FTAG']
        rows.append({
            'Lig': div,
            'Maç': len(g),
            'Ortalama Gol': round(total_goals.mean(), 2),
            'KG %': round((((g['FTHG'] > 0) & (g['FTAG'] > 0)).mean() * 100), 2),
            'Over 2.5 %': round(((total_goals > 2.5).mean() * 100), 2),
            'Home Win %': round(((g['FTHG'] > g['FTAG']).mean() * 100), 2),
            'Draw %': round(((g['FTHG'] == g['FTAG']).mean() * 100), 2),
            'Away Win %': round(((g['FTHG'] < g['FTAG']).mean() * 100), 2),
        })
    out = pd.DataFrame(rows).sort_values(['Maç', 'Lig'], ascending=[False, True]).reset_index(drop=True)
    out['Lig Karakteri'] = out.apply(
        lambda r: 'Gollü' if r['Ortalama Gol'] >= 3 else ('Dengeli' if r['Ortalama Gol'] >= 2.4 else 'Kısır'), axis=1
    )
    return out
