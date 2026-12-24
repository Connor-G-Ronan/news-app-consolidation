# News Application - Django Capstone Project (Consolidation)

## Overview
Django news application with Reader / Editor / Journalist roles,
publishers, articles, newsletters, subscriptions, email approval
notifications, DRF token API, styled dashboard GUI, Sphinx docs, and
Docker deployment backed by MariaDB.

## Repository branches
- `main` - merged docs and container branches plus latest application code
- `docs` - Sphinx documentation and docstrings
- `container` - Dockerfile and .dockerignore

## Prerequisites
- Python 3.10+
- MariaDB or MySQL (for local virtual-environment run)
- Docker Desktop (for the Docker run - start it before running compose)

## Environment Variables (for the virtual environment run)

1. Copy `.env.example` to `.env`:

   ```bash
   copy .env.example .env
   ```

   macOS/Linux:

   ```bash
   cp .env.example .env
   ```

2. Edit `.env` and set values:

   ```env
   SECRET_KEY=change-me-to-a-long-random-string
   DEBUG=True
   USE_SQLITE=0
   DB_NAME=news_db
   DB_USER=news_user
   DB_PASSWORD=your_password
   DB_HOST=localhost
   DB_PORT=3306
   ALLOWED_HOSTS=localhost,127.0.0.1,testserver
   INTERNAL_API_BASE_URL=http://127.0.0.1:8000
   EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
   DEFAULT_FROM_EMAIL=noreply@newsapp.local
   ```

- Set `USE_SQLITE=1` only for a quick local SQLite test.
- Keep `USE_SQLITE=0` and use MariaDB/MySQL for the database requirement.
- Do not commit `.env` - it is excluded by `.gitignore`.

## Database Setup (MySQL/MariaDB)

1. Enter the MySQL/MariaDB shell:

   ```bash
   mysql -u root -p
   ```

2. Run the SQL:

   ```sql
   CREATE DATABASE news_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'news_user'@'localhost' IDENTIFIED BY 'your_password';
   GRANT ALL PRIVILEGES ON news_db.* TO 'news_user'@'localhost';
   FLUSH PRIVILEGES;
   ```

3. Update `.env` with the same credentials and `USE_SQLITE=0`.

## Run with virtual environment

1. Clone the repository and enter the project folder:

   ```bash
   git clone https://github.com/Connor-G-Ronan/news-app-consolidation.git
   cd news-app-consolidation
   ```

2. Create and activate a virtual environment **inside the project folder**:

   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

   macOS/Linux:

   ```bash
   source .venv/bin/activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Create `.env` from `.env.example` if you have not already done so:

   ```bash
   copy .env.example .env
   ```

5. Apply migrations:

   ```bash
   python manage.py makemigrations news
   python manage.py migrate
   ```

6. Create a superuser (optional - only for `/admin/` maintenance):

   ```bash
   python manage.py createsuperuser
   ```

7. (Optional) Seed demo users, a publisher, and a pending article:

   ```bash
   python seed_local.py
   ```

   This creates `reader1`, `journo1`, `editor1`, `admin` (password
   `StrongPass123!`) and the publisher `Cape Town Times`.

8. Run the development server:

   ```bash
   python manage.py runserver
   ```

9. Open:
   - `http://127.0.0.1:8000/` - web UI dashboard
   - `http://127.0.0.1:8000/admin/` - Django admin

10. If `DEBUG=False`, collect static files:

    ```bash
    python manage.py collectstatic --noinput
    ```

## Creating application users (Reader, Editor, Journalist)

Application users are created through the application functionality, not
through Django Admin. Django Admin is only for superuser maintenance.

### Via the web UI
1. Go to `http://127.0.0.1:8000/register/`.
2. Choose Reader, Editor, or Journalist.
3. Enter username, email, password, and confirm password.
4. Submit - the user is logged in automatically.

### Via the API
```http
POST /api/register/
Content-Type: application/json

{
  "username": "editor1",
  "email": "editor1@example.com",
  "password": "StrongPass123!",
  "role": "Editor"
}
```

## Creating a publisher and assigning editors / journalists

1. Log in as an Editor or superuser.
2. Open **Publishers** in the navigation bar.
3. Click **+ New Publisher** and save the name/description.
4. Click **Manage** on the publisher card.
5. Select the Editors and Journalists to assign and save.

Assigned journalists can select that publisher when creating articles.
Assigned editors can approve articles for that publisher.

## Run with Docker (independent of virtual environment, uses MariaDB)

No virtual environment is needed for this section.

1. Start Docker Desktop and wait until it reports that Docker is running.

2. Clone the repository and enter the project folder:

   ```bash
   git clone https://github.com/Connor-G-Ronan/news-app-consolidation.git
   cd news-app-consolidation
   ```

3. Create the Docker environment file and set your own passwords/secret:

   ```bash
   copy .env.docker.example .env.docker
   ```

   Edit `.env.docker` and replace the placeholder passwords and secret key.
   Do not commit `.env.docker` - it is gitignored.

4. Build and start MariaDB + Django:

   ```bash
   docker compose --env-file .env.docker up --build
   ```

   The compose file starts a MariaDB container and the Django web container.
   The web container runs migrations and `collectstatic` before starting the
   server. The Dockerfile comments explain each build step. This setup uses
   MariaDB (USE_SQLITE=0), not SQLite.

5. Open:
   - `http://localhost:8000/` - web UI
   - `http://localhost:8000/register/` - create application users

6. (Optional) Seed demo data inside the running container:

   ```bash
   docker compose --env-file .env.docker exec web python seed_local.py
   ```

7. (Optional) Create a superuser for admin maintenance:

   ```bash
   docker compose --env-file .env.docker exec web python manage.py createsuperuser
   ```

8. When finished, exit:

   - Press `Ctrl+C` in the terminal running `docker compose up`.
   - Then stop and remove the containers:

     ```bash
     docker compose --env-file .env.docker down
     ```

   - To also remove the MariaDB data volume:

     ```bash
     docker compose --env-file .env.docker down -v
     ```

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/register/` | Register Reader, Editor, or Journalist |
| POST | `/api/login/` | Obtain DRF token |
| POST | `/api/logout/` | Delete token |
| GET | `/api/articles/` | List approved articles (role-aware) |
| GET | `/api/articles/subscribed/` | Reader-subscribed articles |
| GET | `/api/articles/<id>/` | Single article |
| POST | `/api/articles/` | Create article (Journalist) |
| PUT/PATCH | `/api/articles/<id>/` | Update article (owner/editor) |
| DELETE | `/api/articles/<id>/` | Delete article (owner/editor) |
| POST | `/api/articles/<id>/approve/` | Approve article (Editor) |
| POST | `/api/approved/` | Internal approved-article log |
| GET | `/api/newsletters/` | List newsletters |
| POST | `/api/newsletters/` | Create newsletter (Journalist/Editor) |
| GET | `/api/newsletters/<id>/` | Newsletter detail |
| PUT/PATCH/DELETE | `/api/newsletters/<id>/` | Modify newsletter (owner/editor) |
| GET | `/api/publishers/` | List publishers |
| GET | `/api/users/` | List users |

## Testing and Linting

Virtual environment:

```bash
python manage.py test
black . --exclude .venv,migrations
flake8 .
```

Docker (with the compose stack running):

```bash
docker compose --env-file .env.docker exec web python manage.py test
```

## Sphinx Documentation
Built HTML documentation is committed in `docs/` (open
`docs/_build/html/index.html`). The `docs/conf.py` contains the Django
setup block required by the task.