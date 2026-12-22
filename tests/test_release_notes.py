import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


spec = importlib.util.spec_from_file_location(
    "release_notes", Path(__file__).resolve().parents[1] / "scripts/release_notes.py"
)
worker = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = worker
spec.loader.exec_module(worker)


class ReleaseNotesTests(unittest.TestCase):
    def test_groups_conventional_commits_into_ordered_sections(self):
        commits = [
            worker.Commit("aaaa111", "fix(qqmusic): switch playlist API to musicu dissinfo"),
            worker.Commit("bbbb222", "feat(api)!: replace legacy endpoint"),
            worker.Commit("cccc333", "perf(voice): reduce audio buffer copies"),
            worker.Commit("dddd444", "chore: tidy workflow"),
            worker.Commit("eeee555", "Update README without prefix"),
        ]

        body = worker.generate_release_notes(
            commits,
            version="v0.1.18",
            previous_tag="v0.1.17",
            repository="HITM1ss/QQmusicTSBot",
        )

        self.assertEqual(
            "\n".join(
                [
                    "### 新功能",
                    "",
                    "- **api**: replace legacy endpoint (`bbbb222`)",
                    "",
                    "### 问题修复",
                    "",
                    "- **qqmusic**: switch playlist API to musicu dissinfo (`aaaa111`)",
                    "",
                    "### 性能优化",
                    "",
                    "- **voice**: reduce audio buffer copies (`cccc333`)",
                    "",
                    "### 其他更新",
                    "",
                    "- tidy workflow (`dddd444`)",
                    "- Update README without prefix (`eeee555`)",
                    "",
                    "**完整变更**：[v0.1.17...v0.1.18]"
                    "(https://github.com/HITM1ss/QQmusicTSBot/compare/v0.1.17...v0.1.18)",
                    "",
                ]
            ),
            body,
        )

    def test_omits_compare_link_without_previous_tag(self):
        body = worker.generate_release_notes(
            [worker.Commit("aaaa111", "feat: first feature")],
            version="v0.1.0",
            repository="HITM1ss/QQmusicTSBot",
        )

        self.assertEqual("### 新功能\n\n- first feature (`aaaa111`)\n", body)

    def test_empty_release_has_fallback_message(self):
        body = worker.generate_release_notes([], version="v0.1.0")

        self.assertEqual("本次发布没有新的提交。\n", body)


class ReleaseNotesGitTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.repo = Path(self._temp_dir.name)
        self._git("init", "-q")
        self._git("config", "user.name", "Release Notes Test")
        self._git("config", "user.email", "release-notes@example.test")
        self._git("config", "commit.gpgsign", "false")

    def tearDown(self) -> None:
        self._temp_dir.cleanup()

    def _git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", "-C", str(self.repo), *args],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        return result.stdout.strip()

    def _commit(self, name: str, message: str) -> None:
        (self.repo / name).write_text(message, encoding="utf-8")
        self._git("add", name)
        self._git("commit", "-q", "-m", message)

    def _run_cli(self, *args: str) -> int:
        previous_cwd = Path.cwd()
        os.chdir(self.repo)
        try:
            return worker.main(list(args))
        finally:
            os.chdir(previous_cwd)

    def test_cli_collects_commits_since_previous_tag(self) -> None:
        self._commit("first.txt", "feat: initial feature")
        self._git("tag", "v0.1.0")
        self._commit("second.txt", "fix: later fix")
        self._commit("third.txt", "chore: docs tweak")
        head_hash = self._git("rev-parse", "--short", "HEAD")
        fix_hash = self._git("rev-parse", "--short", "HEAD~1")
        output = self.repo / "dist" / "release-notes.md"

        exit_code = self._run_cli(
            "--version",
            "v0.1.1",
            "--previous-tag",
            "v0.1.0",
            "--repository",
            "owner/repo",
            "--output",
            str(output),
        )

        self.assertEqual(0, exit_code)
        self.assertEqual(
            "\n".join(
                [
                    "### 问题修复",
                    "",
                    f"- later fix (`{fix_hash}`)",
                    "",
                    "### 其他更新",
                    "",
                    f"- docs tweak (`{head_hash}`)",
                    "",
                    "**完整变更**：[v0.1.0...v0.1.1]"
                    "(https://github.com/owner/repo/compare/v0.1.0...v0.1.1)",
                    "",
                ]
            ),
            output.read_text(encoding="utf-8"),
        )

    def test_cli_skips_merge_commits(self) -> None:
        self._commit("base.txt", "feat: initial feature")
        self._git("tag", "v0.1.0")
        default_branch = self._git("rev-parse", "--abbrev-ref", "HEAD")
        self._git("checkout", "-q", "-b", "feature")
        self._commit("feature.txt", "fix: feature fix")
        self._git("checkout", "-q", default_branch)
        self._commit("main.txt", "chore: main tweak")
        self._git("merge", "-q", "--no-ff", "-m", "Merge branch 'feature'", "feature")
        output = self.repo / "release-notes.md"

        exit_code = self._run_cli(
            "--version",
            "v0.1.1",
            "--previous-tag",
            "v0.1.0",
            "--repository",
            "owner/repo",
            "--output",
            str(output),
        )

        self.assertEqual(0, exit_code)
        body = output.read_text(encoding="utf-8")
        self.assertNotIn("Merge branch", body)
        self.assertIn("- feature fix (`", body)
        self.assertIn("- main tweak (`", body)


if __name__ == "__main__":
    unittest.main()
