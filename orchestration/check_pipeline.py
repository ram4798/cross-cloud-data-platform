"""Validate repeatable Airflow pipeline execution."""

import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AIRFLOW = ROOT / ".venv-airflow" / "bin" / "airflow"


def run_pipeline():
    env = os.environ.copy()

    env["AIRFLOW_HOME"] = str(ROOT / ".airflow")
    env["AIRFLOW__CORE__DAGS_FOLDER"] = str(ROOT / "orchestration" / "dags")
    env["AIRFLOW__CORE__LOAD_EXAMPLES"] = "False"
    env["CROSS_CLOUD_PROJECT_ROOT"] = str(ROOT)

    result = subprocess.run(
        [
            str(AIRFLOW),
            "dags",
            "test",
            "cross_cloud_local",
        ],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )

    print(result.stdout)
    result.check_returncode()

    assert re.search(
        r"DagRun Finished:.*state=success",
        result.stdout,
    ), "Airflow run did not finish successfully"

    return result.stdout


def main():
    first = run_pipeline()
    second = run_pipeline()

    pattern = r"Verified manifest:\s*(manifests/[a-f0-9]{64}\.json)"

    first_manifest = re.search(pattern, first)
    second_manifest = re.search(pattern, second)

    assert first_manifest
    assert second_manifest

    assert first_manifest.group(1) == second_manifest.group(1)

    assert re.search(
        r"Total records ingested:\s*0\b",
        second,
    )

    assert re.search(
        r'"uploaded":\s*0\b',
        second,
    )

    assert "[PASS] All 14 warehouse models reconciled" in second

    print("[PASS] First Airflow execution successful")
    print("[PASS] Second Airflow execution successful")
    print("[PASS] No unchanged records re-ingested")
    print("[PASS] No duplicate files uploaded")
    print("[PASS] Manifest remains deterministic")
    print("[PASS] Airflow repeatability validation complete")


if __name__ == "__main__":
    main()
