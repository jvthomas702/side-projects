import requests
import pandas as pd
import numpy as np
import time
from datetime import date, timedelta, datetime
import sys

# --- CONFIGURATION ---
SEASON_START = date(2025, 10, 21) # Start of 2025-26 Season
TODAY = date.today()
SCOREBOARD_URL = "http://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
SUMMARY_URL = "http://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary"
OUTPUT_FILE = "nba_volatility_2025_26.csv"

def get_dates_to_scrape():
    """Generates a list of date strings (YYYYMMDD) from season start to yesterday."""
    dates = []
    current_date = SEASON_START
    while current_date < TODAY:
        dates.append(current_date.strftime("%Y%m%d"))
        current_date += timedelta(days=1)
    return dates

def get_game_ids_for_date(date_str):
    """Fetches all Game IDs for a specific date."""
    try:
        url = f"{SCOREBOARD_URL}?dates={date_str}"
        resp = requests.get(url, timeout=10).json()
        games = []
        for event in resp.get('events', []):
            status = event['status']['type']['state']
            if status == 'post': # Only completed games
                games.append({
                    'id': event['id'],
                    'name': event['name'],
                    'date': date_str,
                    'shortName': event.get('shortName', 'Unknown')
                })
        return games
    except Exception as e:
        print(f"Error fetching schedule for {date_str}: {e}")
        return []

def calculate_volatility(game_id):
    """Fetches WP data and returns the Volatility Index."""
    try:
        params = {'event': game_id}
        resp = requests.get(SUMMARY_URL, params=params, timeout=10).json()
        
        if 'winprobability' not in resp:
            return None # No data available (common for pre-season or blowouts)
            
        wp_data = resp['winprobability']
        df = pd.DataFrame(wp_data)
        
        # Calculate Volatility: Average absolute change in Win % per play
        # We multiply by 100 to make it readable (e.g., 5.4 instead of 0.054)
        volatility = df['homeWinPercentage'].diff().abs().mean() * 100
        
        # Additional Metric: "Comeback Factor" (Max deficit overcome)
        # 1.0 means home team winning, 0.0 means away team winning
        min_prob = df['homeWinPercentage'].min()
        max_prob = df['homeWinPercentage'].max()
        
        # If Home won (prob ended > 0.5), comeback is how low they got.
        # If Away won, comeback is how high Home got.
        final_result = df['homeWinPercentage'].iloc[-1]
        winner = "Home" if final_result > 0.5 else "Away"
        
        comeback_score = 0
        if winner == "Home":
            comeback_score = (1.0 - min_prob) * 100
        else:
            comeback_score = max_prob * 100
            
        return round(volatility, 3), round(comeback_score, 1), winner
        
    except Exception:
        return None, None, None

def main():
    print(f"--- STARTING SCRAPE: {SEASON_START} to {TODAY} ---")
    all_game_data = []
    dates = get_dates_to_scrape()
    
    total_dates = len(dates)
    
    for i, day in enumerate(dates):
        # Progress indicator
        sys.stdout.write(f"\rProcessing Day {i+1}/{total_dates}: {day}")
        sys.stdout.flush()
        
        games = get_game_ids_for_date(day)
        
        for game in games:
            vol, comeback, winner = calculate_volatility(game['id'])
            
            if vol is not None:
                all_game_data.append({
                    'date': game['date'],
                    'game_id': game['id'],
                    'matchup': game['name'],
                    'winner': winner,
                    'volatility_index': vol,
                    'comeback_score': comeback
                })
            
            # Rate limit protection (very important)
            time.sleep(0.1) 
            
    print(f"\n\n--- SCRAPE COMPLETE ---")
    print(f"Successfully analyzed {len(all_game_data)} games.")
    
    # Save to CSV
    df_results = pd.DataFrame(all_game_data)
    df_results = df_results.sort_values(by='volatility_index', ascending=False)
    
    df_results.to_csv(OUTPUT_FILE, index=False)
    print(f"Data saved to {OUTPUT_FILE}")
    
    # Show Top 5 Most Volatile Games
    print("\nTOP 5 MOST VOLATILE GAMES OF THE SEASON:")
    print(df_results[['date', 'matchup', 'volatility_index']].head(5))

if __name__ == "__main__":
    main()