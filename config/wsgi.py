import os
from pathlib import Path
import shutil

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
application = get_wsgi_application()


def _ensure_vercel_sqlite() -> None:
    """Initialize a writable SQLite database in /tmp when running on Vercel without Postgres."""
    if not os.environ.get("VERCEL"):
        return
    from django.conf import settings
    from django.core.management import call_command

    db_conf = settings.DATABASES.get("default", {})
    if db_conf.get("ENGINE") != "django.db.backends.sqlite3":
        return
    db_path = Path(db_conf["NAME"])
    if db_path.exists():
        return
    db_path.parent.mkdir(parents=True, exist_ok=True)
    bundled_db = settings.BASE_DIR / "db.sqlite3"
    if bundled_db.exists():
        shutil.copy2(bundled_db, db_path)
        return
    call_command("migrate", interactive=False, verbosity=0)
    call_command("seed_demo_data", verbosity=0)


_ensure_vercel_sqlite()
