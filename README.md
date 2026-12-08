# Track Your Set (TYS)

**Track Your Set. Never lose motion again.**

An income and expense tracker for independent creatives (streamers, content creators,
musicians, writers). Log what you earn and spend, see your real profit, stash for taxes,
and track a monthly goal. CPS 4420 Final Project.

## Features
1. Add income and expense entries
2. Edit and delete entries
3. Monthly summary (income, expenses, net profit)
4. Browse any month (last 12 months always available) and filter by category
5. "Set aside for taxes" estimate (about 25% of net profit) with plain-language explanations
6. Income and expenses grouped into two clear lists
7. Monthly goal progress bar and biggest earner
8. "Self-employed 101" page that explains terms like net profit and quarterly taxes
9. Phone-friendly layout with a floating Add button
10. Export all entries to CSV

## Tech
Python, Flask, SQLite (data saves to a local `tys.db` file), HTML/CSS (Jinja templates).

## How to run
1. Install Python 3.9 or newer.
2. In a terminal, go to this folder:
   ```
   cd tys-app
   ```
3. (Optional but recommended) make a virtual environment:
   ```
   python -m venv venv
   source venv/bin/activate        # Windows: venv\Scripts\activate
   ```
4. Install the requirement:
   ```
   pip install -r requirements.txt
   ```
5. (Optional) add sample data:
   ```
   python seed.py
   ```
6. Start the app:
   ```
   python app.py
   ```
7. Open http://127.0.0.1:5000 in your browser.

## Credits
- Flask (https://flask.palletsprojects.com/), BSD license
- Fonts: Cormorant Garamond and DM Sans via Google Fonts
- AI assistance: Claude (Anthropic) helped write and explain the code. See the final report.
