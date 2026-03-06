def build_match_explanation(
    best_market,
    final_probs,
    ai_probs,
    sim_probs,
    similar_probs,
    confidence,
    similar_count,
    value_df
):
    if best_market is None:
        return "Açıklama üretilemedi."

    lines = []

    p = final_probs.get(best_market, 0)
    lines.append(
        f"Bu maç için en güçlü seçim {best_market}. Nihai model olasılığı yaklaşık %{round(p, 2)}."
    )

    ai = ai_probs.get(best_market, None) if ai_probs else None
    mc = sim_probs.get(best_market, None) if sim_probs else None
    sm = similar_probs.get(best_market, None) if similar_probs else None

    supports = []
    if ai is not None:
        supports.append(f"AI modeli %{round(ai, 2)}")
    if mc is not None:
        supports.append(f"simülasyon modeli %{round(mc, 2)}")
    if sm is not None:
        supports.append(f"benzer maç motoru %{round(sm, 2)}")

    if supports:
        lines.append("Bu seçimi destekleyen ana sinyaller: " + ", ".join(supports) + ".")

    lines.append(f"Analizde kullanılan benzer maç sayısı {similar_count}.")

    if value_df is not None and not value_df.empty:
        row = value_df[value_df["Market"] == best_market]
        if not row.empty:
            odds = row.iloc[0]["Oran"]
            ev = row.iloc[0]["EV %"]
            durum = row.iloc[0]["Durum"]
            lines.append(
                f"Bu market için kullanılan oran {odds}. Beklenen değer yaklaşık %{ev}. Durum: {durum}."
            )

    lines.append(f"Genel güven skoru {confidence}/100.")

    if confidence >= 75:
        lines.append("Model sinyalleri güçlü ve birbiriyle uyumlu.")
    elif confidence >= 55:
        lines.append("Model sinyalleri orta seviyede. Destek var ama tam uyum yok.")
    else:
        lines.append("Model sinyalleri zayıf. Bu tahminde dikkatli olunmalı.")

    return "\n\n".join(lines)