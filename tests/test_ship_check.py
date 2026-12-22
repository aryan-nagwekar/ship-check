"""Tests for the script. The main promise: it never prints READY without a real passing test run."""
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "skill/ship-check/scripts/ship_check.py"
GOOD_TEST = "def test_ok():\n    assert True\n"


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                   check=True, capture_output=True)


def commit(repo, files):
    for name, text in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "x")


def check(repo, *args):
    p = subprocess.run([sys.executable, str(SCRIPT), "--repo", str(repo), *args], capture_output=True, text=True)
    return p.returncode, p.stdout


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-qb", "main")
    commit(tmp_path, {"tests/test_a.py": GOOD_TEST, ".gitignore": "__pycache__\n.pytest_cache\n", "app.py": "x = 1\n"})
    git(tmp_path, "checkout", "-qb", "change")
    return tmp_path


def test_ready_when_tests_pass_and_nothing_is_flagged(repo):
    commit(repo, {"README.md": "hello\n"})
    code, out = check(repo)
    assert code == 0 and "ALLOWED: READY" in out and "1 passed" in out


@pytest.mark.parametrize("test_file, status", [
    ("def test_ok():\n    assert False\n", "FAILED"),
    ("import not_a_real_package\n" + GOOD_TEST, "NOT RUN"),
    ("import pytest\n@pytest.mark.skip\n" + GOOD_TEST, "NOT RUN"),
    ("x = 1\n", "NOT RUN"),
])
def test_never_ready_without_a_passing_test(repo, test_file, status):
    commit(repo, {"tests/test_a.py": test_file})
    code, out = check(repo)
    assert code == 2 and f"TESTS       {status}" in out


@pytest.mark.parametrize("command", ["true", "no-such-command-here", "false", f"{sys.executable} -c 'import time; time.sleep(9)'"])
def test_never_ready_when_the_command_proves_nothing(repo, command):
    commit(repo, {"README.md": "hello\n"})
    assert check(repo, "--test-cmd", command, "--timeout", "1")[0] == 2


def test_not_ready_when_repo_has_no_tests(repo):
    git(repo, "rm", "-rq", "tests")
    commit(repo, {"README.md": "hello\n"})
    assert check(repo)[0] == 2


def test_not_ready_with_uncommitted_files(repo):
    commit(repo, {"README.md": "hello\n"})
    (repo / "extra.py").write_text("x = 1\n")
    assert check(repo)[0] == 2


def test_secret_blocks_and_is_never_printed(repo):
    commit(repo, {"app.py": 'API_TOKEN = "made-up-value-12345"\n'})
    code, out = check(repo)
    assert code == 2 and "[SECRET] app.py:1" in out and "made-up-value" not in out


def test_flags_money_client_data_and_missing_tests(repo):
    commit(repo, {"app.py": "budget = 5\nprint(contact)\n"})
    code, out = check(repo)
    assert code == 1
    assert "[MONEY] app.py:1" in out and "[CLIENT DATA] app.py:2" in out and "[NO TEST CHANGED] app.py" in out


def test_flags_skipped_and_removed_tests(repo):
    commit(repo, {"tests/test_a.py": GOOD_TEST + "import pytest\n@pytest.mark.skip\ndef test_b():\n    pass\n"})
    git(repo, "branch", "-f", "main")
    commit(repo, {"tests/test_a.py": "import pytest\n@pytest.mark.skipif(True, reason='x')\ndef test_b():\n    pass\n\n\ndef test_c():\n    pass\n"})
    out = check(repo)[1]
    assert "[TEST SKIPPED]" in out and "[TEST REMOVED OR CHANGED]" in out


def test_deleted_test_file_is_flagged(repo):
    commit(repo, {"tests/test_b.py": GOOD_TEST})
    git(repo, "branch", "-f", "main")
    git(repo, "rm", "-q", "tests/test_b.py")
    commit(repo, {})
    assert "[TEST REMOVED OR CHANGED] tests/test_b.py" in check(repo)[1]


def test_stops_when_there_is_nothing_to_check(repo):
    assert check(repo)[0] == 3
    assert check(repo, "--base", "no-such-branch")[0] == 3
