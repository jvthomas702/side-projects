import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import numpy as np

# --- CONFIGURATION ---
INPUT_FILE = "nba_volatility_2025_26.csv"

def parse_teams(matchup_str):
    """Parses 'Team A @ Team B' or 'Team A vs Team B' strings."""
    s = str(matchup_str).strip()
    if " @ " in s: return s.split(" @ ")
    if " at " in s: return s.split(" at ")
    if " vs " in s: return s.split(" vs ")
    return s, "Unknown"

def main():
    # 1. Load Data
    try:
        df = pd.read_csv(INPUT_FILE)
        print(f"Loaded {len(df)} games.")
    except FileNotFoundError:
        print(f"Error: Could not find {INPUT_FILE}")
        return

    # 2. Process Data (Aggregate by Team)
    team_stats = {}
    for _, row in df.iterrows():
        away, home = parse_teams(row['matchup'])
        if home == "Unknown": continue
        
        # Helper to update stats
        for team, is_winner in [(home, row['winner']=='Home'), (away, row['winner']=='Away')]:
            if team not in team_stats:
                team_stats[team] = {'games': 0, 'vol_sum': 0, 'wins': 0}
            team_stats[team]['games'] += 1
            team_stats[team]['vol_sum'] += row['volatility_index']
            if is_winner: team_stats[team]['wins'] += 1

    # 3. Prepare DataFrame for Plotting
    plot_data = []
    for team, stats in team_stats.items():
        if stats['games'] >= 10: # Only plot teams with significant data
            plot_data.append({
                'Team': team,
                'Win_Pct': (stats['wins'] / stats['games']) * 100,
                'Volatility': stats['vol_sum'] / stats['games']
            })
            
    df_plot = pd.DataFrame(plot_data)

    # 4. Generate the "Frown Curve" Graph
    plt.figure(figsize=(14, 8))
    sns.set_style("whitegrid")
    
    # The Scatter Points
    sns.scatterplot(
        data=df_plot, 
        x='Win_Pct', 
        y='Volatility', 
        size='Volatility', 
        sizes=(100, 400),
        hue='Volatility', 
        palette='magma_r', # Dark colors for high volatility
        legend=False,
        edgecolor='black',
        alpha=0.8
    )

    # The Polynomial Trendline (Order 2 = The Curve)
    sns.regplot(
        data=df_plot, 
        x='Win_Pct', 
        y='Volatility', 
        scatter=False, 
        order=2, 
        color='gray', 
        line_kws={'linestyle': '--', 'alpha': 0.5}
    )

    # Label every team
    for i in range(df_plot.shape[0]):
        plt.text(
            df_plot.Win_Pct[i]+0.5, 
            df_plot.Volatility[i], 
            df_plot.Team[i], 
            fontsize=9, 
            weight='bold',
            alpha=0.9
        )

    # Annotations for the "Zones"
    plt.title('The "Frown Curve": NBA Volatility vs. Win Percentage (2025-26)', fontsize=18, weight='bold')
    plt.xlabel('Win Percentage (%)', fontsize=14)
    plt.ylabel('Volatility Index (Avg Swing per Play)', fontsize=14)
    
    # Draw Zone Boxes
    # Despair Zone (Low Win, Low Vol)
    plt.axvspan(0, 35, color='gray', alpha=0.1)
    plt.text(18, df_plot['Volatility'].max(), "Trash\n(Stable Losing)", ha='center', fontsize=12, color='gray')
    
    # Chaos Zone (Mid Win, High Vol)
    plt.axvspan(35, 65, color='orange', alpha=0.1)
    plt.text(50, df_plot['Volatility'].max(), "Exciting\n(Mediocre Fighting)", ha='center', fontsize=12, color='darkorange')
    
    # Dominance Zone (High Win, Low Vol)
    plt.axvspan(65, 100, color='green', alpha=0.1)
    plt.text(82, df_plot['Volatility'].max(), "Greats\n(Stable Winning)", ha='center', fontsize=12, color='green')

    plt.tight_layout()
    print("Graph generated. Displaying window...")
    plt.show()

if __name__ == "__main__":
    main()