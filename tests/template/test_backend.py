"""Render the template and exercise the generated app's backend in a subprocess.

Each scenario runs in its own interpreter so the generated `app` package is
imported fresh and never cached across tests (ruling R5: check mode, temp DB).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap

import pytest

from foundry.config import load_config

PROBE = textwrap.dedent(
    """
    import json, sys
    from app import create_app

    app = create_app()
    client = app.test_client()
    root = client.get("/")
    page = client.get("/tasks")
    reports = client.get("/reports")
    api = client.get("/api/tasks")
    print(json.dumps({
        "root_status": root.status_code,
        "root_location": root.headers.get("Location", ""),
        "page_status": page.status_code,
        "page_html": page.get_data(as_text=True),
        "reports_status": reports.status_code,
        "api_status": api.status_code,
        "api_items": api.get_json(),
    }))
    """
)


def _probe(project, scenario, script=PROBE, tmp_home=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("FOUNDRY_")}
    env.update({"FOUNDRY_CHECK": "1", "FOUNDRY_SCENARIO": scenario})
    if tmp_home is not None:  # make any accidental real-data-dir write land in tmp
        env.update({"HOME": str(tmp_home), "APPDATA": str(tmp_home), "USERPROFILE": str(tmp_home)})
    proc = subprocess.run(
        [sys.executable, "-c", script], cwd=project, env=env, capture_output=True, text=True, timeout=60
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout.strip().splitlines()[-1])


@pytest.fixture
def project(rendered_project):
    return rendered_project()


def test_many_scenario_lists_1200_tasks(project, tmp_path):
    result = _probe(project, "many", tmp_home=tmp_path / "home")
    assert result["page_status"] == 200
    assert result["reports_status"] == 200
    assert result["api_status"] == 200
    assert len(result["api_items"]) == 1200
    assert result["root_status"] in (301, 302) and result["root_location"].endswith("/tasks")
    assert not (tmp_path / "home").exists(), "check mode must not touch the real data dir"


def test_empty_scenario_has_no_tasks(project):
    result = _probe(project, "empty")
    assert result["page_status"] == 200
    assert result["api_items"] == []


def test_one_scenario_has_one_task(project):
    assert len(_probe(project, "one")["api_items"]) == 1


def test_messy_scenario_escapes_script_text(project):
    result = _probe(project, "messy")
    html = result["page_html"]
    assert result["page_status"] == 200
    assert "&lt;script&gt;" in html
    assert "<script>alert" not in html
    items = result["api_items"]
    assert any(len(t["title"]) == 300 for t in items)
    assert any(t["due"] is None for t in items)


API_SCRIPT = textwrap.dedent(
    """
    import json
    from app import create_app

    client = create_app().test_client()
    out = {}
    created = client.post("/api/tasks", json={"title": "Write report", "due": "2027-01-05"})
    out["create_status"] = created.status_code
    task = created.get_json()
    out["bad_create"] = client.post("/api/tasks", json={"title": "  "}).status_code
    patched = client.patch(f"/api/tasks/{task['id']}", json={"status": "done"})
    out["patched"] = patched.get_json()
    out["bad_patch"] = client.patch(f"/api/tasks/{task['id']}", json={"status": "nope"}).status_code
    out["search"] = [t["title"] for t in client.get("/api/tasks?q=report").get_json()]
    out["delete_status"] = client.delete(f"/api/tasks/{task['id']}").status_code
    out["missing_delete"] = client.delete(f"/api/tasks/{task['id']}").status_code
    out["missing_patch"] = client.patch("/api/tasks/99999", json={"status": "done"}).status_code
    out["non_string_title"] = client.post("/api/tasks", json={"title": 42}).status_code
    out["non_string_status"] = client.post("/api/tasks", json={"title": "Ok", "status": ["done"]}).status_code
    out["patch_no_body"] = client.patch("/api/tasks/1").status_code
    out["patch_list_body"] = client.patch("/api/tasks/1", json=["done"]).status_code
    print(json.dumps(out))
    """
)


def test_api_crud(project):
    out = _probe(project, "empty", script=API_SCRIPT)
    assert out["create_status"] == 201
    assert out["bad_create"] == 400
    assert out["patched"]["status"] == "done"
    assert out["bad_patch"] == 400
    assert out["search"] == ["Write report"]
    assert out["delete_status"] == 204
    assert out["missing_delete"] == 404
    assert out["missing_patch"] == 404
    assert out["non_string_title"] == 400
    assert out["non_string_status"] == 400
    assert out["patch_no_body"] == 400
    assert out["patch_list_body"] == 400


def test_template_has_no_unrendered_placeholders(project):
    for path in project.rglob("*"):
        if path.is_file() and path.suffix in {".py", ".toml", ".txt", ".html"}:
            assert "__APP_" not in path.read_text(encoding="utf-8"), path
            assert "__TEMPLATE_VERSION__" not in path.read_text(encoding="utf-8"), path


def test_rendered_foundry_toml_loads_with_defaults(project):
    cfg = load_config(project)
    assert cfg.app_name == "Demo App" and cfg.template_version == 1
    assert cfg.scenarios == ["empty", "one", "many", "messy"]
    assert cfg.review_fail_on == "never"


def test_generated_app_own_tests_pass(project):
    ini = (project / "pytest.ini").read_text(encoding="utf-8")
    assert "pythonpath = ." in ini and "testpaths = tests" in ini
    env = {k: v for k, v in os.environ.items() if not k.startswith("FOUNDRY_")}
    # -P keeps the cwd off sys.path, so this behaves like running bare `pytest`
    proc = subprocess.run(
        [sys.executable, "-P", "-m", "pytest", "-q", "-p", "no:cacheprovider"],
        cwd=project, env=env, capture_output=True, text=True, timeout=120,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "passed" in proc.stdout
