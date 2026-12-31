"""Check that pyproject.toml declares the project URLs."""

import tomllib
from pathlib import Path


def test_project_urls_present() -> None:
    data = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    urls = data["project"]["urls"]
    for key in ("Homepage", "Repository", "Issues"):
        assert urls[key].startswith("https://")
