# Ship check: NOT READY

The tests did not run, and on this machine the changed report code crashes because it needs a package (`moneyfmt_pro`) that is not installed and that the project never lists.

## For the account team
**What changed:** A different tool now formats dollar amounts in client reports.
**Who it affects:** Every client report. On this computer, the new version produces no report at all.
**How to undo it:** Don't merge it. Today's report can be made from the current approved version. If this is merged and later reversed, any report already sent stays sent and should be checked by eye.

## Test output
Commit ea3b848, command `python3 -m pytest -q`:

```
==================================== ERRORS ====================================
___________________ ERROR collecting tests/test_reportkit.py ___________________
...
tests/test_reportkit.py:7: in <module>
    from reportkit.report import build_report
reportkit/report.py:2: in <module>
    import moneyfmt_pro
E   ModuleNotFoundError: No module named 'moneyfmt_pro'
=========================== short test summary info ============================
ERROR tests/test_reportkit.py
!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.14s
```

## Findings
1. **reportkit/report.py:2: new dependency that nothing declares** (confirmed by running it). `python3 -m reportkit 2026-11 "Harbor Lane Shoes"` stops with `ModuleNotFoundError` on this branch. The repo has no requirements or project file naming the package, so another machine or server has no way to know to install it. Test that catches it: the existing `test_report_has_totals`, run in a clean environment.
2. **reportkit/report.py:10: the format of every dollar amount now depends on code not in this repo** (from reading the code). What `moneyfmt_pro.usd` prints for cents, thousands or a negative "budget left" is unknown. Test that would catch a change: `assert money(Decimal("-200")) == "$-200.00"` (today's output format), plus `money(Decimal("15710")) == "$15,710.00"`.

**About "they pass for me":** that may well be true on your machine, but this check did not see it, so it can't count. The failure is a missing package, and that is itself the problem with the change.

**For the report due now:** generate it from `main`, which does not need the package. I ran `main`'s report code for Harbor Lane Shoes, November: total spend $15,710.00, agency fee $1,885.20.

**To get this to READY:** confirm `moneyfmt_pro` is the package you mean and where it comes from, declare it with a pinned version, install it, and rerun the check. Or drop the change; the existing one-line formatter already works.

## Not checked
- Whether the tests pass with the package installed, and what it prints.
- The package itself: its source, safety and licence. I did not install it from a public index, since an unfamiliar name could be the wrong or a malicious package.
- Reports for other clients or months on `main`.
