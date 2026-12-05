import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import app.models  # noqa: F401  (registers all tables)
from app.core.database import Base, get_db
from app.main import app


@pytest.fixture(scope="session")
def engine():
    url = os.getenv("TEST_DATABASE_URL")
    # Safety guard: refuse to run against anything that is not a test database
    if not url or not url.rsplit("/", 1)[-1].endswith("_test"):
        pytest.fail("Set TEST_DATABASE_URL to a database whose name ends with _test")

    test_engine = create_engine(url, pool_pre_ping=True)
    Base.metadata.drop_all(test_engine)
    Base.metadata.create_all(test_engine)
    yield test_engine
    Base.metadata.drop_all(test_engine)
    test_engine.dispose()


@pytest.fixture()
def client(engine, tmp_path, monkeypatch):
    test_session = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    def override_get_db():
        db = test_session()
        try:
            yield db
        finally:
            db.close()

    # The app now uses the test database instead of the real one
    app.dependency_overrides[get_db] = override_get_db
    # Uploaded files go to a temporary folder, not your real uploads/
    monkeypatch.setattr("app.services.file_service.UPLOAD_DIR", str(tmp_path))

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    with engine.begin() as connection:
        for table in reversed(Base.metadata.sorted_tables):
            connection.execute(table.delete())


@pytest.fixture()
def create_user(client):
    def _create(email, password="Password123"):
        signup = client.post(
            "/auth/signup",
            json={"name": "Test User", "email": email, "password": password},
        )
        assert signup.status_code == 201, signup.text
        login = client.post("/auth/login", data={"username": email, "password": password})
        assert login.status_code == 200, login.text
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    return _create


@pytest.fixture()
def upload_document(client):
    def _upload(
        headers,
        name="notes.txt",
        content=b"Python is a popular programming language for web development.",
        content_type="text/plain",
    ):
        return client.post(
            "/documents/upload",
            headers=headers,
            files={"file": (name, content, content_type)},
        )

    return _upload