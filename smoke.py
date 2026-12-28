"""Start three short-lived loopback servers, or probe an existing local port."""
import argparse
import json
import os
import socket
import subprocess
import sys
import time
from http.client import HTTPConnection
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"


def check(port, ready, process=None):
    expected = [(200, {"status": "ok"}) if ready else (503, {"status": "not_ready"}),
                (200, {"version": "1.0.0"})]
    for path, result in zip(("/health", "/version"), expected):
        deadline = time.monotonic() + 15
        while True:
            if process and process.poll() is not None:
                raise RuntimeError("Server exited before the check")
            connection = HTTPConnection(HOST, port, timeout=2)
            try:
                connection.request("GET", path)
                response = connection.getresponse()
                actual = response.status, json.loads(response.read())
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.2)
            finally:
                connection.close()
        if actual != result:
            raise RuntimeError(f"Unexpected {path} response, expected {result}")
        print(path, actual[0], json.dumps(actual[1], separators=(",", ":")))


def exercise(setting):
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        port = sock.getsockname()[1]
    with subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "service:app", "--host", HOST,
         "--port", str(port), "--log-level", "warning", "--no-access-log"],
        cwd=ROOT, env={**os.environ, "LAB_READY": setting}
    ) as process:
        try:
            check(port, setting == "1", process)
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int)
    parser.add_argument("--expect-failure", action="store_true")
    args = parser.parse_args()
    if args.port is not None:
        check(args.port, not args.expect_failure)
    else:
        if args.expect_failure:
            parser.error("--expect-failure requires --port")
        fixture = (ROOT / "fixtures/not-ready.conf").read_text().strip()
        if fixture != "LAB_READY=0":
            raise ValueError("Unexpected fixture")
        for value in ("1", fixture.split("=")[1], "1"):
            exercise(value)
