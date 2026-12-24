# SPDX-License-Identifier: MIT
"""scripts/fetch_references.py leaves out what a pin says to leave out: this repository fetches no
source of a GPL emulator, and one page of Pan Docs ends in a listing of it (docs/provenance.md)."""

import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).parents[1] / "scripts"
PAGE = "src/Gameboy_Camera.md"


def git(folder: Path, *args: str) -> str:
    who = ("-c", "user.name=t", "-c", "user.email=t@example.invalid")
    return subprocess.run(
        ["git", "-C", str(folder), *who, *args], check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def fetch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """The script, with one pin: a repository made here, under Pan Docs' own list of paths."""
    spec = importlib.util.spec_from_file_location("fetch", SCRIPTS / "fetch_references.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    origin = tmp_path / "origin"
    (origin / "src").mkdir(parents=True)
    git(origin, "init", "-q")
    for name in ("README.md", "src/MBC1.md", PAGE):
        (origin / name).write_text(f"made here: {name}\n", encoding="utf-8")
    git(origin, "add", ".")
    git(origin, "commit", "-q", "-m", "three files")
    git(origin, "config", "uploadpack.allowFilter", "true")
    git(origin, "config", "uploadpack.allowAnySHA1InWant", "true")
    pins = json.loads((SCRIPTS / "pinned_repos.json").read_text(encoding="utf-8"))
    (pin,) = [p for p in pins if p["path"].endswith("/pandocs")]
    pin = {**pin, "url": origin.as_uri(), "rev": git(origin, "rev-parse", "HEAD")}
    (tmp_path / "pins.json").write_text(json.dumps([pin]), encoding="utf-8")
    monkeypatch.setattr(script, "ROOT", tmp_path)
    monkeypatch.setattr(script, "REPOS", tmp_path / "pins.json")
    script.origin, script.tree = origin, tmp_path / pin["path"]
    return script


def test_the_page_with_the_gpl_listing_is_not_fetched(fetch):
    assert fetch.fetch_repos(verify_only=False) == 0
    assert (fetch.tree / "README.md").exists() and (fetch.tree / "src/MBC1.md").exists()
    assert not (fetch.tree / PAGE).exists()
    page = git(fetch.origin, "rev-parse", f"HEAD:{PAGE}")
    objects = git(fetch.tree, "cat-file", "--batch-all-objects", "--batch-check")
    assert page not in objects  # nor is it in the clone's store
    assert fetch.fetch_repos(verify_only=True) == 0


def test_a_tree_fetched_earlier_with_the_page_is_an_error(fetch, capsys):
    fetch.fetch_repos(verify_only=False)
    (fetch.tree / PAGE).write_text("here", encoding="utf-8")
    for verify_only in (True, False):
        assert fetch.fetch_repos(verify_only) == 1
        assert f"pandocs/{PAGE} must not be here" in capsys.readouterr().out
