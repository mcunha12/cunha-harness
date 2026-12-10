import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(HERE), "scripts")
sys.path.insert(0, SCRIPTS)

import devstate  # noqa: E402
import task_watch  # noqa: E402

STALL_S = 1200
POLL_S = 600


def _git(cwd, *args):
    subprocess.run(["git", "-C", cwd, *args], check=True, capture_output=True)


class TaskWatchTest(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.mkdtemp()
        _git(self.repo, "init", "-q", "-b", "main")
        _git(self.repo, "config", "user.email", "dev@exemplo.com")
        _git(self.repo, "config", "user.name", "dev")
        self._write(self.repo, "0")
        _git(self.repo, "add", "a.ts")
        _git(self.repo, "commit", "-q", "-m", "base")
        self.feature = tempfile.mkdtemp()
        state = devstate.init(self.feature, "x", {"r": {"path": self.repo, "feature_branch": "feat/x", "base": "main"}})
        state = devstate.set_task_status(devstate.set_phase(state, "execution"), "T1", "running")
        devstate._save(self.feature, state)
        with open(os.path.join(self.feature, "plan.json"), "w") as f:
            json.dump({"tasks": [{"id": "T1", "repo": "r"}]}, f)
        self.now = 0
        self.polls = 0

    def _write(self, folder, content):
        with open(os.path.join(folder, "a.ts"), "w") as f:
            f.write(f"export const v = {content};\n")

    def _run(self, on_poll, max_polls=10):
        def fake_sleep(_seconds):
            self.now += POLL_S
            self.polls += 1
            on_poll()
        return task_watch.watch(self.feature, STALL_S, POLL_S, clock=lambda: self.now, sleep=fake_sleep, max_polls=max_polls)

    def _finish_task_at(self, poll):
        if self.polls == poll:
            devstate._save(self.feature, devstate.set_task_status(devstate.load(self.feature), "T1", "done"))

    def test_task_without_change_is_reported_stalled(self):
        code, lines = self._run(lambda: None)
        self.assertEqual(code, 3)
        self.assertIn("PARADA T1", lines[0])

    def test_editing_task_is_not_stalled_and_watch_ends_when_task_done(self):
        def edit():
            self._write(self.repo, self.polls)
            self._finish_task_at(5)
        code, _ = self._run(edit)
        self.assertEqual(code, 0)

    def test_feature_with_pending_task_and_nothing_running_ends_after_stall(self):
        devstate._save(self.feature, devstate.set_task_status(devstate.load(self.feature), "T1", "pending"))
        code, lines = self._run(lambda: None)
        self.assertEqual((code, lines), (0, []))
        self.assertEqual(self.now, STALL_S)

    def test_change_inside_task_worktree_counts(self):
        worktree = os.path.join(tempfile.mkdtemp(), "wt")
        _git(self.repo, "worktree", "add", "-q", worktree, "-b", "dev/x/T1")

        def edit_worktree():
            self._write(worktree, self.polls)
            self._finish_task_at(5)
        code, _ = self._run(edit_worktree)
        self.assertEqual(code, 0)

    def test_heavy_lock_running_in_task_dir_counts_as_activity(self):
        env = dict(os.environ, DEV_HEAVY_DIR=tempfile.mkdtemp())
        lock = subprocess.Popen([os.path.join(SCRIPTS, "heavy_lock.sh"), "sleep", "30"], cwd=self.repo, env=env,
                                start_new_session=True)
        try:
            time.sleep(0.5)
            code, lines = self._run(lambda: None, max_polls=4)
        finally:
            os.killpg(lock.pid, signal.SIGTERM)
            lock.wait()
        self.assertIsNone(code, lines)


if __name__ == "__main__":
    unittest.main()
