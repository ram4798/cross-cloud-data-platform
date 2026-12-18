"""Build a reproducible Composer runtime archive."""

import argparse
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]

RUNNER_FILES = (
    "scripts/run_cloud_pipeline.py",
    "scripts/run_federated_pipeline.py",
    "scripts/run_ingestion.py",
    "scripts/upload_gcs.py",
)


def source_files():
    tracked = subprocess.check_output(
        ["git", "ls-files", "--", "src", "dbt"],
        cwd=ROOT,
        text=True,
    ).splitlines()

    files = set(RUNNER_FILES)

    for name in tracked:
        path = Path(name)

        if name.startswith("src/") and path.suffix == ".py":
            files.add(name)

        if (
            name.startswith("dbt/")
            and path.suffix in {".sql", ".yml", ".yaml", ".csv"}
            and path.name != "profiles.yml"
        ):
            files.add(name)

    return sorted(files)


def add_file(archive, name, content):
    info = ZipInfo(name)
    info.compress_type = ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o100644 << 16

    archive.writestr(info, content)


def build_bundle(output, rds_ca=None):
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)

    files = source_files()

    with ZipFile(output, "w") as archive:
        for name in files:
            add_file(
                archive,
                name,
                (ROOT / name).read_bytes(),
            )

        if rds_ca is not None:
            add_file(
                archive,
                "certs/rds-ca.pem",
                Path(rds_ca).read_bytes(),
            )

    return len(files) + int(rds_ca is not None)


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--output",
        default="data/composer/cross_cloud_runtime.zip",
    )

    parser.add_argument("--rds-ca", type=Path)

    args = parser.parse_args()

    count = build_bundle(args.output, args.rds_ca)

    print(f"Created {args.output} with {count} files.")


if __name__ == "__main__":
    main()
