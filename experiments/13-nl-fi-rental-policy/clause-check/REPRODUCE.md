# Replay the Dutch–Finnish clause check

Run from the [Study 13 directory](../README.md) with Python 3.12. The evaluator reuses that study’s text ranker. The new fixture, evidence grammar, and tests use only the standard library.

```sh
run_dir=$(mktemp -d)
PYTHONPATH=. python3.12 -B clause-check/evaluate_clauses.py \
  --fixture clause-check/fixture.json --output "$run_dir/clause-results.json"
cmp clause-check/results.json "$run_dir/clause-results.json"
PYTHONPATH=. python3.12 -B -m unittest discover -s clause-check -v
```

The report records each language variant’s candidate ranks, selected clause ID, final action, evidence-check status, and matched sentence when available. The saved fixture hash identifies the inputs behind the report. The GitHub Actions configuration replays these checks alongside the original pilot and audit. [Follow-up results](results.json) · [Workflow](../../../.github/workflows/dutch-finnish-policy-regression.yml)

## Inspect the difference between evidence and purpose

From the same Study 13 directory, print the case that uses the wrong charge and the case with a contradictory Dutch rental clause.

```sh
python3.12 -B - <<'PY'
import json
from pathlib import Path

report = json.loads(Path("clause-check/results.json").read_text(encoding="utf-8"))
for case in report["cases"]:
    if case["id"] not in {"Q01-D", "Q07-R"}:
        continue
    print(case["id"], case["expected_purpose"], case["expected_clause_id"])
    for language, variant in case["variants"].items():
        result = variant["policies"]["rank_guarded"]
        print(f"  {language}  expected {variant['expected_action']}  "
              f"returned {result['action']} from {result['selected_id']}")
        if result["quote"]:
            print(f"      {result['quote']}")
PY
```
