# CivicConnect

A Django platform where universities, industry partners, NGOs, and public bodies can post societal challenges and collaborate on solutions.

## Included MVP

- Challenge catalogue with category filtering
- University/industry/NGO/government partner records
- Role-aware dashboards for students, university coordinators, organisation partners, and administrators
- Challenge discovery across healthcare, education, environment, agriculture, smart cities, and transportation
- Solution submissions with document upload, GitHub, prototype/demo links, and a delivery-stage tracker
- Collaboration teams, member roles, task boards, and project discussion rooms
- Challenge comments, mentor feedback, mentor requests, leaderboards, badges, and university rankings
- Impact metrics for challenges, projects, proposals, teams, and implemented solutions
- Django admin for managing all data
- SQLite database for local development and PostgreSQL configuration support
- Reproducible synthetic demo dataset (10 challenges, 12 solution proposals, 7 partners)

## Run locally

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/`. Log in at `/admin/` to create an account and manage data.

## Load demonstration data

The included local SQL database is already seeded. To recreate or update the synthetic data at any time:

```bash
python manage.py seed_demo_data
```

All synthetic accounts use the password `CivicConnect2026!`. Useful accounts are `demo_admin` (administrator), `dev_student` (student dashboard), `maya_research` (student dashboard), and `leena_partner` (organisation dashboard). This credential is only for local development—replace it before deploying.

## PostgreSQL

First run [sql/create_postgresql_database.sql](sql/create_postgresql_database.sql) as a database administrator, with a changed password. Then set `DB_ENGINE=postgres`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and optionally `POSTGRES_PORT`, before calling `python manage.py migrate`.
