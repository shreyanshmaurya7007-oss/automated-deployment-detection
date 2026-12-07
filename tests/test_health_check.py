import unittest
from http.client import RemoteDisconnected
from unittest.mock import MagicMock, patch

from scripts import health_check


class HealthCheckTestCase(unittest.TestCase):
    @patch("scripts.health_check.time.sleep")
    @patch("scripts.health_check.urlopen")
    def test_retries_when_connection_closes_during_startup(
        self,
        urlopen,
        sleep,
    ):
        response = MagicMock()
        response.status = 200
        response.__enter__.return_value = response
        urlopen.side_effect = [
            RemoteDisconnected("server closed the connection"),
            ConnectionResetError("connection reset during startup"),
            response,
        ]

        self.assertTrue(health_check.check_health("http://localhost/health"))
        self.assertEqual(urlopen.call_count, 3)
        self.assertEqual(sleep.call_count, 2)
        sleep.assert_called_with(health_check.RETRY_DELAY_SECONDS)


if __name__ == "__main__":
    unittest.main()
