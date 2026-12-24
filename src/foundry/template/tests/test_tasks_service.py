import pytest

from app import db
from app.services import tasks


@pytest.fixture(autouse=True)
def temp_db(tmp_path):
    db.init(tmp_path / "test.db")
    yield
    db.close()


def test_create_and_list_sorted_by_due():
    tasks.create_task("Later", due="2027-03-01")
    tasks.create_task("Sooner", due="2027-01-01")
    tasks.create_task("Someday")
    assert [t["title"] for t in tasks.list_tasks()] == ["Sooner", "Later", "Someday"]


def test_search_and_status_filter():
    tasks.create_task("Pay invoice", status="done")
    tasks.create_task("Pay rent")
    assert [t["title"] for t in tasks.list_tasks(q="pay", status="todo")] == ["Pay rent"]


def test_update_delete_and_summary():
    task = tasks.create_task("Draft plan")
    assert tasks.update_task(task["id"], status="doing")["status"] == "doing"
    assert tasks.summary()["doing"] == 1
    tasks.delete_task(task["id"])
    assert tasks.get_task(task["id"]) is None
    with pytest.raises(LookupError):
        tasks.delete_task(task["id"])


def test_rejects_bad_input():
    with pytest.raises(tasks.TaskError):
        tasks.create_task("   ")
    with pytest.raises(tasks.TaskError):
        tasks.create_task("Ok", status="maybe")
    with pytest.raises(tasks.TaskError):
        tasks.create_task("Ok", due="next week")
    with pytest.raises(tasks.TaskError):
        tasks.create_task(42)
    with pytest.raises(tasks.TaskError):
        tasks.create_task("Ok", status=None)
