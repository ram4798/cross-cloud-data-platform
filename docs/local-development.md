# Local Development Environment

## Architecture

Local development simulates the AWS and GCP source
and storage services using Docker Compose.

| Cloud Service | Local Service |
|---|---|
| AWS RDS PostgreSQL | PostgreSQL 16 |
| Amazon S3 | Moto Server |
| Google Cloud Storage | Fake GCS Server |

## Setup

1. Install Python 3.11 and Docker Desktop.
2. Create and activate a Python virtual environment.
3. Run `make setup`.
4. Copy `.env.example` to `.env`.
5. Run `make up`.
6. Run `make status`.
7. Run `make check`.

## Local Endpoints

- PostgreSQL: localhost:5433
- Amazon S3 emulator: 127.0.0.1:15000
- Google Cloud Storage emulator: localhost:4443

## Security

Local credentials are for development purposes only.
Real cloud credentials must never be committed to Git.

Services are bound to the localhost interface.

## Limitations

Emulators do not provide full parity with managed
AWS and GCP services.

Cloud IAM, BigQuery, Cloud Composer, networking and
production deployments require separate validation.

## Shutdown

Run `make down` to stop the infrastructure.
PostgreSQL data is retained in a Docker volume.
