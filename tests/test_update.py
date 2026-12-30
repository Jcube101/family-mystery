"""The parts of deploy/update.py that move files. Restarting a real service needs a real machine, so it isn't tested here."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("fcntl", reason="the update script is for Linux")

spec = importlib.util.spec_from_file_location("update", Path(__file__).parent.parent / "deploy/update.py")
update = importlib.util.module_from_spec(spec)
spec.loader.exec_module(update)


def git(folder, *command):
    who = ["-c", "user.name=Test", "-c", "user.email=test@example.com"]
    return subprocess.run(["git", *who, *command], cwd=folder, check=True, capture_output=True, text=True).stdout.strip()


def commit(folder, text):
    (folder / "example/case.json").write_text(text)
    git(folder, "add", "example")
    git(folder, "commit", "-qm", text)
    return git(folder, "rev-parse", "HEAD")


@pytest.fixture
def app(tmp_path):
    folder = tmp_path / "app"
    (folder / "example").mkdir(parents=True)
    git(folder, "init", "-q", "-b", "main")
    commit(folder, "old")
    (folder / "cases/1210").mkdir(parents=True)
    (folder / "cases/1210/case.json").write_text("old")
    (folder / ".env").write_text("KEY=made-up")
    app = update.App(folder, "no-such-service", tmp_path / "backups")
    app.python = sys.executable
    return app


def test_going_back_restores_the_example_and_spares_newer_cases(app):
    old = app.commit()
    backup = app.back_up()
    commit(app.folder, "new")
    (app.folder / "cases/1210/case.json").write_text("new")
    (app.folder / "cases/1210/extra.json").write_text("new")
    (app.folder / "cases/2000").mkdir()

    app.return_to(backup)

    assert app.commit() == old
    assert (app.folder / "cases/1210/case.json").read_text() == "old"
    assert sorted(path.name for path in (app.folder / "cases").rglob("*")) == ["1210", "2000", "case.json"]


def test_only_its_own_three_newest_backups_are_kept(app):
    (app.backups / "keep").mkdir(parents=True)
    made = [app.back_up() for _ in range(5)]
    assert app.saved() == made[-3:]
    assert (app.backups / "keep").exists()
    assert (made[-1] / ".env").exists()
    assert json.loads((made[-1] / "about.json").read_text()) == {"commit": app.commit()}


def test_refuses_when_files_were_edited_by_hand(app):
    app.check_nothing_edited()
    (app.folder / "example/case.json").write_text("edited")
    with pytest.raises(update.Stop):
        app.check_nothing_edited()


def test_refuses_a_service_that_runs_in_another_folder(app, monkeypatch):
    monkeypatch.setattr(app, "systemd", lambda name: "/somewhere/else")
    with pytest.raises(update.Stop):
        app.check_it_is_ours()


def test_refuses_while_somebody_may_be_on_a_call(app):
    app.check_nobody_is_playing()
    (app.folder / "calls").mkdir()
    (app.folder / "calls/now.jsonl").write_text("{}")
    with pytest.raises(update.Stop):
        app.check_nobody_is_playing()
