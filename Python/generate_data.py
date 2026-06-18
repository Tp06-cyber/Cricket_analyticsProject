"""
generate_data.py
────────────────
Runs all IPL analysis on the real dataset and exports results as JSON files
into Dashboard/data/. Run this once (or whenever the dataset changes).
"""

import json
import os
import sys
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_loader
import data_cleaning
import analysis


def _batch_player_stats(d_df):
    """Compute batting + bowling stats for ALL players in a single pass."""

    # ── Batting ──────────────────────────────────────────────────────────────
    bat = d_df.groupby('batsman').agg(
        Innings=('match_id', 'nunique'),
        Runs=('batsman_runs', 'sum'),
    ).reset_index()

    balls      = d_df[d_df['wide_runs'] == 0].groupby('batsman').size().reset_index(name='Balls')
    fours      = d_df[d_df['batsman_runs'] == 4].groupby('batsman').size().reset_index(name='Fours')
    sixes      = d_df[d_df['batsman_runs'] == 6].groupby('batsman').size().reset_index(name='Sixes')
    dis        = d_df[d_df['player_dismissed'].str.strip() != ''] \
                    .groupby('player_dismissed').size().reset_index(name='Dismissals')
    dis.columns = ['batsman', 'Dismissals']

    bat = bat.merge(balls, on='batsman', how='left') \
             .merge(fours,  on='batsman', how='left') \
             .merge(sixes,  on='batsman', how='left') \
             .merge(dis,    on='batsman', how='left')
    bat = bat.fillna(0)
    for c in ['Innings', 'Runs', 'Balls', 'Fours', 'Sixes', 'Dismissals']:
        bat[c] = bat[c].astype(int)
    bat['SR']      = (bat['Runs'] / bat['Balls'].replace(0, 1) * 100).round(2)
    bat['Average'] = (bat['Runs'] / bat['Dismissals'].replace(0, 1)).round(2)
    bat_dict = bat.set_index('batsman').to_dict(orient='index')

    # ── Bowling ───────────────────────────────────────────────────────────────
    legal_kinds = ['caught', 'bowled', 'lbw', 'stumped', 'caught and bowled', 'hit wicket']
    wdf      = d_df[d_df['dismissal_kind'].isin(legal_kinds)]
    wickets  = wdf.groupby('bowler').size().reset_index(name='Wickets')

    tmp = d_df.copy()
    for col in ['bye_runs', 'legbye_runs']:
        if col not in tmp.columns:
            tmp[col] = 0
    tmp['bowl_runs'] = tmp['total_runs'] - tmp['bye_runs'] - tmp['legbye_runs']
    runs_c = tmp.groupby('bowler')['bowl_runs'].sum().reset_index(name='RunsConceded')

    legal_b = d_df[(d_df['wide_runs'] == 0) & (d_df['noball_runs'] == 0)] \
                  .groupby('bowler').size().reset_index(name='LegalBalls')

    bowl = wickets.merge(runs_c,   on='bowler', how='left') \
                  .merge(legal_b,  on='bowler', how='left')
    bowl = bowl.fillna(0)
    for c in ['Wickets', 'RunsConceded', 'LegalBalls']:
        bowl[c] = bowl[c].astype(int)
    bowl['Overs']   = (bowl['LegalBalls'] / 6).round(1)
    bowl['Economy'] = (bowl['RunsConceded'] / bowl['Overs'].replace(0, 0.1)).round(2)
    bowl_dict = bowl.set_index('bowler').to_dict(orient='index')

    # ── Merge ─────────────────────────────────────────────────────────────────
    all_names = set(bat_dict) | set(bowl_dict)
    stats = {}
    for p in all_names:
        b  = bat_dict.get(p, {})
        bw = bowl_dict.get(p, {})
        stats[p] = {
            'Innings':      int(b.get('Innings', 0)),
            'Runs':         int(b.get('Runs', 0)),
            'Balls':        int(b.get('Balls', 0)),
            'Fours':        int(b.get('Fours', 0)),
            'Sixes':        int(b.get('Sixes', 0)),
            'Average':      float(b.get('Average', 0)),
            'SR':           float(b.get('SR', 0)),
            'Wickets':      int(bw.get('Wickets', 0)),
            'Overs':        float(bw.get('Overs', 0)),
            'RunsConceded': int(bw.get('RunsConceded', 0)),
            'Economy':      float(bw.get('Economy', 0)),
        }
    return stats


def export_all():
    base    = os.path.dirname(os.path.abspath(__file__))
    d_dir   = os.path.join(os.path.dirname(base), 'Dataset')
    out_dir = os.path.join(os.path.dirname(base), 'Dashboard', 'data')
    os.makedirs(out_dir, exist_ok=True)

    def save(name, obj):
        path = os.path.join(out_dir, f'{name}.json')
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(obj, f, ensure_ascii=False)
        print(f'  [OK]  {name}.json')

    print('Loading IPL dataset...')
    raw_m, raw_d = data_loader.load_data_from_csv(d_dir)
    m_df, d_df   = data_cleaning.clean_dataset(raw_m, raw_d)
    print(f'     {len(m_df):,} matches  |  {len(d_df):,} deliveries\n')

    toss = analysis.get_toss_impact(m_df)
    save('meta', {
        'total_matches':    int(m_df['id'].nunique()),
        'total_deliveries': int(len(d_df)),
        'total_seasons':    int(m_df['season'].nunique()),
        'total_teams':      int(pd.concat([m_df['team1'], m_df['team2']]).nunique()),
        'toss_win_pct':     float(toss['Pct']),
    })

    summary = analysis.get_team_summary(m_df)
    save('team_summary', summary.to_dict(orient='records'))

    save('top_batsmen',  analysis.get_top_batsmen(d_df, 10).to_dict(orient='records'))
    save('top_bowlers',  analysis.get_top_bowlers(d_df, 10).to_dict(orient='records'))

    orange = analysis.get_top_scorer_by_season(m_df, d_df)
    save('orange_cap', orange.to_dict(orient='records'))

    purple = analysis.get_top_bowler_by_season(m_df, d_df)
    save('purple_cap', purple.to_dict(orient='records'))

    save('season_champs',     analysis.get_season_champs(m_df).to_dict(orient='records'))
    save('boundary_analysis', analysis.get_boundary_analysis(d_df, 10).to_dict(orient='records'))
    save('toss_decision',     m_df['toss_decision'].value_counts().to_dict())

    all_players = analysis.get_all_players(d_df)
    save('all_players', all_players)

    print('\nComputing stats for all players (batch mode)...')
    save('player_stats', _batch_player_stats(d_df))

    print('\nAll data exported to Dashboard/data/')


if __name__ == '__main__':
    export_all()
