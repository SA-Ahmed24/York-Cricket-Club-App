# York Cricket Club Management System

A Django-based web application for managing cricket club operations, including player management, fixture scheduling, squad selection, and player availability tracking.

## Features

- **Player Management**: Player registration, activation/deactivation, and role management
- **Season Management**: Create and manage cricket seasons with start/end dates
- **Fixture Management**: Schedule matches with dates, times, and locations
- **Squad Selection**: Captains can select squads for upcoming fixtures
- **Player Availability**: Players can mark their availability for fixtures
- **Monthly Deadlines**: Set deadlines for availability submissions by month
- **Player Statistics**: Track games played per season for each player
- **User Authentication**: Secure login/logout system with role-based access

## Tech Stack

- **Backend**: Django 5.1
- **Database**: SQLite (default, can be configured for PostgreSQL/MySQL)
- **Frontend**: HTML, CSS, JavaScript
- **Python**: 3.12+

## Prerequisites

- Python 3.12 or higher
- pip (Python package manager)
- Virtual environment (recommended)

## Installation

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd cricketApp
   ```

2. **Create a virtual environment**
   ```bash
   python3 -m venv venv
   ```

3. **Activate the virtual environment**
   ```bash
   # On macOS/Linux:
   source venv/bin/activate
   
   # On Windows:
   venv\Scripts\activate
   ```

4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

5. **Set up environment variables**
   
   Create a `.env` file in the project root directory:
   ```bash
   cp .env.example .env
   ```
   
   Edit `.env` and add your configuration:
   ```env
   SECRET_KEY=your-secret-key-here
   DEBUG=True
   ALLOWED_HOSTS=localhost,127.0.0.1
   ```
   
   **Important**: Generate a new SECRET_KEY for production. You can generate one using:
   ```python
   from django.core.management.utils import get_random_secret_key
   print(get_random_secret_key())
   ```

6. **Run migrations**
   ```bash
   python manage.py migrate
   ```

7. **Create a superuser (optional, for admin access)**
   ```bash
   python manage.py createsuperuser
   ```

8. **Run the development server**
   ```bash
   python manage.py runserver
   ```

9. **Access the application**
   - Main application: http://127.0.0.1:8000/
   - Admin panel: http://127.0.0.1:8000/admin/

## Project Structure

```
cricketApp/
├── cric/                    # Main application
│   ├── models.py           # Database models
│   ├── views.py            # View functions
│   ├── urls.py             # URL routing
│   ├── forms.py            # Form definitions
│   ├── admin.py            # Admin configuration
│   └── templates/          # HTML templates
├── cricketApp/             # Project settings
│   ├── settings.py         # Django settings
│   ├── urls.py             # Root URL configuration
│   └── wsgi.py             # WSGI configuration
├── static/                 # Static files (CSS, JS, images)
├── templates/              # Global templates
├── db.sqlite3              # SQLite database (not in git)
├── manage.py              # Django management script
└── requirements.txt       # Python dependencies
```

## Key Models

- **Player**: Stores player information and links to User accounts
- **PlayerRole**: Defines player roles (e.g., Batsman, Bowler, All-rounder)
- **Season**: Represents a cricket season with start/end dates
- **Fixture**: Match information with date, time, and location
- **PlayerAvailability**: Tracks player availability for fixtures
- **SquadSelection**: Stores selected squad for each fixture
- **PlayerSeasonStats**: Tracks player statistics per season
- **MonthDeadline**: Manages monthly deadlines for availability submissions

## Main URLs

- `/signup/` - Player registration
- `/login/` - User login
- `/logout/` - User logout
- `/profile/` - User profile
- `/captains-panel/` - Captain's management panel
- `/dugout/` - Player dugout view
- `/add-fixture/` - Add new fixture
- `/squad-selection/<fixture_id>/` - Squad selection for fixture

## Development

### Running Migrations

When models change, create and apply migrations:
```bash
python manage.py makemigrations
python manage.py migrate
```

### Collecting Static Files

For production, collect static files:
```bash
python manage.py collectstatic
```

### Creating a Superuser

To access the Django admin panel:
```bash
python manage.py createsuperuser
```

## Security Notes

- **Never commit** the `.env` file to version control
- Use a strong `SECRET_KEY` in production
- Set `DEBUG=False` in production
- Configure `ALLOWED_HOSTS` properly for production
- Use a production-ready database (PostgreSQL recommended) for production deployments

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is for York Cricket Club internal use.

## Support

For issues or questions, please contact the development team or create an issue in the repository.
