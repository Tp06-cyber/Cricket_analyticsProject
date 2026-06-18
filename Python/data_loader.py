import os
import pandas as pd
import numpy as np
import random

def split_ipl_csv(ipl_csv_path, data_dir):
    print("Splitting large IPL.csv into matches.csv and deliveries.csv...")
    df = pd.read_csv(ipl_csv_path)
    
    # 1. Extract matches
    match_cols = [
        'match_id', 'season', 'city', 'date', 'match_number', 'venue', 
        'toss_winner', 'toss_decision', 'match_won_by', 'win_outcome', 'player_of_match', 'method', 'umpire'
    ]
    match_cols = [c for c in match_cols if c in df.columns]
    
    m_df = df[match_cols].drop_duplicates(subset=['match_id']).copy()
    m_df = m_df.rename(columns={'match_id': 'id', 'match_won_by': 'winner'})
    
    m_df['result'] = 'runs'
    m_df['result_margin'] = 0
    if 'win_outcome' in m_df.columns:
        def parse_outcome(val):
            if pd.isna(val) or not isinstance(val, str): return 'runs', 0
            val = val.lower().strip()
            parts = val.split()
            if len(parts) >= 2:
                try:
                    margin = int(parts[0])
                    if 'run' in parts[1]: return 'runs', margin
                    if 'wicket' in parts[1]: return 'wickets', margin
                except: pass
            return 'runs', 0
            
        outcomes = m_df['win_outcome'].apply(parse_outcome)
        m_df['result'] = [x[0] for x in outcomes]
        m_df['result_margin'] = [x[1] for x in outcomes]
        
    # Extract team1 and team2
    teams_per_match = df.groupby('match_id')['batting_team'].unique().to_dict()
    team1_list, team2_list = [], []
    for mid in m_df['id']:
        teams = teams_per_match.get(mid, [])
        if len(teams) >= 2:
            team1_list.append(teams[0])
            team2_list.append(teams[1])
        elif len(teams) == 1:
            team1_list.append(teams[0])
            team2_list.append(teams[0])
        else:
            team1_list.append('Unknown')
            team2_list.append('Unknown')
            
    m_df['team1'] = team1_list
    m_df['team2'] = team2_list
    m_df['target_runs'] = 0
    m_df['target_overs'] = 20.0
    m_df['super_over'] = 'N'
    
    # 2. Extract deliveries
    deliv_cols_map = {
        'match_id': 'match_id', 'innings': 'inning', 'batting_team': 'batting_team', 
        'bowling_team': 'bowling_team', 'over': 'over', 'ball': 'ball', 
        'batter': 'batsman', 'non_striker': 'non_striker', 'bowler': 'bowler', 
        'runs_batter': 'batsman_runs', 'runs_extras': 'extra_runs', 'runs_total': 'total_runs', 
        'player_out': 'player_dismissed', 'wicket_kind': 'dismissal_kind', 'fielders': 'fielder'
    }
    deliv_cols_map = {k: v for k, v in deliv_cols_map.items() if k in df.columns}
    
    d_df = df[list(deliv_cols_map.keys())].copy()
    d_df = d_df.rename(columns=deliv_cols_map)
    
    d_df['is_super_over'] = 0
    d_df['wide_runs'] = 0
    d_df['bye_runs'] = 0
    d_df['legbye_runs'] = 0
    d_df['noball_runs'] = 0
    d_df['penalty_runs'] = 0
    
    # Parse extras types
    if 'extra_type' in df.columns and 'extra_runs' in d_df.columns:
        w_mask = df['extra_type'].str.lower().str.contains('wide', na=False)
        n_mask = df['extra_type'].str.lower().str.contains('noball', na=False)
        l_mask = df['extra_type'].str.lower().str.contains('legbye', na=False)
        b_mask = df['extra_type'].str.lower().str.contains('bye', na=False) & ~l_mask
        
        d_df.loc[w_mask, 'wide_runs'] = d_df.loc[w_mask, 'extra_runs']
        d_df.loc[n_mask, 'noball_runs'] = d_df.loc[n_mask, 'extra_runs']
        d_df.loc[l_mask, 'legbye_runs'] = d_df.loc[l_mask, 'extra_runs']
        d_df.loc[b_mask, 'bye_runs'] = d_df.loc[b_mask, 'extra_runs']
        
    m_df.to_csv(os.path.join(data_dir, 'matches.csv'), index=False)
    d_df.to_csv(os.path.join(data_dir, 'deliveries.csv'), index=False)
    print("Splitting complete!")

def generate_mock_data(data_dir):
    os.makedirs(data_dir, exist_ok=True)
    teams = ['Mumbai Indians', 'Chennai Super Kings', 'Royal Challengers Bengaluru', 'Kolkata Knight Riders', 'Rajasthan Royals', 'Delhi Capitals', 'Punjab Kings', 'Sunrisers Hyderabad', 'Gujarat Titans', 'Lucknow Super Giants']
    venues = {'Mumbai': 'Wankhede Stadium', 'Chennai': 'MA Chidambaram Stadium', 'Bengaluru': 'M Chinnaswamy Stadium', 'Kolkata': 'Eden Gardens', 'Delhi': 'Arun Jaitley Stadium'}
    
    batters = {
        'Mumbai Indians': ['RG Sharma', 'I Kishan', 'HH Pandya'],
        'Chennai Super Kings': ['MS Dhoni', 'RD Gaikwad', 'RA Jadeja'],
        'Royal Challengers Bengaluru': ['V Kohli', 'F du Plessis', 'GJ Maxwell'],
        'Kolkata Knight Riders': ['Shreyas Iyer', 'SS Narine', 'AD Russell'],
        'Rajasthan Royals': ['JC Buttler', 'SV Samson', 'YBK Jaiswal'],
        'Delhi Capitals': ['RP Pant', 'DA Warner', 'AR Patel'],
        'Punjab Kings': ['S Dhawan', 'JM Bairstow', 'SM Curran'],
        'Sunrisers Hyderabad': ['TM Head', 'H Klaasen', 'B Kumar'],
        'Gujarat Titans': ['Shubman Gill', 'WP Saha', 'B Sai Sudharsan'],
        'Lucknow Super Giants': ['KL Rahul', 'N Pooran', 'Q de Kock']
    }
    bowlers = {
        'Mumbai Indians': ['JJ Bumrah', 'P Chawla'],
        'Chennai Super Kings': ['M Pathirana', 'DL Chahar'],
        'Royal Challengers Bengaluru': ['Mohammed Siraj', 'Y Dayal'],
        'Kolkata Knight Riders': ['MA Starc', 'CV Varun'],
        'Rajasthan Royals': ['YS Chahal', 'TA Boult'],
        'Delhi Capitals': ['Kuldeep Yadav', 'A Nortje'],
        'Punjab Kings': ['Arshdeep Singh', 'HV Patel'],
        'Sunrisers Hyderabad': ['PJ Cummins', 'T Natarajan'],
        'Gujarat Titans': ['Mohit Sharma', 'Rashid Khan'],
        'Lucknow Super Giants': ['Ravi Bishnoi', 'KH Pandya']
    }
    
    matches = []
    deliveries = []
    
    for i in range(1, 21):
        season = str(random.choice(range(2008, 2026)))
        t1, t2 = random.sample(teams, 2)
        city = random.choice(list(venues.keys()))
        venue = venues[city]
        toss_w = random.choice([t1, t2])
        toss_d = random.choice(['bat', 'field'])
        winner = random.choice([t1, t2])
        
        matches.append({
            'id': i, 'season': season, 'city': city, 'date': f"{season}-04-{random.randint(10,28)}",
            'match_number': f"Match {i}", 'venue': venue, 'team1': t1, 'team2': t2,
            'toss_winner': toss_w, 'toss_decision': toss_d, 'winner': winner,
            'result': 'runs', 'result_margin': random.randint(5, 50), 'target_runs': 160,
            'target_overs': 20.0, 'super_over': 'N', 'method': 'NA',
            'umpire1': 'Nitin Menon', 'umpire2': 'C Shamshuddin'
        })
        
        # Innings
        for inning in [1, 2]:
            bat_team = t1 if inning == 1 else t2
            bowl_team = t2 if inning == 1 else t1
            
            b_list = batters[bat_team]
            bowl_list = bowlers[bowl_team]
            
            for over in range(20):
                bw = bowl_list[over % len(bowl_list)]
                for ball in range(1, 7):
                    bt = b_list[random.randint(0, len(b_list)-1)]
                    r = random.choices([0, 1, 2, 4, 6], weights=[0.4, 0.4, 0.05, 0.1, 0.05])[0]
                    w = random.random() < 0.04
                    pdism = bt if w else None
                    dkind = 'caught' if w else None
                    
                    deliveries.append({
                        'match_id': i, 'inning': inning, 'batting_team': bat_team, 'bowling_team': bowl_team,
                        'over': over, 'ball': ball, 'batsman': bt, 'non_striker': b_list[0], 'bowler': bw,
                        'is_super_over': 0, 'wide_runs': 0, 'bye_runs': 0, 'legbye_runs': 0, 'noball_runs': 0,
                        'penalty_runs': 0, 'batsman_runs': r, 'extra_runs': 0, 'total_runs': r,
                        'player_dismissed': pdism, 'dismissal_kind': dkind, 'fielder': ''
                    })
                    
    pd.DataFrame(matches).to_csv(os.path.join(data_dir, 'matches.csv'), index=False)
    pd.DataFrame(deliveries).to_csv(os.path.join(data_dir, 'deliveries.csv'), index=False)

def load_data_from_csv(data_dir='Dataset'):
    ipl_csv_path = os.path.join(data_dir, 'IPL.csv')
    matches_path = os.path.join(data_dir, 'matches.csv')
    deliveries_path = os.path.join(data_dir, 'deliveries.csv')
    
    # If IPL.csv is present, check if we need to split it
    if os.path.exists(ipl_csv_path):
        # Always split or recreate matches.csv/deliveries.csv if IPL.csv is modified or newer
        if not os.path.exists(matches_path) or not os.path.exists(deliveries_path):
            split_ipl_csv(ipl_csv_path, data_dir)
    elif not os.path.exists(matches_path) or not os.path.exists(deliveries_path):
        generate_mock_data(data_dir)
        
    return pd.read_csv(matches_path), pd.read_csv(deliveries_path)
