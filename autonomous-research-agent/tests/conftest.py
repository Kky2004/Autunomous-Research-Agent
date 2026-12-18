import socket

import pytest
from fastapi.testclient import TestClient

from backend.app.api.routes import services_factory
from backend.app.main import app
from tests.fakes import services


@pytest.fixture(autouse=True)
def no_real_services(monkeypatch):
    """Hide any real keys and refuse every connection that leaves this computer."""
    for name in ("GOOGLE_API_KEY", "TAVILY_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    real_connect = socket.socket.connect

    def local_only(sock, address):
        if isinstance(address, tuple) and address[0] not in ("127.0.0.1", "::1", "localhost"):
            raise RuntimeError(f"Test tried to reach the network: {address}")
        return real_connect(sock, address)

    monkeypatch.setattr(socket.socket, "connect", local_only)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def use_services():
    """Make the API use fake providers."""

    def install(fake=None):
        fake = fake or services()
        app.dependency_overrides[services_factory] = lambda: (lambda: fake)
        return fake

    yield install
    app.dependency_overrides.clear()
