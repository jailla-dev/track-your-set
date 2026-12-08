"""Optional: fills the app with sample entries so you can see it with data.
Run once:  python seed.py
"""
from datetime import date
import sqlite3
from app import DB_PATH, init_db

init_db()
ym = date.today().strftime("%Y-%m")
rows = [
    ("income", "Brand deals",            850.00, f"{ym}-02", "Skincare brand reel"),
    ("income", "Streaming and tips",     312.50, f"{ym}-03", "Weekend stream tips"),
    ("income", "Show money",             600.00, f"{ym}-05", "Chicago showcase"),
    ("income", "Merch",                  214.00, f"{ym}-06", "Hoodie drop"),
    ("income", "Beats and content sales",180.00, f"{ym}-06", "Beat lease"),
    ("expense","Equipment",              249.99, f"{ym}-01", "Ring light"),
    ("expense","Software",                54.99, f"{ym}-03", "Editing app"),
    ("expense","Content and photoshoots",150.00, f"{ym}-04", "Photographer"),
    ("expense","Promo and ads",           75.00, f"{ym}-05", "IG promo"),
    ("expense","Studio time",            120.00, f"{ym}-06", "Recording session"),
]
db = sqlite3.connect(DB_PATH)
db.execute("DELETE FROM entries")
db.executemany("INSERT INTO entries (type, category, amount, date, note) VALUES (?,?,?,?,?)", rows)
db.commit()
db.close()
print("Sample entries added. Run: python app.py")
