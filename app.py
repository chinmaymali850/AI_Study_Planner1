from flask import Flask, render_template, request, redirect, session
import sqlite3

import matplotlib
matplotlib.use('Agg')

import matplotlib.pyplot as plt
from datetime import datetime, date
app = Flask(__name__)
app.secret_key = "studyplanner123"


# ==========================
# DATABASE
# ==========================

def init_db():

    conn = sqlite3.connect("studyplanner.db")
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        email TEXT UNIQUE,
        password TEXT,
        streak INTEGER DEFAULT 0,
        last_login TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS plans(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        subject TEXT,
        difficulty TEXT,
        hours REAL,
        created_date TEXT
    )
    """)

    conn.commit()
    conn.close()


init_db()


# ==========================
# SIGNUP
# ==========================

@app.route('/signup', methods=['GET', 'POST'])
def signup():

    if request.method == 'POST':

        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        conn = sqlite3.connect("studyplanner.db")
        cur = conn.cursor()

        try:

            cur.execute(
                """
                INSERT INTO users(
                username,
                email,
                password
                )
                VALUES(?,?,?)
                """,
                (
                    username,
                    email,
                    password
                )
            )

            conn.commit()

            return redirect('/login')

        except:

            return "Email already exists"

        finally:

            conn.close()

    return render_template('signup.html')


# ==========================
# LOGIN
# ==========================

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        conn = sqlite3.connect("studyplanner.db")
        conn.row_factory = sqlite3.Row

        cur = conn.cursor()

        cur.execute(
            """
            SELECT *
            FROM users
            WHERE email=?
            AND password=?
            """,
            (
                email,
                password
            )
        )

        user = cur.fetchone()

        conn.close()

        if user:

            session['user_id'] = user['id']
            session['username'] = user['username']

            today = str(date.today())

            conn = sqlite3.connect(
                "studyplanner.db"
            )

            cur = conn.cursor()

            if user['last_login'] != today:

                streak = user['streak'] + 1

                cur.execute(
                    """
                    UPDATE users
                    SET streak=?,
                    last_login=?
                    WHERE id=?
                    """,
                    (
                        streak,
                        today,
                        user['id']
                    )
                )

                conn.commit()

            conn.close()

            return redirect('/')

        return "Invalid Login"

    return render_template('login.html')


# ==========================
# LOGOUT
# ==========================

@app.route('/logout')
def logout():

    session.clear()

    return redirect('/login')


# ==========================
# THEME
# ==========================

@app.route('/theme')
def theme():

    current = session.get(
        'theme',
        'dark'
    )

    if current == 'dark':
        session['theme'] = 'light'
    else:
        session['theme'] = 'dark'

    return redirect('/')


# ==========================
# HOME
# ==========================

@app.route('/', methods=['GET', 'POST'])
def index():

    if 'user_id' not in session:
        return redirect('/login')

    timetable = None
    progress = 0
    days_left = None
    exam = None

    conn = sqlite3.connect(
        "studyplanner.db"
    )

    conn.row_factory = sqlite3.Row

    cur = conn.cursor()

    cur.execute(
        """
        SELECT *
        FROM users
        WHERE id=?
        """,
        (
            session['user_id'],
        )
    )

    user = cur.fetchone()

    conn.close()

    if request.method == 'POST':
        exam = request.form.get("exam_date")

    if exam:
        exam_date = datetime.strptime(exam, "%Y-%m-%d")
        today = datetime.today()

        days_left = (exam_date - today).days

        if days_left < 0:
            days_left = 0

        daily_hours = int(
            request.form.get(
                'hours',
                6
            )
        )

        subjects = []

        for i in range(1, 6):

            subject = request.form.get(
                f"sub{i}"
            )

            difficulty = request.form.get(
                f"diff{i}",
                "Medium"
            )

            if subject:

                if difficulty == "Hard":

                    hours = round(
                        daily_hours * 0.25,
                        1
                    )

                elif difficulty == "Easy":

                    hours = round(
                        daily_hours * 0.15,
                        1
                    )

                else:

                    hours = round(
                        daily_hours * 0.20,
                        1
                    )

                subjects.append({

                    "subject": subject,
                    "difficulty": difficulty,
                    "hours": hours

                })

                conn2 = sqlite3.connect(
                    "studyplanner.db"
                )

                cur2 = conn2.cursor()

                cur2.execute(
                    """
                    INSERT INTO plans(
                    user_id,
                    subject,
                    difficulty,
                    hours,
                    created_date
                    )
                    VALUES(?,?,?,?,?)
                    """,
                    (
                        session['user_id'],
                        subject,
                        difficulty,
                        hours,
                        str(date.today())
                    )
                )

                conn2.commit()
                conn2.close()

        timetable = subjects

        progress = min(
            len(subjects) * 20,
            100
        )

        labels = []
        sizes = []

        for item in subjects:

            labels.append(
                item["subject"]
            )

            sizes.append(
                item["hours"]
            )

        if labels:

            plt.figure(
                figsize=(5, 5)
            )

            plt.pie(
                sizes,
                labels=labels,
                autopct='%1.1f%%'
            )

            plt.title(
                "Study Analysis"
            )

            plt.savefig(
                "static/chart.png"
            )

            plt.close()

    conn3 = sqlite3.connect(
        "studyplanner.db"
    )

    conn3.row_factory = sqlite3.Row

    cur3 = conn3.cursor()

    cur3.execute(
        """
        SELECT *
        FROM plans
        WHERE user_id=?
        ORDER BY id DESC
        LIMIT 10
        """,
        (
            session['user_id'],
        )
    )

    history = cur3.fetchall()

    conn3.close()

    return render_template(
        'index.html',
        timetable=timetable,
        progress=progress,
        user=user,
        history=history,
        days_left=days_left
    )
if __name__ == '__main__':
    app.run(debug=True)