import os
import random
import sqlite3
from datetime import datetime
from uuid import uuid4

from app import DB_PATH, UPLOAD_FOLDER, init_db


def make_photo(name):
    data = (
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\rIDATx\x9cc`\x00\x01"
        b"\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    path = os.path.join(UPLOAD_FOLDER, name)
    with open(path, "wb") as f:
        f.write(data)


def main():
    init_db()
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

    first_names = [
        "Алексей", "Мария", "Илья", "София", "Дмитрий", "Ольга",
        "Максим", "Екатерина", "Никита", "Анна", "Кирилл", "Полина",
    ]
    last_names = [
        "Иванов", "Смирнова", "Петров", "Кузнецова", "Соколов", "Попова",
        "Морозов", "Васильева", "Волков", "Лебедева", "Семёнов", "Фёдорова",
    ]
    cities = ["Москва", "Санкт-Петербург", "Казань", "Екатеринбург", "Новосибирск", "Тверь"]
    games = [
        "Каркассон", "Колонизаторы", "Манчкин", "Ticket to Ride", "Codenames",
        "Ужас Аркхэма", "7 Чудес", "Имаджинариум", "Азул", "Пандемия",
    ]
    places = ["антикафе", "дома", "коворкинг", "клуб настолок", "библиотека"]
    contacts = [
        "@board_wolf", "@dice_master", "@meeple_girl", "@card_fox", "@tabletop_cat",
        "+7-900-111-22-33", "+7-901-222-33-44", "+7-902-333-44-55",
    ]

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    user_ids = []
    for i in range(12):
        full_name = f"{random.choice(first_names)} {random.choice(last_names)}"
        username = f"user_{i+1}_{uuid4().hex[:5]}"
        password = "12345"
        contact = random.choice(contacts)
        cur.execute(
            "INSERT INTO users (username, password, name, contact, created_at) VALUES (?, ?, ?, ?, ?)",
            (username, password, full_name, contact, datetime.now().isoformat()),
        )
        user_id = cur.lastrowid
        user_ids.append(user_id)

        photo = f"user_{user_id}_{uuid4().hex[:6]}.png"
        make_photo(photo)
        favorite = ", ".join(random.sample(games, k=3))
        about = random.choice(
            [
                "Люблю долгие стратегические партии",
                "Предпочитаю быстрые и весёлые игры",
                "Играю каждую неделю, ищу компанию",
                "Обожаю евроигры и кооперативы",
            ]
        )
        cur.execute(
            """
            INSERT INTO participants (user_id, name, age, city, favorite_games, about, contact, photo, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                full_name,
                str(random.randint(16, 42)),
                random.choice(cities),
                favorite,
                about,
                contact,
                photo,
                datetime.now().isoformat(),
            ),
        )

    offer_ids = []
    for _ in range(18):
        user_id = random.choice(user_ids)
        user = cur.execute("SELECT name, contact FROM users WHERE id = ?", (user_id,)).fetchone()
        game = random.choice(games)
        city = random.choice(cities)
        photo = f"offer_{uuid4().hex[:8]}.png"
        make_photo(photo)
        title = f"Ищем игроков в {game}"
        details = (
            f"Собираемся {random.choice(['вечером', 'днём', 'в субботу', 'в воскресенье'])} "
            f"в {random.choice(places)}. Новичков тоже ждём."
        )
        cur.execute(
            """
            INSERT INTO offers (user_id, title, game_name, city, players_needed, play_time, details, host_name, host_contact, host_photo, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                title,
                game,
                city,
                str(random.randint(1, 4)),
                random.choice(["Пт 19:00", "Сб 16:00", "Вс 14:00", "Чт 20:00"]),
                details,
                user["name"],
                user["contact"],
                photo,
                datetime.now().isoformat(),
            ),
        )
        offer_ids.append(cur.lastrowid)

    for _ in range(35):
        offer_id = random.choice(offer_ids)
        user_id = random.choice(user_ids)
        user = cur.execute("SELECT name, contact FROM users WHERE id = ?", (user_id,)).fetchone()
        message = random.choice(
            [
                "Привет! Хочу присоединиться.",
                "Есть опыт в этой игре, буду рад сыграть.",
                "Могу в это время, возьмёте?",
                "Ищу компанию, подхожу по количеству игроков.",
            ]
        )
        cur.execute(
            """
            INSERT INTO responses (offer_id, user_id, responder_name, responder_contact, message, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (offer_id, user_id, user["name"], user["contact"], message, datetime.now().isoformat()),
        )

    conn.commit()
    conn.close()
    print("Готово: добавлены случайные пользователи, анкеты, предложения и отклики.")


if __name__ == "__main__":
    main()
