"""
Automated loader that scans for new business-date folders and runs load_data.py.

Usage:
    python auto_loader.py --location 90984 \
        --root "/path/to/Analytics Dashboard Data" \
        --host 127.0.0.1 --port 5432 --dbname postgres \
        --user postgres --password "gkf$B338338"

Designed for cron execution; it only triggers load_data.py for dates that
haven't been logged in meta.etl_run_log yet.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Set

try:
    import psycopg  # type: ignore[attr-defined]

    IS_PSYCOPG3 = True
except ImportError:  # pragma: no cover - fallback
    import psycopg2 as psycopg  # type: ignore

    IS_PSYCOPG3 = False


REPO_ROOT = Path(__file__).resolve().parent


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Detect new POS exports and load them into PostgreSQL.")
    parser.add_argument("--root", default=str(REPO_ROOT), help="Root folder containing location subdirectories.")
    parser.add_argument("--location", required=True, help="Location folder name (e.g., 90984).")
    parser.add_argument("--load-script", default=str(REPO_ROOT / "load_data.py"), help="Path to load_data.py.")
    parser.add_argument("--host", default=os.getenv("PGHOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("PGPORT", "5432")))
    parser.add_argument("--dbname", default=os.getenv("PGDATABASE", "postgres"))
    parser.add_argument("--user", default=os.getenv("PGUSER", "postgres"))
    parser.add_argument("--password", default=os.getenv("PGPASSWORD"))
    parser.add_argument("--dsn", default=os.getenv("DATABASE_URL"), help="Full PostgreSQL DSN.")
    parser.add_argument(
        "--max-dates",
        type=int,
        default=10,
        help="Limit how many missing dates to process per run (useful for cron).",
    )
    return parser.parse_args()


def get_connection(args: argparse.Namespace):
    if args.dsn:
        conn = psycopg.connect(args.dsn)
    else:
        conn = psycopg.connect(
            host=args.host,
            port=args.port,
            dbname=args.dbname,
            user=args.user,
            password=args.password,
        )
    if IS_PSYCOPG3:
        conn.autocommit = True
    else:
        conn.autocommit = True
    return conn


def list_business_dates(location_dir: Path) -> List[str]:
    dates: List[str] = []
    for path in location_dir.iterdir():
        if path.is_dir() and path.name.isdigit() and len(path.name) == 8:
            dates.append(path.name)
    return sorted(dates)


def fetch_loaded_dates(conn, location: str) -> Set[str]:
    like_pattern = f"%/{location}/%"
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT TO_CHAR(business_date, 'YYYYMMDD')
            FROM meta.etl_run_log
            WHERE source_folder LIKE %s
            """,
            (like_pattern,),
        )
        rows = cur.fetchall()
    return {row[0] for row in rows}


def run_loader_for_dates(
    args: argparse.Namespace,
    dates: Sequence[str],
) -> None:
    executable = sys.executable
    for business_date in dates:
        cmd = [
            executable,
            args.load_script,
            "--root",
            args.root,
            "--location",
            args.location,
            "--date",
            business_date,
        ]
        if args.dsn:
            cmd.extend(["--dsn", args.dsn])
        else:
            cmd.extend(
                [
                    "--host",
                    args.host,
                    "--port",
                    str(args.port),
                    "--dbname",
                    args.dbname,
                    "--user",
                    args.user,
                ]
            )
            if args.password:
                cmd.extend(["--password", args.password])

        print(f"[auto_loader] Loading {args.location} for {business_date}")
        completed = subprocess.run(cmd, check=False)
        if completed.returncode != 0:
            print(f"[auto_loader] ERROR loading {business_date} (exit {completed.returncode})", file=sys.stderr)
            break


def main() -> None:
    args = parse_args()
    location_dir = Path(args.root) / args.location
    if not location_dir.exists():
        raise SystemExit(f"Location directory not found: {location_dir}")

    conn = get_connection(args)
    try:
        available_dates = list_business_dates(location_dir)
        if not available_dates:
            print("[auto_loader] No business dates found.")
            return

        loaded_dates = fetch_loaded_dates(conn, args.location)
        pending_dates = [d for d in available_dates if d not in loaded_dates]
        if not pending_dates:
            print("[auto_loader] No new folders to load.")
            return

        if args.max_dates and len(pending_dates) > args.max_dates:
            pending_dates = pending_dates[: args.max_dates]

        run_loader_for_dates(args, pending_dates)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
