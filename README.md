# Premier League Forecasting Pipeline

A Python data pipeline that tracks the Premier League race using live data.

## What it does
- **Ingests live data** from the football-data.org REST API and caches it locally to stay within the free tier's 10-calls-per-minute limit
- **Scenario analysis:** calculates each team's "magic number", the points needed to secure the title, top 4 or safety, accounting for games in hand
- **Match forecasts:** a Poisson model turns each team's scoring and conceding rates into win, draw and loss probabilities


## How it works
**Magic number:** finds the closest rival who could still overtake a team, takes the most points that rival could finish with (current points + 3 × games left), and subtracts the team's current points from that total plus one.

**Poisson model:** estimates expected goals for each side from attack and defense rates plus a home advantage, builds a grid of every likely scoreline, and sums it into win/draw/loss probabilities.

## Project structure
| File | Purpose |
|---|---|
| `FootballData_Fetcher.py` | Pulls and caches data from football-data.org |
| `logicCal.py` | Magic number and clinch scenario logic |
| `Predictor.py` | Poisson match predictor |
| `main.py` | Terminal menu |
| `app.py` | Streamlit web app (in progress) |

## How to run it
1. `pip install -r requirements.txt`
2. Copy `config_example.py` to `config.py` and add your football-data.org API key
3. `py main.py`

## Next steps
- Streamlit web app
- Monte Carlo season forecast, back-tested on the 2024 season with Brier scores
- AI agent that answers questions by calling these functions as tools
