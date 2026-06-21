from flask import Flask, request
import sqlite3

app = Flask(__name__)
DB = "fifa.db"

STYLE = """
<style>
  * { box-sizing: border-box; }
  body {
    background: #0F2818;
    color: #F4F4ED;
    font-family: 'Trebuchet MS', 'Segoe UI', sans-serif;
    max-width: 480px;
    margin: 0 auto;
    padding: 2rem 1.25rem 4rem;
  }
  h2 {
    text-align: center;
    letter-spacing: 0.02em;
    margin-bottom: 0.3rem;
  }
  .stake {
    text-align: center;
    font-size: 2.6rem;
    font-weight: 800;
    color: #D4A53D;
    margin: 0.5rem 0 0.1rem;
  }
  .stake-label, .hint {
    text-align: center;
    color: #9FBBA5;
    font-size: 0.82rem;
    margin-bottom: 1.4rem;
  }
  table {
    width: 100%;
    border-collapse: separate;
    border-spacing: 0 8px;
  }
  td {
    background: #15301F;
    padding: 0.7rem 0.8rem;
    font-size: 0.92rem;
  }
  tr td:first-child { border-radius: 10px 0 0 10px; font-weight: 600; }
  tr td:last-child { border-radius: 0 10px 10px 0; text-align: right; font-weight: 700; }
  th {
    text-align: left;
    font-size: 0.72rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #7A9B7E;
    padding: 0 0.8rem 4px;
  }
  th:last-child { text-align: right; }
  [contenteditable="true"] {
    outline: none;
    border-radius: 6px;
    padding: 2px 4px;
    cursor: text;
  }
  [contenteditable="true"]:focus { background: rgba(212,165,61,0.18); }
  [contenteditable="true"]:empty::before { content: "—"; color: #41594A; }
  a {
    display: block;
    text-align: center;
    color: #D4A53D;
    text-decoration: none;
    font-weight: 600;
    margin-top: 1.6rem;
    font-size: 0.9rem;
  }
  a:hover { text-decoration: underline; }
  form {
    background: #15301F;
    border-radius: 12px;
    padding: 1.5rem;
    margin-top: 1rem;
  }
  label {
    display: block;
    font-size: 0.78rem;
    color: #9FBBA5;
    margin-bottom: 0.5rem;
  }
  input[type="text"] {
    width: 100%;
    background: #0F2818;
    border: 1px solid #284A33;
    border-radius: 8px;
    color: #F4F4ED;
    padding: 0.65rem 0.8rem;
    font-size: 1rem;
    margin-bottom: 1rem;
  }
  input[type="text"]:focus { outline: none; border-color: #D4A53D; }
  input[type="submit"] {
    width: 100%;
    background: #D4A53D;
    color: #0F2818;
    border: none;
    border-radius: 8px;
    padding: 0.75rem;
    font-weight: 700;
    font-size: 0.95rem;
    cursor: pointer;
  }
  input[type="submit"]:hover { opacity: 0.9; }
  .status {
    text-align: center;
    color: #D4A53D;
    font-size: 0.85rem;
    height: 1.2rem;
    margin-top: 0.6rem;
  }
  .warn { color: #E8847A; }
</style>
"""

# ── database setup ───────────────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row   # lets us access columns by name
    return conn

def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS players (
            name TEXT PRIMARY KEY,
            bet TEXT,
            amount REAL DEFAULT 0
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS game (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            c_ties INTEGER DEFAULT 0
        )
    """)
    conn.execute("INSERT OR IGNORE INTO game (id, c_ties) VALUES (1, 0)")
    conn.commit()
    conn.close()

def start():
    names = ['saanvi', 'sanjay', 'seema', 'anuja', 'vishal', 'manya', 'vidhan', 'raina',
             'netanya', 'divya', 'nitesh', 'dev', 'komal', 'kenny', 'kaira', 'rhea',
             'nikhil', 'carmen', 'rishne', 'yash']
    conn = get_db()
    for name in names:
        conn.execute("INSERT OR IGNORE INTO players (name, bet, amount) VALUES (?, NULL, 0)", (name,))
    conn.commit()
    conn.close()

# ── your logic, rewritten to read/write the database instead of the dict ──

def place_bet(name: str, bet: str):
    conn = get_db()
    player = conn.execute("SELECT * FROM players WHERE name = ?", (name,)).fetchone()
    if not player:
        conn.close()
        return "Player not found!"
    conn.execute("UPDATE players SET bet = ? WHERE name = ?", (bet, name))
    conn.commit()
    conn.close()
    return "Bet placed!"

def update_amount(team):
    conn = get_db()
    c_ties = conn.execute("SELECT c_ties FROM game WHERE id = 1").fetchone()["c_ties"]

    if team != "tie":
        all_players = conn.execute("SELECT * FROM players").fetchall()
        winners = [p["name"] for p in all_players if p["bet"] == team]
        losers  = [p["name"] for p in all_players if p["bet"] != team]

        if not winners:
            conn.execute("UPDATE game SET c_ties = c_ties + 1 WHERE id = 1")
            conn.execute("UPDATE players SET bet = NULL")  # clear bets even when nobody wins
            conn.commit()
            conn.close()
            return "No winners — rolls over!"

        stake = 10 + (c_ties * 10)
        pot = (len(losers) * stake) / len(winners)

        for name in winners:
            conn.execute("UPDATE players SET amount = amount + ? WHERE name = ?", (pot, name))
        for name in losers:
            conn.execute("UPDATE players SET amount = amount - ? WHERE name = ?", (stake, name))

        conn.execute("UPDATE game SET c_ties = 0 WHERE id = 1")
        conn.execute("UPDATE players SET bet = NULL")  # clear bets for next round
        conn.commit()
        conn.close()
        return f"{team.title()} won! Each winner got +{pot:.1f} pts"
    else:
        conn.execute("UPDATE game SET c_ties = c_ties + 1 WHERE id = 1")
        conn.execute("UPDATE players SET bet = NULL")
        conn.commit()
        new_c_ties = conn.execute("SELECT c_ties FROM game WHERE id = 1").fetchone()["c_ties"]
        next_stake = 10 + (new_c_ties * 10)
        conn.close()
        return f"Tie! Rolls over. Next stake: {next_stake} pts"

def view_score(name):
    conn = get_db()
    player = conn.execute("SELECT * FROM players WHERE name = ?", (name,)).fetchone()
    conn.close()
    if not player:
        return "Player not found!"
    return str(player["amount"])

def set_amount(name, amount):
    conn = get_db()
    player = conn.execute("SELECT * FROM players WHERE name = ?", (name,)).fetchone()
    if not player:
        conn.close()
        return "Player not found!"
    conn.execute("UPDATE players SET amount = ? WHERE name = ?", (amount, name))
    conn.commit()
    conn.close()
    return "Points updated!"

init_db()
start()

# ── Flask routes — identical to before ──────────────────────────────────

@app.route("/")
def home():
    conn = get_db()
    all_players = conn.execute("SELECT * FROM players ORDER BY amount DESC").fetchall()
    game = conn.execute("SELECT * FROM game WHERE id = 1").fetchone()
    conn.close()

    stake = 10 + (game["c_ties"] * 10)
    rows = ""
    for p in all_players:
        bet_display = p["bet"] if p["bet"] else ""
        rows += f"""
        <tr>
          <td>⚽ {p['name'].title()}</td>
          <td contenteditable="true" class="editable-bet" data-name="{p['name']}">{bet_display}</td>
          <td>{p['amount']:.1f}</td>
        </tr>"""

    tie_note = f'<p class="hint warn">🔁 {game["c_ties"]} tie(s) rolled over — stake doubled up</p>' if game["c_ties"] > 0 else ""

    return f"""
    {STYLE}
    <h2>🏆 FIFA Pool</h2>
    <div class="stake">{stake} pts</div>
    <p class="stake-label">riding on today's result</p>
    {tie_note}
    <p class="hint">Tap a bet cell to edit · Enter to save</p>
    <table>
      <tr><th>Player</th><th>Bet</th><th>Pts</th></tr>
      {rows}
    </table>
    <p class="status" id="save-status"></p>
    <a href="/result">Enter today's result →</a>

    <script>
    function saveBet(cell) {{
      const name = cell.dataset.name;
      const value = cell.innerText.trim();

      fetch('/update_bet', {{
        method: 'POST',
        headers: {{'Content-Type': 'application/json'}},
        body: JSON.stringify({{name: name, value: value}})
      }})
      .then(res => res.json())
      .then(data => {{
        const status = document.getElementById('save-status');
        status.textContent = data.message;
        setTimeout(() => status.textContent = '', 1500);
      }});
    }}

    document.querySelectorAll('.editable-bet').forEach(cell => {{
      cell.addEventListener('blur', () => saveBet(cell));
      cell.addEventListener('keydown', (e) => {{
        if (e.key === 'Enter') {{
          e.preventDefault();
          cell.blur();
        }}
      }});
    }});
    </script>
    """

@app.route("/setup", methods=["GET"])
def setup():
    conn = get_db()
    all_players = conn.execute("SELECT * FROM players ORDER BY name ASC").fetchall()
    conn.close()

    rows = ""
    for p in all_players:
        rows += f"""
        <tr>
          <td> {p['name'].title()}</td>
          <td contenteditable="true" class="editable-amount" data-name="{p['name']}">{p['amount']:.1f}</td>
        </tr>"""

    return f"""
    {STYLE}
    <h2>⚙️ Season Setup</h2>
    <p class="hint warn">One-time only — set each player's starting points before the season begins</p>
    <table>
      <tr><th>Player</th><th>Starting pts</th></tr>
      {rows}
    </table>
    <p class="status" id="save-status"></p>
    <a href="/">← Back to leaderboard</a>

    <script>
    function saveAmount(cell) {{
      const name = cell.dataset.name;
      const value = cell.innerText.trim();

      fetch('/update_amount_setup', {{
        method: 'POST',
        headers: {{'Content-Type': 'application/json'}},
        body: JSON.stringify({{name: name, value: value}})
      }})
      .then(res => res.json())
      .then(data => {{
        const status = document.getElementById('save-status');
        status.textContent = data.message;
        setTimeout(() => status.textContent = '', 1500);
      }});
    }}

    document.querySelectorAll('.editable-amount').forEach(cell => {{
      cell.addEventListener('blur', () => saveAmount(cell));
      cell.addEventListener('keydown', (e) => {{
        if (e.key === 'Enter') {{
          e.preventDefault();
          cell.blur();
        }}
      }});
    }});
    </script>
    """

@app.route("/update_bet", methods=["POST"])
def update_bet():
    data = request.get_json()
    name = data["name"].strip().lower()
    value = data["value"].strip().lower()
    msg = place_bet(name, value if value else None)
    return {"message": msg}

@app.route("/update_amount_setup", methods=["POST"])
def update_amount_setup():
    data = request.get_json()
    name = data["name"].strip().lower()
    value = data["value"].strip().lower()
    try:
        amount = float(value)
    except ValueError:
        return {"message": "Invalid number!"}
    msg = set_amount(name, amount)
    return {"message": msg}

@app.route("/result", methods=["GET", "POST"])
def result():
    if request.method == "POST":
        team = request.form["team"].strip().lower()
        msg = update_amount(team)
        return f"""
        {STYLE}
        <h2>📋 Result Submitted</h2>
        <p class="stake" style="font-size:1.6rem;">{msg}</p>
        <a href="/">← Back to leaderboard</a>
        """
    return f"""
    {STYLE}
    <h2>🏁 Enter Result</h2>
    <p class="hint">Who won today's match?</p>
    <form method="POST">
      <label>Winning team (or type "tie")</label>
      <input type="text" name="team" placeholder="e.g. Brazil" autocomplete="off" required />
      <input type="submit" value="Submit Result" />
    </form>
    <a href="/">← Back to leaderboard</a>
    """

@app.route("/view/<name>")
def view(name):
    score = view_score(name.strip().lower())
    return f"""
    {STYLE}
    <h2>👤 {name.title()}</h2>
    <div class="stake" style="font-size:2.2rem;">{score} pts</div>
    <a href="/">← Back to leaderboard</a>
    """

if __name__ == "__main__":
    app.run(debug=True, port=8080)
