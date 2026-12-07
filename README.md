# Automated Deployment Failure Detection

A beginner-friendly CI/CD project that builds and deploys a Python Flask application with Docker and Jenkins. Deployment health failures are detected with Python scripts and converted into timestamped reports.

## Requirements

- Python 3.11 or newer
- Docker Engine with Docker CLI
- Jenkins
- Git
- Ubuntu/Linux for Jenkins agents
- Internet access to pull the Python Docker base image

## Architecture

```mermaid
flowchart LR
    Developer[Developer / GitHub] -->|Push source| Jenkins[Jenkins Pipeline]
    Jenkins -->|Checkout| App[Flask Application]
    Jenkins -->|docker build| Image[Docker Image]
    Jenkins -->|docker run| Container[Running Container]
    Container -->|HTTP health request| Health[Health Script]
    Health -->|Failure| Detector[Failure Detector]
    Detector --> Report[Timestamped Failure Report]
    Jenkins -->|Archive| Logs[Logs and Reports]
```

## Project Structure

```text
automated-deployment-detection/
├── app.py
├── requirements.txt
├── Dockerfile
├── Jenkinsfile
├── .gitignore
├── README.md
├── .github/
│   └── workflows/
│       └── ci.yml
├── scripts/
│   ├── health_check.py
│   └── detect_failure.py
└── tests/
    ├── test_app.py
    └── test_failure_detector.py
```

The `logs/` and `reports/` directories are created at runtime and are not committed.

## Install Flask locally

```bash
cd automated-deployment-detection
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 app.py
```

Open:

- `http://localhost:5000/`
- `http://localhost:5000/health`

Windows PowerShell activation:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

## Health-Failure Simulation

Normal:

```bash
python3 app.py
```

Intentional failure:

```bash
FAIL_HEALTHCHECK=true python3 app.py
```

Windows PowerShell:

```powershell
$env:FAIL_HEALTHCHECK="true"
python app.py
```

Expected `/health` response: HTTP 500 with `{"status":"unhealthy","message":"Intentional health check failure"}`.

## Docker Commands

```bash
cd automated-deployment-detection

docker build -t automated-deployment-detection:latest .

docker run -d --name app-health -p 5000:5000 automated-deployment-detection:latest

curl http://localhost:5000/
curl -i http://localhost:5000/health

docker rm -f app-health
```

Test intentional failure:

```bash
docker run -d --name app-failure \
  -e FAIL_HEALTHCHECK=true \
  -p 5001:5000 \
  automated-deployment-detection:latest

curl -i http://localhost:5001/health
docker rm -f app-failure
```

## Python Failure Detection

Healthy endpoint check:

```bash
python3 scripts/health_check.py http://127.0.0.1:5000/health
```

A successful check exits with code `0`. A failed check tries five times and exits with code `1`.

Generate a report:

```bash
python3 scripts/detect_failure.py logs reports
```

Example log:

```text
Docker daemon connection failed
Build failed: dependency error
Deployment failed: container could not start
Health check failed with HTTP 500
```

A report is created under `reports/` with a name such as `failure-report-20261204-120000.txt`.

## Jenkins Setup

The repository includes a separate Docker-based inbound agent. Keep it restricted to trusted pipelines because Docker socket access grants host-level control.

1. In Jenkins, create a permanent inbound agent named `docker-agent-rotated-2`, with one executor, remote root `/home/jenkins/agent`, and label `docker-agent`. Restrict it to jobs matching that label.
   Use the secret shown for this node; do not reuse a secret from a prior node identity.
2. Confirm the Jenkins controller is reachable from Docker bridge containers at `http://172.17.0.2:8080/`.
3. On the Windows Docker host, build and start the agent from the project root:

```powershell
docker build -t automated-deployment-jenkins-agent:latest -f jenkins-agent/Dockerfile jenkins-agent
.\jenkins-agent\run-agent.cmd
```

The agent image includes Docker CLI, Buildx, and Python 3 required by the pipeline.
The command launcher runs PowerShell with a process-only execution-policy bypass; it does not change your saved PowerShell policy. It prompts for the `docker-agent-rotated-2` secret with hidden input and stores it in a user-restricted file under `%LOCALAPPDATA%`, outside the repository. Enter only the 64-character hexadecimal token, not the full agent command or the `@secret-file` placeholder. It mounts the Docker socket into the agent only, discovers the socket's group ID, and connects to Jenkins over WebSocket. Do not paste the secret into chat or commit it.

Stop the agent and remove its local secret file with:

```powershell
.\jenkins-agent\run-agent.cmd -Stop
```

4. Create a Pipeline job using this repository, branch `main`, and definition `Pipeline script from SCM`; set Script Path to `Jenkinsfile`.
5. Run a normal build with `FAIL_HEALTHCHECK=false`.
6. Run an intentional failure build with `FAIL_HEALTHCHECK=true`.

Jenkins stages:

1. Checkout source code
2. Prepare log and report directories
3. Build Docker image
4. Deploy Docker container
5. Perform health checks
6. Detect failures
7. Archive logs and reports

The `post` block detects failures, runs the detector, archives `logs/**/*` and `reports/**/*`, and removes the container.

The build and health-check steps explicitly use Bash because they rely on `pipefail` to retain command failures when output is piped through `tee`.

The pipeline is pinned to the `docker-agent` label so Docker commands run on the dedicated Linux agent rather than the Jenkins controller.

## GitHub Actions

The workflow at `.github/workflows/ci.yml` runs for pushes and pull requests targeting `main`, and can also be started manually. It:

- Runs the unit tests on Python 3.11 and 3.13.
- Builds the Docker image and starts a container.
- Calls `/health` using the retrying health-check script.
- Removes the smoke-test container even if the health check fails.

No repository secrets are required for these checks.

## Troubleshooting

### Jenkins reports `set: Illegal option -o pipefail`

The build and health-check pipeline commands require Bash. The Jenkinsfile specifies Bash for both commands. Confirm the agent has `/usr/bin/env` and Bash available, and that the Jenkinsfile change is on the checked-out branch.

### Docker commands fail in Jenkins with permission denied

Check that Docker is running and that the Jenkins agent user can run `docker ps`. On Linux, add the agent user to the Docker group and restart the agent service. Docker-group membership is effectively root-level access.

### The health check keeps failing

Inspect the deployment logs and container state:

```bash
docker ps -a
docker logs automated-deployment-app
docker inspect --format '{{.State.Health.Status}}' automated-deployment-app
```

Confirm the container started with port `5000` mapped to the host port, and that the health URL uses the correct host port. To test failure detection intentionally, set `FAIL_HEALTHCHECK=true`; `/health` should return HTTP 500 and the Docker health status should become `unhealthy`.

### The Docker host port is already in use

Change `HOST_PORT` in the Jenkinsfile or select another host port for the local `docker run` command. The container port remains `5000`.

## Testing

| Test | Command or action | Expected result |
|---|---|---|
| Docker image build | `docker build -t automated-deployment-detection:latest .` | Image build completes |
| Healthy deployment | Run container without `FAIL_HEALTHCHECK` | Container starts |
| Healthy endpoint | `curl -i http://localhost:5000/health` | HTTP 200 and healthy JSON |
| Failed endpoint | Run with `FAIL_HEALTHCHECK=true` | HTTP 500 and unhealthy JSON |
| Health script success | Run script against port 5000 | Exit code 0 |
| Health script failure | Run script against a closed port | Five attempts, exit code 1 |
| Failure detection | `python3 scripts/detect_failure.py logs reports` | Timestamped report created |
| Jenkins success | Build parameter false | All stages pass and artifacts archive |
| Jenkins failure | Build parameter true | Health stage fails, post detector runs, container is cleaned |
| GitHub Actions | Push or open a pull request against `main` | Python tests and Docker health smoke test pass |

For Docker HTTP checks, PowerShell can use:

```powershell
Invoke-WebRequest -Uri http://localhost:5000/health -UseBasicParsing
```

## Publish to GitHub

```bash
git clone https://github.com/shreyanshmaurya7007-oss/automated-deployment-detection.git
```

Push changes to the existing repository with `git push`. Do not place credentials in `app.py`, `Dockerfile`, or `Jenkinsfile`; use Jenkins Credentials or GitHub Actions secrets only when a deployment requires them.

## Viva Notes

- Docker provides an isolated runtime for the Flask application.
- Jenkins automates checkout, build, deployment, testing, reporting, and cleanup.
- The health script uses HTTP status checks and retries.
- The detector reads log files and groups recognized messages into understandable categories.
- The report is timestamped so repeated failures do not overwrite earlier evidence.
- Cleanup and artifact archiving happen in the Jenkins `post` block.

## Project Report Outline

1. Problem statement
2. Objectives
3. Existing deployment/manual testing problem
4. Proposed architecture
5. Tools and technologies
6. Flask implementation
7. Docker implementation
8. Jenkins pipeline implementation
9. Failure detection and report generation
10. Test cases and screenshots
11. Normal and failure pipeline observations
12. Limitations and future enhancements
13. Conclusion

## Viva Questions and Answers

**Q: Why use Docker?**
A: Docker packages the application and dependencies into a consistent image that behaves similarly on development and deployment systems.

**Q: What does the Jenkins pipeline automate?**
A: It checks out source code, builds an image, deploys a container, checks application health, detects failures, archives evidence, and cleans up.

**Q: Why retry health checks?**
A: A container can need a few seconds after startup. Retries reduce false failures caused only by startup delay.

**Q: How is intentional failure created?**
A: The Jenkins `FAIL_HEALTHCHECK` parameter sets an environment variable inside the container. Flask returns HTTP 500 when that variable is enabled.

**Q: How are deployment logs analyzed?**
A: The Python detector searches each `.log` or `.txt` file for Docker, build, deployment, and health-check keywords.

**Q: Why should Jenkins preserve logs?**
A: Logs provide evidence for what failed and allow Jenkins to archive reports even after a pipeline failure.

**Q: How does Jenkins stop hiding build failures?**
A: Docker and health-check commands use real exit statuses, and failure is reported by the pipeline rather than converted to a success result.

**Q: What happens if no logs exist?**
A: The detector creates a report stating that the log directory or files are missing or empty.

**Q: Where are reports stored?**
A: Locally under `reports/` and, for Jenkins runs, as archived build artifacts.
