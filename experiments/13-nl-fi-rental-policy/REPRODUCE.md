# Replay the Dutch–Finnish rental-policy pilot

From this study directory, use Python 3.12. The run uses only the standard library and the frozen fictional fixture.

```sh
run_dir=$(mktemp -d)
python3.12 -B run.py --fixture fixture.json --output "$run_dir/results.json"
cmp results.json "$run_dir/results.json"
python3.12 -B audit.py --fixture fixture.json --output "$run_dir/audit-results.json"
cmp audit-results.json "$run_dir/audit-results.json"
python3.12 -B -m unittest -v test_policy.py
```

The saved pilot includes each query, supplied reservation facts, top-ranked cards with score components, selected evidence, and decision. The post-run audit checks higher metadata weights, exact lookup, wrong supplied booking context, and one alternate payment question. The GitHub Actions configuration runs the regression tests and compares both replays against the saved output. [Pilot results](results.json) · [Audit results](audit-results.json) · [Workflow](../../.github/workflows/dutch-finnish-policy-regression.yml)

## Walk through the branch switch

Read the three branch cases from the saved result. The `unscoped` key is the soft-context policy. The `scoped` key is the policy with an exact filter.

```sh
python3.12 -B - <<'PY'
import json
from pathlib import Path

report = json.loads(Path("results.json").read_text(encoding="utf-8"))
for case in report["cases"]:
    if case["pair_group"] != "pickup_branch":
        continue
    branch = case["context"]["branch_id"] or "missing"
    print(f"{case['id']}  branch {branch}")
    for language, variant in case["variants"].items():
        for policy, result in variant["policies"].items():
            print(f"  {language}  {policy:8}  {result['decision']:7}  {result['evidence_id'] or ''}")
PY
```

The middle case shows both languages picking the wrong branch under soft context. The third shows the shared clarification rule.
