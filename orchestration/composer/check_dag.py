"""Validate the managed DAG without executing cloud tasks."""

from pathlib import Path
from runpy import run_path

dag_file = Path(__file__).resolve().parent / "dags" / "cross_cloud_managed.py"

module = run_path(str(dag_file))

dag = module["dag"]

assert dag.dag_id == "cross_cloud_managed"
assert dag.max_active_runs == 1
assert dag.catchup is False
assert dag.task_ids == ["execute_federated_pipeline"]

task = dag.get_task("execute_federated_pipeline")

assert task.retries == 2
assert task.execution_timeout.total_seconds() == 2700

print("[PASS] Managed Composer DAG loaded")
print("[PASS] Single active run restriction")
print("[PASS] Retry and timeout settings")
print("[PASS] No cloud tasks executed")
