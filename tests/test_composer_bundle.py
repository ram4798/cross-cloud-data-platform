import hashlib
from zipfile import ZipFile

from scripts.build_composer_bundle import build_bundle


def test_composer_bundle_contents(tmp_path):
    output = tmp_path / "runtime.zip"

    count = build_bundle(output)

    with ZipFile(output) as archive:
        names = archive.namelist()

        assert count == len(names)
        assert "scripts/run_cloud_pipeline.py" in names
        assert "scripts/run_federated_pipeline.py" in names
        assert "dbt/dbt_project.yml" in names
        assert "dbt/profiles.example.yml" in names
        assert any(name.startswith("src/cross_cloud/") for name in names)

        assert not any(".env" in name for name in names)
        assert not any("terraform.tfstate" in name for name in names)
        assert not any(name.endswith(".parquet") for name in names)


def test_composer_bundle_is_reproducible(tmp_path):
    first = tmp_path / "first.zip"
    second = tmp_path / "second.zip"

    build_bundle(first)
    build_bundle(second)

    assert (
        hashlib.sha256(first.read_bytes()).hexdigest()
        == hashlib.sha256(second.read_bytes()).hexdigest()
    )


def test_composer_bundle_supports_rds_ca(tmp_path):
    certificate = tmp_path / "ca.pem"
    certificate.write_text("mock-public-certificate")

    output = tmp_path / "runtime.zip"

    build_bundle(output, rds_ca=certificate)

    with ZipFile(output) as archive:
        assert archive.read("certs/rds-ca.pem") == b"mock-public-certificate"
