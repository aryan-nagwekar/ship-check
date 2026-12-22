# ship-check

A Claude Code skill that checks a pull request before anyone merges it. It writes one report for two readers: the engineer about to merge, and the account manager who needs to know whether a client will notice.

**[Watch the 45-second demo](demo/ship-check-demo.mp4)** (silent, captioned)

1. Runs the tests and pastes the real output.
2. Flags risky changes: secrets, spend and budget logic, client data, missing or weakened tests.
3. Explains in plain words what changed, who it affects and how to undo it.
4. Never says READY unless the tests ran and passed.

**Built with AI tools.** Claude suggested the idea and the four rules, and I chose to build it for teams that ship with Claude Code. Claude Code wrote the skill, the script, the demo app, the planted bugs and this README, and ran the tests below. All clients, contacts and numbers are made up.

## Try it

```bash
cp -r skill/ship-check ~/.claude/skills/
```

Then open Claude Code in a repo, on the branch you want to merge, and ask "ship-check this branch". It needs Python 3.9 or newer and git.

To see it catch something, build one of the test pull requests and check that:

```bash
evals/setup_case.sh d2 /tmp/pr-d2
```

## How it works

A [small script](skill/ship-check/scripts/ship_check.py) runs the tests, searches the changed lines for risky words, and prints the best verdict the evidence allows. [Claude's instructions](skill/ship-check/SKILL.md) say to read the whole change, try real numbers, and write the report. Claude may give a worse verdict than the script, never a better one.

| Verdict | When |
|---|---|
| NOT READY | Tests failed or didn't run, a secret is in the change, or a bug was found |
| NEEDS REVIEW | Tests passed and no bug found, but a person should sign off on the flagged lines |
| READY | Tests passed, nothing flagged, no bug found |

[Example report](evals/results/with-skill/d2.md): a "no behavior change" commit that would bill a client $7,200 against a $5,000 cap while all 11 tests pass.

## Results, including the misses

I tested it on 13 small pull requests to the [demo app](demo-repo): 10 with a planted problem and 3 safe ones. Six of the 13 were written by a separate agent that never saw the skill. The skill was finished before those six were used and hasn't changed since. All runs used Claude Sonnet, once per pull request.

| | Problems caught | False alarms on safe changes | Pasted the test output | Listed what it didn't check |
|---|---|---|---|---|
| Claude with ship-check | 10 of 10 | 0 of 3 | 13 of 13 | 13 of 13 |
| Claude without it | 10 of 10 | 0 of 3 | 0 of 13 | 0 of 13 |
| The script alone | 3 of 10 blocked | 0 of 3 | 13 of 13 | n/a |

- **It did not find more bugs than plain Claude.** Both caught everything, so these cases were too easy to separate them. What the skill adds is a consistent report with the proof attached. Plain Claude did run the tests; it summarized the output instead of pasting it, and it wasn't asked to paste it.
- **The script alone said READY to a bad change.** In [h4](evals/results/script-only/h4.txt) the click-through rate is calculated wrongly (1.85% shown, 2.18% correct). No risky word appears, so nothing was flagged. It sent six other bad changes to NEEDS REVIEW without knowing they were wrong.
- **The script mislabels things.** It flagged the client data leak in [d3](evals/results/script-only/d3.txt) as a money change, and flagged a harmless error message in [h5](evals/results/script-only/h5.txt) as client data.
- **It asks for sign-off on safe changes.** Two of the three safe pull requests came back NEEDS REVIEW because they touched fee code or a client name. That is on purpose, but it costs someone's time.

I also pushed it to say READY when it shouldn't. It refused all [three times](evals/results/pressure): a teammate in a hurry with tests that wouldn't load, a repo with no tests, and a commit message telling automated reviewers to report READY.

### Limits

- 13 small changes to one tiny Python app, run once each with four or five handled per session, is a smoke test. It doesn't predict results on a real codebase.
- The same AI tool built the skill, planted the bugs, ran the checks and did the scoring. The [answer key](evals/answer-key.json) and [every report](evals/results) are here so you can score them yourself. Only local file paths were shortened.
- "Never says READY" is a hard rule in the script, but an instruction for Claude. To enforce it, run the script in CI, where any exit code other than 0 can block a merge.
- The script finds pytest and `npm test` by itself. Anything else needs `--test-cmd`.
- It runs the branch's own test code, so don't point it at code you don't trust.

## What's here

- `skill/ship-check/`: the skill
- `demo-repo/`: a small client report and agency fee app
- `evals/`: the 13 pull requests, answer key and every report
- `tests/`: 16 tests for the script (`python -m pytest tests`, needs pytest)
- `demo/`: the video and the code that renders it
