"""Fetch a fixed public fixture through the configured HTTPS proxy."""

import http.client
import json
import os
import ssl
from pathlib import Path

HOST = "pypi.org"
RESPONSE_LIMIT = 64 * 1024


def main() -> None:
    if os.environ.get("HTTPS_PROXY") != "http://127.0.0.1:3128":
        raise RuntimeError("Expected the configured local HTTPS proxy")

    connection = http.client.HTTPSConnection(
        "127.0.0.1", port=3128, timeout=12, context=ssl.create_default_context()
    )
    try:
        connection.set_tunnel(HOST, port=443)
        connection.request(
            "GET",
            "/pypi/pip/24.0/json",
            headers={"Host": HOST, "Accept": "application/json"},
        )
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Unexpected HTTP status {response.status}")
        content = response.read(RESPONSE_LIMIT + 1)
        if len(content) > RESPONSE_LIMIT:
            raise RuntimeError("Fixture response exceeds 64 KiB")
        package = json.loads(content)["info"]
        if (package["name"], package["version"]) != ("pip", "24.0"):
            raise RuntimeError("Unexpected package metadata")
    finally:
        connection.close()

    Path("https-proof.txt").write_bytes(b"Verified HTTPS pypi.org pip 24.0 200\n")


if __name__ == "__main__":
    main()
