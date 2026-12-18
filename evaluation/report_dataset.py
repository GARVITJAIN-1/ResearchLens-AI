"""CLI script printing coverage and manual review status for a benchmark dataset."""

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from evaluation.datasets.manager import BenchmarkDatasetManager


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Print benchmark dataset coverage and manual review status."
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=REPO_ROOT / "evaluation" / "datasets" / "sample_benchmark.json",
        help="Path to benchmark dataset JSON file.",
    )
    args = parser.parse_args()

    manager = BenchmarkDatasetManager()
    dataset = manager.load(args.dataset)
    coverage = manager.coverage_report(dataset)
    print(json.dumps(coverage.model_dump(mode="json"), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
