# News Application – Django Capstone Project

## Overview
Django news application with custom user roles (Reader, Editor, Journalist),
publishers, articles, newsletters, subscriptions, email approval
notifications, and a DRF REST API with token authentication.

## Prerequisites
- Python 3.10+
- Docker Desktop (for container run)
- MariaDB or MySQL (or use `USE_SQLITE=1` for local testing)

## Environment Variables
Create a `.env` file in the project root:

    SECRET_KEY=your-secret-key
    DEBUG=False
    USE_SQLITE=0
    DB_NAME=news_db
    DB_USER=news_user
    DB_PASSWORD=your_password
    DB_HOST=localhost
    DB_PORT=3306
    INTERNAL_API_BASE_URL=http://127.0.0.1:8000

- Set `USE_SQLITE=1` for local development with SQLite.
- Leave `USE_SQLITE=0` or unset to use MySQL/MariaDB.
- **Do not commit `.env`** — it is excluded by `.gitignore`.

## Database Setup (MySQL/MariaDB)
1. Install and start MariaDB/MySQL.
2. Create database and user:

    CREATE DATABASE news_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
    CREATE USER 'news_user'@'localhost' IDENTIFIED BY 'your_password';
    GRANT ALL PRIVILEGES ON news_db.* TO 'news_user'@'localhost';
    FLUSH PRIVILEGES;

3. Update `.env` with the same credentials.

## Run with virtual environment
1. Create and activate virtual environment:

    python -m venv venv
    venv\Scripts\activate

2. Install dependencies:

    pip install -r requirements.txt

3. Apply migrations:

    python manage.py makemigrations news
    python manage.py migrate

4. Create a superuser:

    python manage.py createsuperuser

5. Create an Editor account (required for article approval):
   Option A — Django Admin:
   - Run `python manage.py runserver`
   - Visit `http://127.0.0.1:8000/admin/`
   - Log in as superuser
   - Authentication and Authorization → Users → Add user
   - Set Role to Editor, save, set password
   - Add the user to the Editor group (Authentication → Groups)

   Option B — Django shell:

    python manage.py shell
    from news.models import CustomUser, ROLE_EDITOR
    u = CustomUser.objects.create_user(
        username="editor1",
        email="e@example.com",
        password="StrongPass123!",
        role=ROLE_EDITOR,
    )
    u.save()

6. Collect static files (needed when DEBUG=False):

    python manage.py collectstatic --noinput

7. Run the development server:

    python manage.py runserver

## Run with Docker
1. Build the image:

    docker build -t news-app-consolidation .

2. Run the container:

    docker run -p 8000:8000 news-app-consolidation

The container uses SQLite automatically (`USE_SQLITE=1` is set in the Dockerfile),
so no external database is required. Visit:

- `http://127.0.0.1:8000/` for the web UI
- `http://127.0.0.1:8000/admin/` for Django admin (CSS/JS served by WhiteNoise)

## API Endpoints
| Method | Endpoint | Description |
|---|---|---|
| POST | /api/register/ | Register Reader or Journalist |
| POST | /api/login/ | Obtain DRF token |
| POST | /api/logout/ | Delete token |
| GET | /api/articles/ | List approved articles |
| GET | /api/articles/subscribed/ | Reader-subscribed articles |
| GET | /api/articles/<id>/ | Single article |
| POST | /api/articles/ | Create article (Journalist) |
| PUT/PATCH | /api/articles/<id>/ | Update article (owner/editor) |
| DELETE | /api/articles/<id>/ | Delete article (owner/editor) |
| POST | /api/articles/<id>/approve/ | Approve article (Editor) |
| POST | /api/approved/ | Internal approved-article log |
| GET | /api/newsletters/ | List newsletters |
| POST | /api/newsletters/ | Create newsletter (Journalist/Editor) |
| GET | /api/newsletters/<id>/ | Newsletter detail |
| PUT/PATCH/DELETE | /api/newsletters/<id>/ | Modify newsletter (owner/editor) |
| GET | /api/publishers/ | List publishers |
| GET | /api/users/ | List users |

## Testing and Linting
    python manage.py test
    black . --exclude "(venv|migrations|__pycache__)"
    flake8 .
