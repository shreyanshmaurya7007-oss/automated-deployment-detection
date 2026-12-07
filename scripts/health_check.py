#!/usr/bin/env python3
"""Check an application's health endpoint with retries."""

import sys
import time
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


RETRY_COUNT = 5
RETRY_DELAY_SECONDS = 2


def check_health(url):
    for attempt in range(1, RETRY_COUNT + 1):
        try:
            with urlopen(url, timeout=5) as response:
                if 200 <= response.status < 300:
                    print(f"Health check passed: {url} (HTTP {response.status})")
                    return True
                print(
                    f"Health check failed: {url} "
                    f"(HTTP {response.status}, attempt {attempt}/{RETRY_COUNT})"
                )
        except HTTPError as error:
            print(
                f"Health check failed: {url} "
                f"(HTTP {error.code}, attempt {attempt}/{RETRY_COUNT})"
            )
        except URLError as error:
            print(
                f"Connection error for {url}: {error.reason} "
                f"(attempt {attempt}/{RETRY_COUNT})"
            )
        except TimeoutError:
            print(
                f"Connection timeout for {url} "
                f"(attempt {attempt}/{RETRY_COUNT})"
            )
        except HTTPException as error:
            print(
                f"Connection error for {url}: {error} "
                f"(attempt {attempt}/{RETRY_COUNT})"
            )
        except OSError as error:
            print(
                f"Connection error for {url}: {error} "
                f"(attempt {attempt}/{RETRY_COUNT})"
            )

        if attempt < RETRY_COUNT:
            time.sleep(RETRY_DELAY_SECONDS)

    print(f"Health check failed after {RETRY_COUNT} attempts: {url}")
    return False


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:5000/health"

    if check_health(url):
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
