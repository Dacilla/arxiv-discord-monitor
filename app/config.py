import os
import logging
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


def _env(key: str, default: str = "") -> str:
    return os.getenv(key, default)


def _env_bool(key: str, default: bool = False) -> bool:
    val = os.getenv(key, str(default).lower()).lower()
    return val in ("true", "1", "yes")


def _env_int(key: str, default: int = 0) -> int:
    try:
        return int(os.getenv(key, str(default)))
    except (TypeError, ValueError):
        return default


DATABASE_PATH: str = _env("DATABASE_PATH", "./data/arxiv-monitor.sqlite3")
DISCORD_WEBHOOK_URL: str = _env("DISCORD_WEBHOOK_URL", "")
CHECK_INTERVAL_HOURS: int = _env_int("CHECK_INTERVAL_HOURS", 24)
AUTHOR_FEED_URL: str = _env("AUTHOR_FEED_URL", "")
AUTHOR_QUERY: str = _env("AUTHOR_QUERY", "")
FILTER_MATH_ONLY: bool = _env_bool("FILTER_MATH_ONLY", True)
NOTIFY_ON_NEW_VERSIONS: bool = _env_bool("NOTIFY_ON_NEW_VERSIONS", False)
LOG_LEVEL: str = _env("LOG_LEVEL", "INFO")

BASE_DIR: Path = Path(__file__).resolve().parent.parent
DATA_DIR: Path = BASE_DIR / "data"


def resolve_db_path() -> str:
    path = Path(DATABASE_PATH)
    if not path.is_absolute():
        path = BASE_DIR / path
    path.parent.mkdir(parents=True, exist_ok=True)
    return str(path)


def setup_logging() -> None:
    logging.basicConfig(
        level=getattr(logging, LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
