<details>
<summary>⚙️ Metadata (auto-managed by <code>readmees</code> — edit values, not structure)</summary>

```yaml
is_due: false
id: L19
name: L19
title: Application Deployment and Distribution
description: Flet packaging, Docker, HTTPS, persistent storage, backups and releases.
category: Lessons
date_due:
  month: null
  day: null
  year: null
  hour: null
```

</details>

# Lesson 19 — Application Deployment and Distribution

<!-- progress:start -->
<p align="center"><img src="./images/progress-19.svg" width="600" alt="Tutorial series progress"></p>
<!-- progress:end -->

**Time:** 150–180 minutes, excluding SDK downloads and build times.

## 1. From source to release

![Release pipeline](images/pipeline.svg)

A release is a versioned artifact plus its configuration, deployment instructions, and verification results. A build is not a deployment; a successful deployment is not proof of correctness.

This module reuses the inventory client and persistent backend from Lesson 18. It does not merge the separate real-time or hardware examples into that client. The backend starts with an empty database.

**Security boundary:** This teaching API has no authentication or authorization. Keep it on localhost or a controlled private network with synthetic data. Do not expose it publicly merely because HTTPS works. Public deployment requires authentication, authorization, abuse controls and a security review.

## 2. Local baseline

From this lesson directory:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn backend.main:app
```

In another activated terminal:

```bash
python scripts/smoke.py
flet run main.py
```

Create a device and restart the backend. Confirm that the device remains. The default database is `data/server.sqlite3`.

## 3. Configuration and secrets

| Variable | Meaning |
|---|---|
| LAB_API_URL | API base URL used by the Python client |
| LAB_CLIENT_DIR | Writable client cache directory |
| LAB_DB_PATH | Server SQLite file |
| RELEASE_TAG | Compose image tag |

```bash
export LAB_API_URL=http://127.0.0.1:8000
export LAB_CLIENT_DIR="$HOME/.local/share/lab-monitor"
flet run main.py
```

Environment variables belong to the process that executes Python. A packaged phone app does not inherit the developer's shell environment. For native builds, implement a user-configurable API URL and use a platform-supported writable application data directory before distribution. The supplied desktop defaults are not a mobile storage solution.

A URL is configuration, not a secret. Never embed private API keys, passwords or signing credentials in a mobile or static web bundle. Users can inspect distributed artifacts. `.env.example` is a template; `.env` is ignored. Compose uses `.env` for interpolation, not automatic injection of every variable into containers.

## 4. Flet packaging

`pyproject.toml` defines project name, version, dependencies, organization and client source path. Replace `edu.example` with an organization identifier you control before publishing. Keep the identifier stable across upgrades.

```bash
python scripts/stage_client.py
flet doctor
flet build --help
```

The staging script copies only the client code into `client/`. Inspect it before building; remove stale staged files if necessary. The commands below are standard Flet CLI targets; verify against the installed release and its platform prerequisites. Builds were not executed in the authoring environment.

| Target | Command | Notes |
|---|---|---|
| Linux | `flet build linux` | Linux build host and native build dependencies |
| Android APK | `flet build apk` | Direct installation/testing, Android SDK/JDK |
| Android AAB | `flet build aab` | Store upload bundle, not directly installable |
| Windows | `flet build windows` | Windows build host/toolchain |
| macOS | `flet build macos` | macOS build host/toolchain |
| iOS | `flet build ipa` | macOS, Xcode, signing/provisioning |
| Static web | `flet build web` | Browser-compatible Python dependencies required |

Build outputs are normally under `build/`; inspect the CLI output for exact paths. SDK downloads can be substantial. Do not assume cross-compilation works for every target.

### Android exercise

First build a minimal standalone Flet app if the inventory client has not yet been adapted for mobile configuration/storage. Enable USB debugging on a test device and use `adb devices`, then `adb install -r path/to/app.apk` with the actual artifact path. Only install your own trusted builds. An emulator commonly reaches its host via `10.0.2.2`; a physical phone needs a reachable server address. Loopback refers to the phone itself when Python runs there. Android cleartext HTTP policies may block development connections; use HTTPS for distribution.

APK signing identifies the publisher. Preserve the release key securely, outside Git. AAB distribution generally uses Play App Signing and an upload key. A new key may prevent upgrades to existing installations. iOS requires appropriate certificates and provisioning; App Store distribution has additional account and review requirements. Do not require students to purchase developer accounts.

## 5. Web deployment models

| Model | Python executes | Considerations |
|---|---|---|
| Development web (`flet run --web main.py`) | Development server | Not a production hosting recipe |
| Server-hosted Flet | Server | Session lifecycle, WebSockets, per-user cache isolation |
| Static Flet web build | Browser | WebAssembly compatibility, CORS, browser storage |

The supplied inventory client uses filesystem caching and HTTPX. Do not assume it works unchanged in static browser builds. For a static web exercise, use a simple local-state app first. Serve the generated static output with an HTTP server rather than opening files directly. A browser API client needs appropriate origin-specific CORS configuration and HTTPS; do not enable unrestricted CORS as a substitute for authentication.

For server-hosted Flet, use the installed version's documented ASGI integration and production server. Isolate user sessions and caches. This module supplies a production-style **backend** container, not a production Flet web hosting configuration.

## 6. Containerize FastAPI

![Deployment architecture](images/architecture.svg)

Install Docker Engine and the Compose plugin using your distribution's supported instructions. Docker access is privileged; do not give untrusted users access to the Docker socket.

Inspect `Dockerfile`, `compose.yaml`, and `.dockerignore`. The image uses Python 3.12 slim, installs server-only dependencies, runs as a non-root user, and starts Uvicorn without reload. The database is stored in a named volume, not the disposable container filesystem.

Stop the local Uvicorn process before starting Compose on the same port.

```bash
cp .env.example .env
docker compose config
docker compose up -d --build
docker compose ps
docker compose logs --tail=50 api
python scripts/smoke.py
```

The API port is bound to host loopback. `0.0.0.0` inside the container permits Docker forwarding; it does not mean the host port must be public.

```bash
docker compose restart api
python scripts/smoke.py
docker compose down
docker compose up -d
```

Create a device before restarting and verify its ID afterward. `docker compose down` preserves named volumes by default. **Do not run `docker compose down -v` unless intentionally deleting the database.**

The health check verifies HTTP responsiveness, not full database integrity or readiness. The smoke script additionally checks the inventory endpoint.

## 7. Reverse proxy and HTTPS

Caddy can terminate TLS and forward HTTP requests to Uvicorn. The included `Caddyfile.example` is a host-installed Caddy configuration, not a second Compose service.

For a controlled local HTTPS exercise, replace the example hostname with `localhost`, and use `tls internal` inside the site block. Caddy's local CA must be trusted by the test client; do not disable certificate verification. Follow your OS's trust-store instructions.

For a real domain, replace the placeholder with a DNS name you control. Public automatic certificates require suitable DNS and challenge reachability. Open only required firewall ports. **Do not publish the unauthenticated sample API.** Add access controls before any public deployment.

```bash
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl reload caddy
```

These commands assume a systemd-based host with Caddy installed and the reviewed configuration copied to `/etc/caddy/Caddyfile`. Use a separate test configuration if the host already serves other sites. Caddy supports WebSocket proxying, but the separate Lesson 17 server is not deployed by this Compose file.

## 8. Backups and recovery

![Backup workflow](images/backup.svg)

SQLite's online backup API produces a consistent snapshot. Copying a live database file alone can miss data in its journal or WAL.

For a local database:

```bash
python scripts/backup.py data/server.sqlite3 backups/local-v1.sqlite3
```

For the running container (use a fresh destination each time):

```bash
mkdir -p backups
docker compose exec -T api python -c 'import sqlite3; s=sqlite3.connect("/data/server.sqlite3"); d=sqlite3.connect("/tmp/snapshot.sqlite3"); s.backup(d); d.close(); s.close()'
docker compose cp api:/tmp/snapshot.sqlite3 backups/container-v1.sqlite3
docker compose exec -T api rm /tmp/snapshot.sqlite3
```

Verify the copied snapshot with `sqlite3 backups/container-v1.sqlite3 'PRAGMA integrity_check;'` (install the SQLite CLI if necessary). Keep encrypted off-host backups when real data is involved. A volume is not a backup.

Restore into an isolated environment first:

```bash
cp backups/container-v1.sqlite3 backups/restore-test.sqlite3
LAB_DB_PATH=backups/restore-test.sqlite3 python -m uvicorn backend.main:app --port 8001
```

In another terminal run `python scripts/smoke.py http://127.0.0.1:8001` and compare known records. Stop the restore test afterward. Never overwrite a live database while writers are active. A production restore needs downtime or a coordinated migration, ownership checks, and a recovery plan.

## 9. Releases and rollback

![Rollback workflow](images/rollback.svg)

Use semantic versioning as a communication convention: MAJOR for incompatible changes, MINOR for compatible features, PATCH for compatible fixes. Mobile stores also require monotonically increasing platform build numbers; consult the installed Flet build configuration for the relevant fields.

```bash
git tag -a v0.1.0 -m "First teaching release"
git push origin v0.1.0
sha256sum path/to/app.apk
```

Use GitHub Releases to attach the actual artifacts, checksums, release notes, supported platforms and known limitations. On macOS use `shasum -a 256` instead. Checksums detect accidental corruption; signatures or trusted release channels establish provenance.

For a backend upgrade, retain the previous image, back up the database, build a new unique tag, deploy, and smoke test. Example after building a new version:

```bash
RELEASE_TAG=0.2.0 docker compose up -d --build
python scripts/smoke.py
# If verification fails and schema is compatible:
RELEASE_TAG=0.1.0 docker compose up -d --no-build
```

Do not rebuild the old tag from new source. Preserve the original image. Rollback of application code is not rollback of database schema; incompatible migrations need a separate recovery procedure. Record exact dependency versions and image digests for reproducible releases; this lesson's requirements are intentionally unpinned, so it is not yet a reproducible production build.

## 10. Troubleshooting and observability

| Symptom | First check |
|---|---|
| Connection refused | Process, port mapping, host address |
| TLS verification failure | DNS, certificate chain, client trust |
| HTTP 502 | Caddy upstream and API logs |
| HTTP 422 | Request schema and validation |
| Empty inventory after restart | Database path and volume mount |
| Permission denied | Writable directory and container UID |
| Build fails | `flet doctor`, SDK versions, platform dependencies |

Use `docker compose logs -f api` for live logs. Avoid logging credentials or private data. Set retention limits in a real deployment. Health checks and smoke tests are complementary; neither replaces the tests from Lesson 18.

## 11. Mini-lab: Release Equipment Checkout

Deploy the student's existing equipment checkout backend using a named volume. Produce a desktop or Android build, or a documented static web demonstration if mobile tooling is unavailable. Preserve atomic checkout/return rules and validate rejected operations. Keep the API private. Demonstrate persistence across restart, backup and isolated restore, release tagging, smoke tests and rollback. Submit source, configuration templates, release notes, checksum, and screenshots or logs. Use `exercises/release-checklist.md`.

| Criterion | Points |
|---|---:|
| Repeatable build and configuration | 25 |
| Backend deployment and persistent data | 25 |
| Backup, recovery and rollback | 20 |
| Security and platform considerations | 15 |
| Tests, release notes and evidence | 15 |

## 12. Review questions

1. Why does a container restart differ from deleting a volume?
2. Why is an AAB not a directly installable APK?
3. Why is HTTPS insufficient to protect an unauthenticated API?
4. Where does Python execute in each web deployment model?
5. Why should a database backup be tested by restoring it?
6. What happens if a rollback uses an incompatible database schema?
7. Why must a release signing key never be committed to Git?

## 13. References and verification

- [Flet documentation](https://flet.dev/docs/)
- [Docker Compose documentation](https://docs.docker.com/compose/)
- [Caddy documentation](https://caddyserver.com/docs/)
- [FastAPI deployment](https://fastapi.tiangolo.com/deployment/)
- [SQLite backup API](https://www.sqlite.org/backup.html)
- [GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github)

Five automated tests cover backup integrity, missing-source cleanup, smoke success/failure, and persistence across application instances. Flet builds, Docker, Caddy, signing and actual mobile installation were not executed in the authoring environment. Verify tool versions and platform requirements before classroom use.
