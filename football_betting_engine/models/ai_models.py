import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split


class AIModels:
    def __init__(self):
        self.models = {}
        self.features = [
            'B365CH', 'B365CD', 'B365CA', 'strength_diff', 'shot_diff', 'sot_diff',
            'form_pts_diff', 'tempo_index', 'home_attack_rating', 'away_attack_rating', 'attack_vs_defense'
        ]
        self.feature_importances_ = {}

    def prepare(self, df):
        df = df.copy()
        for f in self.features:
            if f not in df.columns:
                df[f] = 0.0
        df[self.features] = df[self.features].apply(pd.to_numeric, errors='coerce').fillna(0.0)
        df = df.dropna(subset=['FTHG', 'FTAG']).copy()
        df['MS'] = df.apply(lambda x: 1 if x['FTHG'] > x['FTAG'] else (0 if x['FTHG'] == x['FTAG'] else -1), axis=1)
        df['KG'] = ((df['FTHG'] > 0) & (df['FTAG'] > 0)).astype(int)
        df['O25'] = ((df['FTHG'] + df['FTAG']) > 2.5).astype(int)
        return df

    def train(self, df):
        df = self.prepare(df)
        if len(df) < 20:
            return
        X = df[self.features]
        for target in ['MS', 'KG', 'O25']:
            y = df[target]
            stratify = y if y.nunique() > 1 else None
            X_train, _, y_train, _ = train_test_split(X, y, test_size=0.2, random_state=42, stratify=stratify)
            model = RandomForestClassifier(n_estimators=200, max_depth=10, random_state=42, n_jobs=-1)
            model.fit(X_train, y_train)
            self.models[target] = model
            self.feature_importances_[target] = pd.Series(model.feature_importances_, index=self.features).sort_values(ascending=False)

    def _row_to_frame(self, row):
        if isinstance(row, pd.Series):
            row = row.to_dict()
        payload = {f: row.get(f, 0.0) if isinstance(row, dict) else 0.0 for f in self.features}
        return pd.DataFrame([payload])[self.features].apply(pd.to_numeric, errors='coerce').fillna(0.0)

    def predict(self, row):
        if not self.models:
            return {}
        X = self._row_to_frame(row)
        result = {}
        if 'MS' in self.models:
            probs = self.models['MS'].predict_proba(X)[0]
            classes = self.models['MS'].classes_
            mp = dict(zip(classes, probs))
            result['MS1'] = mp.get(1, 0) * 100
            result['MS0'] = mp.get(0, 0) * 100
            result['MS2'] = mp.get(-1, 0) * 100
        if 'KG' in self.models:
            probs = self.models['KG'].predict_proba(X)[0]
            classes = self.models['KG'].classes_
            mp = dict(zip(classes, probs))
            result['KG Var'] = mp.get(1, 0) * 100
            result['KG Yok'] = mp.get(0, 0) * 100
        if 'O25' in self.models:
            probs = self.models['O25'].predict_proba(X)[0]
            classes = self.models['O25'].classes_
            mp = dict(zip(classes, probs))
            result['2.5 Üst'] = mp.get(1, 0) * 100
            result['2.5 Alt'] = mp.get(0, 0) * 100
        return {k: round(v, 2) for k, v in result.items()}

    def get_feature_importance(self, target='MS'):
        return self.feature_importances_.get(target, pd.Series(dtype=float))
