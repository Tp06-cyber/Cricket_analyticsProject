/* ═══════════════════════════════════════════════════════════
   IPL Analytics Dashboard — app.js
   Loads JSON data → renders charts & tables via Chart.js
═══════════════════════════════════════════════════════════ */

// ── Global state ────────────────────────────────────────────────────────────
const D = {};                    // data cache
const charts = {};               // Chart.js instances
let acHighlight = -1;            // autocomplete keyboard index
let currentPage = 'overview';

// ── Chart.js global defaults ─────────────────────────────────────────────────
Chart.defaults.color          = '#8b949e';
Chart.defaults.font.family    = "'Outfit', sans-serif";
Chart.defaults.font.size      = 12;
Chart.defaults.plugins.legend.display = false;
Chart.defaults.plugins.tooltip.backgroundColor = '#1c2333';
Chart.defaults.plugins.tooltip.borderColor      = '#30363d';
Chart.defaults.plugins.tooltip.borderWidth      = 1;
Chart.defaults.plugins.tooltip.titleColor       = '#e6edf3';
Chart.defaults.plugins.tooltip.bodyColor        = '#8b949e';
Chart.defaults.plugins.tooltip.padding          = 10;

// ── Colours ──────────────────────────────────────────────────────────────────
const ORANGE  = '#f97316';
const BLUE    = '#3b82f6';
const GREEN   = '#22c55e';
const PURPLE  = '#a855f7';
const RED     = '#ef4444';
const PALETTE = [ORANGE,'#fb923c',BLUE,'#60a5fa',GREEN,'#4ade80',PURPLE,'#c084fc',RED,'#f87171','#eab308'];

// ── Utility: destroy existing chart before redraw ───────────────────────────
function mkChart(id, config) {
  if (charts[id]) charts[id].destroy();
  const ctx = document.getElementById(id);
  if (!ctx) return null;
  charts[id] = new Chart(ctx, config);
  return charts[id];
}

// ── Build HTML table from array of objects ───────────────────────────────────
function buildTable(rows, rankCol = null) {
  if (!rows || !rows.length) return '<p style="color:var(--sub);padding:20px">No data</p>';
  const cols = Object.keys(rows[0]);
  const head = cols.map(c => `<th>${c}</th>`).join('');
  const body = rows.map((row, i) => {
    const cells = cols.map(c => {
      if (c === rankCol) {
        const cls = i === 0 ? 'gold' : i === 1 ? 'silver' : i === 2 ? 'bronze' : '';
        return `<td><span class="rank-badge ${cls}">${i + 1}</span></td>`;
      }
      return `<td>${row[c]}</td>`;
    }).join('');
    return `<tr>${cells}</tr>`;
  }).join('');
  return `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
}

// ── Data loading ─────────────────────────────────────────────────────────────
const FILES = [
  'meta','team_summary','top_batsmen','top_bowlers',
  'orange_cap','purple_cap','season_champs',
  'boundary_analysis','toss_decision','all_players','player_stats',
];

async function loadAllData() {
  for (const file of FILES) {
    const res = await fetch(`data/${file}.json`);
    D[file] = await res.json();
  }
}

// ── Navigation ───────────────────────────────────────────────────────────────
function showPage(key) {
  if (key === currentPage) return;
  currentPage = key;

  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));

  document.getElementById('page-' + key).classList.add('active');
  document.querySelector(`[data-page="${key}"]`).classList.add('active');

  // Render chart for the page the first time it is shown
  const renderers = {
    overview:  renderOverview,
    team:      renderTeam,
    batting:   renderBatting,
    bowling:   renderBowling,
    caps:      renderCaps,
    winners:   renderWinners,
    player:    () => {},
  };
  if (renderers[key]) renderers[key]();
}

// ── KPI counter animation ─────────────────────────────────────────────────────
function animateCount(el, target, duration = 900, isFloat = false) {
  const start    = performance.now();
  const numMatch = String(target).match(/[\d.]+/);
  const num      = numMatch ? parseFloat(numMatch[0]) : 0;
  const suffix   = String(target).replace(/[\d.]+/, '');

  const step = (now) => {
    const progress = Math.min((now - start) / duration, 1);
    const ease     = 1 - Math.pow(1 - progress, 3);
    const cur      = isFloat ? (num * ease).toFixed(1) : Math.round(num * ease);
    el.textContent = cur.toLocaleString() + suffix;
    if (progress < 1) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

// ── Overview ─────────────────────────────────────────────────────────────────
let overviewDone = false;
function renderOverview() {
  if (overviewDone) return;
  overviewDone = true;

  const m = D.meta;
  const kpis = [
    { icon:'🏟', label:'Total Matches',    value: m.total_matches.toLocaleString(), color: ORANGE },
    { icon:'📅', label:'Seasons Played',   value: m.total_seasons,                  color: BLUE   },
    { icon:'🏅', label:'Teams Participated',value:m.total_teams,                   color: GREEN  },
    { icon:'🎲', label:'Toss Wins Match %', value: m.toss_win_pct + '%',            color: PURPLE },
  ];

  const row = document.getElementById('kpi-row');
  row.innerHTML = kpis.map(k => `
    <div class="kpi-card" style="--accent-color:${k.color}">
      <div class="kpi-icon">${k.icon}</div>
      <div class="kpi-value" data-target="${k.value}">${k.value}</div>
      <div class="kpi-label">${k.label}</div>
    </div>
  `).join('');

  // Animate counters
  row.querySelectorAll('.kpi-value').forEach(el => {
    const raw = el.dataset.target;
    animateCount(el, raw, 900, raw.includes('.'));
  });

  // Team wins bar chart
  const twData = D.team_summary.slice(0, 10);
  mkChart('chart-team-wins', {
    type: 'bar',
    data: {
      labels: twData.map(r => r.Team.replace('Super Kings','SK').replace('Indians','').replace('Royals','').replace('Capitals','').replace('Kings','').replace('Punjab','PK').replace('Bengaluru','RCB').trim()),
      datasets: [{
        data: twData.map(r => r.Wins),
        backgroundColor: twData.map((_, i) => PALETTE[i % PALETTE.length] + 'cc'),
        borderColor:     twData.map((_, i) => PALETTE[i % PALETTE.length]),
        borderWidth: 1.5,
        borderRadius: 6,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { tooltip: { callbacks: { label: ctx => ` ${ctx.parsed.y} wins` } } },
      scales: {
        x: { grid: { color: '#1f2937' }, ticks: { maxRotation: 30 } },
        y: { grid: { color: '#1f2937' }, beginAtZero: true },
      },
    },
  });

  // Toss pie
  const td = D.toss_decision;
  mkChart('chart-toss', {
    type: 'doughnut',
    data: {
      labels: Object.keys(td),
      datasets: [{
        data: Object.values(td),
        backgroundColor: [ORANGE + 'cc', BLUE + 'cc'],
        borderColor:     [ORANGE, BLUE],
        borderWidth: 2,
        hoverOffset: 8,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      cutout: '60%',
      plugins: {
        legend: {
          display: true,
          position: 'bottom',
          labels: { padding: 18, font: { size: 13 } },
        },
        tooltip: { callbacks: { label: ctx => ` ${ctx.label}: ${ctx.parsed}` } },
      },
    },
  });
}

// ── Team Analysis ─────────────────────────────────────────────────────────────
let teamDone = false;
function renderTeam() {
  if (teamDone) return;
  teamDone = true;
  document.getElementById('tbl-team').innerHTML = buildTable(D.team_summary, 'Team');
}

// ── Batting ───────────────────────────────────────────────────────────────────
let battingDone = false;
function renderBatting() {
  if (battingDone) return;
  battingDone = true;

  const bat = D.top_batsmen;

  // Table
  document.getElementById('tbl-batsmen').innerHTML = buildTable(bat, 'Player');

  // Horizontal bar — runs
  mkChart('chart-batsmen', {
    type: 'bar',
    data: {
      labels: bat.map(r => r.Player),
      datasets: [{
        data: bat.map(r => r.Runs),
        backgroundColor: ORANGE + 'bb',
        borderColor: ORANGE,
        borderWidth: 1.5,
        borderRadius: 5,
      }],
    },
    options: {
      indexAxis: 'y',
      responsive: true, maintainAspectRatio: false,
      plugins: { tooltip: { callbacks: { label: ctx => ` ${ctx.parsed.x.toLocaleString()} runs` } } },
      scales: {
        x: { grid: { color: '#1f2937' }, beginAtZero: true },
        y: { grid: { color: '#1f2937' } },
      },
    },
  });

  // Boundary grouped bar
  const bd = D.boundary_analysis;
  mkChart('chart-boundary', {
    type: 'bar',
    data: {
      labels: bd.map(r => r.Player),
      datasets: [
        {
          label: 'Fours',
          data: bd.map(r => r.Fours),
          backgroundColor: BLUE + 'bb',
          borderColor: BLUE,
          borderWidth: 1.5,
          borderRadius: 4,
        },
        {
          label: 'Sixes',
          data: bd.map(r => r.Sixes),
          backgroundColor: ORANGE + 'bb',
          borderColor: ORANGE,
          borderWidth: 1.5,
          borderRadius: 4,
        },
      ],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: {
        legend: { display: true, position: 'top', labels: { padding: 16, font: { size: 13 } } },
        tooltip: { callbacks: { label: ctx => ` ${ctx.dataset.label}: ${ctx.parsed.y}` } },
      },
      scales: {
        x: { grid: { color: '#1f2937' }, ticks: { maxRotation: 30 } },
        y: { grid: { color: '#1f2937' }, beginAtZero: true },
      },
    },
  });
}

// ── Bowling ───────────────────────────────────────────────────────────────────
let bowlingDone = false;
function renderBowling() {
  if (bowlingDone) return;
  bowlingDone = true;

  const bowl = D.top_bowlers;
  document.getElementById('tbl-bowlers').innerHTML = buildTable(bowl, 'Player');

  mkChart('chart-bowlers', {
    type: 'bar',
    data: {
      labels: bowl.map(r => r.Player),
      datasets: [{
        data: bowl.map(r => r.Wickets),
        backgroundColor: RED + 'bb',
        borderColor: RED,
        borderWidth: 1.5,
        borderRadius: 5,
      }],
    },
    options: {
      indexAxis: 'y',
      responsive: true, maintainAspectRatio: false,
      plugins: { tooltip: { callbacks: { label: ctx => ` ${ctx.parsed.x} wickets` } } },
      scales: {
        x: { grid: { color: '#1f2937' }, beginAtZero: true },
        y: { grid: { color: '#1f2937' } },
      },
    },
  });
}

// ── Season Caps ───────────────────────────────────────────────────────────────
let capsDone = false;
function renderCaps() {
  if (capsDone) return;
  capsDone = true;

  const oc = D.orange_cap;
  const pc = D.purple_cap;

  document.getElementById('tbl-orange').innerHTML = buildTable(oc);
  document.getElementById('tbl-purple').innerHTML = buildTable(pc);

  mkChart('chart-orange', {
    type: 'bar',
    data: {
      labels: oc.map(r => r.Season),
      datasets: [{
        data: oc.map(r => r.Runs),
        backgroundColor: ORANGE + 'bb',
        borderColor: ORANGE,
        borderWidth: 1.5,
        borderRadius: 4,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: {
        tooltip: {
          callbacks: {
            title: ctx => oc[ctx[0].dataIndex].Player,
            label: ctx => ` ${ctx.parsed.y} runs in ${ctx.label}`,
          },
        },
      },
      scales: {
        x: { grid: { color: '#1f2937' }, ticks: { maxRotation: 45, font: { size: 10 } } },
        y: { grid: { color: '#1f2937' }, beginAtZero: true },
      },
    },
  });

  mkChart('chart-purple', {
    type: 'bar',
    data: {
      labels: pc.map(r => r.Season),
      datasets: [{
        data: pc.map(r => r.Wickets),
        backgroundColor: PURPLE + 'bb',
        borderColor: PURPLE,
        borderWidth: 1.5,
        borderRadius: 4,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: {
        tooltip: {
          callbacks: {
            title: ctx => pc[ctx[0].dataIndex].Player,
            label: ctx => ` ${ctx.parsed.y} wickets in ${ctx.label}`,
          },
        },
      },
      scales: {
        x: { grid: { color: '#1f2937' }, ticks: { maxRotation: 45, font: { size: 10 } } },
        y: { grid: { color: '#1f2937' }, beginAtZero: true },
      },
    },
  });
}

// ── Season Winners ────────────────────────────────────────────────────────────
let winnersDone = false;
function renderWinners() {
  if (winnersDone) return;
  winnersDone = true;

  document.getElementById('tbl-champs').innerHTML = buildTable(D.season_champs);

  // Build season trend from orange_cap runs (proxy for total scoring trend)
  const oc = D.orange_cap;
  mkChart('chart-trend', {
    type: 'line',
    data: {
      labels: oc.map(r => r.Season),
      datasets: [{
        label: 'Top Scorer Runs',
        data: oc.map(r => r.Runs),
        borderColor: BLUE,
        backgroundColor: BLUE + '22',
        fill: true,
        tension: 0.4,
        pointBackgroundColor: BLUE,
        pointRadius: 5,
        pointHoverRadius: 7,
        borderWidth: 2.5,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: {
        legend: { display: true, position: 'top' },
        tooltip: {
          callbacks: {
            title: ctx => oc[ctx[0].dataIndex].Season,
            label: ctx => ` ${oc[ctx[0].dataIndex].Player}: ${ctx.parsed.y} runs`,
          },
        },
      },
      scales: {
        x: { grid: { color: '#1f2937' }, ticks: { maxRotation: 45, font: { size: 10 } } },
        y: { grid: { color: '#1f2937' }, beginAtZero: false },
      },
    },
  });
}

// ── Player Search ─────────────────────────────────────────────────────────────
function onPlayerInput() {
  const typed = document.getElementById('player-input').value.trim().toLowerCase();
  const ul    = document.getElementById('autocomplete-list');
  acHighlight = -1;

  if (typed.length < 1) { ul.innerHTML=''; ul.classList.remove('open'); return; }

  const matches = D.all_players.filter(p => p.toLowerCase().includes(typed)).slice(0, 10);
  if (!matches.length) { ul.innerHTML=''; ul.classList.remove('open'); return; }

  ul.innerHTML = matches.map((p, i) => `<li onclick="selectPlayer('${p.replace(/'/g,"\\'")}') ">${p}</li>`).join('');
  ul.classList.add('open');
}

function selectPlayer(name) {
  document.getElementById('player-input').value = name;
  document.getElementById('autocomplete-list').classList.remove('open');
  searchPlayer();
}

function onPlayerKey(e) {
  const ul    = document.getElementById('autocomplete-list');
  const items = ul.querySelectorAll('li');
  if (!items.length) return;

  if (e.key === 'ArrowDown') {
    acHighlight = Math.min(acHighlight + 1, items.length - 1);
  } else if (e.key === 'ArrowUp') {
    acHighlight = Math.max(acHighlight - 1, -1);
  } else if (e.key === 'Enter') {
    if (acHighlight >= 0) { items[acHighlight].click(); return; }
    searchPlayer(); return;
  } else if (e.key === 'Escape') {
    ul.classList.remove('open'); return;
  }
  items.forEach((li, i) => li.classList.toggle('highlighted', i === acHighlight));
}

function searchPlayer() {
  document.getElementById('autocomplete-list').classList.remove('open');
  const name = document.getElementById('player-input').value.trim();
  const res  = document.getElementById('player-result');

  if (!name) { res.innerHTML = ''; return; }

  const stats = D.player_stats[name];
  if (!stats) {
    res.innerHTML = `<div class="player-not-found">
      <p style="font-size:2rem">🔍</p>
      <p style="margin-top:12px;font-size:1rem;color:var(--sub)">
        "<strong style="color:var(--text)">${name}</strong>" not found.<br>
        Try selecting from the suggestions while typing.
      </p>
    </div>`;
    return;
  }

  res.innerHTML = `
    <div class="player-grid">
      <div class="stat-card batting">
        <div class="stat-card-header">🏏 &nbsp;${name} — Batting</div>
        ${statRow('Innings Played',  stats.Innings)}
        ${statRow('Total Runs',      stats.Runs.toLocaleString())}
        ${statRow('Balls Faced',     stats.Balls.toLocaleString())}
        ${statRow('Batting Average', stats.Average)}
        ${statRow('Strike Rate',     stats.SR)}
        ${statRow('Fours (4️⃣)',      stats.Fours.toLocaleString())}
        ${statRow('Sixes (6️⃣)',      stats.Sixes.toLocaleString())}
      </div>
      <div class="stat-card bowling">
        <div class="stat-card-header">🎯 &nbsp;${name} — Bowling</div>
        ${statRow('Wickets Taken',   stats.Wickets)}
        ${statRow('Overs Bowled',    stats.Overs)}
        ${statRow('Runs Conceded',   stats.RunsConceded.toLocaleString())}
        ${statRow('Economy Rate',    stats.Economy)}
      </div>
    </div>
  `;
}

function statRow(key, val) {
  return `<div class="stat-row"><span class="stat-key">${key}</span><span class="stat-val">${val}</span></div>`;
}

// ── Bootstrap ─────────────────────────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', async () => {
  try {
    await loadAllData();
    document.getElementById('loader').style.display = 'none';
    renderOverview();
  } catch (err) {
    document.getElementById('loader').innerHTML = `
      <div class="loader-inner">
        <p style="color:#ef4444;font-size:1rem">⚠ Could not load data.</p>
        <p style="color:var(--sub);margin-top:8px;font-size:0.85rem">
          Run <code>python launch_dashboard.py</code> first.
        </p>
      </div>`;
  }
});
