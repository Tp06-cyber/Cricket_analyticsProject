import pandas as pd
import numpy as np

def get_team_list(m_df):
    teams = set(m_df['team1'].dropna().unique()) | set(m_df['team2'].dropna().unique())
    teams.discard('No Winner')
    teams.discard('Unknown')
    return sorted(list(teams))

def get_team_summary(m_df):
    teams = get_team_list(m_df)
    res = []
    for t in teams:
        played = len(m_df[(m_df['team1'] == t) | (m_df['team2'] == t)])
        wins = len(m_df[m_df['winner'] == t])
        pct = round(wins / played * 100, 2) if played > 0 else 0
        res.append({'Team': t, 'Played': played, 'Wins': wins, 'Win %': pct})
    return pd.DataFrame(res).sort_values(by='Win %', ascending=False).reset_index(drop=True)

def get_top_batsmen(d_df, n=10):
    runs = d_df.groupby('batsman')['batsman_runs'].sum().reset_index(name='Runs')
    balls = d_df[d_df['wide_runs'] == 0].groupby('batsman').size().reset_index(name='Balls')
    merged = pd.merge(runs, balls, on='batsman', how='left')
    merged['SR'] = round(merged['Runs'] / merged['Balls'] * 100, 2)
    merged.columns = ['Player', 'Runs', 'Balls', 'SR']
    return merged.sort_values(by='Runs', ascending=False).head(n).reset_index(drop=True)

def get_top_bowlers(d_df, n=10):
    wdf = d_df[d_df['dismissal_kind'].isin(['caught', 'bowled', 'lbw', 'stumped', 'caught and bowled', 'hit wicket'])]
    bowlers = wdf.groupby('bowler').size().reset_index(name='Wickets')
    # Economy
    runs = d_df.groupby('bowler').apply(
        lambda x: (x['total_runs'] - x['bye_runs'] - x['legbye_runs']).sum()
    ).reset_index(name='Runs')
    balls = d_df[(d_df['wide_runs'] == 0) & (d_df['noball_runs'] == 0)].groupby('bowler').size().reset_index(name='Balls')
    merged = bowlers.merge(runs, on='bowler', how='left').merge(balls, on='bowler', how='left')
    merged['Overs'] = round(merged['Balls'] / 6, 1)
    merged['Economy'] = round(merged['Runs'] / merged['Overs'], 2)
    merged.columns = ['Player', 'Wickets', 'Runs', 'Balls', 'Overs', 'Economy']
    return merged.sort_values(by='Wickets', ascending=False).head(n).reset_index(drop=True)

def get_top_scorer_by_season(m_df, d_df):
    if 'season' not in d_df.columns:
        merged = d_df.merge(m_df[['id', 'season']], left_on='match_id', right_on='id')
    else:
        merged = d_df.copy()

    season_runs = merged.groupby(['season', 'batsman'])['batsman_runs'].sum().reset_index()
    idx = season_runs.groupby('season')['batsman_runs'].idxmax()
    result = season_runs.loc[idx].sort_values('season').reset_index(drop=True)
    result.columns = ['Season', 'Player', 'Runs']
    return result

def get_top_bowler_by_season(m_df, d_df):
    if 'season' not in d_df.columns:
        merged = d_df.merge(m_df[['id', 'season']], left_on='match_id', right_on='id')
    else:
        merged = d_df.copy()

    wdf = merged[merged['dismissal_kind'].isin(['caught', 'bowled', 'lbw', 'stumped', 'caught and bowled', 'hit wicket'])]
    season_wck = wdf.groupby(['season', 'bowler']).size().reset_index(name='Wickets')
    idx = season_wck.groupby('season')['Wickets'].idxmax()
    result = season_wck.loc[idx].sort_values('season').reset_index(drop=True)
    result.columns = ['Season', 'Player', 'Wickets']
    return result

def get_venue_analysis(m_df, d_df):
    venues = m_df.groupby('venue')['id'].count().reset_index(name='Matches')
    d_m = pd.merge(d_df, m_df[['id', 'venue']], left_on='match_id', right_on='id', how='left')
    avg_score = d_m.groupby(['match_id', 'venue'])['total_runs'].sum().reset_index()
    avg_venue = avg_score.groupby('venue')['total_runs'].mean().reset_index(name='Avg Score')
    avg_venue['Avg Score'] = round(avg_venue['Avg Score'], 1)
    return pd.merge(venues, avg_venue, on='venue', how='left').sort_values(by='Matches', ascending=False).reset_index(drop=True)

def get_season_champs(m_df):
    seasons = sorted(m_df['season'].unique())
    res = []
    for s in seasons:
        s_m = m_df[m_df['season'] == s].sort_values(by='date')
        if not s_m.empty:
            final = s_m.iloc[-1]
            res.append({'Season': s, 'Champion': final['winner']})
    return pd.DataFrame(res)

def get_all_players(d_df):
    batsmen = set(d_df['batsman'].dropna().unique())
    bowlers = set(d_df['bowler'].dropna().unique())
    all_players = sorted(batsmen | bowlers)
    return [p for p in all_players if isinstance(p, str) and len(p.strip()) > 1]


def search_player(d_df, name):
    bat = d_df[d_df['batsman'] == name]
    runs = int(bat['batsman_runs'].sum())
    balls = int((d_df['wide_runs'] == 0).sum() if len(bat) == 0 else len(bat[bat['wide_runs'] == 0]) if 'wide_runs' in bat.columns else len(bat))
    fours = int(len(bat[bat['batsman_runs'] == 4]))
    sixes = int(len(bat[bat['batsman_runs'] == 6]))
    sr = round(runs / balls * 100, 2) if balls > 0 else 0
    inns = bat['match_id'].nunique()
    dismissals = int(len(d_df[d_df['player_dismissed'] == name]))
    avg = round(runs / dismissals, 2) if dismissals > 0 else runs

    bowl = d_df[d_df['bowler'] == name]
    wdf = bowl[bowl['dismissal_kind'].isin(['caught', 'bowled', 'lbw', 'stumped', 'caught and bowled', 'hit wicket'])]
    wickets = int(len(wdf))
    runs_con = int((bowl['total_runs'] - bowl.get('bye_runs', 0) - bowl.get('legbye_runs', 0)).sum())
    legal_balls = int(len(bowl[(bowl['wide_runs'] == 0) & (bowl['noball_runs'] == 0)])) if 'wide_runs' in bowl.columns else len(bowl)
    overs = round(legal_balls / 6, 1)
    econ = round(runs_con / overs, 2) if overs > 0 else 0

    return {
        'Innings': inns, 'Runs': runs, 'Balls': balls, 'Fours': fours,
        'Sixes': sixes, 'Average': avg, 'SR': sr,
        'Wickets': wickets, 'Overs': overs, 'Runs Conceded': runs_con, 'Economy': econ
    }

def get_boundary_analysis(d_df, n=10):
    fours = d_df[d_df['batsman_runs'] == 4].groupby('batsman').size().reset_index(name='Fours')
    sixes = d_df[d_df['batsman_runs'] == 6].groupby('batsman').size().reset_index(name='Sixes')
    merged = fours.merge(sixes, on='batsman', how='outer').fillna(0)
    merged['Fours'] = merged['Fours'].astype(int)
    merged['Sixes'] = merged['Sixes'].astype(int)
    merged['Total'] = merged['Fours'] + merged['Sixes']
    merged.columns = ['Player', 'Fours', 'Sixes', 'Total Boundaries']
    return merged.sort_values(by='Total Boundaries', ascending=False).head(n).reset_index(drop=True)

def get_toss_impact(m_df):
    valid = m_df[m_df['winner'] != 'No Winner']
    total = len(valid)
    toss_won_match = len(valid[valid['toss_winner'] == valid['winner']])
    pct = round(toss_won_match / total * 100, 2) if total > 0 else 0
    return {'Total': total, 'Toss Win & Match Win': toss_won_match, 'Pct': pct}
