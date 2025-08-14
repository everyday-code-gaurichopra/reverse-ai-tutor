
from flask import Flask, render_template, request, jsonify, g, redirect, url_for, session, flash
import sqlite3, os, re
from datetime import datetime
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "data.db")

app = Flask(__name__)
app.secret_key = "dev-secret-key-change-me"

# ---------------------- DB ----------------------
def get_db():
    db = getattr(g, '_db', None)
    if db is None:
        db = g._db = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_db(error):
    db = getattr(g, '_db', None)
    if db is not None:
        db.close()

def init_db():
    db = get_db()
    db.executescript('''
    CREATE TABLE IF NOT EXISTS session(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        topic TEXT NOT NULL,
        score INTEGER DEFAULT 0,
        created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS concept(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        topic TEXT,
        name TEXT
    );
    CREATE TABLE IF NOT EXISTS relationship(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        topic TEXT,
        source TEXT,
        target TEXT,
        relation TEXT
    );
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        email TEXT UNIQUE,
        password_hash TEXT,
        security_question TEXT,
        security_answer_hash TEXT
    );
    ''')
    db.commit()

with app.app_context():
    init_db()

# ------------------ helpers ------------------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped

# simple AI helpers
def extract_concepts(text):
    tokens = re.findall(r"[A-Za-z][A-Za-z\-]{2,}", text)
    stop = set(["the","and","for","with","that","this","from","into","onto","have","has","are","was","were","but","about","over","under","than","then","also","very","more","less","your","their","them","you"])
    concepts = []
    for t in tokens:
        if t.lower() not in stop and t.capitalize() not in concepts:
            concepts.append(t.capitalize())
        if len(concepts) >= 10:
            break
    return concepts

def propose_relationships(concepts):
    links = []
    for i in range(len(concepts)-1):
        links.append((concepts[i], concepts[i+1], "related_to"))
    return links

def next_question(concepts, seen_count):
    base = [
        "Define the core idea and list 3 key components.",
        "How do two of your concepts connect? Give a concrete example.",
        "What's a common misconception and how would you correct it?",
        "Outline a step-by-step process involving one concept.",
        "Compare your topic to a similar one. Where do learners get confused?",
        "Propose a rubric to assess mastery of one concept.",
        "What are the limitations or failure modes of your approach?",
        "Teach it to a 10-year-old in 3 sentences."
    ]
    if not concepts:
        return base[0]
    idx = min(seen_count, len(base)-1)
    anchor = concepts[seen_count % len(concepts)] if concepts else "it"
    return base[idx].replace("one concept", anchor).replace("your topic", anchor)

def score_answer(answer):
    words = re.findall(r"[A-Za-z]+", answer)
    richness = len(set(w.lower() for w in words))
    score = min(10, richness//6 + len(words)//35)
    if score >= 7:
        fb = "Excellent clarity and depth."
    elif score >= 4:
        fb = "Good start—add examples and specifics."
    else:
        fb = "Too brief—explain with steps, examples, and definitions."
    return score, fb

# ------------------ Routes (pages) ------------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/teach")
@login_required
def teach():
    return render_template("teach.html")

@app.route("/progress")
@login_required
def progress_page():
    return render_template("progress.html")

@app.route("/knowledge-graph")
@login_required
def knowledge_graph():
    return render_template("knowledge_graph.html")

@app.route("/about")
def about():
    return render_template("about.html")

# ------------- Auth pages -------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username","").strip()
        password = request.form.get("password","")
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE username=? OR email=?", (username, username)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            nxt = request.args.get("next") or url_for("teach")
            return redirect(nxt)
        flash("Invalid credentials", "error")
    return render_template("login.html")

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form.get("username","").strip()
        email = request.form.get("email","").strip()
        password = request.form.get("password","")
        question = request.form.get("security_question","").strip()
        answer = request.form.get("security_answer","")
        if not (username and email and password and question and answer):
            flash("All fields are required.", "error")
            return render_template("signup.html")
        db = get_db()
        try:
            db.execute("INSERT INTO users(username,email,password_hash,security_question,security_answer_hash) VALUES(?,?,?,?,?)",
                       (username, email, generate_password_hash(password), question, generate_password_hash(answer)))
            db.commit()
            flash("Account created. Please log in.", "success")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("Username or email already exists.", "error")
    return render_template("signup.html")

@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    db = get_db()
    if request.method == "POST":
        step = request.form.get("step","1")
        if step == "1":
            username = request.form.get("username","").strip()
            user = db.execute("SELECT * FROM users WHERE username=? OR email=?", (username, username)).fetchone()
            if not user:
                flash("User not found.", "error")
                return render_template("forgot_password.html", step=1)
            # show question
            return render_template("forgot_password.html", step=2, username=username, question=user["security_question"])
        elif step == "2":
            username = request.form.get("username","").strip()
            answer = request.form.get("security_answer","")
            new_password = request.form.get("new_password","")
            user = db.execute("SELECT * FROM users WHERE username=? OR email=?", (username, username)).fetchone()
            if not user:
                flash("User not found.", "error")
                return render_template("forgot_password.html", step=1)
            if not check_password_hash(user["security_answer_hash"], answer):
                flash("Incorrect security answer.", "error")
                return render_template("forgot_password.html", step=2, username=username, question=user["security_question"])
            db.execute("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(new_password), user["id"]))
            db.commit()
            flash("Password reset successful. You can log in now.", "success")
            return redirect(url_for("login"))
    return render_template("forgot_password.html", step=1)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

# ------------------ API ------------------
@app.route("/api/start", methods=["POST"])
@login_required
def api_start():
    data = request.get_json() or {}
    topic = data.get("topic", "General")
    db = get_db()
    db.execute("INSERT INTO session(topic, score, created_at) VALUES(?,?,?)",
               (topic, 0, datetime.utcnow().isoformat()))
    db.commit()
    sid = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
    return jsonify({"session_id": sid, "topic": topic})

@app.route("/api/extract", methods=["POST"])
@login_required
def api_extract():
    data = request.get_json() or {}
    text = data.get("text", "")
    topic = data.get("topic", "General")
    concepts = extract_concepts(text)
    db = get_db()
    for c in concepts:
        db.execute("INSERT INTO concept(topic, name) VALUES(?,?)", (topic, c))
    for s,t,r in propose_relationships(concepts):
        db.execute("INSERT INTO relationship(topic, source, target, relation) VALUES(?,?,?,?)",
                   (topic, s, t, r))
    db.commit()
    return jsonify({"concepts": concepts})

@app.route("/api/next-question", methods=["POST"])
@login_required
def api_next_question():
    data = request.get_json() or {}
    topic = data.get("topic", "General")
    seen = int(data.get("seen", 0))
    db = get_db()
    concepts = [row["name"] for row in db.execute("SELECT name FROM concept WHERE topic=?", (topic,)).fetchall()]
    q = next_question(concepts, seen)
    return jsonify({"question": q})

@app.route("/api/answer", methods=["POST"])
@login_required
def api_answer():
    data = request.get_json() or {}
    session_id = int(data.get("session_id", 0))
    answer = data.get("answer", "")
    db = get_db()
    row = db.execute("SELECT * FROM session WHERE id=?", (session_id,)).fetchone()
    if not row:
        return jsonify({"error": "Session not found"}), 404
    delta, fb = score_answer(answer)
    new_score = row["score"] + delta
    db.execute("UPDATE session SET score=? WHERE id=?", (new_score, session_id))
    db.commit()
    return jsonify({"new_score": new_score, "feedback": fb})

@app.route("/api/progress")
@login_required
def api_progress():
    db = get_db()
    rows = db.execute("SELECT topic, score, created_at FROM session ORDER BY created_at ASC").fetchall()
    return jsonify([dict(r) for r in rows])

@app.route("/api/graph")
@login_required
def api_graph():
    topic = request.args.get("topic", "General")
    db = get_db()
    nodes = sorted({r["name"] for r in db.execute("SELECT name FROM concept WHERE topic=?", (topic,)).fetchall()})
    links = [{"source": r["source"], "target": r["target"], "value": 1}
             for r in db.execute("SELECT source, target FROM relationship WHERE topic=?", (topic,)).fetchall()]
    return jsonify({"nodes": [{"id": n, "group": 1} for n in nodes], "links": links})

@app.route('/api/topics', methods=['GET'])
def api_topics():
    db = get_db()
    rows = db.execute("SELECT DISTINCT topic FROM session ORDER BY created_at ASC").fetchall()
    topics = [r['topic'] for r in rows if r['topic']]
    # also include any topics from concept table not present in session
    extra = db.execute("SELECT DISTINCT topic FROM concept WHERE topic NOT IN (SELECT DISTINCT topic FROM session)").fetchall()
    for r in extra:
        if r['topic'] and r['topic'] not in topics:
            topics.append(r['topic'])
    return jsonify({'topics': topics})

@app.route('/api/history/all', methods=['GET'])
def api_history_all():
    db = get_db()
    # We'll compile a chronological history from sessions and concepts/relationships for context
    sessions = db.execute("SELECT id, topic, score, created_at FROM session ORDER BY created_at ASC").fetchall()
    history = []
    for s in sessions:
        sid = s['id']
        # fetch concepts added in that topic (best-effort)
        concepts = [r['name'] for r in db.execute("SELECT name FROM concept WHERE topic=?", (s['topic'],)).fetchall()]
        history.append({
            'session_id': sid,
            'topic': s['topic'],
            'score': s['score'],
            'created_at': s['created_at'],
            'concepts': concepts
        })
    return jsonify({'history': history})

if __name__ == "__main__":
    app.run(debug=True)
