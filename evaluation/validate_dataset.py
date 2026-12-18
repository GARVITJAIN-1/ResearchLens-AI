"""CLI script validating a benchmark dataset JSON file against schema and PostgreSQL/SQLite."""

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
for path_entry in (str(REPO_ROOT), str(BACKEND_DIR)):
    if path_entry not in sys.path:
        sys.path.insert(0, path_entry)

from app.core.config import get_settings
from app.database.session import build_engine
from sqlalchemy.orm import sessionmaker

from evaluation.datasets.manager import BenchmarkDatasetManager
from evaluation.datasets.validator import validate_dataset_against_db


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate a ResearchLens AI retrieval benchmark dataset against the database."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=REPO_ROOT / "evaluation" / "datasets" / "sample_benchmark.json",
        help="Path to benchmark dataset JSON file.",
    )
    parser.add_argument(
        "--db-url",
        type=str,
        default=None,
        help="Optional SQLAlchemy database URL override (defaults to Settings.DATABASE_URL).",
    )
    args = parser.parse_args()

    manager = BenchmarkDatasetManager()
    dataset = manager.load(args.dataset)
    coverage = manager.coverage_report(dataset)

    db_url = args.db_url or get_settings().DATABASE_URL
    assert db_url is not None
    engine = build_engine(db_url)
    SessionFactory = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    try:
        with SessionFactory() as db:
            report = validate_dataset_against_db(dataset, db)
    finally:
        engine.dispose()

    output = {
        "validation": report.model_dump(mode="json"),
        "coverage": coverage.model_dump(mode="json"),
    }
    print(json.dumps(output, indent=2))
    return 0 if report.valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
