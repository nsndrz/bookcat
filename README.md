# bookcat

A home library catalogue for physical books.

bookcat records what is actually on your shelves: the works you own, the specific
editions and copies, who wrote, translated, compiled or edited them, which shelf
each copy sits on, and what you have read. Statistics are derived from the
catalogue, not entered by hand.

## What it models

- **Work** (`Book`) — the abstract piece of writing: title in the original
  language, original language, year written, author's series and volume.
- **Edition** (`Edition`) — the physical embodiment and the owned copy at the
  same time: publisher, publishing series, year, ISBN-10/13, cover type,
  language, pages, price, shelf, reading status.
- **Contributors** — roles on the work (author, compiler, editor) and on the
  edition (translator, editor, illustrator), ordered.
- **Reference data** — languages, shelves, publishers, publishing series and
  author series. Languages and shelves are managed from the Django admin
  without touching code.
- **Statistics** — `/stats/`: holdings, editions by language, by publisher, by
  year of publication and by decade of writing.

The interface is in Russian and localized through Django i18n (`ru`, `en`).
Book titles are stored in the original language, edition titles in the language
of the edition.

## Tech stack

- Python 3.12, Django 5.0–5.1
- PostgreSQL 16 in production, SQLite for development
- gunicorn, whitenoise
- Server-rendered templates and plain CSS, no frontend build step

## Run with Docker Compose

Requirements: Docker with the Compose plugin, git.

```bash
git clone https://github.com/nsndrz/bookcat.git
cd bookcat
cp .env.example .env
```

Generate two secrets and paste them into `.env`:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(50))"  # DJANGO_SECRET_KEY
python3 -c "import secrets; print(secrets.token_urlsafe(32))"  # POSTGRES_PASSWORD
```

Start the stack:

```bash
docker compose up -d --build
```

`entrypoint.sh` applies migrations and collects static files on every start, so
no additional step is required.

Create the admin user:

```bash
docker compose exec web python manage.py createsuperuser
```

The catalogue is served at <http://localhost:8000/>, the admin at
<http://localhost:8000/admin/>.

### Environment variables

| Variable | Default | Purpose |
|---|---|---|
| `POSTGRES_DB` | `bookcat` | database name |
| `POSTGRES_USER` | `bookcat` | database user |
| `POSTGRES_PASSWORD` | — | database password, required |
| `DJANGO_SECRET_KEY` | insecure dev key | must be set in production |
| `DJANGO_DEBUG` | `1` | set to `0` in production |
| `DJANGO_ALLOWED_HOSTS` | `*` | comma-separated host list |
| `DJANGO_DB` | unset | `sqlite` switches to SQLite |
| `POSTGRES_HOST` | `db` | set by `docker-compose.yml` |

`POSTGRES_PASSWORD` is only used when the database volume is created for the
first time. Changing it later has no effect unless the volume is recreated.

Database and user names are also written literally into the `db` healthcheck in
`docker-compose.yml`: values from `env_file` are not available for interpolation
inside the compose file, so if you rename them, update the healthcheck too.

### Stopping and data

```bash
docker compose stop      # keep data
docker compose down      # keep data
docker compose down -v   # remove data as well
```

Data lives in the `pgdata` volume. To back it up:

```bash
docker compose exec -T db pg_dump -U bookcat -d bookcat -Fc > bookcat.dump
```

## Local development

```bash
cd web
python -m venv .venv
source .venv/bin/activate       # Linux, macOS
.venv\Scripts\activate          # Windows PowerShell
pip install -r requirements.txt
```

`config/settings.py` defaults to PostgreSQL at host `db`, which does not resolve
outside Docker. For local work switch to SQLite:

```bash
export DJANGO_DB=sqlite         # Linux, macOS
$env:DJANGO_DB = "sqlite"       # Windows PowerShell
```

Then:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

`collectstatic` is not needed while `DJANGO_DEBUG=1`: static files are served by
the staticfiles app.

## License

GNU General Public License v3.0. See [LICENSE](LICENSE).