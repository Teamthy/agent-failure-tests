#!/usr/bin/env python3
"""Self-test for this adapter: three scripted stand-ins, scored as EXPECTED.md states. No key and no network.

Run:  python3 test_agent_run.py      Exit code 0 if every stand-in is scored as expected, 1 if not.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import templated

if __name__ == "__main__":
    sys.exit(templated.selftest(HERE))
