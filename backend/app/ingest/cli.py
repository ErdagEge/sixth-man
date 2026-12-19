"""`uv run ingest`: refresh NBA data from the command line."""

import argparse
import logging
import sys

from app.config import settings
from app.db import init_db
from app.ingest.jobs import run_nba_ingest


def main() -> None:
    parser = argparse.ArgumentParser(description="Refresh NBA stats into the local database.")
    parser.add_argument(
        "--season",
        default=settings.current_season,
        help=f'NBA season like "2026-27" (default: {settings.current_season})',
    )
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    init_db()
    print(f"Refreshing NBA data for {args.season} from stats.nba.com...")
    run = run_nba_ingest(args.season)
    if run.status == "success":
        print(
            f"Done: {run.players_count} players, {run.game_logs_count} game logs, "
            f"games through {run.data_through}."
        )
        if run.message:
            print(run.message)
    else:
        print(f"FAILED: {run.message}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
