import os
import unittest

from app import app


class AppTestCase(unittest.TestCase):
    def setUp(self):
        self.original_failure_setting = os.environ.pop("FAIL_HEALTHCHECK", None)
        self.client = app.test_client()

    def tearDown(self):
        os.environ.pop("FAIL_HEALTHCHECK", None)
        if self.original_failure_setting is not None:
            os.environ["FAIL_HEALTHCHECK"] = self.original_failure_setting

    def test_home_and_health_are_healthy_by_default(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        self.assertEqual(self.client.get("/health").status_code, 200)
        self.assertEqual(self.client.get("/health").get_json(), {"status": "healthy"})

    def test_health_failure_simulation_returns_500(self):
        os.environ["FAIL_HEALTHCHECK"] = "true"
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 500)
        self.assertEqual(response.get_json()["status"], "unhealthy")


if __name__ == "__main__":
    unittest.main()
