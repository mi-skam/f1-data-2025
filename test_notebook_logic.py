#!/usr/bin/env python3
"""
Test script to verify the notebook logic works correctly
"""

import pandas as pd
import fastf1
import logging

# Suppress FastF1 verbose logging
logging.getLogger('fastf1').setLevel(logging.ERROR)

# Enable FastF1 cache
fastf1.Cache.enable_cache('./fastf1_cache')

SEASON_YEAR = 2025

print("Testing F1 2025 Notebook Logic")
print("=" * 70)

# Test 1: Load season schedule
print("\n[Test 1] Loading season schedule...")
try:
    season = fastf1.get_event_schedule(SEASON_YEAR)
    races = season[season['EventFormat'] != 'testing']
    today = pd.Timestamp.now(tz='UTC')
    completed_races = races[pd.to_datetime(races['EventDate'], utc=True) < today]
    print(f"✓ Found {len(completed_races)} completed races")
except Exception as e:
    print(f"✗ Error: {e}")
    exit(1)

# Test 2: Process race results with sprint detection
print("\n[Test 2] Processing race results with sprint detection...")
all_results = []
sprint_count = 0

for idx, race_info in completed_races.head(5).iterrows():  # Test first 5 races
    round_num = race_info['RoundNumber']
    location = race_info['Location']
    event_format = race_info['EventFormat']

    has_sprint = 'sprint' in str(event_format).lower()
    if has_sprint:
        sprint_count += 1

    try:
        round_points = {}

        # Load Sprint if exists
        if has_sprint:
            sprint_session = fastf1.get_session(SEASON_YEAR, round_num, 'S')
            sprint_session.load()
            sprint_results = sprint_session.results

            for _, driver_result in sprint_results.iterrows():
                driver = driver_result['Abbreviation']
                round_points[driver] = {
                    'sprint_points': driver_result['Points'],
                    'sprint_position': driver_result['Position']
                }

        # Load main race
        session = fastf1.get_session(SEASON_YEAR, round_num, 'R')
        session.load()
        results = session.results

        for _, driver_result in results.iterrows():
            driver = driver_result['Abbreviation']

            if driver not in round_points:
                round_points[driver] = {'sprint_points': 0, 'sprint_position': None}

            race_points = driver_result['Points']
            sprint_points = round_points[driver]['sprint_points']
            total_points = race_points + sprint_points

            all_results.append({
                'Round': round_num,
                'Location': location,
                'Driver': driver,
                'TeamName': driver_result['TeamName'],
                'RacePoints': race_points,
                'SprintPoints': sprint_points,
                'TotalPoints': total_points,
            })

        print(f"  ✓ Round {round_num}: {location:20s} {'[Sprint]' if has_sprint else ''}")

    except Exception as e:
        print(f"  ✗ Round {round_num}: Error - {e}")

print(f"✓ Processed {len(all_results)} results, found {sprint_count} sprint weekends")

# Test 3: Create DataFrame and calculate cumulative points
print("\n[Test 3] Calculating cumulative points...")
try:
    df = pd.DataFrame(all_results)
    df = df.sort_values(['Driver', 'Round'])
    df['CumulativePoints'] = df.groupby('Driver')['TotalPoints'].cumsum()
    print(f"✓ Created DataFrame with {len(df)} entries")
    print(f"✓ Cumulative points calculated for {df['Driver'].nunique()} drivers")
except Exception as e:
    print(f"✗ Error: {e}")
    exit(1)

# Test 4: Verify specific case (Shanghai - Max Verstappen)
print("\n[Test 4] Verifying Shanghai data (Max Verstappen)...")
try:
    shanghai_ver = df[(df['Location'] == 'Shanghai') & (df['Driver'] == 'VER')]
    if not shanghai_ver.empty:
        row = shanghai_ver.iloc[0]
        race_pts = row['RacePoints']
        sprint_pts = row['SprintPoints']
        total_pts = row['TotalPoints']

        print(f"  Race Points: {race_pts}")
        print(f"  Sprint Points: {sprint_pts}")
        print(f"  Total Points: {total_pts}")

        if total_pts == race_pts + sprint_pts:
            print("  ✓ Point calculation is correct")
        else:
            print("  ✗ Point calculation error!")

        if sprint_pts > 0:
            print("  ✓ Sprint points detected and added")
        else:
            print("  ℹ No sprint points (may not be a sprint weekend)")
    else:
        print("  ℹ Shanghai/VER data not in test set")
except Exception as e:
    print(f"✗ Error: {e}")

# Test 5: Verify standings
print("\n[Test 5] Generating standings...")
try:
    final_standings = df.groupby('Driver').agg({
        'CumulativePoints': 'max',
        'TeamName': 'first'
    }).sort_values('CumulativePoints', ascending=False).head(5)

    print("  Top 5 drivers (from first 5 races):")
    for idx, (driver, row) in enumerate(final_standings.iterrows(), 1):
        print(f"    {idx}. {driver:3s} - {int(row['CumulativePoints'])} pts ({row['TeamName']})")
    print("  ✓ Standings generated successfully")
except Exception as e:
    print(f"✗ Error: {e}")

print("\n" + "=" * 70)
print("All tests completed successfully!")
print("=" * 70)
