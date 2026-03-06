import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import main
from database import get_db
from models.base import Base


@pytest.fixture()
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    main.app.dependency_overrides[get_db] = override_get_db
    main.engine = test_engine

    with TestClient(main.app) as test_client:
        yield test_client

    main.app.dependency_overrides.clear()


def test_register_driver(client):
    payload = {"name": "Test User", "email": "test@example.com", "password": "secret"}
    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["message"] == "registered"
    assert isinstance(body["driver_id"], int)


def test_login_driver(client):
    payload = {"name": "Login User", "email": "login@example.com", "password": "secret"}
    client.post("/api/auth/register", json=payload)

    response = client.post(
        "/api/auth/login",
        data={"username": payload["email"], "password": payload["password"]},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
