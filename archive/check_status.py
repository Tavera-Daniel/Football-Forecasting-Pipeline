# Checks your API-Football account. Does NOT use up any of your daily requests.
import requests
import config

r = requests.get(
    "https://v3.football.api-sports.io/status",
    headers={"x-apisports-key": config.API_KEY}
)
data = r.json()

if data.get("errors"):
    print("Key problem:", data["errors"])
else:
    info = data["response"]
    print("Account:", info["account"]["firstname"], info["account"]["lastname"])
    print("Plan:", info["subscription"]["plan"], "| active:", info["subscription"]["active"])
    print("Requests today:", info["requests"]["current"], "of", info["requests"]["limit_day"])