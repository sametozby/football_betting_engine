import pandas as pd


class TeamStrength:

    def __init__(self, base_attack=1.0, base_defense=1.0, lr=0.08):

        self.attack = {}
        self.defense = {}

        self.base_attack = base_attack
        self.base_defense = base_defense

        self.lr = lr


    def get_strength(self, team):

        if team not in self.attack:

            self.attack[team] = self.base_attack
            self.defense[team] = self.base_defense

        return self.attack[team], self.defense[team]


    def update(self, home, away, hg, ag):

        ha, hd = self.get_strength(home)
        aa, ad = self.get_strength(away)

        exp_home = ha / max(ad, 0.2)
        exp_away = aa / max(hd, 0.2)

        self.attack[home] = max(
            0.2,
            ha + self.lr * (hg - exp_home)
        )

        self.attack[away] = max(
            0.2,
            aa + self.lr * (ag - exp_away)
        )

        self.defense[home] = max(
            0.2,
            hd + self.lr * (ag - exp_away)
        )

        self.defense[away] = max(
            0.2,
            ad + self.lr * (hg - exp_home)
        )


def build_strength(df):

    model = TeamStrength()

    rows = []

    df = df.sort_values("Date")

    for _, row in df.iterrows():

        home = row["HomeTeam"]
        away = row["AwayTeam"]

        hg = row["FTHG"]
        ag = row["FTAG"]

        ha, hd = model.get_strength(home)
        aa, ad = model.get_strength(away)

        rows.append({
            "home_attack": ha,
            "home_defense": hd,
            "away_attack": aa,
            "away_defense": ad,
            "strength_diff": ha - aa
        })

        model.update(home, away, hg, ag)

    return pd.DataFrame(rows)