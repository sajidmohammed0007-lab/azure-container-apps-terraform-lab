import asyncio
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from service import create_app


def request(app, path="/health", method="GET"):
    async def exchange():
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test.invalid",
                               trust_env=False) as client:
            return await client.request(method, path)

    return asyncio.run(exchange())


def test_default(monkeypatch):
    monkeypatch.delenv("LAB_READY", raising=False)
    response = request(create_app())
    assert (response.status_code, response.json()) == (200, {"status": "ok"})


@pytest.mark.parametrize("setting", ["0", "", "true", "1 ", "unexpected"])
def test_fail_closed(monkeypatch, setting):
    monkeypatch.setenv("LAB_READY", setting)
    app = create_app()
    response = request(app)
    assert (response.status_code, response.json()) == (503, {"status": "not_ready"})
    version = request(app, "/version")
    assert (version.status_code, version.json()) == (200, {"version": "1.0.0"})


def test_restart_recovers(monkeypatch):
    fixture = Path(__file__).parents[1] / "fixtures" / "not-ready.conf"
    key, value = fixture.read_text().strip().split("=")
    monkeypatch.setenv(key, value)
    failed = create_app()
    monkeypatch.setenv(key, "1")
    assert request(failed).status_code == 503
    assert request(create_app()).status_code == 200


def test_read_only():
    app = create_app()
    assert request(app, method="POST").status_code == 405
    assert request(app, "/docs").status_code == 404
    assert request(app, "/missing").status_code == 404
