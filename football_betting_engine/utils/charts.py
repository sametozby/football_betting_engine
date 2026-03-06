import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st


def plot_market_probs(market_probs):

    if not market_probs:
        return

    df = pd.DataFrame({
        "Market": list(market_probs.keys()),
        "Probability": list(market_probs.values())
    })

    fig, ax = plt.subplots()

    ax.bar(df["Market"], df["Probability"])

    ax.set_ylabel("Probability %")
    ax.set_title("Market Probabilities")

    plt.xticks(rotation=30)

    st.pyplot(fig)


def plot_score_distribution(score_df):

    if score_df is None or score_df.empty:
        return

    fig, ax = plt.subplots()

    ax.bar(score_df["Skor"], score_df["Olasılık %"])

    ax.set_title("Score Distribution")

    plt.xticks(rotation=45)

    st.pyplot(fig)


def plot_backtest(acc):

    fig, ax = plt.subplots()

    ax.bar(["Accuracy"], [acc])

    ax.set_ylim(0, 100)

    ax.set_title("Backtest Accuracy")

    st.pyplot(fig)