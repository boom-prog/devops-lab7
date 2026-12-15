import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ.setdefault("DB_ADDR", "localhost")
os.environ.setdefault("DB_USER", "postgres")
os.environ.setdefault("DB_PASSWORD", "postgres")
os.environ.setdefault("DB_NAME", "test_db")

from user_backend.__main__ import app
from user_backend.models.base import Base
from importlib import import_module
user = import_module("user_backend.routers.user")

from sqlalchemy.pool import StaticPool

engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

Session = sessionmaker(bind=engine)


@pytest.fixture(autouse=True)
def setup_database(monkeypatch):
    Base.metadata.create_all(engine)
    monkeypatch.setattr(user, "Database", Session)
    yield
    Base.metadata.drop_all(engine)


client = TestClient(app)
URL = "/api/v1/users"
DATA = {"name": "Ivan Ivanov", "age": 20, "male": True}


def create_test_user():
    response = client.post(URL + "/", json=DATA)
    assert response.status_code == 201
    return response.json()


def test_get_existed_user():
    user_id = create_test_user()
    response = client.get(f"{URL}/{user_id}")
    assert response.status_code == 200
    assert response.json() == {"id": user_id, **DATA}


def test_get_unexisted_user():
    response = client.get(f"{URL}/99999")
    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_create_user():
    user_id = create_test_user()
    assert isinstance(user_id, int)

    response = client.get(f"{URL}/{user_id}")
    assert response.status_code == 200
    assert response.json()["name"] == DATA["name"]


def test_create_user_invalid_data():
    response = client.post(
        URL + "/",
        json={"name": "Test", "age": "invalid"},
    )
    assert response.status_code == 422


def test_update_user_name():
    user_id = create_test_user()

    response = client.put(
        f"{URL}/{user_id}",
        json={"name": "New Name"},
    )
    assert response.status_code == 204

    response = client.get(f"{URL}/{user_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "New Name"


def test_delete_user():
    user_id = create_test_user()

    response = client.delete(
        URL,
        params={"user_id": user_id},
    )
    assert response.status_code == 204

    response = client.get(f"{URL}/{user_id}")
    assert response.status_code == 404

