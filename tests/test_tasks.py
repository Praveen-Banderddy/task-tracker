import atexit
import os
import shutil
import tempfile
from pathlib import Path

# Keep test data outside the project and separate from the app's normal database.
_TEST_DATABASE_DIR = tempfile.mkdtemp(prefix="task_tracker_tests_")
atexit.register(shutil.rmtree, _TEST_DATABASE_DIR, ignore_errors=True)
os.environ["SECRET_KEY"] = "test-only-secret-key-for-local-pytest-2026-not-production"
os.environ["DATABASE_URL"] = ""
os.environ["DATABASE_PATH"] = str(Path(_TEST_DATABASE_DIR) / "test_tasks.db")

from fastapi.testclient import TestClient

import main


def test_task_notes_can_be_created_updated_and_listed():
    with TestClient(main.app) as client:
        username = f"test_user_{os.urandom(4).hex()}"
        password = "test-password-123"

        register_response = client.post(
            "/auth/register",
            json={"username": username, "password": password},
        )
        assert register_response.status_code == 201

        login_response = client.post(
            "/auth/login",
            json={"username": username, "password": password},
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        create_response = client.post(
            "/tasks",
            json={"title": "Test notes", "notes": "Initial note"},
            headers=headers,
        )
        assert create_response.status_code == 200
        task = create_response.json()
        assert task["notes"] == "Initial note"

        update_response = client.put(
            f"/tasks/{task['id']}",
            json={"notes": "Updated note"},
            headers=headers,
        )
        assert update_response.status_code == 200
        assert update_response.json()["notes"] == "Updated note"

        list_response = client.get("/tasks", headers=headers)
        assert list_response.status_code == 200
        saved_task = next(item for item in list_response.json() if item["id"] == task["id"])
        assert saved_task["notes"] == "Updated note"
