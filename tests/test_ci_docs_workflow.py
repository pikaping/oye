"""Tests for the docs CI workflow definition."""

from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = ROOT / "ci" / "docs.yml"


def _load() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def _triggers(data: dict) -> dict:
    # PyYAML (YAML 1.1) parses the bare key `on` as True.
    return data.get("on", data.get(True))


def _steps(job: dict) -> list[dict]:
    return job["steps"]


def test_workflow_exists_and_is_valid_yaml() -> None:
    assert WORKFLOW.is_file()
    assert isinstance(_load(), dict)


def test_triggers_on_pull_request_and_push_to_main() -> None:
    triggers = _triggers(_load())
    assert "pull_request" in triggers
    assert triggers["push"]["branches"] == ["main"]


def test_top_level_permissions_are_read_only() -> None:
    assert _load()["permissions"] == {"contents": "read"}


def test_installs_docs_extra() -> None:
    runs = [s.get("run", "").strip() for s in _steps(_load()["jobs"]["build"])]
    assert 'pip install -e ".[docs]"' in runs


def test_builds_strict() -> None:
    runs = [s.get("run", "").strip() for s in _steps(_load()["jobs"]["build"])]
    assert "mkdocs build --strict" in runs


def test_uses_python_312() -> None:
    versions = [
        str(s["with"]["python-version"])
        for s in _steps(_load()["jobs"]["build"])
        if "with" in s and "python-version" in s["with"]
    ]
    assert "3.12" in versions


def test_deploy_only_on_push_to_main() -> None:
    deploy = _load()["jobs"]["deploy"]
    assert "github.event_name == 'push'" in deploy["if"]
    assert "refs/heads/main" in deploy["if"]


def test_deploy_has_minimal_pages_permissions() -> None:
    assert _load()["jobs"]["deploy"]["permissions"] == {
        "pages": "write",
        "id-token": "write",
    }


def test_build_job_has_no_write_permissions() -> None:
    assert "permissions" not in _load()["jobs"]["build"]


def test_does_not_reference_secrets() -> None:
    assert "secrets." not in WORKFLOW.read_text(encoding="utf-8")


def test_notes_mention_moving_workflow() -> None:
    notes = (ROOT / "NOTES.md").read_text(encoding="utf-8")
    assert "ci/docs.yml" in notes
    assert "mkdocs serve" in notes
