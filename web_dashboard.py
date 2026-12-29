import re
import json
import yaml
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
from datetime import datetime

LOG_FILE = Path("monitor.log")
SNAPSHOT_FILE = Path("stock_snapshot.txt")
CONFIG_FILE = Path("config.yaml")
PORT = 8080

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Hot Wheels × Blinkit</title>
  <link rel="icon" type="image/jpeg" href="/banner.jpg" />
  <style>
    :root {
      --bg:#060911;
      --glass:rgba(255,255,255,0.06);
      --glass-strong:rgba(255,255,255,0.10);
      --glass-border:rgba(255,255,255,0.16);
      --glass-highlight:rgba(255,255,255,0.28);
      --text:#f8fafc; --muted:rgba(226,232,240,0.68);
      --green:#34d399; --amber:#fbbf24; --red:#fb7185; --accent:#38bdf8;
    }
    * { box-sizing:border-box; font-family:-apple-system, BlinkMacSystemFont, "SF Pro Display", "Segoe UI", sans-serif; }
    body {
      margin:0; padding:30px 24px 56px; color:var(--text); min-height:100vh;
      background:var(--bg); overflow-x:hidden; position:relative;
    }
    body::before, body::after {
      content:""; position:fixed; border-radius:50%; filter:blur(90px);
      z-index:-1; pointer-events:none; opacity:0.55;
      animation:floatOrb 14s ease-in-out infinite alternate;
    }
    body::before {
      width:520px; height:520px; top:-140px; left:-100px;
      background:radial-gradient(circle, rgba(239,68,68,0.42), rgba(245,158,11,0.18), transparent 70%);
    }
    body::after {
      width:560px; height:560px; bottom:-160px; right:-120px;
      background:radial-gradient(circle, rgba(250,204,21,0.28), rgba(56,189,248,0.24), transparent 70%);
      animation-delay:-7s;
    }
    @keyframes floatOrb {
      0% { transform:translate(0, 0) scale(1); }
      100% { transform:translate(36px, 28px) scale(1.08); }
    }
    .wrap { max-width:1180px; margin:0 auto; }
    header {
      display:flex; justify-content:space-between; align-items:center;
      flex-wrap:wrap; gap:16px; margin-bottom:28px;
      padding:16px 22px; border-radius:24px;
      background:linear-gradient(135deg, rgba(255,255,255,0.11), rgba(255,255,255,0.04));
      border:1px solid var(--glass-border);
      box-shadow:0 16px 40px rgba(0,0,0,0.35), inset 0 1px 0 var(--glass-highlight);
      backdrop-filter:blur(24px) saturate(180%);
      -webkit-backdrop-filter:blur(24px) saturate(180%);
    }
    .brand-row {
      display:flex; align-items:center; gap:14px; flex-wrap:wrap;
    }
    .hw-logo {
      height:46px; width:auto; display:block;
      filter:drop-shadow(0 6px 18px rgba(239,68,68,0.45));
      transition:transform .2s cubic-bezier(.22,1,.36,1);
    }
    .hw-logo:hover { transform:scale(1.04) rotate(-1deg); }
    .collab-x {
      font-size:30px; font-weight:300; line-height:1;
      color:rgba(255,255,255,0.88);
      padding:0 2px;
      user-select:none;
    }
    .blinkit-badge {
      display:inline-flex; align-items:center;
      padding:6px 14px; border-radius:14px;
      background:#f8cb46; color:#0f172a;
      box-shadow:0 6px 20px rgba(248,203,70,0.30), inset 0 1px 0 rgba(255,255,255,0.65);
      font-weight:900; font-size:19px; letter-spacing:-0.04em;
    }
    .blinkit-badge em {
      font-style:normal; color:#15803d;
    }
    .sub { font-size:12.5px; color:var(--muted); margin-top:6px; }
    .pill {
      display:inline-flex; align-items:center; gap:8px;
      font-size:12px; font-weight:600; padding:8px 15px; border-radius:999px;
      border:1px solid rgba(52,211,153,0.35);
      background:rgba(52,211,153,0.12);
      color:var(--green);
      box-shadow:inset 0 1px 0 rgba(255,255,255,0.22);
      backdrop-filter:blur(16px) saturate(160%);
    }
    .pill::before {
      content:""; width:8px; height:8px; border-radius:50%; background:var(--green);
      box-shadow:0 0 0 0 rgba(52,211,153,0.75); animation:pulse 2s infinite;
    }
    @keyframes pulse {
      0% { box-shadow:0 0 0 0 rgba(52,211,153,0.65); }
      70% { box-shadow:0 0 0 8px rgba(52,211,153,0); }
      100% { box-shadow:0 0 0 0 rgba(52,211,153,0); }
    }
    .grid { display:grid; grid-template-columns:repeat(auto-fit, minmax(230px, 1fr)); gap:16px; margin-bottom:24px; }
    .loc-card {
      background:linear-gradient(145deg, rgba(255,255,255,0.09), rgba(255,255,255,0.03));
      border:1px solid var(--glass-border); border-radius:22px;
      padding:18px 20px; cursor:pointer; text-align:left; color:inherit; width:100%;
      backdrop-filter:blur(22px) saturate(180%);
      -webkit-backdrop-filter:blur(22px) saturate(180%);
      box-shadow:0 10px 30px rgba(0,0,0,0.28), inset 0 1px 0 rgba(255,255,255,0.22);
      transition:transform .22s cubic-bezier(.22,1,.36,1), background .2s ease, border-color .2s ease, box-shadow .22s ease;
    }
    .loc-card:hover {
      transform:translateY(-4px) scale(1.01);
      background:linear-gradient(145deg, rgba(255,255,255,0.14), rgba(255,255,255,0.05));
      border-color:rgba(255,255,255,0.28);
    }
    .loc-card:active { transform:scale(0.985); }
    .loc-card.active {
      border-color:rgba(56,189,248,0.65);
      background:linear-gradient(145deg, rgba(56,189,248,0.20), rgba(255,255,255,0.06));
      box-shadow:0 14px 36px rgba(56,189,248,0.20), inset 0 1px 0 rgba(255,255,255,0.42);
    }
    .label { font-size:11.5px; font-weight:600; color:var(--muted); text-transform:uppercase; letter-spacing:.07em; display:flex; justify-content:space-between; }
    .loc-card.active .label span:last-child { color:#bae6fd; }
    .value { font-size:33px; font-weight:750; margin:10px 0 4px; letter-spacing:-0.025em; font-variant-numeric:tabular-nums; }
    .value span { font-size:13px; color:var(--muted); font-weight:500; }
    .section {
      background:linear-gradient(145deg, rgba(255,255,255,0.08), rgba(255,255,255,0.025));
      border:1px solid var(--glass-border); border-radius:24px;
      padding:22px; margin-bottom:22px;
      backdrop-filter:blur(24px) saturate(180%);
      -webkit-backdrop-filter:blur(24px) saturate(180%);
      box-shadow:0 16px 40px rgba(0,0,0,0.30), inset 0 1px 0 rgba(255,255,255,0.20);
    }
    .section-head { display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px; margin-bottom:14px; }
    h2 { font-size:16.5px; font-weight:700; margin:0; letter-spacing:-0.015em; }
    .btn {
      font-size:12px; font-weight:600; padding:8px 15px; border-radius:999px;
      border:1px solid var(--glass-border);
      background:rgba(255,255,255,0.08); color:var(--text);
      cursor:pointer; backdrop-filter:blur(12px);
      box-shadow:inset 0 1px 0 rgba(255,255,255,0.20);
      transition:transform .16s ease, background .16s ease, border-color .16s ease;
    }
    .btn:hover, .btn.active {
      transform:translateY(-1px);
      border-color:rgba(56,189,248,0.65); color:#e0f2fe; background:rgba(56,189,248,0.18);
    }
    .btn:active { transform:scale(0.97); }
    .filters {
      display:grid; grid-template-columns:repeat(auto-fit, minmax(165px, 1fr));
      gap:10px; margin-bottom:16px; padding:12px; border-radius:16px;
      background:rgba(0,0,0,0.24); border:1px solid rgba(255,255,255,0.10);
    }
    .filters input, .filters select {
      width:100%; padding:9px 12px; border-radius:11px;
      border:1px solid rgba(255,255,255,0.14);
      background:rgba(255,255,255,0.07); color:var(--text); font-size:12.5px; outline:none;
      transition:border-color .15s ease, box-shadow .15s ease, background .15s ease;
    }
    .filters input::placeholder { color:rgba(226,232,240,0.5); }
    .filters input:focus, .filters select:focus {
      border-color:var(--accent); background:rgba(255,255,255,0.11);
      box-shadow:0 0 0 3px rgba(56,189,248,0.18);
    }
    table { width:100%; border-collapse:collapse; font-size:13px; }
    th {
      text-align:left; font-size:11px; font-weight:600; text-transform:uppercase;
      color:var(--muted); letter-spacing:.06em; padding:11px 8px;
      border-bottom:1px solid rgba(255,255,255,0.12); position:sticky; top:0;
      background:rgba(12,18,28,0.72); backdrop-filter:blur(14px);
    }
    td { padding:11px 8px; border-bottom:1px solid rgba(255,255,255,0.06); vertical-align:middle; }
    tbody tr { transition:background .15s ease; }
    tbody tr:hover { background:rgba(255,255,255,0.06); }
    tr:last-child td { border-bottom:none; }
    .badge {
      display:inline-flex; align-items:center; font-size:11px; padding:3px 10px;
      border-radius:999px; font-weight:650; letter-spacing:.02em;
    }
    .in-stock { background:rgba(52,211,153,.18); color:#6ee7b7; border:1px solid rgba(52,211,153,.35); }
    .out-stock { background:rgba(251,113,133,.14); color:#fda4af; border:1px solid rgba(251,113,133,.28); }
    .unk-stock { background:rgba(251,191,36,.15); color:#fde68a; border:1px solid rgba(251,191,36,.30); }
    .loc-tag {
      background:rgba(255,255,255,0.09); color:#e2e8f0;
      border:1px solid rgba(255,255,255,0.14);
      font-size:11px; padding:3px 9px; border-radius:999px; font-weight:500;
    }
    .log-box {
      background:rgba(0,0,0,0.32); border:1px solid rgba(255,255,255,0.10);
      border-radius:16px; padding:14px; max-height:260px; overflow-y:auto;
      font-family:ui-monospace, SFMono-Regular, Menlo, monospace; font-size:12px; line-height:1.6;
    }
    .log-box::-webkit-scrollbar { width:8px; }
    .log-box::-webkit-scrollbar-thumb { background:rgba(255,255,255,0.18); border-radius:999px; }
    .log-line { padding:4px 0; border-bottom:1px solid rgba(255,255,255,0.05); white-space:pre-wrap; }
    .alert-line { color:#6ee7b7; font-weight:600; }
    .warn-line { color:#fde68a; }
    .err-line { color:#fda4af; }
    a { color:#7dd3fc; font-weight:550; text-decoration:none; }
    a:hover { text-decoration:underline; }
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <div class="brand-row">
          <img class="hw-logo" src="/banner.jpg" alt="Hot Wheels" />
          <span class="collab-x" aria-hidden="true">&times;</span>
          <div class="blinkit-badge" aria-label="Blinkit">blink<em>it</em></div>
        </div>
        <div class="sub">Live stock tracker • Auto-refreshes every 5s</div>
      </div>
      <div class="pill" id="status">LIVE • Loading...</div>
    </header>

    <div class="grid" id="cards"></div>

    <div class="section">
      <div class="section-head">
        <div>
          <h2 id="watchTitle">Your Watchlist — Home</h2>
          <div class="sub" id="reportMeta">Report: Waiting for refresh</div>
        </div>
        <button class="btn" id="allBtn" onclick="selectLoc('ALL')">Show All Locations</button>
      </div>
      <table>
        <thead>
          <tr>
            <th>Watchlist Car</th>
            <th>Stock Status</th>
            <th>Price</th>
            <th>Last Refreshed</th>
            <th>Link</th>
          </tr>
        </thead>
        <tbody id="watchBody">
          <tr><td colspan="5" style="color:var(--muted);">Loading watchlist...</td></tr>
        </tbody>
      </table>
    </div>

        <div class="section">
      <div class="section-head">
        <div>
          <h2>Recently Added Hot Wheels</h2>
          <div class="sub">Latest NEW / restocked sightings from monitor.log across all locations</div>
        </div>
      </div>
            <div class="filters" style="margin-bottom:14px;">
        <select id="recentLoc">
          <option value="">All locations</option>
        </select>
        <input id="recentCar" type="text" placeholder="Filter by car name..." />
        <select id="recentEvent">
          <option value="">All events</option>
          <option value="ADDED">Added</option>
          <option value="BACK">Back in Stock</option>
        </select>
        <input id="recentTime" type="text" placeholder="Filter by time (e.g. 05:30)" />
        <select id="recentLimit">
          <option value="10">10 rows</option>
          <option value="20">20 rows</option>
          <option value="30">30 rows</option>
          <option value="40">40 rows</option>
          <option value="50">50 rows</option>
          <option value="100">100 rows</option>
          <option value="9999">100+ (All)</option>
        </select>
      </div>
      <table>
        <thead><tr><th>Time</th><th>Location</th><th>Car</th><th>Event</th></tr></thead>
        <tbody id="recent-body"><tr><td colspan="4" class="sub">Waiting for recent sightings...</td></tr></tbody>
      </table>
    </div>

<div class="section">
      <div class="section-head">
        <div>
          <h2 id="listTitle">Available Hot Wheels Stock</h2>
          <div class="sub" id="stockCount"></div>
        </div>
        <button class="btn" onclick="resetFilters()">Reset Filters</button>
      </div>

      <div class="filters">
        <input type="text" id="filterName" placeholder="Filter by car name..." oninput="applyFilters()" />
        <select id="filterLoc" onchange="onLocDropdownChange()">
          <option value="ALL">All Locations</option>
        </select>
        <select id="filterPrice" onchange="applyFilters()">
          <option value="ALL">All Prices</option>
          <option value="UNDER200">Under ₹200</option>
          <option value="200PLUS">₹200 &amp; Above</option>
          <option value="179">₹179 Only</option>
          <option value="299">₹299 Only</option>
          <option value="NONE">No Price Listed</option>
        </select>
        <select id="filterStatus" onchange="applyFilters()">
          <option value="ALL">All Stock Status</option>
          <option value="IN STOCK">IN STOCK</option>
          <option value="OUT OF STOCK">OUT OF STOCK</option>
          <option value="UNKNOWN">UNKNOWN</option>
        </select>
        <select id="filterLink" onchange="applyFilters()">
          <option value="ALL">All Link Types</option>
          <option value="DIRECT">Direct Link (Open ↗)</option>
          <option value="SEARCH">Search Link (Search ↗)</option>
        </select>
      </div>

      <table>
        <thead>
          <tr>
            <th>#</th>
            <th>Hot Wheels Name</th>
            <th>Price</th>
            <th>Location</th>
            <th>Stock Status</th>
            <th>Link</th>
          </tr>
        </thead>
        <tbody id="carsBody">
          <tr><td colspan="6" style="color:var(--muted);">Waiting for snapshot data...</td></tr>
        </tbody>
      </table>
    </div>

        <div class="section">
      <div class="section-head">
        <div>
          <h2>Telegram Alerts</h2>
          <div class="sub">Mute instantly or set quiet hours (IST) — no monitor restart required</div>
        </div>
        <span id="alertCfgStatus" class="sub"></span>
      </div>
      <div class="filters" style="align-items:center;gap:14px;flex-wrap:wrap;">
        <label style="display:flex;align-items:center;gap:6px;cursor:pointer;">
          <input type="checkbox" id="tgEnabled" checked /> Alerts Enabled
        </label>
        <label style="display:flex;align-items:center;gap:6px;cursor:pointer;">
          <input type="checkbox" id="tgSchedEnabled" /> Sleep Hours
        </label>
        <label style="display:flex;align-items:center;gap:6px;">
          From <input type="time" id="tgFrom" value="23:00" />
        </label>
        <label style="display:flex;align-items:center;gap:6px;">
          Until <input type="time" id="tgTo" value="07:00" />
        </label>
        <button id="tgSaveBtn" type="button" style="padding:7px 14px;border-radius:8px;border:none;background:#f5c518;color:#111;font-weight:600;cursor:pointer;">Save</button>
      </div>
    </div>

<div class="section">
      <div class="section-head">
        <h2>Recent Alerts</h2>
      </div>
      <div class="log-box" id="alerts">No alerts logged yet.</div>
    </div>
  </div>

  <script>
    let selectedLoc = 'Home';
    let lastData = null;

    function selectLoc(name) {
      selectedLoc = name;
      document.getElementById('filterLoc').value = name;
      if (lastData) render(lastData);
    }

    function onLocDropdownChange() {
      selectedLoc = document.getElementById('filterLoc').value;
      if (lastData) render(lastData);
    }

    function applyFilters() {
      if (lastData) render(lastData);
    }

    function resetFilters() {
      document.getElementById('filterName').value = '';
      document.getElementById('filterPrice').value = 'ALL';
      document.getElementById('filterStatus').value = 'ALL';
      document.getElementById('filterLink').value = 'ALL';
      selectLoc('Home');
    }

    function lineClass(l) {
      if (/alert|new arrival|back in stock|restock/i.test(l)) return 'alert-line';
      if (/blocked|warn|timeout/i.test(l)) return 'warn-line';
      if (/error|failed|exception|traceback/i.test(l)) return 'err-line';
      return '';
    }

    function badgeFor(status) {
      if (status === 'IN STOCK') return '<span class="badge in-stock">IN STOCK</span>';
      if (status === 'OUT OF STOCK') return '<span class="badge out-stock">OUT OF STOCK</span>';
      return '<span class="badge unk-stock">UNKNOWN</span>';
    }

    function parseNumericPrice(priceStr) {
      if (!priceStr || priceStr === '—') return null;
      const n = parseInt(priceStr.replace(/[^0-9]/g, ''), 10);
      return Number.isNaN(n) ? null : n;
    }

    function linkifyCar(name) {
      const map = window._carLinks || {};
      if (!name) return '';
      if (map[name]) return `<a href="${map[name]}" target="_blank" rel="noopener" style="color:inherit;text-decoration:underline dotted;">${name}</a>`;
      const low = name.toLowerCase();
      for (const [k, v] of Object.entries(map)) {
        if (k.toLowerCase() === low || k.toLowerCase().includes(low) || low.includes(k.toLowerCase())) {
          return `<a href="${v}" target="_blank" rel="noopener" style="color:inherit;text-decoration:underline dotted;">${name}</a>`;
        }
      }
      return name;
    }

    function render(d) {
      window._carLinks = d.links || {};
      const recentBody = document.getElementById('recent-body');
      const rLoc = document.getElementById('recentLoc');
      const rCar = document.getElementById('recentCar');
      const rEvt = document.getElementById('recentEvent');
      const rTime = document.getElementById('recentTime');
      const rLimit = document.getElementById('recentLimit');

      window._recentItems = d.recently_added || [];

      if (rLoc) {
        const currentVal = rLoc.value;
        const fromAddrs = (d.addresses || []).map(a => a.name);
        const fromItems = window._recentItems.map(r => r.location);
        const locs = [...new Set([...fromAddrs, ...fromItems].filter(Boolean))].sort();
        const existing = [...rLoc.options].slice(1).map(o => o.value);
        if (JSON.stringify(existing) !== JSON.stringify(locs)) {
          rLoc.innerHTML = '<option value="">All locations</option>' +
            locs.map(l => `<option value="${l}">${l}</option>`).join('');
          rLoc.value = currentVal;
        }
      }

      function drawRecent() {
        if (!recentBody) return;
        const fLoc = (rLoc && rLoc.value || '').toLowerCase();
        const fCar = (rCar && rCar.value || '').trim().toLowerCase();
        const fEvt = (rEvt && rEvt.value || '').toUpperCase();
        const fTime = (rTime && rTime.value || '').trim().toLowerCase();
        const limit = parseInt((rLimit && rLimit.value) || '10', 10);

        const normEvt = (t) => {
          const u = (t || '').toUpperCase();
          return (u === 'STOCK-BACK' || u === 'BACK') ? 'BACK' : 'ADDED';
        };

        const filtered = (window._recentItems || []).filter(r => {
          if (fLoc && (r.location || '').toLowerCase() !== fLoc) return false;
          if (fCar && !(r.name || '').toLowerCase().includes(fCar)) return false;
          if (fEvt && normEvt(r.type) !== fEvt) return false;
          if (fTime && !(r.time || '').toLowerCase().includes(fTime)) return false;
          return true;
        }).slice(0, limit);

        recentBody.innerHTML = filtered.length
          ? filtered.map(r => {
              const isNew = normEvt(r.type) === 'ADDED';
              const label = isNew ? 'Added' : 'Back in Stock';
              return `<tr>
                <td style="font-variant-numeric:tabular-nums;color:var(--muted)">${r.time}</td>
                <td><span class="loc-tag">${r.location}</span></td>
                <td>${linkifyCar(r.name)}</td>
                <td><span class="badge ${isNew ? 'in-stock' : 'unk-stock'}">${label}</span></td>
              </tr>`;
            }).join('')
          : '<tr><td colspan="4" class="sub">No matching sightings.</td></tr>';
      }

      if (!window._recentBound && rLoc && rCar && rEvt && rTime) {
        [rLoc, rEvt, rLimit].filter(Boolean).forEach(el => el.addEventListener('change', drawRecent));
        [rCar, rTime].forEach(el => el.addEventListener('input', drawRecent));
        window._recentBound = true;
      }
      drawRecent();

      document.getElementById('status').textContent = `LIVE • Refreshed ${d.updated_at} • Every ${d.poll_interval}s`;
      document.getElementById('reportMeta').textContent =
        `Report status: ${d.report_status} • Last snapshot: ${d.snapshot_updated || 'Not captured yet'}`;

      const locSel = document.getElementById('filterLoc');
      const existingOpts = [...locSel.options].map(o => o.value).join('|');
      const wantedOpts = ['ALL', ...d.addresses.map(a => a.name)].join('|');
      if (existingOpts !== wantedOpts) {
        locSel.innerHTML = '<option value="ALL">All Locations</option>' +
          d.addresses.map(a => `<option value="${a.name}">${a.name}</option>`).join('');
      }
      if (selectedLoc !== 'ALL' && !d.addresses.some(a => a.name.toLowerCase() === selectedLoc.toLowerCase())) {
        selectedLoc = d.addresses[0]?.name || 'ALL';
      }
      locSel.value = selectedLoc;

      const cardsEl = document.getElementById('cards');
      cardsEl.innerHTML = d.addresses.map(a => `
        <button class="loc-card ${selectedLoc.toLowerCase() === a.name.toLowerCase() ? 'active' : ''}" onclick="selectLoc('${a.name.replace(/'/g, "\\'")}')">
          <div class="label">
            <span>${a.name}</span>
            <span>${selectedLoc.toLowerCase() === a.name.toLowerCase() ? 'Selected' : 'View list →'}</span>
          </div>
          <div class="value">${a.in_stock ?? '--'} <span>/ ${a.listed ?? '--'} listed</span></div>
          <div class="sub">${a.last_seen ? 'Last check: ' + a.last_seen : 'From latest snapshot'}</div>
        </button>
      `).join('');

      document.getElementById('allBtn').className = 'btn' + (selectedLoc === 'ALL' ? ' active' : '');
      document.getElementById('watchTitle').textContent =
        selectedLoc === 'ALL' ? 'Your Watchlist (All Locations)' : `Your Watchlist — ${selectedLoc}`;
      document.getElementById('listTitle').textContent = 'Available Hot Wheels Stock';

      const watchBody = document.getElementById('watchBody');
      if (d.watchlist.length) {
        const enriched = d.watchlist.map(w => {
          const matches = d.cars.filter(c =>
            (selectedLoc === 'ALL' || c.location.toLowerCase() === selectedLoc.toLowerCase()) &&
            c.name.toLowerCase().includes(w.key)
          );
          const inStockMatches = matches.filter(c => c.status === 'IN STOCK');
          const isInStock = inStockMatches.length > 0;
          const locs = [...new Set(inStockMatches.map(m => m.location))].join(', ');

          return {
            ...w,
            isInStock,
            price: isInStock ? (inStockMatches[0].price || '—') : '—',
            badgeHtml: isInStock
              ? `<span class="badge in-stock">${selectedLoc === 'ALL' ? 'IN STOCK (' + locs + ')' : 'IN STOCK'}</span>`
              : '<span class="badge out-stock">OUT OF STOCK</span>'
          };
        });

        enriched.sort((a, b) => Number(b.isInStock) - Number(a.isInStock) || a.name.localeCompare(b.name));

        watchBody.innerHTML = enriched.map(w => `
          <tr>
            <td><strong>${w.name}</strong></td>
            <td>${w.badgeHtml}</td>
            <td>${w.price}</td>
            <td style="color:var(--muted);">${d.snapshot_updated || d.updated_at}</td>
            <td><a href="${w.url}" target="_blank">Open ↗</a></td>
          </tr>
        `).join('');
      } else {
        watchBody.innerHTML = '<tr><td colspan="5" style="color:var(--muted);">No watch URLs configured in config.yaml.</td></tr>';
      }

      const nameQ = document.getElementById('filterName').value.trim().toLowerCase();
      const priceF = document.getElementById('filterPrice').value;
      const statusF = document.getElementById('filterStatus').value;
      const linkF = document.getElementById('filterLink').value;

      const withLinks = d.cars.map(c => {
        const watchMatch = d.watchlist.find(w => c.name.toLowerCase().includes(w.key));
        return {
          ...c,
          hasDirectLink: Boolean(watchMatch),
          linkUrl: watchMatch ? watchMatch.url : `https://blinkit.com/s/?q=${encodeURIComponent(c.name)}`,
          linkLabel: watchMatch ? 'Open ↗' : 'Search ↗',
          numericPrice: parseNumericPrice(c.price)
        };
      });

      const rows = withLinks.filter(c => {
        if (selectedLoc !== 'ALL' && c.location.toLowerCase() !== selectedLoc.toLowerCase()) return false;
        if (nameQ && !c.name.toLowerCase().includes(nameQ)) return false;
        if (statusF !== 'ALL' && c.status !== statusF) return false;
        if (linkF === 'DIRECT' && !c.hasDirectLink) return false;
        if (linkF === 'SEARCH' && c.hasDirectLink) return false;
        if (priceF === 'UNDER200' && !(c.numericPrice !== null && c.numericPrice < 200)) return false;
        if (priceF === '200PLUS' && !(c.numericPrice !== null && c.numericPrice >= 200)) return false;
        if (priceF === '179' && c.numericPrice !== 179) return false;
        if (priceF === '299' && c.numericPrice !== 299) return false;
        if (priceF === 'NONE' && c.numericPrice !== null) return false;
        return true;
      });

      const inStockCount = rows.filter(c => c.status === 'IN STOCK').length;
      document.getElementById('stockCount').textContent = `${inStockCount} in stock / ${rows.length} shown`;

      const tbody = document.getElementById('carsBody');
      if (rows.length) {
        tbody.innerHTML = rows.map((c, idx) => `
          <tr>
            <td style="color:var(--muted);">${idx + 1}</td>
            <td><strong>${c.name}</strong></td>
            <td>${c.price || '—'}</td>
            <td><span class="loc-tag">${c.location}</span></td>
            <td>${badgeFor(c.status)}</td>
            <td><a href="${c.linkUrl}" target="_blank">${c.linkLabel}</a></td>
          </tr>
        `).join('');
      } else {
        tbody.innerHTML = `<tr><td colspan="6" style="color:var(--muted);">No Hot Wheels match your current filters.</td></tr>`;
      }

      const alertsEl = document.getElementById('alerts');
      alertsEl.innerHTML = d.alerts.length
        ? d.alerts.map(l => `<div class="log-line ${lineClass(l)}">${l}</div>`).join('')
        : '<div class="log-line" style="color:var(--muted);">No recent alerts yet.</div>';
    }

    async function refresh() {
      try {
        const res = await fetch('/api/status');
        lastData = await res.json();
        render(lastData);
      } catch (e) {
        document.getElementById('status').textContent = 'DISCONNECTED';
      }
    }

    refresh();
    setInterval(refresh, 5000);

    async function loadAlertsCfgUI() {
      try {
        const res = await fetch('/api/alerts_config');
        const c = await res.json();
        document.getElementById('tgEnabled').checked = !!c.enabled;
        document.getElementById('tgSchedEnabled').checked = !!c.schedule_enabled;
        document.getElementById('tgFrom').value = c.sleep_from || '23:00';
        document.getElementById('tgTo').value = c.sleep_to || '07:00';
      } catch (e) {}
    }
    const saveBtn = document.getElementById('tgSaveBtn');
    if (saveBtn) {
      loadAlertsCfgUI();
      saveBtn.addEventListener('click', async () => {
        const payload = {
          enabled: document.getElementById('tgEnabled').checked,
          schedule_enabled: document.getElementById('tgSchedEnabled').checked,
          sleep_from: document.getElementById('tgFrom').value,
          sleep_to: document.getElementById('tgTo').value
        };
        const st = document.getElementById('alertCfgStatus');
        try {
          const res = await fetch('/api/alerts_config', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(payload)
          });
          if (res.ok) {
            st.textContent = 'Saved ✓';
            setTimeout(() => { st.textContent = ''; }, 2500);
          } else {
            st.textContent = 'Save failed';
          }
        } catch (e) {
          st.textContent = 'Save failed';
        }
      });
    }
  </script>
</body>
</html>
"""

def parse_snapshot(lines):
    cars = []
    current_loc = None
    for line in lines:
        s = line.strip()
        if not s:
            continue
        if s.startswith("==") and s.endswith("=="):
            current_loc = s.strip("= ").strip()
            continue
        if not current_loc or "[" not in s or "]" not in s:
            continue
        left, rest = s.rsplit("[", 1)
        status_raw = rest.split("]", 1)[0].strip().upper()
        if status_raw == "IN STOCK":
            status = "IN STOCK"
        elif "OUT" in status_raw:
            status = "OUT OF STOCK"
        elif "UNKNOWN" in status_raw:
            status = "UNKNOWN"
        else:
            continue
        parts = left.strip().rsplit(None, 1)
        name = left.strip()
        price = "—"
        if len(parts) == 2 and re.match(r"^₹?\d+$", parts[1]):
            name = parts[0].strip()
            raw_p = parts[1].replace("₹", "")
            price = f"₹{raw_p}" if raw_p != "0" else "—"
        if name.lower() in ("oops!", ""):
            continue
        cars.append({
            "location": current_loc,
            "name": name,
            "price": price,
            "status": status,
        })
    return cars

def parse_state():
    cfg = {}
    if CONFIG_FILE.exists():
        cfg = yaml.safe_load(CONFIG_FILE.read_text()) or {}

    addresses = []
    for a in cfg.get("addresses", []):
        addresses.append({"name": a.get("name", "Unknown"), "listed": None, "in_stock": None, "last_seen": "", "store_state": "OFFLINE"})

    addresses.sort(key=lambda a: 0 if a["name"].lower() == "home" else 1)

    poll_interval = cfg.get("poll_interval_seconds", 45)
    watch_urls = cfg.get("watch_urls") or []
    watchlist = []
    for u in watch_urls:
        slug = u.split("/prn/")[1].split("/prid/")[0].replace("-", " ").title() if "/prn/" in u else u
        key = slug.lower().replace("hot wheels ", "").replace(" die cast car", "").replace(" 1 unit", "").replace(" 1 pc", "").strip()
        watchlist.append({"name": slug, "key": key, "url": u})

    log_lines = LOG_FILE.read_text(errors="replace").splitlines() if LOG_FILE.exists() else []
    snap_lines = SNAPSHOT_FILE.read_text(errors="replace").splitlines() if SNAPSHOT_FILE.exists() else []

    snapshot_updated = ""
    if SNAPSHOT_FILE.exists():
        snapshot_updated = datetime.fromtimestamp(SNAPSHOT_FILE.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")

    cars = parse_snapshot(snap_lines)
    status_order = {"IN STOCK": 0, "OUT OF STOCK": 1, "UNKNOWN": 2}
    cars.sort(key=lambda c: (0 if c["location"].lower() == "home" else 1, status_order.get(c["status"], 3), c["location"], c["name"]))

    for a in addresses:
        loc_cars = [c for c in cars if c["location"].lower() == a["name"].lower()]
        if loc_cars:
            a["listed"] = len(loc_cars)
            a["in_stock"] = sum(1 for c in loc_cars if c["status"] == "IN STOCK")

    for a in addresses:
        key = a["name"].lower()
        tag = f"[{key}]"
        loc_lines = [l.lower() for l in reversed(log_lines) if tag in l.lower()]
        if not loc_lines:
            a["store_state"] = "OFFLINE"
            continue
        latest = loc_lines[0]
        if "browser has been closed" in latest or "target page, context or browser" in latest or "check failed" in latest:
            a["store_state"] = "OFFLINE"
            continue
        status_decided = None
        for l in loc_lines[:15]:
            if ("store looks closed/partial" in l) or ("not serviceable" in l) or ("currently unavailable in your area" in l) or ("0 hot wheels listed" in l) or ("0 listed" in l):
                status_decided = "CLOSED"
                break
            if ("store back to normal" in l) or re.search(r"\d+.*listed,\s*\d+\s+in stock", l):
                status_decided = "OPEN"
                break
        if status_decided:
            a["store_state"] = status_decided
        elif a.get("listed") and a["listed"] > 0:
            a["store_state"] = "OPEN"
        else:
            a["store_state"] = "OFFLINE"

    recently_added = []
    seen_recent = set()
    recent_pat = re.compile(r"(\d{2}:\d{2}:\d{2})\s+\[([^\]]+)\]\s+(STOCK-NEW|NEW|STOCK-BACK|ADDED).*?:\s*(.+)$", re.I)
    for line in reversed(log_lines):
        m = recent_pat.search(line.strip())
        if not m:
            continue
        ts, loc, kind, name = m.group(1), m.group(2).strip(), m.group(3).upper(), m.group(4).strip()
        key = (loc.lower(), name.lower())
        if key in seen_recent:
            continue
        seen_recent.add(key)
        recently_added.append({"time": ts, "location": loc, "type": kind, "name": name})
        if len(recently_added) >= 200:
            break

    count_pat = re.compile(r"\[([^\]]+)\]\s+(\d+).*?listed,\s+(\d+)\s+in stock", re.I)
    for line in reversed(log_lines):
        m = count_pat.search(line)
        if m:
            loc = m.group(1)
            for a in addresses:
                if a["name"].lower() == loc.lower() and not a["last_seen"]:
                    a["last_seen"] = line[:8] if re.match(r"\d{2}:\d{2}:\d{2}", line) else "Latest"

    alerts = [
        l for l in log_lines
        if re.search(r"alert|restock|new arrival|back in stock|telegram|blocked|error|failed", l, re.I)
    ][-5000:][::-1]

    report_status = "Refreshed (LIVE)" if (log_lines or snap_lines) else "Closed / Idle"

    _hw_pat = re.compile(r"(\d{2}:\d{2}:\d{2})\s+\[([^\]]+)\]\s+(\d+)\s+Hot Wheels listed,\s*(\d+)\s+in stock", re.I)
    _seen_counts = set()
    for _line in reversed(log_lines):
        _m = _hw_pat.search(_line)
        if not _m:
            continue
        _ts, _loc, _listed, _instock = _m.group(1), _m.group(2).strip().lower(), int(_m.group(3)), int(_m.group(4))
        if _loc in _seen_counts:
            continue
        _seen_counts.add(_loc)
        for _a in addresses:
            if _a["name"].strip().lower() == _loc:
                _a["listed"] = _listed
                _a["in_stock"] = _instock
                _a["last_seen"] = _ts
                if _a.get("store_state") == "OFFLINE":
                    _a["store_state"] = "OPEN"

    _links_map = {}
    _lp = Path("links.json")
    if _lp.exists():
        try:
            _links_map = json.loads(_lp.read_text())
        except Exception:
            _links_map = {}

    return {
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "snapshot_updated": snapshot_updated,
        "report_status": report_status,
        "poll_interval": poll_interval,
        "addresses": addresses,
        "links": _links_map,
        "watchlist": watchlist,
        "recently_added": recently_added,
        "cars": cars,
        "alerts": alerts,
    }


ALERTS_CFG_PATH = Path("alerts_config.json")

def load_alerts_cfg():
    default = {"enabled": True, "schedule_enabled": False, "sleep_from": "23:00", "sleep_to": "07:00"}
    if not ALERTS_CFG_PATH.exists():
        return default
    try:
        data = json.loads(ALERTS_CFG_PATH.read_text())
        default.update(data)
        return default
    except Exception:
        return default

def save_alerts_cfg(payload):
    cur = load_alerts_cfg()
    cur["enabled"] = bool(payload.get("enabled", cur["enabled"]))
    cur["schedule_enabled"] = bool(payload.get("schedule_enabled", cur["schedule_enabled"]))
    cur["sleep_from"] = str(payload.get("sleep_from", cur["sleep_from"]))[:5]
    cur["sleep_to"] = str(payload.get("sleep_to", cur["sleep_to"]))[:5]
    ALERTS_CFG_PATH.write_text(json.dumps(cur, indent=2))
    return cur


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/api/alerts_config"):
            body = json.dumps(load_alerts_cfg()).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if self.path in ("/banner.jpg", "/hotwheels.jpg"):
            img = Path("banner.jpg") if Path("banner.jpg").exists() else Path("hotwheels.jpg")
            if img.exists():
                self.send_response(200)
                self.send_header("Content-Type", "image/jpeg")
                self.end_headers()
                self.wfile.write(img.read_bytes())
            else:
                self.send_response(404)
                self.end_headers()
            return
        if self.path == "/api/status":
            data = json.dumps(parse_state()).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML.encode())

    def do_POST(self):
        if self.path.startswith("/api/alerts_config"):
            length = int(self.headers.get("Content-Length", 0))
            raw = self.rfile.read(length) if length else b"{}"
            try:
                payload = json.loads(raw.decode("utf-8"))
            except Exception:
                payload = {}
            saved = save_alerts_cfg(payload)
            body = json.dumps(saved).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        return

if __name__ == "__main__":
    print(f"Dashboard running at http://localhost:{PORT}")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
