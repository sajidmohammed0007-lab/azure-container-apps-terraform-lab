"""Exercise one locally built image without publishing a host port."""
from pathlib import Path
import subprocess
import uuid


def docker(*args, **kwargs):
    return subprocess.run(["docker", *args], check=True, **kwargs)


def run(fail):
    name = "readiness-" + uuid.uuid4().hex[:12]
    options = ["--env-file", "fixtures/not-ready.conf"] if fail else []
    docker("run", "--pull=never", "--network=none", "--rm", "-d", "--name", name,
           *options, "readiness-lab:1.0.0-r2", "python", "-m", "uvicorn", "service:app",
           "--host", "127.0.0.1", "--port", "8000")
    try:
        docker("exec", name, "python", "-c",
               "import os,sys; print('uid',os.getuid()); sys.exit(os.getuid()!=10001)")
        docker("exec", "-i", name, "python", "-", "--port", "8000",
               *(["--expect-failure"] if fail else []), input=Path("smoke.py").read_bytes())
    finally:
        docker("rm", "-f", name)


if __name__ == "__main__":
    platform = docker("image", "inspect", "readiness-lab:1.0.0-r2", "--format", "{{.Os}}/{{.Architecture}}",
                      capture_output=True, text=True).stdout.strip()
    if platform != "linux/amd64":
        raise RuntimeError("Expected Linux amd64")
    for failed in (False, True, False):
        run(failed)
