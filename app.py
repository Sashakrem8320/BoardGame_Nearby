import os
import sqlite3
from datetime import datetime
from uuid import uuid4

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "board_game.db")
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

app = Flask(__name__)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.secret_key = "board_games_secret"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password TEXT NOT NULL,
            name TEXT NOT NULL,
            contact TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    participant_cols = [row["name"] for row in cur.execute("PRAGMA table_info(participants)").fetchall()]
    if "user_id" not in participant_cols:
        cur.execute("ALTER TABLE participants ADD COLUMN user_id INTEGER NOT NULL DEFAULT 1")
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS participants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            age TEXT NOT NULL,
            city TEXT NOT NULL,
            favorite_games TEXT NOT NULL,
            about TEXT NOT NULL,
            contact TEXT NOT NULL,
            photo TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
        """
    )
    offer_cols = [row["name"] for row in cur.execute("PRAGMA table_info(offers)").fetchall()]
    if "user_id" not in offer_cols:
        cur.execute("ALTER TABLE offers ADD COLUMN user_id INTEGER NOT NULL DEFAULT 1")
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS offers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            game_name TEXT NOT NULL,
            city TEXT NOT NULL,
            players_needed TEXT NOT NULL,
            play_time TEXT NOT NULL,
            details TEXT NOT NULL,
            host_name TEXT NOT NULL,
            host_contact TEXT NOT NULL,
            host_photo TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS responses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            offer_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            responder_name TEXT NOT NULL,
            responder_contact TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (offer_id) REFERENCES offers (id),
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
        """
    )
    response_cols = [row["name"] for row in cur.execute("PRAGMA table_info(responses)").fetchall()]
    if "user_id" not in response_cols:
        cur.execute("ALTER TABLE responses ADD COLUMN user_id INTEGER NOT NULL DEFAULT 1")
    conn.commit()
    conn.close()


def allowed_file(filename):
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def save_photo(file_obj):
    if not file_obj or not file_obj.filename:
        return ""
    if not allowed_file(file_obj.filename):
        return ""
    name = secure_filename(file_obj.filename)
    ext = name.rsplit(".", 1)[1].lower()
    new_name = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid4().hex}.{ext}"
    path = os.path.join(app.config["UPLOAD_FOLDER"], new_name)
    file_obj.save(path)
    return new_name


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return user


def require_auth():
    if not session.get("user_id"):
        flash("Нужно войти в аккаунт.")
        return False
    return True


@app.context_processor
def inject_user():
    return {"current_user": current_user()}


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        name = request.form.get("name", "").strip()
        contact = request.form.get("contact", "").strip()
        if not (username and password and name and contact):
            flash("Заполните все поля.")
            return redirect(url_for("register"))
        conn = get_db()
        exists = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
        if exists:
            conn.close()
            flash("Такой логин уже занят.")
            return redirect(url_for("register"))
        conn.execute(
            "INSERT INTO users (username, password, name, contact, created_at) VALUES (?, ?, ?, ?, ?)",
            (username, password, name, contact, datetime.now().isoformat()),
        )
        conn.commit()
        conn.close()
        flash("Регистрация успешна. Теперь войдите.")
        return redirect(url_for("login"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        conn = get_db()
        user = conn.execute(
            "SELECT * FROM users WHERE username = ? AND password = ?",
            (username, password),
        ).fetchone()
        conn.close()
        if not user:
            flash("Неверный логин или пароль.")
            return redirect(url_for("login"))
        session["user_id"] = user["id"]
        flash("Вы вошли в аккаунт.")
        return redirect(url_for("index"))
    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    flash("Вы вышли из аккаунта.")
    return redirect(url_for("index"))


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/participants")
def participants():
    q = request.args.get("q", "").strip()
    conn = get_db()
    if q:
        rows = conn.execute(
            """
            SELECT * FROM participants
            WHERE city LIKE ? OR favorite_games LIKE ? OR name LIKE ?
            ORDER BY id DESC
            """,
            (f"%{q}%", f"%{q}%", f"%{q}%"),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM participants ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("participants.html", participants=rows, q=q)


@app.route("/participants/new", methods=["GET", "POST"])
def participant_new():
    if not require_auth():
        return redirect(url_for("login"))
    user = current_user()
    if request.method == "POST":
        name = user["name"]
        age = request.form.get("age", "").strip()
        city = request.form.get("city", "").strip()
        favorite_games = request.form.get("favorite_games", "").strip()
        about = request.form.get("about", "").strip()
        contact = user["contact"]
        photo_file = request.files.get("photo")
        photo = save_photo(photo_file)
        if not (name and age and city and favorite_games and about and contact and photo):
            flash("Заполните все поля и загрузите фото.")
            return redirect(url_for("participant_new"))
        conn = get_db()
        conn.execute(
            """
            INSERT INTO participants (user_id, name, age, city, favorite_games, about, contact, photo, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user["id"],
                name,
                age,
                city,
                favorite_games,
                about,
                contact,
                photo,
                datetime.now().isoformat(),
            ),
        )
        conn.commit()
        conn.close()
        flash("Анкета участника создана.")
        return redirect(url_for("participants"))
    return render_template("participant_new.html", user=user)


@app.route("/offers")
def offers():
    q = request.args.get("q", "").strip()
    conn = get_db()
    if q:
        rows = conn.execute(
            """
            SELECT * FROM offers
            WHERE city LIKE ? OR game_name LIKE ? OR title LIKE ?
            ORDER BY id DESC
            """,
            (f"%{q}%", f"%{q}%", f"%{q}%"),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM offers ORDER BY id DESC").fetchall()
    conn.close()
    return render_template("offers.html", offers=rows, q=q)


@app.route("/offers/new", methods=["GET", "POST"])
def offer_new():
    if not require_auth():
        return redirect(url_for("login"))
    user = current_user()
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        game_name = request.form.get("game_name", "").strip()
        city = request.form.get("city", "").strip()
        players_needed = request.form.get("players_needed", "").strip()
        play_time = request.form.get("play_time", "").strip()
        details = request.form.get("details", "").strip()
        host_name = user["name"]
        host_contact = user["contact"]
        photo_file = request.files.get("host_photo")
        host_photo = save_photo(photo_file)
        if not (
            title
            and game_name
            and city
            and players_needed
            and play_time
            and details
            and host_name
            and host_contact
            and host_photo
        ):
            flash("Заполните все поля и загрузите фото.")
            return redirect(url_for("offer_new"))
        conn = get_db()
        conn.execute(
            """
            INSERT INTO offers (user_id, title, game_name, city, players_needed, play_time, details, host_name, host_contact, host_photo, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user["id"],
                title,
                game_name,
                city,
                players_needed,
                play_time,
                details,
                host_name,
                host_contact,
                host_photo,
                datetime.now().isoformat(),
            ),
        )
        conn.commit()
        conn.close()
        flash("Предложение игры создано.")
        return redirect(url_for("offers"))
    return render_template("offer_new.html", user=user)


@app.route("/offers/<int:offer_id>", methods=["GET", "POST"])
def offer_detail(offer_id):
    conn = get_db()
    offer = conn.execute("SELECT * FROM offers WHERE id = ?", (offer_id,)).fetchone()
    if not offer:
        conn.close()
        return "Предложение не найдено", 404

    if request.method == "POST":
        if not require_auth():
            conn.close()
            return redirect(url_for("login"))
        user = current_user()
        responder_name = user["name"]
        responder_contact = user["contact"]
        message = request.form.get("message", "").strip()
        if not (responder_name and responder_contact and message):
            flash("Заполните поля отклика.")
            conn.close()
            return redirect(url_for("offer_detail", offer_id=offer_id))
        conn.execute(
            """
            INSERT INTO responses (offer_id, user_id, responder_name, responder_contact, message, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                offer_id,
                user["id"],
                responder_name,
                responder_contact,
                message,
                datetime.now().isoformat(),
            ),
        )
        conn.commit()
        revealed = session.get("revealed_contacts", [])
        if offer_id not in revealed:
            revealed.append(offer_id)
        session["revealed_contacts"] = revealed
        flash("Отклик отправлен. Контакт организатора открыт.")
        conn.close()
        return redirect(url_for("offer_detail", offer_id=offer_id))

    responses = conn.execute(
        "SELECT * FROM responses WHERE offer_id = ? ORDER BY id DESC", (offer_id,)
    ).fetchall()
    conn.close()
    revealed = session.get("revealed_contacts", [])
    show_contact = offer_id in revealed
    return render_template(
        "offer_detail.html",
        offer=offer,
        responses=responses,
        show_contact=show_contact,
    )


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
