import os
from pathlib import Path

from dotenv import load_dotenv

# Load ../.env in local development if present; real environment variables win.
_ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=_ENV_PATH, override=False)

REQUIRED_PG_VARS = ("PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD")
MAX_NOTE_LENGTH = 500
MAX_NOTES_LIST = 100


def get_db_settings() -> dict[str, str | int]:
    """Read PostgreSQL connection settings exclusively from PG* env vars."""
    missing = [name for name in REQUIRED_PG_VARS if not os.environ.get(name)]
    if missing:
        raise RuntimeError(f"Missing required DB environment variables: {', '.join(missing)}")

    try:
        port = int(os.environ["PGPORT"])
    except ValueError as exc:
        raise RuntimeError("PGPORT must be an integer") from exc

    if not (1 <= port <= 65535):
        raise RuntimeError("PGPORT must be between 1 and 65535")

    return {
        "host": os.environ["PGHOST"],
        "port": port,
        "dbname": os.environ["PGDATABASE"],
        "user": os.environ["PGUSER"],
        "password": os.environ["PGPASSWORD"],
    }
