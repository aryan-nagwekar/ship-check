import sys

from .report import build_report

if len(sys.argv) != 3:
    sys.exit('usage: python -m reportkit MONTH "CLIENT NAME"')
print(build_report(sys.argv[2], sys.argv[1]))
