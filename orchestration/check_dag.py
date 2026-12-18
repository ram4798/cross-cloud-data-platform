"""Validate DAG structure and operational settings."""

from pathlib import Path
from runpy import run_path

path = Path(__file__).resolve().parent / "dags" / "cross_cloud_pipeline.py"

dag = run_path(str(path))["pipeline"]

expected = [
    "validate_sources",
    "extract_sources",
    "upload_gcs",
    "load_bronze",
    "build_reference_warehouse",
    "build_dbt",
    "quality_gate",
]

assert dag.dag_id == "cross_cloud_local"
assert set(dag.task_ids) == set(expected)
assert dag.catchup is False
assert dag.max_active_runs == 1

for current, following in zip(expected, expected[1:]):
    task = dag.get_task(current)
    assert task.downstream_task_ids == {following}

for task in dag.tasks:
    assert task.retries == 2

assert not dag.get_task("quality_gate").downstream_task_ids

print("[PASS] All seven required tasks exist")
print("[PASS] Task dependencies validated")
print("[PASS] Retry configuration validated")
print("[PASS] Concurrent execution safeguards validated")
print("[PASS] DAG structure validation complete")
