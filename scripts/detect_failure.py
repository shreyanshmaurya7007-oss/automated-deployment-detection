#!/usr/bin/env python3
"""Read deployment logs and generate a timestamped failure report."""

import sys
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOG_DIR = PROJECT_ROOT / "logs"
DEFAULT_REPORT_DIR = PROJECT_ROOT / "reports"


CLASSIFICATION_RULES = (
    ("docker error", ("docker daemon", "docker error", "container could not start", "container failed", "cannot connect to the docker")),
    ("build error", ("build failed", "compile error", "pip install", "dependency error")),
    ("deployment error", ("deploy failed", "deployment failed", "killed", "not found")),
    ("health-check error", ("health check", "healthcheck", "unhealthy", "http 500", "connection refused")),
)


def classify_line(line):
    lowered = line.lower()
    classifications = []

    for category, keywords in CLASSIFICATION_RULES:
        if any(keyword in lowered for keyword in keywords):
            classifications.append(category)

    if not classifications:
        return ["unknown error"]
    return classifications


def read_log_files(log_dir):
    if not log_dir.exists():
        return [], f"Log directory does not exist: {log_dir}"

    log_files = sorted(
        path for path in log_dir.iterdir()
        if path.is_file() and path.suffix.lower() in {".log", ".txt"}
    )

    if not log_files:
        return [], f"No .log or .txt files found in: {log_dir}"

    return log_files, None


def generate_report(log_dir, report_dir):
    report_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc)
    report_timestamp = timestamp.strftime("%Y%m%d-%H%M%S")
    report_path = report_dir / f"failure-report-{report_timestamp}.txt"
    sequence = 1
    while report_path.exists():
        report_path = report_dir / f"failure-report-{report_timestamp}-{sequence}.txt"
        sequence += 1

    log_files, directory_message = read_log_files(log_dir)
    findings = []

    if directory_message:
        findings.append(directory_message)
    else:
        found_error_line = False
        for log_file in log_files:
            try:
                content = log_file.read_text(encoding="utf-8", errors="replace")
            except OSError as error:
                findings.append(f"Could not read {log_file.name}: {error}")
                continue

            if not content.strip():
                findings.append(f"Log file is empty: {log_file.name}")
                continue

            for line_number, line in enumerate(content.splitlines(), start=1):
                stripped = line.strip()
                if not stripped:
                    continue
                categories = classify_line(stripped)
                if "unknown error" not in categories:
                    found_error_line = True
                    findings.append(
                        f"{log_file.name}:{line_number} [{', '.join(categories)}] {stripped}"
                    )

        if not findings:
            if found_error_line:
                findings.append("Matching error lines were found, but no findings were recorded.")
            else:
                findings.append("No recognized deployment failure was found in the log files.")

    lines = [
        "AUTOMATED DEPLOYMENT FAILURE REPORT",
        f"Generated (UTC): {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}",
        f"Log directory: {log_dir}",
        "",
        "FINDINGS",
    ]
    lines.extend(f"- {finding}" for finding in findings)

    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Failure report generated: {report_path}")
    return report_path


def main():
    log_dir = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_LOG_DIR
    report_dir = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else DEFAULT_REPORT_DIR

    generate_report(log_dir, report_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
