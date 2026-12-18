# Evaluation Workspace

- `datasets/`: Retrieval benchmark schemas, manager, validator, candidate generator, and JSON benchmark datasets (`sample_benchmark.json`).
- `validate_dataset.py`: Verifies benchmark items against schema rules and PostgreSQL `documents` / `document_chunks`.
- `generate_candidates.py`: Generates `UNREVIEWED` candidate items from ingested database papers without fabricating ground-truth answers.
- `report_dataset.py`: Prints dataset coverage and manual review status.
- `experiments/`, `metrics/`, `results/`: Reserved for Phase 4+ retrieval evaluation runs.

See [benchmark_methodology.md](../docs/benchmark_methodology.md) for the full annotation and validation guide.
