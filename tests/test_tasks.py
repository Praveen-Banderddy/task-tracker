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


def test_users_cannot_access_each_others_tasks():
    with TestClient(main.app) as client:
        password = "test-password-123"
        usernames = [f"test_user_{os.urandom(4).hex()}" for _ in range(2)]
        headers_by_user = []

        for username in usernames:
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
            headers_by_user.append({"Authorization": f"Bearer {token}"})

        owner_headers, other_user_headers = headers_by_user
        create_response = client.post(
            "/tasks",
            json={"title": "Private test task", "notes": "Only for account one"},
            headers=owner_headers,
        )
        assert create_response.status_code == 200
        task_id = create_response.json()["id"]

        other_tasks_response = client.get("/tasks", headers=other_user_headers)
        assert other_tasks_response.status_code == 200
        assert task_id not in [task["id"] for task in other_tasks_response.json()]

        update_response = client.put(
            f"/tasks/{task_id}",
            json={"title": "Changed by another account"},
            headers=other_user_headers,
        )
        assert update_response.status_code == 404

        delete_response = client.delete(
            f"/tasks/{task_id}",
            headers=other_user_headers,
        )
        assert delete_response.status_code == 404

        owner_tasks_response = client.get("/tasks", headers=owner_headers)
        assert owner_tasks_response.status_code == 200
        owner_task = next(task for task in owner_tasks_response.json() if task["id"] == task_id)
        assert owner_task["title"] == "Private test task"
        assert owner_task["notes"] == "Only for account one"


def test_completing_monthly_task_creates_next_occurrence():
    with TestClient(main.app) as client:
        username = f"test_user_{os.urandom(4).hex()}"
        password = "test-password-123"
        client.post(
            "/auth/register",
            json={"username": username, "password": password},
        )
        login_response = client.post(
            "/auth/login",
            json={"username": username, "password": password},
        )
        assert login_response.status_code == 200
        headers = {
            "Authorization": f"Bearer {login_response.json()['access_token']}"
        }

        create_response = client.post(
            "/tasks",
            json={
                "title": "Monthly test task",
                "notes": "Carry these notes forward",
                "due_date": "2099-01-31",
                "priority": "high",
                "category": "Study",
                "recurrence": "monthly",
            },
            headers=headers,
        )
        assert create_response.status_code == 200
        original_task_id = create_response.json()["id"]

        complete_response = client.put(
            f"/tasks/{original_task_id}",
            json={"done": True},
            headers=headers,
        )
        assert complete_response.status_code == 200
        next_task_id = complete_response.json()["next_task_id"]
        assert next_task_id is not None

        tasks_response = client.get("/tasks", headers=headers)
        assert tasks_response.status_code == 200
        next_task = next(task for task in tasks_response.json() if task["id"] == next_task_id)
        assert next_task["title"] == "Monthly test task"
        assert next_task["notes"] == "Carry these notes forward"
        assert next_task["due_date"] == "2099-02-28"
        assert next_task["priority"] == "high"
        assert next_task["category"] == "Study"
        assert next_task["recurrence"] == "monthly"
        assert next_task["done"] is False
