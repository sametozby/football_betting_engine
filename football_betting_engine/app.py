import pandas as pd
import streamlit as st

from utils.data_loader import load_data, resolve_default_dataset
from utils.validators import validate_dataframe
from utils.charts import plot_market_probs, plot_score_distribution, plot_backtest
from utils.exporter import to_excel_bytes
from utils.pipeline import refresh_local_artifacts

from modules.team_strength import build_strength
from modules.form_engine import build_form_features
from modules.feature_engine import build_features
from modules.xg_engine import compute_xg
from modules.montecarlo import simulate_match
from modules.market_probability import market_probabilities
from modules.ht_engine import simulate_first_half, ht_market_probs
from modules.similar_match_engine import find_similar_matches, summarize_similar_matches
from modules.value_engine import market_value_table
from modules.confidence_engine import build_confidence
from modules.explanation_engine import build_match_explanation
from modules.scanner import scanner_top10
from modules.report_engine import build_daily_report
from modules.league_analysis import build_league_table
from modules.risk_filter import evaluate_risk
from modules.bet_strategy import suggested_stake
from modules.coupon_optimizer import optimize_coupons

from models.ai_models import AIModels
from models.model_fusion import fuse_probabilities
from models.odds_pattern_engine import nearest_pattern


st.set_page_config(page_title='Football Betting Engine', layout='wide')
st.title('⚽ Football Betting Engine')


@st.cache_data(show_spinner=False)
def prepare_df(_uploaded_file=None):
    df = load_data(_uploaded_file)
    errors = validate_dataframe(df)
    if errors:
        raise ValueError('\n'.join(errors))

    if 'strength_diff' not in df.columns:
        df = pd.concat([df.reset_index(drop=True), build_strength(df).reset_index(drop=True)], axis=1)
    if 'form_pts_diff' not in df.columns:
        df = pd.concat([df.reset_index(drop=True), build_form_features(df).reset_index(drop=True)], axis=1)
    df = build_features(df)
    for c in ['B365CH', 'B365CD', 'B365CA']:
        if c not in df.columns:
            df[c] = 0.0
    return df


@st.cache_resource(show_spinner=False)
def train_ai(_df):
    ai = AIModels()
    ai.train(_df)
    return ai


def get_team_snapshot(df, team):
    team_rows = df[(df['HomeTeam'] == team) | (df['AwayTeam'] == team)].copy().sort_values('Date')
    played = team_rows.dropna(subset=['FTHG', 'FTAG']).tail(5)
    if played.empty:
        return {'attack': 1.0, 'shots': 10.0, 'sot': 4.0, 'form': 0.0}
    gf = []
    ga = []
    shots = []
    sot = []
    pts = []
    for _, r in played.iterrows():
        if r['HomeTeam'] == team:
            gf.append(float(r.get('FTHG', 0) or 0)); ga.append(float(r.get('FTAG', 0) or 0))
            shots.append(float(r.get('HS', 0) or 0)); sot.append(float(r.get('HST', 0) or 0))
            pts.append(3 if r.get('FTHG', 0) > r.get('FTAG', 0) else (1 if r.get('FTHG', 0) == r.get('FTAG', 0) else 0))
        else:
            gf.append(float(r.get('FTAG', 0) or 0)); ga.append(float(r.get('FTHG', 0) or 0))
            shots.append(float(r.get('AS', 0) or 0)); sot.append(float(r.get('AST', 0) or 0))
            pts.append(3 if r.get('FTAG', 0) > r.get('FTHG', 0) else (1 if r.get('FTAG', 0) == r.get('FTHG', 0) else 0))
    return {
        'attack': round((sum(gf) / max(len(gf), 1)) / max((sum(ga) / max(len(ga), 1)), 0.5), 2),
        'shots': round(sum(shots) / max(len(shots), 1), 2),
        'sot': round(sum(sot) / max(len(sot), 1), 2),
        'form': round(sum(pts) / max(len(pts), 1), 2),
    }


def choose_odds_columns(mode):
    if mode == 'Canlıya Yakın Analiz':
        return 'B365CH', 'B365CD', 'B365CA'
    return 'B365H', 'B365D', 'B365A'


with st.sidebar:
    st.subheader('Veri Kaynağı')
    use_default = st.toggle('Varsayılan dataset kullan', value=True)
    uploaded = None if use_default else st.file_uploader('Excel veri yükle (.xlsx)', type=['xlsx'])
    if use_default:
        st.caption(f'Varsayılan dataset: {resolve_default_dataset()}')
    if st.button('Yerel artefaktları yenile'):
        try:
            _, processed_path = refresh_local_artifacts()
            st.success(f'Processed dataset güncellendi: {processed_path.name}')
        except Exception as e:
            st.error(f'Yenileme hatası: {e}')

try:
    df = prepare_df(uploaded if not use_default else None)
except Exception as e:
    st.error(str(e))
    st.stop()

ai = train_ai(df)

played_df = df.dropna(subset=['FTHG', 'FTAG']).copy()
upcoming_df = df[df['FTHG'].isna() | df['FTAG'].isna()].copy() if {'FTHG', 'FTAG'}.issubset(df.columns) else pd.DataFrame()

st.caption(f'Toplam satır: {len(df)} | Oynanmış: {len(played_df)} | Upcoming: {len(upcoming_df)}')

tabs = st.tabs(['Scanner', 'Oran Analizi', 'Takım Analizi', 'Tahmin Motoru', 'Lig Analizi', 'Backtest', 'ROI / Yield', 'Günlük Rapor'])

with tabs[0]:
    st.header('Scanner')
    scan_df = upcoming_df if not upcoming_df.empty else df.tail(300)
    if st.button('Top Value Bets'):
        res = scanner_top10(scan_df.fillna(0), ai.predict)
        st.dataframe(res, use_container_width=True)
        coupons = optimize_coupons(res.head(8)) if not res.empty else {}
        for size, cdf in coupons.items():
            st.subheader(f'En iyi {size}’li kuponlar')
            st.dataframe(cdf, use_container_width=True)

with tabs[1]:
    st.header('Oran Analizi')
    mode = st.radio('Analiz modu', ['Normal Analiz', 'Canlıya Yakın Analiz'], horizontal=True)
    oh, od, oa = choose_odds_columns(mode)
    ms1 = st.number_input('MS1', value=1.80, min_value=1.01, step=0.01)
    ms0 = st.number_input('MS0', value=3.40, min_value=1.01, step=0.01)
    ms2 = st.number_input('MS2', value=4.50, min_value=1.01, step=0.01)
    tol = st.slider('Tolerans', 0.01, 0.60, 0.10)
    sample = played_df[
        played_df[oh].between(ms1 - tol, ms1 + tol) & played_df[od].between(ms0 - tol, ms0 + tol) & played_df[oa].between(ms2 - tol, ms2 + tol)
    ].copy() if oh in played_df.columns and od in played_df.columns and oa in played_df.columns else pd.DataFrame()
    st.metric('Benzer maç sayısı', len(sample))
    pattern = nearest_pattern(played_df.rename(columns={oh:'B365CH', od:'B365CD', oa:'B365CA'}), ms1, ms0, ms2, tol) if not played_df.empty else {}
    if pattern:
        st.subheader('Odds Pattern Özeti')
        st.json(pattern)
    if not sample.empty:
        st.dataframe(sample[['Date', 'Div', 'HomeTeam', 'AwayTeam', 'FTHG', 'FTAG', oh, od, oa]].tail(100), use_container_width=True)

with tabs[2]:
    st.header('Takım Analizi')
    teams = sorted(df['HomeTeam'].dropna().unique())
    team = st.selectbox('Takım', teams)
    matches = df[(df['HomeTeam'] == team) | (df['AwayTeam'] == team)].copy().sort_values('Date', ascending=False)
    st.dataframe(matches.head(20), use_container_width=True)
    recent = matches.dropna(subset=['FTHG', 'FTAG']).head(5).copy()
    if not recent.empty:
        st.subheader('Son 5 maç')
        st.dataframe(recent[['Date', 'HomeTeam', 'AwayTeam', 'HTHG', 'HTAG', 'FTHG', 'FTAG', 'HS', 'AS', 'HST', 'AST']], use_container_width=True)

with tabs[3]:
    st.header('Tahmin Motoru')
    mode = st.radio('Tahmin modu', ['Normal Analiz', 'Canlıya Yakın Analiz'], horizontal=True, key='predict_mode')
    home = st.selectbox('Ev Sahibi', teams)
    away = st.selectbox('Deplasman', [t for t in teams if t != home])
    ms1 = st.number_input('MS1 Oranı', value=1.80, min_value=1.01, step=0.01, key='p_ms1')
    ms0 = st.number_input('MS0 Oranı', value=3.40, min_value=1.01, step=0.01, key='p_ms0')
    ms2 = st.number_input('MS2 Oranı', value=4.50, min_value=1.01, step=0.01, key='p_ms2')
    bankroll = st.number_input('Bankroll', value=1000.0, min_value=0.0, step=50.0)

    if st.button('Tahmin Üret'):
        home_snap = get_team_snapshot(played_df, home)
        away_snap = get_team_snapshot(played_df, away)
        row = {
            'B365CH': ms1, 'B365CD': ms0, 'B365CA': ms2,
            'strength_diff': home_snap['attack'] - away_snap['attack'],
            'shot_diff': home_snap['shots'] - away_snap['shots'],
            'sot_diff': home_snap['sot'] - away_snap['sot'],
            'form_pts_diff': home_snap['form'] - away_snap['form'],
            'tempo_index': home_snap['shots'] + away_snap['shots'],
            'home_attack_rating': home_snap['attack'] + (home_snap['sot'] / max(home_snap['shots'] + 1, 1)),
            'away_attack_rating': away_snap['attack'] + (away_snap['sot'] / max(away_snap['shots'] + 1, 1)),
            'attack_vs_defense': home_snap['attack'] - away_snap['attack'],
        }
        ai_pred = ai.predict(row)
        xg_home, xg_away = compute_xg(max(home_snap['attack'], 0.5), max(away_snap['attack'], 0.5), home_snap['shots'], away_snap['shots'], home_snap['sot'], away_snap['sot'])
        scores = simulate_match(xg_home, xg_away)
        mc_probs, score_df = market_probabilities(scores)
        ht_scores = simulate_first_half(xg_home, xg_away)
        ht_probs, ht_score_df = ht_market_probs(ht_scores)
        sim_df = find_similar_matches(played_df.fillna(0), row, top_n=25)
        sim_summary, sim_scores = summarize_similar_matches(sim_df)
        odds_probs = nearest_pattern(played_df, ms1, ms0, ms2, tolerance=0.12)
        final_probs = fuse_probabilities(mc_probs, sim_summary, ai_pred, odds_probs)
        best_market = max(final_probs, key=final_probs.get) if final_probs else None
        odds_map = {'MS1': ms1, 'MS0': ms0, 'MS2': ms2}
        value_df = market_value_table(final_probs, odds_map)
        confidence, conf_detail = build_confidence(best_market, final_probs, ai_pred.get(best_market), mc_probs.get(best_market), sim_summary.get(best_market), len(sim_df), float(value_df.iloc[0]['EV %']) if not value_df.empty else 0)
        disagreement = 0
        vals = [x for x in [ai_pred.get(best_market), mc_probs.get(best_market), sim_summary.get(best_market)] if x is not None]
        if vals:
            disagreement = max(vals) - min(vals)
        risk = evaluate_risk(len(sim_df), confidence, final_probs.get(best_market, 0), float(value_df.iloc[0]['EV %']) if not value_df.empty else 0, disagreement)

        c1, c2, c3 = st.columns(3)
        c1.metric('xG Ev', xg_home)
        c2.metric('xG Dep', xg_away)
        c3.metric('Confidence', round(confidence, 2))

        st.subheader('Model Bileşenleri')
        mix = pd.DataFrame([
            {'Kaynak': 'AI', **ai_pred},
            {'Kaynak': 'MonteCarlo', **mc_probs},
            {'Kaynak': 'Similar Match', **sim_summary},
            {'Kaynak': 'Odds Pattern', **{k:v for k,v in odds_probs.items() if k != 'sample_size'}},
            {'Kaynak': 'Fusion', **final_probs},
        ]).fillna('')
        st.dataframe(mix, use_container_width=True)

        st.subheader('Market Olasılıkları')
        st.dataframe(pd.DataFrame([{'Market': k, 'Probability': v} for k, v in final_probs.items()]), use_container_width=True)
        plot_market_probs(final_probs)

        st.subheader('Skor Dağılımı')
        st.dataframe(score_df.head(15), use_container_width=True)
        plot_score_distribution(score_df.head(15))

        st.subheader('İlk Yarı Olasılıkları')
        st.write(ht_probs)
        st.dataframe(ht_score_df.head(10), use_container_width=True)

        st.subheader('Benzer Maç Analizi')
        st.write(sim_summary)
        st.dataframe(sim_df[['Date', 'Div', 'HomeTeam', 'AwayTeam', 'FTHG', 'FTAG', 'similarity']].head(20), use_container_width=True)
        if not sim_scores.empty:
            st.dataframe(sim_scores.head(10), use_container_width=True)

        st.subheader('Value Bets')
        st.dataframe(value_df, use_container_width=True)

        if best_market in odds_map:
            stake, stake_pct = suggested_stake(bankroll, final_probs.get(best_market, 0), odds_map[best_market])
            st.info(f'Bet Strategy: {best_market} için önerilen yarım-Kelly stake {stake} ({stake_pct}%)')

        st.subheader('Risk Filter')
        st.write(risk)
        st.write(conf_detail)

        explanation = build_match_explanation(best_market, final_probs, ai_pred, mc_probs, sim_summary, confidence, len(sim_df), value_df)
        st.subheader('Tahmin Açıklaması')
        st.write(explanation)

        fi = ai.get_feature_importance('MS')
        if not fi.empty:
            st.subheader('Feature Importance')
            st.dataframe(fi.reset_index().rename(columns={'index': 'Feature', 0: 'Importance'}).head(10), use_container_width=True)

with tabs[4]:
    st.header('Lig Analizi')
    league_df = build_league_table(played_df)
    st.dataframe(league_df, use_container_width=True)

with tabs[5]:
    st.header('Backtest')
    seasons = sorted([s for s in df['Season'].dropna().unique()]) if 'Season' in df.columns else []
    season = st.selectbox('Season', seasons) if seasons else None
    test = played_df[played_df['Season'] == season] if season else played_df.copy()
    records = []
    correct = 0
    total = 0
    for _, row in test.iterrows():
        pred = ai.predict(row)
        if not pred:
            continue
        predicted = max(['MS1', 'MS0', 'MS2'], key=lambda k: pred.get(k, 0))
        real = 'MS1' if row['FTHG'] > row['FTAG'] else ('MS0' if row['FTHG'] == row['FTAG'] else 'MS2')
        hit = int(predicted == real)
        correct += hit; total += 1
        records.append({'Maç': f"{row['HomeTeam']} - {row['AwayTeam']}", 'Tahmin': predicted, 'Gerçek': real, 'Doğru': hit})
    acc = round((correct / total) * 100, 2) if total else 0
    st.metric('Accuracy', acc)
    plot_backtest(acc)
    if records:
        st.dataframe(pd.DataFrame(records).head(200), use_container_width=True)

with tabs[6]:
    st.header('ROI / Yield Paneli')
    roi_rows = []
    use = played_df.dropna(subset=['B365CH', 'B365CD', 'B365CA'])
    for div, g in use.groupby('Div'):
        profit = 0.0; bets = 0
        for _, row in g.iterrows():
            pred = ai.predict(row)
            if not pred:
                continue
            market = max(['MS1', 'MS0', 'MS2'], key=lambda k: pred.get(k, 0))
            odds = row['B365CH'] if market == 'MS1' else (row['B365CD'] if market == 'MS0' else row['B365CA'])
            real = 'MS1' if row['FTHG'] > row['FTAG'] else ('MS0' if row['FTHG'] == row['FTAG'] else 'MS2')
            profit += (float(odds) - 1.0) if market == real else -1.0
            bets += 1
        if bets:
            roi_rows.append({'Lig': div, 'Bet': bets, 'Profit Unit': round(profit, 2), 'ROI %': round((profit / bets) * 100, 2)})
    roi_df = pd.DataFrame(roi_rows).sort_values('ROI %', ascending=False) if roi_rows else pd.DataFrame()
    st.dataframe(roi_df, use_container_width=True)

with tabs[7]:
    st.header('Günlük Rapor')
    report = build_daily_report(match_name='Football Betting Engine')
    if report:
        excel = to_excel_bytes(report)
        st.download_button('Excel indir', excel, 'report.xlsx')
    else:
        st.info('Rapor için en az bir analiz çalıştırman gerekiyor.')
