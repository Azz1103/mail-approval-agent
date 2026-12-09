from json import loads
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from mantis.main import create_app


@pytest.fixture
def sample():
    path = Path(__file__).parents[1] / "fixtures" / "email.json"
    return loads(path.read_text(encoding="utf-8"))


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("MANTIS_MODEL", raising=False)
    return TestClient(create_app(tmp_path))


def submit(client, sample):
    response = client.post("/tasks", json=sample)
    assert response.status_code == 200
    return response.json()


def confirm(client, task, decision="approve", **kwargs):
    response = client.post(f"/tasks/{task['task_id']}/review", json={"decision": decision, **kwargs})
    assert response.status_code == 200
    return response.json()


def test_approval(client, sample):
    task = submit(client, sample)
    assert task["status"] == "waiting_review"
    assert "已查到的资料：设备型号" in task["draft"]
    assert task["send_count"] == 0
    sent = confirm(client, task, edited_draft="这是人工审核后的正文。")
    assert sent["draft"] == "这是人工审核后的正文。"
    assert (sent["status"], sent["send_count"]) == ("sent", 1)


def test_rejection(client, sample):
    result = confirm(client, submit(client, sample), decision="reject")
    assert (result["status"], result["send_count"]) == ("rejected", 0)


def test_timeout_recovers(client, sample):
    task = submit(client, {**sample, "fail_once": True})
    assert (task["status"], task["attempts"]) == ("waiting_review", 2)


def test_duplicate_submission_and_approval(client, sample):
    task = submit(client, sample)
    assert submit(client, sample)["task_id"] == task["task_id"]
    assert confirm(client, task)["send_count"] == 1
    assert confirm(client, task)["send_count"] == 1


def test_missing_details(client, sample):
    task = submit(client, {**sample, "subject": "补件", "body": "补件：设备型号"})
    assert task["status"] == "needs_info"
    assert task["send_count"] == 0


def test_resume_after_restart(tmp_path, monkeypatch, sample):
    monkeypatch.delenv("MANTIS_MODEL", raising=False)
    original_client = TestClient(create_app(tmp_path))
    task = submit(original_client, sample)
    restarted_client = TestClient(create_app(tmp_path))
    snapshot = restarted_client.get(f"/tasks/{task['task_id']}").json()
    assert snapshot["status"] == "waiting_review"
    assert confirm(restarted_client, task)["send_count"] == 1
