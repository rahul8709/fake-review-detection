from flask import Flask, render_template, request, redirect, url_for, session
import joblib
import sqlite3

app = Flask(__name__)
app.secret_key = "secret123"

model = joblib.load("model/fake_review_model.pkl")

# Database Setup
def init_db():
    conn = sqlite3.connect("reviews.db")
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE,
        password TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS reviews(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        review TEXT,
        rating INTEGER,
        prediction TEXT,
        confidence REAL,
        suspicious TEXT
    )
    """)

    conn.commit()
    conn.close()

init_db()

# Register
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("reviews.db")
        cur = conn.cursor()

        try:
            cur.execute("INSERT INTO users(username,password) VALUES(?,?)",
                        (username,password))
            conn.commit()
            conn.close()
            return redirect("/login")
        except:
            conn.close()
            return "Username already exists"

    return render_template("register.html")

# Login
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        conn = sqlite3.connect("reviews.db")
        cur = conn.cursor()

        cur.execute("SELECT * FROM users WHERE username=? AND password=?",
                    (username,password))

        user = cur.fetchone()
        conn.close()

        if user:
            session["user"] = username
            return redirect("/")
        else:
            return "Invalid Login"

    return render_template("login.html")

# Logout
@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/login")

# Home
@app.route("/")
def home():
    if "user" not in session:
        return redirect("/login")

    conn = sqlite3.connect("reviews.db")
    cur = conn.cursor()

    cur.execute("SELECT * FROM reviews ORDER BY id DESC")
    history = cur.fetchall()

    cur.execute("SELECT COUNT(*) FROM reviews")
    total = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM reviews WHERE prediction='fake'")
    fake_count = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM reviews WHERE prediction='real'")
    real_count = cur.fetchone()[0]

    conn.close()

    return render_template(
        "index.html",
        history=history,
        total=total,
        fake_count=fake_count,
        real_count=real_count,
        user=session["user"]
    )

# Predict
@app.route("/predict", methods=["POST"])
def predict():
    if "user" not in session:
        return redirect("/login")

    review = request.form["review"]
    rating = int(request.form["rating"])

    prediction = model.predict([review])[0]
    probability = model.predict_proba([review])[0]
    confidence = round(max(probability)*100,2)

    suspicious = "No"

    if rating >= 4 and "bad" in review.lower():
        suspicious = "Yes"

    color = "green"
    if prediction == "fake":
        color = "red"

    conn = sqlite3.connect("reviews.db")
    cur = conn.cursor()

    cur.execute("""
    INSERT INTO reviews(review,rating,prediction,confidence,suspicious)
    VALUES(?,?,?,?,?)
    """,(review,rating,prediction,confidence,suspicious))

    conn.commit()

    cur.execute("SELECT * FROM reviews ORDER BY id DESC")
    history = cur.fetchall()

    cur.execute("SELECT COUNT(*) FROM reviews")
    total = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM reviews WHERE prediction='fake'")
    fake_count = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM reviews WHERE prediction='real'")
    real_count = cur.fetchone()[0]

    conn.close()

    return render_template(
        "index.html",
        prediction=prediction,
        confidence=confidence,
        suspicious=suspicious,
        color=color,
        history=history,
        total=total,
        fake_count=fake_count,
        real_count=real_count,
        user=session["user"]
    )

@app.route("/admin")
def admin():

    conn = sqlite3.connect("reviews.db")
    cur = conn.cursor()

    cur.execute("SELECT id, username FROM users")
    users = cur.fetchall()

    cur.execute("SELECT * FROM reviews ORDER BY id DESC")
    reviews = cur.fetchall()

    conn.close()

    return render_template(
        "admin.html",
        users=users,
        reviews=reviews
    )
if __name__ == "__main__":
    app.run(debug=True)