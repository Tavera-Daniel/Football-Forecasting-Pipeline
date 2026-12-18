#Data Fetcher
#This scrpt is responsible for retrieving the football data from the API
#And parsing and organizing it for use in the rest of the application

#https://v3.football.api-sports.io/standings?league=39&season=2024

import requests
import config
import json

class Data_Fetcher:

    def __init__(self):
        self.api_key = config.API_KEY
        self.api_host = "v3.football.api-sports.io"
        self.base_url = "https://v3.football.api-sports.io/standings"

    def FetchLeagueData(self, league_id, cache_file = None, season = config.SEASON):
        if cache_file is None:
            cache_file = f"standings_cache_{season}.json"
        
        try:
            with open(cache_file, "r") as f:
                print(f"Using cached data from {cache_file}...")
                data = json.load(f)
        
        except FileNotFoundError:
            print(f"No cache found, fetching season {season} from API...")
            #The Handshake with the API Data retrieval
            headers = {"x-apisports-Key": self.api_key,}#Tells the API who we are and what key we are using to access it
            parameters = {# what exactly are we using from the API
                "league": league_id,
                "season": season
            }
            response = requests.get(self.base_url, headers=headers, params=parameters)#requets.get is the actual call to the API
            response.raise_for_status()  # Check if the request was successful
            data = response.json()  # Return the JSON data #the program recieves the data block from the API
            #the .json after response converts the text into a python dictionary so now we can use things like ['response'] and ['league'] to get certain information
            
            
            #method saves data locally 
            #the w just stands for write and write the file
            #json.dump just dumps it into the file
            #indent = 4 makes it look nice
            #with opens and closes the file when you are done
            #You HAVE to indent back to close it

            #Open the file 'standings_cache.json' for writing, and while it's open, let's just call it f
            if data.get("errors"):
                raise RuntimeError(f"API error: {data['errors']}")
            
            if not data.get("response"):
                raise RuntimeError(f"No standings returned for seasons{season}.")

            with open(cache_file, "w") as f:
                json.dump(data, f, indent = 4)  # Cache the data for future use

        raw_data = data['response'][0]['league']['standings'][0]  # Extract the relevant part of the data

        #Open data from file in layers.
        #Goes deeper layer by layer

        cleaned_data = []

        #The for loop goes through all the teams in the league and just pulls out these 4 pieces of infomation
        #then it adds then to the cleaned_data list
        for team in raw_data:
            team_info = {
                "rank": team['rank'],
                "team_name": team['team']['name'],
                "points": team['points'],
                "played": team['all']['played'],
            }
            cleaned_data.append(team_info)
        return cleaned_data



#set API_HOST = "v3.football.api-sports.io"

#set URL = "https://v3.football.api-sports.io/standings?league=" + league_id + "&season=2024"


'''METHOD FetchLeagueData(api_key, league_id):
    // API logic goes here
    RETURN raw_data'''