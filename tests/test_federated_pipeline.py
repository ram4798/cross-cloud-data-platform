from unittest.mock import Mock

import pytest

from scripts import run_federated_pipeline as federated


@pytest.fixture
def cloud_env():
    return {
        "APP_ENV": "cloud",
        "AWS_ROLE_ARN": "arn:aws:iam::123456789012:role/test",
        "AWS_DEFAULT_REGION": "us-east-1",
        "AWS_WEB_IDENTITY_AUDIENCE": "https://example.test/aws",
        "GCP_PROJECT_ID": "mock-project",
        "POSTGRES_PASSWORD_SECRET_ID": "postgres-reader",
    }


def test_dry_run_makes_no_cloud_calls(monkeypatch):
    mocked = Mock()

    monkeypatch.setattr(
        federated,
        "build_environment",
        mocked,
    )

    assert federated.main([]) == 0

    mocked.assert_not_called()


def test_requires_cloud_mode(cloud_env):
    cloud_env["APP_ENV"] = "local"

    with pytest.raises(ValueError, match="requires APP_ENV"):
        federated.build_environment(cloud_env)


def test_requires_federation_settings(cloud_env):
    del cloud_env["AWS_ROLE_ARN"]

    with pytest.raises(ValueError, match="AWS_ROLE_ARN"):
        federated.build_environment(cloud_env)


def test_exchange_credentials_and_retrieve_secret(
    monkeypatch,
    cloud_env,
):
    fetch_token = Mock(return_value="mock-google-token")

    monkeypatch.setattr(
        federated.id_token,
        "fetch_id_token",
        fetch_token,
    )

    sts = Mock()

    sts.assume_role_with_web_identity.return_value = {
        "Credentials": {
            "AccessKeyId": "mock-temporary-key",
            "SecretAccessKey": "mock-temporary-secret",
            "SessionToken": "mock-session-token",
        }
    }

    monkeypatch.setattr(
        federated.boto3,
        "client",
        Mock(return_value=sts),
    )

    secret_client = Mock()

    secret_client.access_secret_version.return_value.payload.data = (
        b"mock-database-password"
    )

    monkeypatch.setattr(
        federated.secretmanager,
        "SecretManagerServiceClient",
        Mock(return_value=secret_client),
    )

    cloud_env["AWS_PROFILE"] = "old-profile"

    runtime = federated.build_environment(cloud_env)

    assert runtime["AWS_SESSION_TOKEN"] == "mock-session-token"
    assert runtime["POSTGRES_PASSWORD"] == "mock-database-password"
    assert runtime["AWS_ACCESS_KEY_ID"] == "mock-temporary-key"
    assert "AWS_PROFILE" not in runtime

    assert "POSTGRES_PASSWORD" not in cloud_env
    assert cloud_env["AWS_PROFILE"] == "old-profile"

    sts.assume_role_with_web_identity.assert_called_once_with(
        RoleArn=cloud_env["AWS_ROLE_ARN"],
        RoleSessionName="cross-cloud-ingestion",
        WebIdentityToken="mock-google-token",
        DurationSeconds=3600,
    )

    secret_client.access_secret_version.assert_called_once_with(
        request={
            "name": ("projects/mock-project/secrets/postgres-reader/versions/latest")
        }
    )


def test_execute_requires_work_directory():
    with pytest.raises(SystemExit):
        federated.main(["--execute"])


def test_execute_forwards_runtime_environment(
    monkeypatch,
    tmp_path,
):
    runtime = {
        "APP_ENV": "cloud",
        "AWS_SESSION_TOKEN": "mock-token",
    }

    monkeypatch.setattr(
        federated,
        "build_environment",
        Mock(return_value=runtime),
    )

    process = Mock()
    process.returncode = 0

    runner = Mock(return_value=process)

    monkeypatch.setattr(
        federated.subprocess,
        "run",
        runner,
    )

    assert (
        federated.main(
            [
                "--execute",
                "--work-dir",
                str(tmp_path),
            ]
        )
        == 0
    )

    assert runner.call_args.kwargs["env"] == runtime
    assert "--execute" in runner.call_args.args[0]
