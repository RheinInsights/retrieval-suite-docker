# RheinInsights Retrieval Suite Deployment for Indexing into Microsoft Copilot – Docker example

A Docker Compose setup that runs the [RheinInsights Retrieval Suite](https://www.rheininsights.com)
with a PostgreSQL database on a single machine:

| Service | Image | Host port | Purpose |
|---|---|---|---|
| `suite` | built from `./suite` | 14000 (https) | RheinInsights Retrieval Suite |
| `postgres` | `postgres:17-alpine` | – | Database for the suite (optional, instead of the embedded H2) |

## Before you start: request the software and a trial license

The Retrieval Suite and its license are not part of this repository. Request them in the
[RheinInsights customer portal](https://www.rheininsights.com/en/customer-portal.php). Access is
approved by RheinInsights, which takes some time, so do this first. Once approved, you get the
release zip `rheininsights-retrieval-suite-<version>.zip` and the trial license through the portal.

## Prerequisites

- Docker with Docker Compose v2, about 2 GB of free RAM and 5 GB of disk
- The Retrieval Suite release zip and license files from the
  [RheinInsights customer portal](https://www.rheininsights.com/en/customer-portal.php) (see above)

## Setup

Run all commands in the `copilot/` folder of this repository.

1. Copy the configuration and fill in the empty value:
   ```
   cp .env.example .env
   ```
   - `POSTGRES_ADMIN_PASSWORD`: password of the Postgres admin user; you enter it in the
     suite's first-run setup (see [Database](#database))
2. Put the Retrieval Suite release zip `rheininsights-retrieval-suite-<version>.zip` into
   `suite/` as it is, without renaming. If there are several versions, the build uses the
   newest one (a final release counts as newer than its release candidates) and names it in
   the build output. If the zip contains more than one jar, set `SUITE_JAR` to the
   application jar's file name.

   If you do not have the zip yet, see
   [Before you start](#before-you-start-request-the-software-and-a-trial-license).
3. The image takes the suite's certificates from the `certs` folder inside the release zip,
   including its HTTPS certificate `RIHTTPSCertrificate.crt` / `RIHTTPSCertrificate.key`; the
   build stops if these are missing. Put additional files, such as the license file
   `RIPublicKey.jks`, into `suite/certs/`. Files there are added to `/certs` in the image and
   replace files of the same name from the zip, for example your own HTTPS certificate.
4. Start everything:
   ```
   docker compose up -d --build
   ```
   Follow the progress with `docker compose logs -f`.
5. Open the suite at https://localhost:14000 and carry out the first-run configuration as
   described in the [documentation](https://www.rheininsights.com/documentation/9896062.php).
   For the database settings, see [Database](#database).

## Database

For tests the suite can use its embedded H2 database. For long-running setups, choose
PostgreSQL in the suite's first-run setup and enter:

| Setting | Value |
|---|---|
| Host | `postgres` |
| Port | `5432` |
| Database | `retrieval_suite` (`POSTGRES_DB` in `.env`) |
| User | `postgres` (`POSTGRES_ADMIN_USER` in `.env`) |
| Password | `POSTGRES_ADMIN_PASSWORD` from `.env` |

As a JDBC URL: `jdbc:postgresql://postgres:5432/retrieval_suite`. Postgres creates the user and
the database from these values when its data volume is created; changing them in `.env`
afterwards has no effect on the existing database. Postgres has no published port and is only
reachable from inside the stack; for manual access use
`docker exec -it postgres psql -U postgres retrieval_suite`.

To back up the database:
```
docker exec postgres pg_dump -U postgres -Fc retrieval_suite > retrieval_suite.dump
```

## Updating the suite

Put the new `rheininsights-retrieval-suite-<version>.zip` into `suite/` and rebuild the suite:
```
docker compose up -d --build suite
```
The newest zip is used; older zips can stay or be deleted. Configuration and data are kept in
`suite/config` and the Docker volumes.

## Operating notes

- **This is an example, not a hardened production setup.** Port 14000 is published on all
  interfaces. Docker-published ports bypass host firewalls such as `ufw`; to keep the suite
  local, publish it as `127.0.0.1:14000:443`.
- Stop everything with `docker compose down`. Data stays in the Docker volumes;
  `docker compose down -v` deletes it, including the database.

## License

The files in this repository are licensed under the [Apache License 2.0](../LICENSE), see also
[NOTICE](../NOTICE). This covers only the configuration in this example (Compose file and
Dockerfile).

The RheinInsights Retrieval Suite is proprietary software. It is not part of this repository
and requires a license from [RheinInsights GmbH](https://www.rheininsights.com).

## Third-party components

This repository does not contain or redistribute third-party software. Docker pulls the images;
each remains under its own license:

| Component | Used by | License |
|---|---|---|
| [PostgreSQL](https://www.postgresql.org) | `postgres` | PostgreSQL License |
| [Eclipse Temurin](https://adoptium.net) | `suite` base image | GPL-2.0 with Classpath Exception |
