# Campus Lost and Found

A web app where students post lost and found items. It suggests likely matches, and lets owners claim an item without contact details being public.

![Lost and found items](docs/browse.png)

*Screenshots use sample data.*

## Features

- Post a lost or found item with its category, colour, place and date
- Search and filter open items
- See likely matches for your own item, best match first
- Claim a found item by answering the finder's secret question
- The finder reads the answers and accepts one claim
- Phone numbers are shared only after a claim is accepted

![Likely matches for a lost bottle](docs/matches.png)

## How matching works

The category must be the same, and the item can't be found before it was lost. Then points are added:

| Detail | Points |
|---|---|
| Same category | 40 |
| Same colour | 25 |
| Same place | 20 |
| Found within 7 days of being lost | 15 |

Items with 55 points or more are shown as likely matches.

## Tech stack

Python, Flask, MySQL, HTML, CSS, pytest, GitHub Actions

## Run it locally

You need Python 3.10 or newer and a running MySQL server.

1. Install the packages:

   ```bash
   python -m venv venv
   venv\Scripts\activate          # Mac or Linux: source venv/bin/activate
   pip install -r requirements.txt
   ```

2. Copy `.env.example` to `.env` and add your MySQL user name and password.

3. Create the tables and start the app:

   ```bash
   flask --app run init-db
   python run.py
   ```

4. Open http://localhost:5000.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests use a separate database, `lost_and_found_test`.

## How it is organised

| File | What it does |
|---|---|
| `lostfound/matching.py` | Match score and the category, colour and place lists |
| `lostfound/schema.sql` | The three tables: users, items and claims |
| `lostfound/db.py` | Connects to MySQL and runs queries |
| `lostfound/forms.py` | Checks form input |
| `lostfound/auth.py` | Registration, login and logout |
| `lostfound/items.py` | Posting, matching and claiming items |

## Limitations

- Email addresses are not verified yet, even when `EMAIL_DOMAIN` is set.
- There are no photos, notifications, password reset or limit on login attempts yet.
