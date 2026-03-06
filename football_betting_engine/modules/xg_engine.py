def compute_xg(home_attack,
               away_attack,
               home_shots,
               away_shots,
               hst,
               ast,
               league_goal_avg=2.6):

    shot_quality_home = (hst + 1) / (home_shots + 2)
    shot_quality_away = (ast + 1) / (away_shots + 2)

    tempo = (home_shots + away_shots) / 20

    tempo = max(0.6, min(1.6, tempo))

    base_home = league_goal_avg / 2
    base_away = league_goal_avg / 2

    xg_home = base_home * home_attack * shot_quality_home * tempo
    xg_away = base_away * away_attack * shot_quality_away * tempo

    return round(xg_home, 2), round(xg_away, 2)