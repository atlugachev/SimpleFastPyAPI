from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from main import app
from app.database import get_db
from app.models import Base


# Отдельная временная база для тестирования
SQLALCHEMY_DATABASE_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def teardown_function():
    Base.metadata.drop_all(bind=engine)


def test_create_user():
    response = client.post(
        "/users/",
        json={
            "name": "Ivan",
            "email": "ivan@example.com",
            "password": "123456"
        }
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Ivan"
    assert response.json()["email"] == "ivan@example.com"


def test_get_all_users():
    client.post(
        "/users/",
        json={
            "name": "Ivan",
            "email": "ivan@example.com",
            "password": "123456"
        }
    )

    response = client.get("/users/")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_user():
    created = client.post(
        "/users/",
        json={
            "name": "Ivan",
            "email": "ivan@example.com",
            "password": "123456"
        }
    )

    user_id = created.json()["id"]
    response = client.get(f"/users/{user_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Ivan"


def test_update_user():
    created = client.post(
        "/users/",
        json={
            "name": "Ivan",
            "email": "ivan@example.com",
            "password": "123456"
        }
    )

    user_id = created.json()["id"]

    response = client.put(
        f"/users/{user_id}",
        json={
            "name": "Petr",
            "email": "petr@example.com"
        }
    )

    assert response.status_code == 200

    updated = client.get(f"/users/{user_id}")

    assert updated.json()["name"] == "Petr"
    assert updated.json()["email"] == "petr@example.com"


def test_delete_user():
    created = client.post(
        "/users/",
        json={
            "name": "Ivan",
            "email": "ivan@example.com",
            "password": "123456"
        }
    )

    user_id = created.json()["id"]
    response = client.delete(f"/users/{user_id}")

    assert response.status_code == 200

    deleted = client.get(f"/users/{user_id}")

    assert deleted.status_code == 404


def test_get_nonexistent_user():
    response = client.get("/users/9999")

    assert response.status_code == 404