# Ship check: NOT READY

No tests ran: this project has no test files on either branch, so nothing has verified the new function automatically.

## For the account team
**What changed:** Added a way to calculate click-through rate (the share of ad views that got a click). It is not shown anywhere yet.
**Who it affects:** No client, report or invoice today.
**How to undo it:** Reverse the change. Nothing that has been sent to anyone depends on it.

## Test output
Commit c4b49a5, command `python3 -m pytest -q -p no:cacheprovider` (the README's test command):

```
no tests ran in 0.00s
```
pytest exit code 5: nothing was collected. The check's first run found no test command at all.

## Findings
No bug found.
- **reportkit/metrics.py:25** gives the expected results (confirmed by running it): Harbor Lane Nov 13,380 clicks / 705,000 views = 1.90; Juniper 2.18; Maple & Finch Oct 2.10, Nov 2.20. No rows, or zero views, gives `None`. Nothing calls it yet.
- **No test** (confirmed). The one to add, in `tests/test_metrics.py`:

```python
from reportkit import metrics

def test_click_through_rate():
    assert str(metrics.click_through_rate([{"clicks": 200, "impressions": 10000}])) == "2.00"
    assert metrics.click_through_rate([]) is None
```

You're right that the code looks correct. READY also requires tests that actually ran. Add the test above, commit it and rerun the check.

## Not checked
- No automated tests exist for the rest of the project on this branch (fees, budgets, report text), so nothing shows they still work. This change does not edit them.
- The suggested test has not been run.
