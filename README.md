# Run scripts (v3, 2026-12-28)

Builders and validator for the 2-Year High/Low/Buy-Check page and the Options Income Screener page.
Contains code only: no positions, fills, cash, run data or account details.

Usage (RUN = a run folder holding the raw pull files):
    RUN=/tmp/run/A bash run_T.sh /tmp/run/A     # build both pages' data.json and validate
    RUN=/tmp/run/A python3 val.py test_screener.json test_checks.json

js/fid_pull.js is pasted into a logged-in Fidelity tab to pull quotes and option chains (read-only).
facts.template.json shows the facts file format (placeholder values).
