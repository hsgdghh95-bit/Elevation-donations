
# app.py — The Elevation Church Donations (Phase 1: Email-based)
# Single-file Flask app (no login), USD currency, open-amount giving,
# many causes, real-time totals, data saved to SQLite.
#
# How to run locally:
#   pip install flask==3.0.0 waitress==3.0.0
#   python app.py
#
# Deploy (Render/Railway/VPS):
#   Use: waitress-serve --port=$PORT app:app

from flask import Flask, request, redirect, jsonify, render_template_string, url_for
import sqlite3, os, datetime

APP_TITLE = "The Elevation Church Headquarters"
CHURCH_EMAIL = "theelevationchurch12@gmail.com"
DB_PATH = os.environ.get("DB_PATH", "donations.db")

# --- Causes (add or edit freely) ---
CAUSES = [
    {"key":"tithes_offerings","name":"Tithes & Offerings","summary":"Give freely as you are led. Your giving supports the church’s mission, outreach, and operations.","goal_usd":None},
    {"key":"thanksgiving","name":"Thanksgiving","summary":"Grateful giving in response to God’s goodness—supporting ministry and benevolence.","goal_usd":None},
    {"key":"first_fruit","name":"First Fruit","summary":"Honour the Lord with the first of your increase—supporting the work of the house.","goal_usd":None},
    {"key":"gaza_relief","name":"Gaza Humanitarian Relief","summary":"Provide urgent aid to civilians affected by conflict: medical care, food, water, and temporary shelter. Funds support trusted relief partners serving the most vulnerable.","goal_usd":50000},
    {"key":"orphans_widows","name":"Orphans & Widows Support","summary":"Food assistance, clothing, school materials, and counseling for vulnerable children and widows.","goal_usd":20000},
    {"key":"education_support","name":"Education Support for Children","summary":"Scholarships, books, uniforms, and school fees for underprivileged kids.","goal_usd":15000},
    {"key":"medical_aid","name":"Medical Aid Fund","summary":"Emergency treatments, essential medicines, and clinic support for families in crisis.","goal_usd":25000},
    {"key":"disaster_relief","name":"Natural Disaster Relief","summary":"Rapid response to floods, earthquakes, fires, and storms with clean water, hygiene kits, shelter materials, and basic supplies.","goal_usd":30000},
    {"key":"refugee_support","name":"Refugee & Displaced Families","summary":"Support for families uprooted by conflict—food parcels, temporary housing, counseling, and resettlement help.","goal_usd":30000},
    {"key":"church_development","name":"Church Development & Missions","summary":"Facility improvements, equipment, and mission outreach to strengthen the church’s service to the community.","goal_usd":40000},
    {"key":"community_projects","name":"Community Development Projects","summary":"Wells, sanitation, food drives, and small infrastructure that uplift communities in need.","goal_usd":35000},
    {"key":"other_cause","name":"Other / Specify a Cause","summary":"Give to a special need not listed above. Use the notes box to tell us the purpose.","goal_usd":None}
]

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS donations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            donor_name TEXT,
            donor_email TEXT,
            cause_key TEXT,
            cause_name TEXT,
            amount_usd REAL,
            note TEXT,
            created_at TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

app = Flask(__name__)

# ---------------- Templates (inline) ----------------
BASE_HTML = """
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{{ title }}</title>
  <style>
    :root{--brand:#8b5cf6;--bg:#0b1220;--card:#101a2f;--text:#e7ecf3;--muted:#9fb0cc;--ok:#1fa971;}
    *{box-sizing:border-box} body{margin:0;background:var(--bg);color:var(--text);font-family:system-ui,-apple-system,Segoe UI,Roboto,Inter,Arial,sans-serif}
    a{color:var(--brand);text-decoration:none} a:hover{text-decoration:underline}
    header{position:sticky;top:0;background:#0b1220e6;backdrop-filter:saturate(1.2) blur(8px);border-bottom:1px solid #1b2847}
    .wrap{max-width:1050px;margin:0 auto;padding:18px}
    .row{display:grid;gap:18px}
    .hero{padding:36px 0}
    h1{margin:0 0 6px 0;font-size:28px}
    .muted{color:var(--muted)}
    .cta{display:inline-flex;align-items:center;gap:8px;background:var(--brand);color:#fff;padding:10px 16px;border-radius:12px;font-weight:600;border:0}
    .cta:hover{opacity:.92;cursor:pointer}
    .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}
    .card{background:var(--card);border:1px solid #1b2847;border-radius:16px;padding:16px}
    .card h3{margin:0 0 6px 0}
    .pill{display:inline-block;padding:5px 10px;border-radius:999px;border:1px solid #2a3c69;color:#c8d6f0;font-size:12px}
    .footer{color:#8da3c7;border-top:1px solid #1b2847;margin-top:28px;padding:18px 0;font-size:13px}
    input,textarea,select{width:100%;padding:10px;border-radius:12px;border:1px solid #2a3c69;background:#0e1730;color:#e7ecf3}
    label{font-size:14px;color:#c8d6f0}
    .btn{display:inline-block;background:var(--ok);color:#042a19;padding:10px 16px;border-radius:12px;border:0;font-weight:700}
    .btn:hover{opacity:.95;cursor:pointer}
    .split{display:grid;grid-template-columns:1.3fr .7fr;gap:18px}
    @media (max-width:800px){.split{grid-template-columns:1fr}}
    table{width:100%;border-collapse:collapse} th,td{padding:8px;border-bottom:1px solid #1b2847;text-align:left}
    .tiny{font-size:12px}
    blockquote{margin:0;padding:10px 12px;border-left:3px solid var(--brand);background:#0e1730;border-radius:8px}
    .tag{display:inline-block;font-size:11px;border:1px dashed #334a7a;border-radius:999px;padding:4px 8px;margin-right:6px;color:#bcd0f6}
  </style>
</head>
<body>
<header>
  <div class="wrap row" style="grid-template-columns:auto 1fr auto;align-items:center">
    <div style="display:flex;align-items:center;gap:10px">
      <div style="width:32px;height:32px;border-radius:8px;background:linear-gradient(135deg,var(--brand),#22d3ee)"></div>
      <strong>{{ title }}</strong>
    </div>
    <nav class="muted tiny" style="text-align:center">
      <a href="{{ url_for('home') }}">Home</a> ·
      <a href="{{ url_for('donate') }}">Donate</a> ·
      <a href="{{ url_for('impact') }}">Impact</a> ·
      <a href="{{ url_for('contact') }}">Contact</a>
    </nav>
    <div><a class="pill" href="mailto:{{ church_email }}">Email us</a></div>
  </div>
</header>
<main class="wrap">
  {% block content %}{% endblock %}
  <div class="footer">© {{ year }} {{ title }} · Built for giving and impact.</div>
</main>
</body>
</html>
"""

HOME_HTML = """
{% extends "base" %}
{% block content %}
<section class="hero">
  <h1>Giving that elevates lives</h1>
  <p class="muted">“Each of you should give what you have decided in your heart to give, not reluctantly or under compulsion, for God loves a cheerful giver.” — <strong>2 Corinthians 9:7</strong></p>
  <p class="muted">“Give, and it will be given to you… For with the measure you use, it will be measured to you.” — <strong>Luke 6:38</strong></p>
  <p class="muted">“It is more blessed to give than to receive.” — <strong>Acts 20:35</strong></p>
  <p style="margin-top:10px"><a class="cta" href="{{ url_for('donate') }}">Donate now</a></p>
</section>

<div class="card" style="margin-bottom:18px">
  <h3>About The Elevation Church Headquarters</h3>
  <p class="muted">We are committed to spreading the love of Christ, transforming lives, and impacting communities. Through worship, discipleship, outreach, and missions, we help people discover and live out their God‑given purpose. Your generosity fuels practical compassion—feeding families, educating children, bringing relief to the vulnerable, and advancing the Gospel.</p>
  <div class="tiny">
    <span class="tag">Worship</span>
    <span class="tag">Missions</span>
    <span class="tag">Compassion</span>
    <span class="tag">Community</span>
  </div>
</div>

<h2>Featured causes</h2>
<div class="grid">
  {% for c in causes %}
  <div class="card">
    <h3>{{ c.name }}</h3>
    <p class="muted">{{ c.summary }}</p>
    <div class="tiny">Raised: <strong id="raised_{{ c.key }}">$0</strong>{% if c.goal_usd %} of ${{ "{:,.0f}".format(c.goal_usd) }}{% endif %}</div>
    <p style="margin-top:10px"><a class="btn" href="{{ url_for('donate', cause=c.key) }}">Give to {{ c.name }}</a></p>
  </div>
  {% endfor %}
</div>

<script>
async function refreshTotals(){
  try{
    const res = await fetch("{{ url_for('api_totals') }}");
    const data = await res.json();
    for(const k in data){
      const el = document.getElementById("raised_"+k);
      if(el){ el.textContent = "$"+Number(data[k].total_usd).toLocaleString(); }
    }
  }catch(e){ /* ignore */ }
}
refreshTotals();
setInterval(refreshTotals, 10000);
</script>
{% endblock %}
"""

DONATE_HTML = """
{% extends "base" %}
{% block content %}
<h1>Give</h1>
<div class="split">
  <div class="card">
    <form method="post" action="{{ url_for('donate') }}">
      <div class="row" style="grid-template-columns:1fr 1fr">
        <div>
          <label>Your name (optional)</label>
          <input name="donor_name" placeholder="e.g., John A." />
        </div>
        <div>
          <label>Your email (optional)</label>
          <input name="donor_email" type="email" placeholder="you@example.com" />
        </div>
      </div>
      <div style="margin-top:10px">
        <label>Choose a cause</label>
        <select name="cause_key" required>
          {% for c in causes %}
          <option value="{{ c.key }}" {% if active_cause==c.key %}selected{% endif %}>{{ c.name }}</option>
          {% endfor %}
        </select>
      </div>
      <div style="margin-top:10px">
        <label>Amount (USD)</label>
        <input name="amount_usd" type="number" min="1" step="0.01" placeholder="Enter any amount" required />
      </div>
      <div style="margin-top:10px">
        <label>Notes (optional: specify purpose or other details)</label>
        <textarea name="note" rows="3" placeholder="e.g., For food supplies for displaced families"></textarea>
      </div>
      <div style="margin-top:12px;display:flex;gap:10px;align-items:center">
        <button class="btn" type="submit">Record pledge</button>
        <span class="tiny muted">You’ll email us to get payment instructions.</span>
      </div>
    </form>
    {% if saved %}
    <div class="success" style="margin-top:12px">
      Thank you! Your pledge was saved. Please email us now so we can share payment options:
      <div style="margin-top:6px">
        <a class="pill" href="mailto:{{ church_email }}?subject=Donation%20Instructions&body=Hello%2C%0A%0AI%20just%20pledged%20to%20give%20${{ amount_str }}%20for%20{{ cause_name }}.%0APlease%20send%20me%20the%20available%20payment%20options.%0A%0AThank%20you!">Email {{ church_email }}</a>
      </div>
    </div>
    {% endif %}
  </div>
  <div class="card">
    <h3>How giving works (Phase 1)</h3>
    <ol class="tiny" style="line-height:1.6">
      <li>Choose a cause and enter any USD amount.</li>
      <li>Click “Record pledge”. This saves your pledge (for transparency and tracking).</li>
      <li>Click the email button to request payment instructions. Our finance team will reply.</li>
    </ol>
    <div class="warn tiny" style="margin-top:8px">
      Coming soon: automatic crypto payments with instant on‑chain confirmation (BTC &amp; USDT‑TRC20).
    </div>
    <div style="margin-top:10px" class="tiny muted">
      Transparency: totals update in real time as pledges and confirmed gifts are recorded by the team.
    </div>
  </div>
</div>

<h2 style="margin-top:28px">Impact so far</h2>
<table>
  <thead><tr><th>Cause</th><th>Raised (USD)</th>{% for c in causes if c.goal_usd %}<th>Goal</th>{% endfor %}</tr></thead>
  <tbody id="impact_rows">
    {% for c in causes %}
    <tr><td>{{ c.name }}</td><td id="row_{{ c.key }}">$0</td>{% if c.goal_usd %}<td>${{ "{:,.0f}".format(c.goal_usd) }}</td>{% endif %}</tr>
    {% endfor %}
  </tbody>
</table>

<script>
async function refreshImpact(){
  try{
    const res = await fetch("{{ url_for('api_totals') }}");
    const data = await res.json();
    for(const k in data){
      const el = document.getElementById("row_"+k);
      if(el){ el.textContent = "$"+Number(data[k].total_usd).toLocaleString(); }
    }
  }catch(e){ /* ignore */ }
}
refreshImpact();
setInterval(refreshImpact, 10000);
</script>
{% endblock %}
"""

IMPACT_HTML = """
{% extends "base" %}
{% block content %}
<h1>Impact & Transparency</h1>
<p class="muted">Real-time totals by cause. These reflect pledges and confirmed gifts recorded by the team.</p>
<table>
  <thead><tr><th>Cause</th><th>Raised (USD)</th>{% for c in causes if c.goal_usd %}<th>Goal</th>{% endfor %}</tr></thead>
  <tbody id="impact_rows">
    {% for c in causes %}
    <tr><td>{{ c.name }}</td><td id="row_{{ c.key }}">$0</td>{% if c.goal_usd %}<td>${{ "{:,.0f}".format(c.goal_usd) }}</td>{% endif %}</tr>
    {% endfor %}
  </tbody>
</table>

<script>
async function refreshImpact(){
  try{
    const res = await fetch("{{ url_for('api_totals') }}");
    const data = await res.json();
    for(const k in data){
      const el = document.getElementById("row_"+k);
      if(el){ el.textContent = "$"+Number(data[k].total_usd).toLocaleString(); }
    }
  }catch(e){ /* ignore */ }
}
refreshImpact();
setInterval(refreshImpact, 10000);
</script>
{% endblock %}
"""

CONTACT_HTML = """
{% extends "base" %}
{% block content %}
<h1>Contact & Payment Options</h1>
<p>For payment options (bank transfer or crypto), please email us and our finance team will reply with the details:</p>
<p><a class="cta" href="mailto:{{ church_email }}">Email {{ church_email }}</a></p>
<p class="muted tiny">We’ll soon add automatic crypto payments (BTC &amp; USDT‑TRC20) with instant confirmations.</p>
{% endblock %}
"""

def render_page(template, **ctx):
    return render_template_string(template, **{
        "title": APP_TITLE,
        "church_email": CHURCH_EMAIL,
        "year": datetime.datetime.utcnow().year,
        **ctx
    })

def cause_dict():
    return {c["key"]: c for c in CAUSES}

def totals_by_cause():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT cause_key, COALESCE(SUM(amount_usd),0) FROM donations GROUP BY cause_key")
    rows = cur.fetchall()
    conn.close()
    idx = {k: {"total_usd": 0.0} for k in [c["key"] for c in CAUSES]}
    for k, s in rows:
        if k in idx:
            idx[k]["total_usd"] = round(float(s or 0.0), 2)
    return idx

app = Flask(__name__)

@app.get("/")
def home():
    return render_template_string(HOME_HTML, base=BASE_HTML, title=APP_TITLE, church_email=CHURCH_EMAIL, year=datetime.datetime.utcnow().year, causes=CAUSES)

@app.route("/donate", methods=["GET", "POST"])
def donate():
    saved = False
    amount_str = ""
    cause_name = ""
    active_cause = request.args.get("cause", "")

    if request.method == "POST":
        donor_name = request.form.get("donor_name","").strip()
        donor_email = request.form.get("donor_email","").strip()
        cause_key = request.form.get("cause_key","").strip()
        note = request.form.get("note","").strip()
        amount_usd = request.form.get("amount_usd","").strip()

        try:
            amount = round(float(amount_usd), 2)
            if amount <= 0: raise ValueError()
        except:
            amount = None

        cdict = cause_dict()
        if cause_key not in cdict or amount is None:
            return redirect(url_for("donate"))

        cause_name = cdict[cause_key]["name"]
        amount_str = f"{amount:,.2f}"

        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO donations (donor_name, donor_email, cause_key, cause_name, amount_usd, note, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (donor_name or None, donor_email or None, cause_key, cause_name, amount, note or None, datetime.datetime.utcnow().isoformat())
        )
        conn.commit()
        conn.close()
        saved = True
        active_cause = cause_key

    return render_template_string(DONATE_HTML, base=BASE_HTML, title=APP_TITLE, church_email=CHURCH_EMAIL, year=datetime.datetime.utcnow().year, causes=CAUSES, saved=saved, amount_str=amount_str, cause_name=cause_name, active_cause=active_cause)

@app.get("/impact")
def impact():
    return render_template_string(IMPACT_HTML, base=BASE_HTML, title=APP_TITLE, church_email=CHURCH_EMAIL, year=datetime.datetime.utcnow().year, causes=CAUSES)

@app.get("/contact")
def contact():
    return render_template_string(CONTACT_HTML, base=BASE_HTML, title=APP_TITLE, church_email=CHURCH_EMAIL, year=datetime.datetime.utcnow().year)

@app.get("/api/totals")
def api_totals():
    return jsonify(totals_by_cause())

@app.get("/healthz")
def healthz():
    return jsonify({"ok": True})

def init_db_if_needed():
    if not os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        conn.close()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='donations'")
    exists = cur.fetchone()
    conn.close()
    if not exists:
        init_db()

init_db_if_needed()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    try:
        from waitress import serve
        serve(app, host="0.0.0.0", port=port)
    except Exception:
        app.run(host="0.0.0.0", port=port, debug=False)
