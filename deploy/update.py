"""Update the running app, the same way every time. For the always-on Linux machine, not a laptop.

python3 deploy/update.py            go to the newest main
python3 deploy/update.py --try      only test the newest main, and leave the app alone
python3 deploy/update.py --back     return to the version before the last update
python3 deploy/update.py --backup   only back up

An update tests the new version in a separate folder, backs up what Git doesn't hold, switches, restarts and
checks the running app. If the check fails, it goes back by itself. Code goes back through Git. The example case
goes back from the backup, because its files sit outside Git but must match the code.

It backs up .env, switch.json and cases/, and keeps the last three. calls/ is left out: an update never touches
it, and a copy would outlive a record you had deleted.
"""

import argparse
import fcntl
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

EXAMPLE = "1210"
PRIVATE = [".env", "switch.json", "cases"]
KEEP = 3
CALL_IS_RECENT = 120  # seconds since a call's record last changed
START_SECONDS = 60
STEADY_SECONDS = 8  # the service restarts a crashed app after 3, so a crash loop shows within this


class Stop(Exception):
    """Something isn't right, and the reason is worth reading."""


def say(text: str) -> None:
    """Even if the connection that started this has dropped, finish the job."""
    try:
        print(text, flush=True)
    except OSError:
        pass


def run(*command, cwd=None, env=None) -> str:
    done = subprocess.run([str(part) for part in command], cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode:
        raise Stop(f"This failed: {' '.join(map(str, command))}\n{(done.stdout + done.stderr)[-3000:]}")
    return done.stdout.strip()


class App:
    def __init__(self, folder: Path, service: str, backups: Path):
        self.folder, self.service, self.backups = folder, service, backups
        self.python = folder / ".venv/bin/python"

    def git(self, *command) -> str:
        return run("git", *command, cwd=self.folder)

    def commit(self) -> str:
        return self.git("rev-parse", "HEAD")

    def changed(self, old: str, new: str, *paths) -> bool:
        return bool(self.git("diff", "--name-only", old, new, "--", *paths))

    def port(self) -> int:
        return int(run(self.python, "-c", "import config; print(config.PORT)", cwd=self.folder))

    def systemd(self, name: str) -> str:
        return run("systemctl", "--user", "show", self.service, "-p", name, "--value")

    def check_it_is_ours(self) -> None:
        """So that a practice copy can never restart the real app."""
        runs_in = self.systemd("WorkingDirectory")
        if not runs_in or Path(runs_in).resolve() != self.folder:
            raise Stop(f"The service {self.service} runs in {runs_in or 'no folder'}, not {self.folder}.")

    def check_nothing_edited(self) -> None:
        if self.git("status", "--porcelain", "--untracked-files=no"):
            raise Stop("Files in the app's folder were edited by hand. Commit or undo that first.")

    def check_nobody_is_playing(self) -> None:
        records = [path.stat().st_mtime for path in (self.folder / "calls").glob("*.jsonl")]
        if records and time.time() - max(records) < CALL_IS_RECENT:
            raise Stop("Somebody may be on a call. Try again in a few minutes, or add --now to cut them off.")

    # The backup

    def saved(self) -> list[Path]:
        """Finished backups made by this script, oldest first. Nothing else in the folder counts."""
        return sorted(path.parent for path in self.backups.glob("update-*/about.json"))

    def back_up(self) -> Path:
        self.backups.mkdir(parents=True, exist_ok=True)
        place = self.backups / f"update-{datetime.now():%Y%m%d-%H%M%S-%f}"
        unfinished = self.backups / f"unfinished-{place.name}"
        unfinished.mkdir()
        for name in PRIVATE:
            source = self.folder / name
            if source.is_dir():
                shutil.copytree(source, unfinished / name)
            elif source.exists():
                shutil.copy2(source, unfinished / name)
        (unfinished / "packages.txt").write_text(run(self.python, "-m", "pip", "freeze"))
        (unfinished / "about.json").write_text(json.dumps({"commit": self.commit()}))
        unfinished.rename(place)
        for old in self.saved()[:-KEEP]:
            shutil.rmtree(old)
        say(f"Backed up to {place}")
        return place

    # Trying the new version

    def test(self, commit: str) -> None:
        """In one fixed folder, which is always deleted afterwards."""
        place = self.backups / "testing"
        shutil.rmtree(place, ignore_errors=True)
        place.mkdir(parents=True)
        try:
            pack = place / "code.tar"
            self.git("archive", "-o", pack, commit)
            code = place / "code"
            code.mkdir()
            run("tar", "-xf", pack, "-C", code)
            python = self.python
            if self.changed(self.commit(), commit, "requirements.txt", "requirements-dev.txt"):
                say("The packages changed, so installing the new ones to test with. This takes a while.")
                run(sys.executable, "-m", "venv", place / "venv")
                python = place / "venv/bin/python"
                run(python, "-m", "pip", "install", "-q", "-r", "requirements-dev.txt", cwd=code)
            say("Testing the new version.")
            files = sorted((code / "tests").glob("test_*.py"))
            if not files:
                raise Stop("The new version has no tests.")
            check = ["nice", python, "-m", "pytest", "-q", "-p", "no:cacheprovider"]
            # Most of a test's time is spent waiting, so three files at once leaves the app room to run.
            with ThreadPoolExecutor(3) as pool:
                results = list(pool.map(lambda file: run(*check, file, cwd=code), files))
            for file, result in zip(files, results):
                say(f"  {file.name}: {result.splitlines()[-1]}")
        finally:
            shutil.rmtree(place, ignore_errors=True)

    # The running app

    def lines(self, port: int) -> dict:
        """What the page is told. It can hold the phone number, so never print it."""
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/lines", timeout=5) as reply:
            return json.load(reply)

    def owns_port(self, pid: str, port: int) -> bool:
        listening = run("ss", "-Hltnp", f"sport = :{port}")
        return f"pid={pid}," in listening

    def should_be_open(self) -> bool:
        """The same reading as switch.py: anything unreadable counts as closed."""
        try:
            return json.loads((self.folder / "switch.json").read_text())["open"] is True
        except (OSError, ValueError, KeyError, TypeError):
            return False

    def problem(self, old_pid: str) -> str | None:
        """What is wrong with the running app, if anything."""
        port, reason = self.port(), "it never answered"
        until = time.monotonic() + START_SECONDS
        while time.monotonic() < until:
            time.sleep(1)
            if self.systemd("NRestarts") != "0":  # counted from our own restart
                return "it crashed"
            pid = self.systemd("MainPID")
            if pid in ("0", old_pid) or not self.owns_port(pid, port):
                continue
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as page:
                    page.read()
                lines = self.lines(port)
                if lines["open"] != self.should_be_open():
                    return "it doesn't follow the switch"
                if lines["open"] and not lines["browser"]:
                    return "the example case can't be played"
            except (OSError, ValueError, KeyError) as error:
                reason = f"the page failed: {error!r}"
                continue
            time.sleep(STEADY_SECONDS)
            if self.systemd("MainPID") != pid:
                return "it ran for a moment and then crashed"
            return None
        return reason

    def restart(self) -> str | None:
        pid = self.systemd("MainPID")
        run("systemctl", "--user", "restart", self.service)
        return self.problem(pid)

    # Moving between versions

    def go_to(self, commit: str) -> None:
        old = self.commit()
        self.git("reset", "--keep", commit)
        if self.changed(old, commit, "requirements.txt"):
            run(self.python, "-m", "pip", "install", "-q", "-r", "requirements.txt", cwd=self.folder)
        if self.changed(old, commit, "example"):
            run(self.python, "cases.py", "example", cwd=self.folder)
        if self.changed(old, commit, "example/ending.json"):
            say("The example's ending changed. Its recordings, ending-*.wav in the case's folder, may need making again.")
        if self.changed(old, commit, "deploy/family-mystery.service"):
            say("The service file changed. Copying it over is still up to you: see 'Keep it running' in the README.")

    def return_to(self, backup: Path) -> None:
        old, commit = self.commit(), json.loads((backup / "about.json").read_text())["commit"]
        self.git("reset", "--keep", commit)
        if self.changed(old, commit, "requirements.txt"):
            run(self.python, "-m", "pip", "install", "-q", "-r", backup / "packages.txt")
        # Only the example. A family's case made since the backup must survive.
        saved, current = backup / "cases" / EXAMPLE, self.folder / "cases" / EXAMPLE
        if saved.exists() and self.changed(old, commit, "example"):
            fresh = Path(tempfile.mkdtemp(dir=self.folder / "cases", prefix="returning-"))
            shutil.copytree(saved, fresh / EXAMPLE)
            if current.exists():
                current.rename(fresh / "replaced")
            (fresh / EXAMPLE).rename(current)
            shutil.rmtree(fresh)


def update(app: App, only_try: bool, now: bool) -> None:
    app.check_nothing_edited()
    app.git("fetch", "-q", "origin", "main")
    old, new = app.commit(), app.git("rev-parse", "FETCH_HEAD")
    if old == new:
        say("Already the newest version.")
        return
    if app.git("merge-base", old, new) != old:
        raise Stop("This version isn't part of main's history, so there is no plain way forward.")
    say(app.git("log", "--oneline", f"{old}..{new}"))
    app.test(new)
    if only_try:
        say("The tests pass. The app is as it was.")
        return
    if not now:
        app.check_nobody_is_playing()
    backup = app.back_up()
    try:
        app.go_to(new)
        problem = app.restart()
    except (Exception, KeyboardInterrupt) as error:
        problem = str(error) or repr(error)
    if problem:
        say(f"The new version isn't right: {problem}\nGoing back.")
        try:
            app.return_to(backup)
            again = app.restart()
        except Exception as error:
            again = str(error) or repr(error)
        if again:
            raise Stop(f"THE APP MAY BE DOWN. The old version didn't come back either: {again}\nThe backup is {backup}")
        raise Stop(f"The app is running the old version, {old[:7]}.")
    say(f"Updated to {new[:7]}, and it is running well. To undo: python3 deploy/update.py --back")


def back(app: App, now: bool) -> None:
    app.check_nothing_edited()
    here = app.commit()
    older = [b for b in app.saved() if json.loads((b / "about.json").read_text())["commit"] != here]
    if not older:
        raise Stop("There is no backup of another version to go back to.")
    if not now:
        app.check_nobody_is_playing()
    app.return_to(older[-1])
    problem = app.restart()
    if problem:
        raise Stop(f"THE APP IS DOWN: {problem}")
    say(f"Back at {app.commit()[:7]}, and it is running well.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Update the running app, or go back.")
    what = parser.add_mutually_exclusive_group()
    what.add_argument("--try", action="store_true", dest="only_try", help="only test the newest main")
    what.add_argument("--back", action="store_true", help="return to the version before the last update")
    what.add_argument("--backup", action="store_true", help="only back up")
    parser.add_argument("--now", action="store_true", help="even if somebody is on a call")
    parser.add_argument("--app", type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument("--service", default="family-mystery")
    parser.add_argument("--backups", type=Path, default=Path.home() / "backups/family-mystery")
    args = parser.parse_args()

    os.umask(0o077)
    signal.signal(signal.SIGHUP, signal.SIG_IGN)
    app = App(args.app.resolve(), args.service, args.backups.resolve())
    app.backups.mkdir(parents=True, exist_ok=True)
    with (app.backups / "lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise Stop("Another update is running.") from None
        app.check_it_is_ours()
        if args.backup:
            app.back_up()
        elif args.back:
            back(app, args.now)
        else:
            update(app, args.only_try, args.now)


if __name__ == "__main__":
    try:
        main()
    except Stop as reason:
        sys.exit(str(reason))
