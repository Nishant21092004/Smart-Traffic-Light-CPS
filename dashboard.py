"""Web dashboard for the Smart Traffic Light CPS.

Run in a second terminal while ``main.py`` is running (or after a
demo run)::

    python dashboard.py

Then open http://localhost:5000 (or http://<pi-ip>:5000 on the LAN).

Endpoints:

* ``/``            -- live 4-way intersection page (polls every 2 s)
* ``/api/status``  -- live light state from ``traffic_state.json``
                     (falls back to the latest CSV row)
* ``/api/latest``  -- latest row of ``traffic_log.csv``
* ``/api/history`` -- recent log rows (``?limit=N``, default 50)
"""

import csv
import json
import os
from datetime import datetime

from flask import Flask, jsonify, render_template_string, request

from config import BASE_DIR, LOG_FILE, STATE_FILE

app = Flask(__name__)

# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------


def read_log_rows(limit=None):
    """Read the CSV log, newest last. Returns a list of dicts."""
    if not os.path.exists(LOG_FILE):
        return []
    with open(LOG_FILE, newline="") as f:
        rows = list(csv.DictReader(f))
    if limit:
        rows = rows[-limit:]
    return rows


def read_live_state():
    """Read the live light state written by simulated_lights.py."""
    if not os.path.exists(STATE_FILE):
        return None
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None


def latest_row():
    """Latest CSV row, or None when there is no data yet."""
    rows = read_log_rows()
    return rows[-1] if rows else None


# ---------------------------------------------------------------------------
# HTML page (single template, no external assets)
# ---------------------------------------------------------------------------

HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Smart Traffic Light CPS - Dashboard</title>
<style>
  body { font-family: Arial, sans-serif; background: #111; color: #eee;
         text-align: center; padding: 20px; margin: 0; }
  h1 { margin: 10px 0 4px; }
  .sub { color: #aaa; margin-bottom: 20px; }
  .card { background: #222; padding: 20px; margin: 16px auto; width: 560px;
          max-width: 92vw; border-radius: 12px; }
  .intersection { position: relative; width: 320px; height: 320px;
                  margin: 10px auto; background: #2b2b2b; border-radius: 8px; }
  .road-v { position: absolute; left: 130px; top: 0; width: 60px; height: 320px;
            background: #444; }
  .road-h { position: absolute; top: 130px; left: 0; height: 60px; width: 320px;
            background: #444; }
  .lane { position: absolute; text-align: center; font-size: 15px; }
  .lane b { display: block; font-size: 18px; margin-bottom: 4px; }
  .lane .count { font-size: 26px; font-weight: bold; }
  #lane-NORTH { left: 130px; top: 8px; width: 60px; }
  #lane-SOUTH { left: 130px; top: 258px; width: 60px; }
  #lane-WEST  { left: 8px;  top: 140px; width: 60px; }
  #lane-EAST  { left: 252px; top: 140px; width: 60px; }
  .dot { display: inline-block; width: 16px; height: 16px; border-radius: 50%;
         background: #555; margin: 2px; border: 1px solid #000; }
  .dot.red.on { background: #ff2d2d; box-shadow: 0 0 8px #ff2d2d; }
  .dot.yellow.on { background: #ffcc00; box-shadow: 0 0 8px #ffcc00; }
  .dot.green.on { background: #00e65c; box-shadow: 0 0 8px #00e65c; }
  .green-text { color: #00ff66; }
  table { margin: 0 auto; border-collapse: collapse; font-size: 14px; }
  th, td { border: 1px solid #444; padding: 5px 10px; }
  th { background: #333; }
  .muted { color: #999; font-size: 13px; }
</style>
</head>
<body>
<h1>Smart Traffic Light CPS</h1>
<div class="sub">Adaptive signal control &middot; YOLOv8 vehicle detection &middot;
Raspberry Pi &middot; live update every 2 s</div>

<div class="card">
  <h2>Live Intersection</h2>
  <div class="intersection">
    <div class="road-v"></div><div class="road-h"></div>
    <div class="lane" id="lane-NORTH"><b>NORTH</b><span class="lights"></span><br><span class="count">-</span></div>
    <div class="lane" id="lane-SOUTH"><b>SOUTH</b><span class="lights"></span><br><span class="count">-</span></div>
    <div class="lane" id="lane-WEST"><b>WEST</b><span class="lights"></span><br><span class="count">-</span></div>
    <div class="lane" id="lane-EAST"><b>EAST</b><span class="lights"></span><br><span class="count">-</span></div>
  </div>
  <p id="status">Loading...</p>
</div>

<div class="card">
  <h2>Latest Signal Decision</h2>
  <div id="latest">Loading...</div>
</div>

<div class="card">
  <h2>Recent History</h2>
  <div id="history">Loading...</div>
  <p class="muted">Source: traffic_log.csv &middot; live state: traffic_state.json</p>
</div>

<script>
const DIRS = ["NORTH", "EAST", "SOUTH", "WEST"];
function lightsHtml(color) {
  const on = c => c === color ? "on" : "";
  return `<span class="dot red ${on("RED")}"></span>` +
         `<span class="dot yellow ${on("YELLOW")}"></span>` +
         `<span class="dot green ${on("GREEN")}"></span>`;
}
async function loadData() {
  try {
    const [statusRes, latestRes, histRes] = await Promise.all([
      fetch("/api/status"), fetch("/api/latest"), fetch("/api/history?limit=8")
    ]);
    const status = await statusRes.json();
    const latest = await latestRes.json();
    const history = await histRes.json();

    // Live lights + counts
    const counts = latest.counts || {};
    const lights = (status && status.lights) || {};
    for (const d of DIRS) {
      const lane = document.getElementById("lane-" + d);
      lane.querySelector(".lights").innerHTML = lightsHtml(lights[d] || "RED");
      lane.querySelector(".count").textContent =
        (counts[d.toLowerCase()] !== undefined ? counts[d.toLowerCase()] : "-");
    }
    document.getElementById("status").innerHTML =
      status && status.active_direction
        ? `<span class="green-text"><b>${status.active_direction} ${status.active_color}</b></span>` +
          ` &middot; updated ${status.timestamp || ""}`
        : "No live state yet - run <code>python main.py</code> first.";

    // Latest decision
    document.getElementById("latest").innerHTML = latest.error
      ? latest.error
      : `<p>Time: ${latest.timestamp}</p>` +
        `<p>North: ${latest.north_count} &middot; East: ${latest.east_count} ` +
        `&middot; South: ${latest.south_count} &middot; West: ${latest.west_count}</p>` +
        `<p class="green-text">Green signal: <b>${latest.selected_direction}</b> ` +
        `for ${latest.green_time} seconds</p>`;

    // History table
    if (history.error || !history.rows || history.rows.length === 0) {
      document.getElementById("history").innerHTML =
        history.error || "No data yet.";
    } else {
      let html = "<table><tr><th>Time</th><th>N</th><th>E</th><th>S</th><th>W</th>" +
                 "<th>Green</th><th>Secs</th></tr>";
      for (const r of history.rows.slice().reverse()) {
        html += `<tr><td>${r.timestamp}</td><td>${r.north_count}</td>` +
                `<td>${r.east_count}</td><td>${r.south_count}</td>` +
                `<td>${r.west_count}</td><td>${r.selected_direction}</td>` +
                `<td>${r.green_time}</td></tr>`;
      }
      document.getElementById("history").innerHTML = html + "</table>";
    }
  } catch (e) {
    document.getElementById("status").textContent = "Failed to load data: " + e;
  }
}
setInterval(loadData, 2000);
loadData();
</script>
</body>
</html>
"""

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.route("/")
def home():
    """Dashboard page."""
    return render_template_string(HTML)


@app.route("/api/status")
def api_status():
    """Live light state (from traffic_state.json, else latest CSV row)."""
    state = read_live_state()
    if state:
        return jsonify(state)
    row = latest_row()
    if not row:
        return jsonify({"error": "No data yet - run main.py first"}), 404
    direction = row["selected_direction"]
    lights = {d: ("GREEN" if d == direction else "RED") for d in
              ["NORTH", "EAST", "SOUTH", "WEST"]}
    return jsonify({
        "timestamp": row["timestamp"],
        "active_direction": direction,
        "active_color": "GREEN",
        "lights": lights,
        "source": "traffic_log.csv (no live state file)",
    })


@app.route("/api/latest")
def api_latest():
    """Latest CSV row, with a nested counts dict for the page JS."""
    row = latest_row()
    if not row:
        return jsonify({"error": "No log file found - run main.py first"}), 404
    row = dict(row)
    row["counts"] = {
        "north": int(row["north_count"]),
        "east": int(row["east_count"]),
        "south": int(row["south_count"]),
        "west": int(row["west_count"]),
    }
    return jsonify(row)


@app.route("/api/history")
def api_history():
    """Recent log rows, newest last. ``?limit=N`` (default 50)."""
    try:
        limit = int(request.args.get("limit", 50))
    except ValueError:
        limit = 50
    rows = read_log_rows(limit=max(1, min(limit, 500)))
    if not rows:
        return jsonify({"error": "No log file found - run main.py first"}), 404
    return jsonify({"rows": rows, "count": len(rows)})


if __name__ == "__main__":
    print(f"[DASHBOARD] Log file: {LOG_FILE}")
    print("[DASHBOARD] Open http://localhost:5000  (LAN: http://<pi-ip>:5000)")
    app.run(host="0.0.0.0", port=5000)
