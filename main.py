#Main Logic Calculator
#This script is responsible for using the data from Data Fetcher and calculating the logic
#Use methods like calculate_top_4,identify_direct_rivals(), calculate_Title_hopes etc
import json
from FootballData_Fetcher import FootballData_Fetcher
from logicCal import logicCal
from Predictor import Forecaster

USE_TEST_DATA = False
totalGames = 38
ZONES = {"Title": 2, "Top 4": 5, "Survival": 18}  # zone name -> first rank OUTSIDE the zone

def ordinal(n):  # 1 -> 1st, 2 -> 2nd, 11 -> 11th
    if 11 <= n % 100 <= 13:
        return f"{n}th"
    return f"{n}" + {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")

def load_test_table(path="tests/test_standings.json"):
    # Made-up mid-season table, stored in API-Football's layout, so unwrap it here
    with open(path, "r") as f:
        data = json.load(f)
    rows = data['response'][0]['league']['standings'][0]
    return [{"rank": t['rank'], "team_name": t['team']['name'],
             "points": t['points'], "played": t['all']['played']} for t in rows]

def pick_team(calculator, prompt = "Enter the name of your team: "):
    TTeam_stats = None
    while TTeam_stats is None:
        targetTeam = input(prompt) # Get user input for their team
        TTeam_stats = calculator.get_team_stats(targetTeam) # Get the stats for the target team
    return TTeam_stats

def show_summary(calculator, TTeam_stats):
    maxPointsTeam = calculator.calculate_max_points(TTeam_stats['points'],TTeam_stats['played'])
    gamesLeft = totalGames - TTeam_stats['played']
    print(f"\nFound {TTeam_stats['team_name']} with {TTeam_stats['points']} points. It currently sits at {ordinal(TTeam_stats['rank'])} place.")
    print(f"The highest amount of points {TTeam_stats['team_name']} can get are {maxPointsTeam} points")
    print(f"They currently have {gamesLeft} games left to play.\n")

def show_prediction(calculator, forecaster):
    home = pick_team(calculator, "Home team: ")
    away = pick_team(calculator, "Away team: ")
    
    while away['team_name'] == home['team_name']:
        print("A team can't play itself. Pick a different away team.")
        away = pick_team(calculator, "Away team: ")    
    
    r = forecaster.predict_match(home['team_name'], away['team_name'])

    print(f"\n{r['home']} vs {r['away']}")
    print(f"Expected goals: {r['home_xg']:.2f} - {r['away_xg']:.2f}")
    print(f"{r['home']} win: {r['home_win']:.1%}")
    print(f"Draw: {r['draw']:.1%}")
    print(f"{r['away']} win: {r['away_win']:.1%}")
    hg, ag = r['likely_score']
    print(f"Most likely score: {hg}-{ag} ({r['likely_score_prob']:.1%})")

def show_zone(calculator, TTeam_stats, zoneName, boundaryRank):
    gatekeeper = calculator.GetRivalCeiling(TTeam_stats, boundaryRank)
    result = calculator.CalculateMagicNumber(TTeam_stats, gatekeeper, boundaryRank)
    status = result['status']
    magic = result['magic_number']
    name = TTeam_stats['team_name']
    pointsLeft = (totalGames - TTeam_stats['played']) * 3

    if status == "CLINCHED":
        print(f"{zoneName}: CLINCHED - {gatekeeper['team_name']} can reach at most {gatekeeper['ceiling']} pts.")
    elif status == "ELIMINATED":
        print(f"{zoneName}: ELIMINATED - {name} can no longer finish in this zone.")
    elif status == "OUT_OF_CONTROL":
        print(f"{zoneName}: OUT OF CONTROL - needs {magic} pts but only {pointsLeft} left. Needs help from other results.")
    else:  # ACTIVE
        print(f"{zoneName}: ACTIVE - needs {magic} more pts to guarantee it "
              f"({gatekeeper['team_name']} can still reach {gatekeeper['ceiling']}).")


def show_table(league_table):
    print(f"\n{'Pos':<5}{'Team':<22}{'Pts':>4}{'P':>4}")
    for team in league_table:
        print(f"{team['rank']:<5}{team['team_name']:<22}{team['points']:>4}{team['played']:>4}")

def show_menu():
    print("\nWhat do you want to know?")
    print("  1. Title chances")
    print("  2. Top 4 chances")
    print("  3. Relegation / survival")
    print("  4. All of the above")
    print("  5. Show league table")
    print("  6. Pick a different team")
    print("  7. Predict a match")
    print("  q. Quit")

def main():
    if USE_TEST_DATA:
        league_table = load_test_table()                              # made-up mid-season table
    else:
        league_table = FootballData_Fetcher().FetchLeagueData("PL")   # live current season
    calculator = logicCal(league_table) # Create an instance of the Logic_Calculator with the fetched data

    forecaster = None
    if not USE_TEST_DATA:
        forecaster = Forecaster(FootballData_Fetcher().FetchTeamGoals("PL"))
    
    TTeam_stats = pick_team(calculator)
    show_summary(calculator, TTeam_stats)

    zone_options = {"1": "Title", "2": "Top 4", "3": "Survival"}

    while True:
        show_menu()
        choice = input("Choose an option: ").strip().lower()

        if choice in zone_options:
            zoneName = zone_options[choice]
            print()
            show_zone(calculator, TTeam_stats, zoneName, ZONES[zoneName])
        elif choice == "4":
            print()
            for zoneName, boundaryRank in ZONES.items():
                show_zone(calculator, TTeam_stats, zoneName, boundaryRank)
        elif choice == "5":
            show_table(league_table)
        elif choice == "6":
            TTeam_stats = pick_team(calculator)
            show_summary(calculator, TTeam_stats)
        elif choice == "7":
            if forecaster is None:
                print("Match predictions need live data (set USE_TEST_DATA = False).")
            else:
                show_prediction(calculator, forecaster)        
        elif choice == "q":
            print("Goodbye!")
            break
        else:
            print("Not a valid option, try again.")


if __name__ == "__main__":
    main()





''' # 
METHOD IdentifySixPointers(TargetTeam, UpcomingFixtures, RivalList):
    // Logic to see if upcoming games are against "Direct Rivals"
    RETURN match_list # '''