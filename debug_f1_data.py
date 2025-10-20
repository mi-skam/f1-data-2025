#!/usr/bin/env python3
"""
Debug script to investigate F1 data from FastF1 API.
This script analyzes race and sprint results to verify data accuracy.
"""

import datetime
import pandas as pd
import fastf1

# Enable FastF1 cache (same location as notebook)
fastf1.Cache.enable_cache('./fastf1_cache')

SEASON_YEAR = 2025

print(f"Debugging FastF1 data for {SEASON_YEAR} season")
print("=" * 80)

# Get season schedule
season = fastf1.get_event_schedule(SEASON_YEAR)
races = season[season['EventFormat'] != 'testing']
today = datetime.datetime.now()
completed_races = races[pd.to_datetime(races['EventDate']) < today]

print(f"\nFound {len(completed_races)} completed races")

# Debug specific race - Shanghai (Round 2)
debug_round = 2
print(f"\n{'=' * 80}")
print(f"Round {debug_round}: Shanghai Grand Prix - Detailed Analysis")
print("=" * 80)

# Check if there's a Sprint race
event = fastf1.get_event(SEASON_YEAR, debug_round)
print(f"\nEvent Format: {event['EventFormat']}")
print(f"Available sessions: {event['Session1']}, {event['Session2']}, {event['Session3']}, {event['Session4']}, {event['Session5']}")

has_sprint = 'sprint' in str(event['EventFormat']).lower()
print(f"\nHas Sprint Race: {has_sprint}")

if has_sprint:
    print("\n--- SPRINT RACE RESULTS ---")
    sprint_session = fastf1.get_session(SEASON_YEAR, debug_round, 'S')
    sprint_session.load()
    sprint_results = sprint_session.results
    debug_cols = ['Abbreviation', 'Position', 'Points', 'TeamName', 'Status']
    print(sprint_results[debug_cols].head(10).to_string())

    # Check Max's sprint result
    max_sprint = sprint_results[sprint_results['Abbreviation'] == 'VER']
    if not max_sprint.empty:
        print(f"\nMax Verstappen Sprint: P{int(max_sprint.iloc[0]['Position'])} = {max_sprint.iloc[0]['Points']} points")

print("\n--- MAIN RACE RESULTS ---")
session = fastf1.get_session(SEASON_YEAR, debug_round, 'R')
session.load()
results = session.results

# Show what FastF1 returns
print("\nFastF1 Raw Data (Top 10):")
print("-" * 80)
debug_cols = ['Abbreviation', 'Position', 'Points', 'TeamName', 'Status']
print(results[debug_cols].head(10).to_string())

print("\n\nExpected F1 Points System:")
print("-" * 80)
points_system = {
    1: 25, 2: 18, 3: 15, 4: 12, 5: 10,
    6: 8, 7: 6, 8: 4, 9: 2, 10: 1
}
print("Position | Points")
for pos, pts in points_system.items():
    print(f"   {pos:2d}    |   {pts:2d}")
print("\n+1 point for fastest lap if in top 10")

# Check if Max Verstappen got 18 points total
max_result = results[results['Abbreviation'] == 'VER']
if not max_result.empty:
    print(f"\n\nMax Verstappen (VER) in Shanghai TOTAL:")
    print("-" * 80)
    race_points = max_result.iloc[0]['Points']
    print(f"Main Race Position: P{int(max_result.iloc[0]['Position'])}")
    print(f"Main Race Points: {race_points}")

    if has_sprint:
        max_sprint = sprint_results[sprint_results['Abbreviation'] == 'VER']
        if not max_sprint.empty:
            sprint_points = max_sprint.iloc[0]['Points']
            total_points = race_points + sprint_points
            print(f"Sprint Points: {sprint_points}")
            print(f"TOTAL Points: {total_points}")
            print(f"Expected (your claim): 18")
            print(f"Match: {'✓' if total_points == 18 else '✗'}")
    else:
        print(f"No sprint race")
        print(f"Expected (your claim): 18")
        print(f"Match: {'✓' if race_points == 18 else '✗'}")

# Now check cumulative calculation across first 3 races
print(f"\n\n{'=' * 80}")
print("Cumulative Points Analysis (First 3 Races)")
print("=" * 80)

all_results = []
for idx, race_info in completed_races.head(3).iterrows():
    round_num = race_info['RoundNumber']
    event_name = race_info['EventName']
    location = race_info['Location']

    # Check if this race has a sprint
    event = fastf1.get_event(SEASON_YEAR, round_num)
    has_sprint = 'sprint' in str(event['EventFormat']).lower()

    # Load sprint results if available
    sprint_points_map = {}
    if has_sprint:
        try:
            sprint_session = fastf1.get_session(SEASON_YEAR, round_num, 'S')
            sprint_session.load()
            sprint_results = sprint_session.results
            for _, driver_result in sprint_results.iterrows():
                sprint_points_map[driver_result['Abbreviation']] = driver_result['Points']
        except Exception:
            pass  # If sprint session fails to load, continue without it

    # Load main race session
    session = fastf1.get_session(SEASON_YEAR, round_num, 'R')
    session.load()
    results = session.results

    for _, driver_result in results.iterrows():
        driver_abbr = driver_result['Abbreviation']
        race_points = driver_result['Points']
        sprint_points = sprint_points_map.get(driver_abbr, 0)
        total_points = race_points + sprint_points

        all_results.append({
            'Round': round_num,
            'EventName': event_name,
            'Location': location,
            'Driver': driver_abbr,
            'Points': total_points,
            'Position': driver_result['Position']
        })

df = pd.DataFrame(all_results)
df = df.sort_values(['Driver', 'Round'])
df['CumulativePoints'] = df.groupby('Driver')['Points'].cumsum()

# Show Max Verstappen's progression
print("\nMax Verstappen (VER) race-by-race:")
print("-" * 80)
ver_data = df[df['Driver'] == 'VER'][['Round', 'Location', 'Position', 'Points', 'CumulativePoints']]
print(ver_data.to_string(index=False))

# Show top 3 drivers after 3 races
print("\n\nTop 3 Drivers after 3 races:")
print("-" * 80)
top_3 = df.groupby('Driver').agg({
    'CumulativePoints': 'max'
}).sort_values('CumulativePoints', ascending=False).head(3)
print(top_3.to_string())

print(f"\n{'=' * 80}")
print("Analysis complete!")
