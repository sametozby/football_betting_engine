import pandas as pd


class SelfLearningEngine:

    def __init__(self):

        self.history = []

    def log_prediction(self, match, market, prob, result):

        self.history.append({
            "Match": match,
            "Market": market,
            "Prediction %": prob,
            "Result": result
        })

    def get_history(self):

        return pd.DataFrame(self.history)

    def accuracy(self):

        df = self.get_history()

        if df.empty:
            return 0

        correct = df.apply(
            lambda x: 1 if (
                x["Prediction %"] > 50 and x["Result"] == 1
            ) else 0,
            axis=1
        )

        return round(correct.mean() * 100, 2)