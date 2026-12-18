"""
Back-test the Poisson match predictor on a finished Premier League season.

For each match, team strengths are calculated ONLY from matches played before
it (walk-forward), so the model never sees future results. The script reports:
  - accuracy: how often the most likely outcome (home win / draw / away win) was right
  - Brier score: how good the probabilities were (0 = perfect, lower is better)
  - simple baselines to compare against

Usage:
    py backtest.py            # 2024-25 season (season=2024)
    py backtest.py 2023       # another season

Needs your football-data.org key, either as FOOTBALL_DATA_KEY in config.py
or as the environment variable FOOTBALL_DATA_KEY.
"""

import json
import math
import os
import sys

import requests

SEASON = int(sys.argv[1]) if len(sys.argv) > 1 else 2024
CACHE_FILE = f"pl_matches_{SEASON}.json"

# Match these to Predictor.py so you're testing the same model
HOME_ADVANTAGE = 1.15     # multiplier on the home side's expected goals
MAX_GOALS = 10            # scorelines 0-0 up to 10-10
MIN_GAMES = 5             # skip matches until both teams have played this many


def get_api_key():
    try:
        import config
        return config.FOOTBALL_DATA_KEY
    except (ImportError, AttributeError):
        return os.environ["FOOTBALL_DATA_KEY"]


def load_matches():
    """Load the season's finished matches, from the local cache if possible (1 API call)."""
    if os.path.exists(CACHE_FILE):
        with open(CACHE_FILE) as f:
            return json.load(f)

    url = f"https://api.football-data.org/v4/competitions/PL/matches?season={SEASON}&status=FINISHED"
    response = requests.get(url, headers={"X-Auth-Token": get_api_key()})
    response.raise_for_status()

    matches = []
    for m in response.json()["matches"]:
        matches.append({
            "date": m["utcDate"],
            "home": m["homeTeam"]["name"],
            "away": m["awayTeam"]["name"],
            "home_goals": m["score"]["fullTime"]["home"],
            "away_goals": m["score"]["fullTime"]["away"],
        })
    matches.sort(key=lambda m: m["date"])

    with open(CACHE_FILE, "w") as f:
        json.dump(matches, f, indent=4)
    return matches


def poisson(k, lam):
    return math.exp(-lam) * lam ** k / math.factorial(k)


def predict(stats, home, away):
    """Return (P home win, P draw, P away win) from goals-for/against rates so far."""
    total_goals = sum(s["gf"] for s in stats.values())
    total_games = sum(s["played"] for s in stats.values())
    league_avg = total_goals / total_games  # average goals per team per game

    h, a = stats[home], stats[away]
    home_attack = (h["gf"] / h["played"]) / league_avg
    home_defence = (h["ga"] / h["played"]) / league_avg
    away_attack = (a["gf"] / a["played"]) / league_avg
    away_defence = (a["ga"] / a["played"]) / league_avg

    lam_home = home_attack * away_defence * league_avg * HOME_ADVANTAGE
    lam_away = away_attack * home_defence * league_avg

    p_home = p_draw = p_away = 0.0
    for hg in range(MAX_GOALS + 1):
        for ag in range(MAX_GOALS + 1):
            p = poisson(hg, lam_home) * poisson(ag, lam_away)
            if hg > ag:
                p_home += p
            elif hg == ag:
                p_draw += p
            else:
                p_away += p

    total = p_home + p_draw + p_away  # renormalise the tiny tail above MAX_GOALS
    return p_home / total, p_draw / total, p_away / total


def outcome(m):
    if m["home_goals"] > m["away_goals"]:
        return 0  # home win
    if m["home_goals"] == m["away_goals"]:
        return 1  # draw
    return 2      # away win


def main():
    matches = load_matches()
    stats = {}
    tested = correct = 0
    brier_total = 0.0
    home_baseline_correct = 0

    for m in matches:
        home, away = m["home"], m["away"]
        for team in (home, away):
            stats.setdefault(team, {"played": 0, "gf": 0, "ga": 0, "pts": 0, "exp_pts": 0.0})

        actual = outcome(m)
        actual_home_pts = (3, 1, 0)[actual]
        actual_away_pts = (0, 1, 3)[actual]

        # Predict only once both teams have enough history
        if stats[home]["played"] >= MIN_GAMES and stats[away]["played"] >= MIN_GAMES:
            probs = predict(stats, home, away)

            # Points the model expected each side to get from this match
            stats[home]["exp_pts"] += 3 * probs[0] + probs[1]
            stats[away]["exp_pts"] += 3 * probs[2] + probs[1]

            tested += 1
            if probs.index(max(probs)) == actual:
                correct += 1
            if actual == 0:
                home_baseline_correct += 1
            brier_total += sum((p - (1 if i == actual else 0)) ** 2 for i, p in enumerate(probs))
        else:
            # Early-season matches weren't predicted, so count their real points
            stats[home]["exp_pts"] += actual_home_pts
            stats[away]["exp_pts"] += actual_away_pts

        # Then add this result to the history
        stats[home]["pts"] += actual_home_pts
        stats[away]["pts"] += actual_away_pts
        stats[home]["played"] += 1
        stats[home]["gf"] += m["home_goals"]
        stats[home]["ga"] += m["away_goals"]
        stats[away]["played"] += 1
        stats[away]["gf"] += m["away_goals"]
        stats[away]["ga"] += m["home_goals"]

    if tested == 0:
        print("No matches tested. Check the season and MIN_GAMES.")
        return

    print(f"Season: {SEASON}-{(SEASON + 1) % 100:02d}")
    print(f"Matches in season: {len(matches)}")
    print(f"Matches tested (after first {MIN_GAMES} games per team): {tested}")
    print(f"Model accuracy: {correct / tested:.1%} ({correct}/{tested})")
    print(f"Brier score: {brier_total / tested:.3f}  (lower is better; always guessing 1/3 each = 0.667)")
    print(f"Baseline, always pick home win: {home_baseline_correct / tested:.1%}")
    print_table(stats)


def print_table(stats):
    """Final table from real results, next to the points the model expected."""
    actual_order = sorted(
        stats,
        key=lambda t: (stats[t]["pts"], stats[t]["gf"] - stats[t]["ga"], stats[t]["gf"]),
        reverse=True,
    )
    model_order = sorted(stats, key=lambda t: stats[t]["exp_pts"], reverse=True)
    model_pos = {team: i + 1 for i, team in enumerate(model_order)}

    print()
    print("Final table (real results) vs. model's expected points")
    print(f"{'Pos':>3}  {'Team':<28}{'P':>3}{'GD':>5}{'Pts':>5}{'Model Pts':>11}{'Model Pos':>11}")
    for i, team in enumerate(actual_order, start=1):
        s = stats[team]
        gd = s["gf"] - s["ga"]
        print(f"{i:>3}  {team:<28}{s['played']:>3}{gd:>+5}{s['pts']:>5}"
              f"{s['exp_pts']:>11.1f}{model_pos[team]:>11}")

    total_gap = sum(abs(stats[t]["pts"] - stats[t]["exp_pts"]) for t in stats)
    print(f"\nAverage gap between real and expected points: {total_gap / len(stats):.1f} per team")


if __name__ == "__main__":
    main()