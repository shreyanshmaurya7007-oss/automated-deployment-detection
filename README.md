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
├── scripts/
│   ├── health_check.py
│   └── detect_failure.py
├── logs/
├── reports/
└── screenshots/
```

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

1. Install Jenkins and Java on Ubuntu.
2. Grant Jenkins Docker access:

```bash
sudo usermod -aG docker jenkins
sudo systemctl restart docker
sudo systemctl restart jenkins
```

Log out and back in after group changes. The Jenkins service may require a reboot or service restart to receive the Docker group permission.

3. In Jenkins, create a Pipeline job.
4. Configure the job to use this repository and select `Jenkinsfile` as the Pipeline script.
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

For Docker HTTP checks, PowerShell can use:

```powershell
Invoke-WebRequest -Uri http://localhost:5000/health -UseBasicParsing
```

## Publish to GitHub

```bash
git init
git add .
git commit -m "Add automated deployment failure detection project"
git branch -M main
git remote add origin https://github.com/<your-username>/<repository-name>.git
git push -u origin main
```

Do not place credentials in `app.py`, `Dockerfile`, or `Jenkinsfile`. Use Jenkins Credentials or environment variables for private tokens and registry passwords.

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
