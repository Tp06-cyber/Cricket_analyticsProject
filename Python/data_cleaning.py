import pandas as pd
import numpy as np

TEAM_MAP = {
    'Kings XI Punjab': 'Punjab Kings',
    'Delhi Daredevils': 'Delhi Capitals',
    'Deccan Chargers': 'Sunrisers Hyderabad',
    'Royal Challengers Bangalore': 'Royal Challengers Bengaluru'
}

def clean_matches(df):
    if df is None: return None
    df = df.copy()
    df['date'] = pd.to_datetime(df['date'], errors='coerce')
    df['season'] = df['season'].astype(str).str.strip()

    for col in ['team1', 'team2', 'toss_winner', 'winner']:
        if col in df.columns:
            df[col] = df[col].replace(TEAM_MAP).str.strip()

    df['winner'] = df['winner'].fillna('No Winner')
    df['city'] = df['city'].fillna('Unknown')
    df['result'] = df['result'].fillna('runs')
    df['result_margin'] = pd.to_numeric(df['result_margin'], errors='coerce').fillna(0).astype(int)
    return df

def clean_deliveries(df):
    if df is None: return None
    df = df.copy()
    for col in ['batting_team', 'bowling_team']:
        if col in df.columns:
            df[col] = df[col].replace(TEAM_MAP).str.strip()

    df['player_dismissed'] = df['player_dismissed'].fillna('')
    df['dismissal_kind'] = df['dismissal_kind'].fillna('')

    for col in ['batsman_runs', 'extra_runs', 'total_runs', 'wide_runs', 'bye_runs', 'legbye_runs', 'noball_runs']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
    return df

def clean_dataset(m_df, d_df):
    return clean_matches(m_df), clean_deliveries(d_df)
