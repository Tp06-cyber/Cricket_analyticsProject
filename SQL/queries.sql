USE IPL_DB;

-- 1. Total matches played
SELECT COUNT(*) FROM matches;

-- 2. Total distinct teams
SELECT COUNT(DISTINCT winner) FROM matches WHERE winner <> 'No Winner';

-- 3. Total distinct venues
SELECT COUNT(DISTINCT venue) FROM matches;

-- 4. Matches played in 2024
SELECT COUNT(*) FROM matches WHERE season = '2024';

-- 5. Matches won by Chennai Super Kings
SELECT id, date, team1, team2, result_margin FROM matches WHERE winner = 'Chennai Super Kings';

-- 6. Matches with margin > 100 runs
SELECT * FROM matches WHERE result = 'runs' AND result_margin > 100;

-- 7. Matches won by toss winners
SELECT COUNT(*) FROM matches WHERE toss_winner = winner;

-- 8. Top 10 run scorers
SELECT TOP 10 batsman, SUM(batsman_runs) AS runs FROM deliveries GROUP BY batsman ORDER BY runs DESC;

-- 9. Top 10 wicket takers
SELECT TOP 10 bowler, COUNT(*) AS wickets FROM deliveries 
WHERE player_dismissed IS NOT NULL AND player_dismissed <> '' 
AND dismissal_kind IN ('bowled', 'caught', 'lbw', 'stumped', 'caught and bowled')
GROUP BY bowler ORDER BY wickets DESC;

-- 10. Toss decision counts
SELECT toss_decision, COUNT(*) FROM matches GROUP BY toss_decision;

-- 11. Average runs scored per match by season
SELECT m.season, SUM(d.total_runs) / COUNT(DISTINCT m.id) AS avg_runs 
FROM matches m JOIN deliveries d ON m.id = d.match_id GROUP BY m.season;

-- 12. Matches won by each team
SELECT winner, COUNT(*) FROM matches WHERE winner <> 'No Winner' GROUP BY winner;

-- 13. Toss impact on winning
SELECT toss_decision, COUNT(*) FROM matches WHERE toss_winner = winner GROUP BY toss_decision;

-- 14. Venue wise wins for Mumbai Indians
SELECT venue, COUNT(*) FROM matches WHERE winner = 'Mumbai Indians' GROUP BY venue;

-- 15. Rank teams by season wins
SELECT season, winner, COUNT(*) AS wins, 
DENSE_RANK() OVER(PARTITION BY season ORDER BY COUNT(*) DESC) AS rnk 
FROM matches WHERE winner <> 'No Winner' GROUP BY season, winner;

-- 16. Orange Cap Winner by Season
WITH Runs AS (
    SELECT m.season, d.batsman, SUM(d.batsman_runs) AS truns,
    ROW_NUMBER() OVER(PARTITION BY m.season ORDER BY SUM(d.batsman_runs) DESC) AS rn
    FROM matches m JOIN deliveries d ON m.id = d.match_id GROUP BY m.season, d.batsman
)
SELECT season, batsman, truns FROM Runs WHERE rn = 1;

-- 17. Purple Cap Winner by Season
WITH Wickets AS (
    SELECT m.season, d.bowler, COUNT(*) AS twick,
    ROW_NUMBER() OVER(PARTITION BY m.season ORDER BY COUNT(*) DESC) AS rn
    FROM matches m JOIN deliveries d ON m.id = d.match_id
    WHERE d.player_dismissed IS NOT NULL AND d.player_dismissed <> ''
    AND d.dismissal_kind IN ('bowled', 'caught', 'lbw', 'stumped', 'caught and bowled')
    GROUP BY m.season, d.bowler
)
SELECT season, bowler, twick FROM Wickets WHERE rn = 1;

-- 18. Bowlers with economy < 7 in 2024
SELECT bowler, SUM(total_runs) * 6.0 / COUNT(*) AS econ 
FROM deliveries GROUP BY bowler HAVING COUNT(*) >= 120 AND (SUM(total_runs) * 6.0 / COUNT(*)) < 7.0;

-- 19. Running total of runs for V Kohli in 2016
SELECT m.date, d.batsman, SUM(d.batsman_runs) AS match_runs,
SUM(SUM(d.batsman_runs)) OVER(ORDER BY m.date) AS running_total
FROM matches m JOIN deliveries d ON m.id = d.match_id 
WHERE m.season = '2016' AND d.batsman = 'V Kohli' GROUP BY m.date, d.batsman;

-- 20. Top 5 players with most 400+ run seasons
WITH SeasonRuns AS (
    SELECT m.season, d.batsman, SUM(d.batsman_runs) AS runs
    FROM matches m JOIN deliveries d ON m.id = d.match_id GROUP BY m.season, d.batsman HAVING SUM(d.batsman_runs) >= 400
)
SELECT TOP 5 batsman, COUNT(*) AS seasons FROM SeasonRuns GROUP BY batsman ORDER BY seasons DESC;

-- 21. Highest team score in IPL history
SELECT TOP 1 match_id, batting_team, SUM(total_runs) AS score 
FROM deliveries GROUP BY match_id, batting_team ORDER BY score DESC;
