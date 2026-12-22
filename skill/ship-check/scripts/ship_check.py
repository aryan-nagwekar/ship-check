#!/usr/bin/env python3
"""Run a branch's tests, scan its diff, and print the best verdict the evidence allows.

Usage: ship_check.py [--repo PATH] [--base BRANCH] [--test-cmd "CMD"] [--timeout SECONDS]
Exit code: 0 READY, 1 NEEDS REVIEW, 2 NOT READY, 3 the check itself could not start.

Runs the branch's own test code, so only point it at code you would run anyway.
"""
import argparse
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

SECRET = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"\b(?:gh[pousr]_|github_pat_|sk-|xox[abprs]-|AIza)[\w-]{16,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"""(?i)[\w-]*(?:secret|token|passw(?:or)?d|api_?key|access_?key)[\w-]*["']?\s*[:=]\s*["'][^"'\s]{8,}["']"""),
]
MONEY = re.compile(r"(?i)budget|spend|\bbid|fee|invoice|billing|price|cost|\bcap\b|_cap\b|markup|margin|discount|refund")
CLIENT = re.compile(r"(?i)e-?mail|phone|contact|address|customer|client_?(?:id|name|data)|\bssn\b|password")
SKIP = re.compile(r"(?i)\bskip(?:if|test)?\b|\bxfail\b|\b(?:it|test|describe)\.(?:skip|only)\b|\bxit\(")
CODE = {".py", ".js", ".jsx", ".ts", ".tsx", ".rb", ".go", ".java", ".php", ".sql", ".sh"}
TEXT_ONLY = {".md", ".rst", ".txt"}


def git(repo, *args):
    p = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, errors="replace")
    if p.returncode:
        print(f"ship-check could not start: git {' '.join(args)}\n{p.stderr.strip()}")
        sys.exit(3)
    return p.stdout


def is_test(path):
    p = Path(path)
    return bool({"tests", "test", "__tests__"} & set(p.parts[:-1])) or bool(
        re.search(r"(^test_|_test\.|\.test\.|\.spec\.)", p.name))


def redact(text):
    for pattern in SECRET:
        text = pattern.sub("[REDACTED]", text)
    return text


def find_test_command(repo):
    package = repo / "package.json"
    if package.exists() and json.loads(package.read_text()).get("scripts", {}).get("test"):
        return ["npm", "test"]
    if any(repo.glob("test*/**/test_*.py")) or any(repo.glob("test_*.py")):
        return [sys.executable, "-m", "pytest", "-q"]
    return None


def run_tests(repo, command, timeout):
    """Return (status, detail, output). Only PASSED counts as proof."""
    if not command:
        return "NOT RUN", "no test command found; pass --test-cmd", ""
    try:
        p = subprocess.run(command, cwd=repo, capture_output=True, text=True, errors="replace", timeout=timeout)
    except FileNotFoundError:
        return "NOT RUN", f"command not found: {command[0]}", ""
    except subprocess.TimeoutExpired:
        return "NOT RUN", f"stopped after {timeout}s without finishing", ""
    output = (p.stdout + p.stderr).strip()
    if p.returncode:
        # pytest uses 2-5 when it stops before running tests, such as on a broken import.
        never_ran = p.returncode in (126, 127) or "No module named pytest" in output or (
            "pytest" in command and p.returncode in (2, 3, 4, 5))
        if never_ran:
            return "NOT RUN", f"stopped with exit code {p.returncode} before tests could run", output
        return "FAILED", f"exit code {p.returncode}", output
    # A green exit code with nothing executed is not proof of anything.
    if not output or re.search(r"(?i)no tests? (?:ran|found|collected)|\bran 0 tests|\btests:?\s+0\b", output) or (
            re.search(r"\d+ (?:skipped|deselected)", output) and not re.search(r"[1-9]\d* pass", output)):
        return "NOT RUN", "the command succeeded but no test executed", output
    return "PASSED", "exit code 0", output


def changed_lines(diff):
    """Yield (path, line number, '+' or '-', text) for each changed line."""
    old_path = path = None
    old = new = 0
    in_hunk = False
    for line in diff.splitlines():
        if line.startswith("diff --git"):
            in_hunk = False
        elif not in_hunk and line.startswith("--- "):
            old_path = line[4:].removeprefix("a/")
        elif not in_hunk and line.startswith("+++ "):
            path = line[4:].removeprefix("b/")
            path = old_path if path == "/dev/null" else path
        elif m := re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)", line):
            old, new, in_hunk = int(m[1]), int(m[2]), True
        elif in_hunk and line.startswith("+"):
            yield path, new, "+", line[1:]
            new += 1
        elif in_hunk and line.startswith("-"):
            yield path, old, "-", line[1:]
            old += 1


def scan(diff, files):
    flags = []
    for path, number, sign, text in changed_lines(diff):
        def flag(kind):
            flags.append((kind, f"{path}:{number}", sign, redact(text.strip())[:110]))

        if sign == "+" and any(p.search(text) for p in SECRET):
            flag("SECRET")
        if is_test(path):
            if sign == "+" and SKIP.search(text):
                flag("TEST SKIPPED")
            if sign == "-" and re.search(r"assert|expect\(|def test_|\bit\(|\btest\(", text):
                flag("TEST REMOVED OR CHANGED")
        elif Path(path).suffix not in TEXT_ONLY:
            if MONEY.search(text):
                flag("MONEY")
            if CLIENT.search(text):
                flag("CLIENT DATA")
    for path in files:
        if Path(path).name.startswith(".env") and "example" not in path:
            flags.append(("SECRET", path, "", "environment file is in the diff"))
    source = [f for f in files if Path(f).suffix in CODE and not is_test(f)]
    if source and not any(is_test(f) for f in files):
        flags.append(("NO TEST CHANGED", ", ".join(source), "", "code changed but no test file did"))
    return flags


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--base", default="main")
    ap.add_argument("--test-cmd")
    ap.add_argument("--timeout", type=int, default=600)
    args = ap.parse_args()

    repo = Path(git(args.repo, "rev-parse", "--show-toplevel").strip())
    head = git(repo, "rev-parse", "--short", "HEAD").strip()
    span = f"{args.base}...HEAD"
    diff = git(repo, "diff", "--no-color", "--no-ext-diff", "--no-renames", "--unified=0", span)
    files = git(repo, "diff", "--name-only", "--no-renames", span).splitlines()
    if not files:
        print(f"ship-check could not start: nothing differs from {args.base}")
        sys.exit(3)
    dirty = git(repo, "status", "--porcelain").strip()

    command = shlex.split(args.test_cmd) if args.test_cmd else find_test_command(repo)
    status, detail, output = run_tests(repo, command, args.timeout)
    flags = scan(diff, files)

    reasons = []
    if status != "PASSED":
        reasons.append(f"tests {status.lower()} ({detail})")
    if dirty:
        reasons.append("uncommitted files present, so the tests did not run on exactly what would merge")
    if any(f[0] == "SECRET" for f in flags):
        reasons.append("possible secret in the diff")
    if reasons:
        verdict, code = "NOT READY", 2
    elif flags:
        verdict, code = "NEEDS REVIEW", 1
        reasons.append("a person should look at the flagged lines")
    else:
        verdict, code = "READY", 0
        reasons.append("tests passed and nothing was flagged")

    print(f"COMMIT      {head} compared with {args.base}")
    print(f"FILES       {', '.join(files)}")
    print(f"TESTS       {status} ({detail})")
    print(f"COMMAND     {shlex.join(command) if command else 'none'}")
    print("\n--- real test output ---")
    print(redact("\n".join(output.splitlines()[-40:])) or "(none)")
    print("--- end of test output ---\n")
    print(f"FLAGS       {len(flags)}")
    for kind, where, sign, text in flags:
        print(f"  [{kind}] {where}  {sign} {text}")
    print(f"\nBEST VERDICT ALLOWED: {verdict}")
    print(f"BECAUSE: {'; '.join(reasons)}")
    sys.exit(code)


if __name__ == "__main__":
    main()
