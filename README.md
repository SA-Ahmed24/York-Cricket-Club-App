<div align="center">

# 🏏 York Cricket Club: Team Management App

**A full-stack Django web app that runs a real amateur cricket club: player sign-ups, captain approvals, seasons, fixtures, availability deadlines and squad selection.**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.1-092E20?logo=django&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?logo=css3&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)

<a href="https://github.com/SA-Ahmed24/York-Cricket-Club-App/releases/download/v1.0/York-Cricket-Club-Demo.mp4">
  <img src="docs/images/demo-thumbnail.jpg" alt="Watch the York Cricket Club app demo" width="760">
</a>

<sub>▶ Click to watch the full 10:50 walkthrough · <a href="https://github.com/SA-Ahmed24/York-Cricket-Club-App/releases/tag/v1.0">all demo files (incl. full-quality original)</a></sub>

</div>

---

## Why I built it

Organizing a club team over group chats doesn't scale. Every week the captain chases players for availability, tracks who has played how many games, and picks a squad by hand. This app replaces that with one place where **players mark availability** and **captains manage the season**, with deadlines that lock availability so squads can be finalized.

## Features

### 👤 For players: *The Dugout*
- Self-registration with playing role (batsman, fast bowler, all-rounder, wicket-keeper, spin…)
- Personal dashboard showing the current season, games played and upcoming fixtures
- One-click **available / not available** for each fixture, until the month's deadline passes
- Past-season history with appearances per season

### 🧢 For captains: *Captain's Dashboard*
- **Approval workflow**: new sign-ups start inactive until the captain activates them
- **Player management**: search, activate, deactivate or remove players, with live counts (total / active / pending)
- **Season management**: start a season, end it, and keep per-season player stats
- **Fixture management**: add matches (opponent, date, time, venue), grouped by month
- **Monthly availability deadlines**: set a cut-off date/time per month, see its status (approaching / passed), and optionally **lock** the month
- **Squad selection**: for each fixture, see unavailable / available / selected players side by side and build the squad

## Screenshots

<table>
  <tr>
    <td><img src="docs/images/captains-dashboard.jpg" alt="Captain's dashboard"><p align="center"><b>Captain's dashboard</b>: seasons & fixtures by month</p></td>
    <td><img src="docs/images/squad-selection.jpg" alt="Squad selection"><p align="center"><b>Squad selection</b>: unavailable · available · selected</p></td>
  </tr>
  <tr>
    <td><img src="docs/images/availability-deadline.jpg" alt="Availability deadline"><p align="center"><b>Monthly availability deadline</b> with optional lock</p></td>
    <td><img src="docs/images/player-dugout.jpg" alt="Player dugout"><p align="center"><b>Player dugout</b>: season stats & upcoming fixtures</p></td>
  </tr>
  <tr>
    <td colspan="2" align="center"><img src="docs/images/register.jpg" alt="Player registration" width="70%"><p align="center"><b>Player registration</b></p></td>
  </tr>
</table>

## Architecture

```mermaid
erDiagram
    USER ||--|| PLAYER : "has profile"
    PLAYERROLE ||--o{ PLAYER : "assigned to"
    SEASON ||--o{ FIXTURE : contains
    SEASON ||--o{ PLAYERSEASONSTATS : tracks
    PLAYER ||--o{ PLAYERSEASONSTATS : "games played"
    PLAYER ||--o{ PLAYERAVAILABILITY : marks
    FIXTURE ||--o{ PLAYERAVAILABILITY : "for"
    FIXTURE ||--o| SQUADSELECTION : "squad (JSON list of players)"
    SEASON ||--o{ MONTHDEADLINE : "monthly availability cut-offs"
    USER ||--o{ MONTHDEADLINE : "set by captain"
```

- **Django 5.1** with server-rendered templates, plus **JSON endpoints** called from vanilla JS for snappy, no-reload updates (activation toggles, availability, squad saves, deadlines)
- Domain logic lives in models: season lifecycle, per-season stats, deadline status (`is_deadline_passed`) and month locking
- Config through environment variables (`python-dotenv`), with a `.env.example` provided

## Run it locally

```bash
git clone https://github.com/SA-Ahmed24/York-Cricket-Club-App.git
cd York-Cricket-Club-App
python3 -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                # set SECRET_KEY, DEBUG, ALLOWED_HOSTS
python manage.py migrate
python manage.py createsuperuser                    # captain / admin account
python manage.py runserver
```

| URL | What's there |
|---|---|
| `http://127.0.0.1:8000/signup/` | Player registration |
| `http://127.0.0.1:8000/dugout/` | Player dashboard |
| `http://127.0.0.1:8000/captains-panel/` | Captain's dashboard |
| `http://127.0.0.1:8000/admin/` | Django admin |

<details>
<summary><b>Project structure</b></summary>

```
York-Cricket-Club-App/
├── cric/                    # Main app: models, views, forms, URLs, templates
│   ├── templates/cric/      # captains_panel, dugout, login, player_signup
│   └── templatetags/        # custom template filters
├── cricketApp/              # Project settings & root URLs
├── static/                  # CSS, JS, images
├── templates/               # Shared layout & navbar
├── docs/images/             # README media
└── requirements.txt
```

</details>

## Roadmap

- Email/SMS reminders before availability deadlines
- Match results & batting/bowling stats per player
- Deploy with PostgreSQL

## Author

**Syed Abdullah Ahmed** · [GitHub @SA-Ahmed24](https://github.com/SA-Ahmed24)
