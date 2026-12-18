#Predictor
#Predicts single matches with a Poisson goals model
#Ratings come from each team's overall goals scored/conceded this season (TOTAL table),
#plus a fixed home advantage, because the free data has no home/away split

from math import exp, factorial

shrink_games = 5     # early-season ratings are pulled toward average (1.0) as if from 5 "average" games
home_advantage = 1.10  # home teams score ~10% above the league average, away teams ~10% below
                       # (about 1.2x as many goals at home as away; a typical Premier League figure)


class Forecaster:

    def __init__(self, team_goals):
        # team_goals = output of FootballData_Fetcher.FetchTeamGoals()
        if not team_goals:
            raise RuntimeError("No team goals data. Check FetchTeamGoals.")
        self.teams = team_goals
        self._league_average()
        self._team_ratings()

    def _league_average(self):
        # Average goals ONE team scores per game, across the whole league
        total_goals = sum(t["goals_for"] for t in self.teams.values())
        total_games = sum(t["played"] for t in self.teams.values())
        self.avg_goals = total_goals / total_games
        self.avg_home_goals = self.avg_goals * home_advantage
        self.avg_away_goals = self.avg_goals * (2 - home_advantage)

    def _shrink(self, raw_rating, games):
        return (raw_rating * games + 1.0 * shrink_games) / (games + shrink_games)

    def _team_ratings(self):
        # 1.0 = league average. Attack 1.3 = scores 30% more than average.
        # Defence 0.8 = concedes 20% less than average (lower is better).
        self.ratings = {}
        for name, t in self.teams.items():
            played = t["played"]
            attack = (t["goals_for"] / played) / self.avg_goals if played else 1.0
            defence = (t["goals_against"] / played) / self.avg_goals if played else 1.0
            self.ratings[name] = {
                "attack": self._shrink(attack, played),
                "defence": self._shrink(defence, played),
            }

    def _poisson(self, expected, k):  # the Poisson distribution equation
        # Chance of scoring exactly k goals when you expect 'expected' goals
        return expected ** k * exp(-expected) / factorial(k)
        #      λ^k          ·  e^(−λ)          /  k!

    def predict_match(self, home, away):
        h = self.ratings[home]
        a = self.ratings[away]

        # Expected goals: attack x opponent's defence x league average (with home advantage) Added
        home_xg = h["attack"] * a["defence"] * self.avg_home_goals
        away_xg = a["attack"] * h["defence"] * self.avg_away_goals

        # Every scoreline's probability, added up into win / draw / loss
        home_win = draw = away_win = 0.0
        likely_score, likely_prob = (0, 0), 0.0
        for hg in range(11):
            for ag in range(11):
                p = self._poisson(home_xg, hg) * self._poisson(away_xg, ag)
                if hg > ag:
                    home_win += p
                elif hg == ag:
                    draw += p
                else:
                    away_win += p
                if p > likely_prob:
                    likely_score, likely_prob = (hg, ag), p

        return {
            "home": home, "away": away,
            "home_xg": home_xg, "away_xg": away_xg,
            "home_win": home_win, "draw": draw, "away_win": away_win,
            "likely_score": likely_score, "likely_score_prob": likely_prob,
        }