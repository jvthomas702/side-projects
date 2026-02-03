import pandas as pd
import numpy as np

# --- CONFIGURATION ---
INPUT_FILE = "nba_volatility_2025_26.csv"

def parse_teams(matchup_str):
    """
    Robust parser that handles multiple formats:
    - "LAL @ GSW"
    - "Lakers at Warriors"
    - "Lakers vs Warriors"
    """
    # Clean the string just in case
    matchup_str = str(matchup_str).strip()
    
    if " @ " in matchup_str:
        parts = matchup_str.split(" @ ")
        return parts[0], parts[1]
    
    if " at " in matchup_str:
        parts = matchup_str.split(" at ")
        return parts[0], parts[1]
        
    if " vs " in matchup_str:
        parts = matchup_str.split(" vs ")
        return parts[0], parts[1]
        
    # Fallback: If we can't parse it, return the whole string as the "Away" team just to see it
    return matchup_str, "Unknown"

def main():
    print("--- LOADING DATA ---")
    try:
        df = pd.read_csv(INPUT_FILE)
        print(f"Loaded {len(df)} games.")
        
        # DEBUG: Print the first matchup to prove it's reading correctly
        first_match = df['matchup'].iloc[0]
        print(f"DEBUG: Sample Matchup String -> '{first_match}'")
        
    except FileNotFoundError:
        print(f"Error: Could not find {INPUT_FILE}.")
        return

    # --- DATA PROCESSING ---
    team_stats = {}

    for index, row in df.iterrows():
        away, home = parse_teams(row['matchup'])
        
        # Skip if parser failed completely
        if home == "Unknown":
            continue
            
        volatility = row['volatility_index']
        winner = row['winner'] # "Home" or "Away"
        
        # Initialize dictionary entries if new team
        if home not in team_stats: team_stats[home] = {'games': 0, 'volatility_sum': 0, 'wins': 0}
        if away not in team_stats: team_stats[away] = {'games': 0, 'volatility_sum': 0, 'wins': 0}
        
        # Update Stats
        team_stats[home]['games'] += 1
        team_stats[home]['volatility_sum'] += volatility
        if winner == "Home": team_stats[home]['wins'] += 1
            
        team_stats[away]['games'] += 1
        team_stats[away]['volatility_sum'] += volatility
        if winner == "Away": team_stats[away]['wins'] += 1

    # Convert to DataFrame
    results = []
    for team, stats in team_stats.items():
        # Only include teams with enough sample size (e.g., >5 games)
        if stats['games'] > 5:
            results.append({
                'Team': team,
                'Games': stats['games'],
                'Avg_Volatility': stats['volatility_sum'] / stats['games'],
                'Win_Pct': (stats['wins'] / stats['games']) * 100
            })
    
    results_df = pd.DataFrame(results)

    # --- FINAL OUTPUTS ---
    if results_df.empty:
        print("\nERROR: No teams found. Please check the 'DEBUG' line above.")
        return

    print("\n\n=== FINDING 1: THE CHAOS RANKINGS (Top 5) ===")
    print("Teams that play the most unstable games:")
    print(results_df.sort_values(by='Avg_Volatility', ascending=False)[['Team', 'Avg_Volatility', 'Win_Pct']].head(5).to_string(index=False))

    print("\n\n=== FINDING 2: THE ANESTHESIA RANKINGS (Top 5) ===")
    print("Teams that play the most stable games:")
    print(results_df.sort_values(by='Avg_Volatility', ascending=True)[['Team', 'Avg_Volatility', 'Win_Pct']].head(5).to_string(index=False))

    print("\n\n=== FINDING 3: THE 'CLUTCH' CORRELATION ===")
    correlation = results_df['Avg_Volatility'].corr(results_df['Win_Pct'])
    print(f"Correlation: {correlation:.4f}")
    
    if correlation > 0.15:
        print("-> Conclusion: POSITIVE. Volatile, messy games favor winning teams.")
    elif correlation < -0.15:
        print("-> Conclusion: NEGATIVE. Stable, controlled games favor winning teams.")
    else:
        print("-> Conclusion: NEUTRAL. Chaos is random.")

if __name__ == "__main__":
    main()