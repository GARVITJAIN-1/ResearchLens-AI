"""CLI script generating UNREVIEWED benchmark candidate questions from ingested DB papers."""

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

from evaluation.datasets.candidate_generator import generate_candidate_questions_from_db
from evaluation.datasets.manager import BenchmarkDatasetManager


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate UNREVIEWED candidate benchmark questions from actual ingested papers."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "evaluation" / "datasets" / "candidates_unreviewed.json",
        help="Destination JSON path for candidate questions.",
    )
    parser.add_argument(
        "--dataset-name",
        type=str,
        default="researchlens-benchmark-candidates",
        help="Dataset name metadata.",
    )
    parser.add_argument(
        "--db-url",
        type=str,
        default=None,
        help="Optional SQLAlchemy database URL override.",
    )
    args = parser.parse_args()

    db_url = args.db_url or get_settings().DATABASE_URL
    assert db_url is not None
    engine = build_engine(db_url)
    SessionFactory = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    try:
        with SessionFactory() as db:
            dataset = generate_candidate_questions_from_db(db, dataset_name=args.dataset_name)
    finally:
        engine.dispose()

    manager = BenchmarkDatasetManager()
    manager.save(dataset, args.output)
    coverage = manager.coverage_report(dataset)
    print(json.dumps(coverage.model_dump(mode="json"), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
