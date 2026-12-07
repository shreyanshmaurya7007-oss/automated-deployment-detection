import os

from flask import Flask, jsonify

app = Flask(__name__)


def health_is_simulated_failure():
    """Return True only when FAIL_HEALTHCHECK is enabled."""
    return os.getenv("FAIL_HEALTHCHECK", "0").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


@app.route("/")
def home():
    """Display the application status."""
    if health_is_simulated_failure():
        return jsonify(
            {
                "application": "Automated Deployment Failure Detection",
                "status": "degraded",
                "reason": "Health check failure simulation is enabled",
            }
        ), 200

    return jsonify(
        {
            "application": "Automated Deployment Failure Detection",
            "status": "running",
        }
    ), 200


@app.route("/health")
def health():
    """Return 200 normally or 500 when failure simulation is enabled."""
    if health_is_simulated_failure():
        return jsonify(
            {
                "status": "unhealthy",
                "message": "Intentional health check failure",
            }
        ), 500

    return jsonify({"status": "healthy"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
