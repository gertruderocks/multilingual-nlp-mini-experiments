# Reproduce the Dutch hotel amenity study

Run these commands from this directory with Python 3.12. The evaluator uses the standard library and local files.

```sh
run_dir=$(mktemp -d)
python3.12 -B run.py --fixture fixture.json --grammar grammar.json --output "$run_dir/results.json"
cmp results.json "$run_dir/results.json"
python3.12 -B audit_shortlist.py --fixture fixture.json --grammar grammar.json --output "$run_dir/shortlist-audit-results.json"
cmp shortlist-audit-results.json "$run_dir/shortlist-audit-results.json"
python3.12 -B -m unittest -v test_amenities.py test_shortlist.py
```

The report includes the fixture and grammar SHA-256 hashes, the parsed intent, and the ranked results with catalog status for both policies. The `lexical` key contains the text ranking. The `known_only` key contains the verified amenity filter. A `clarify` action marks a query the grammar cannot resolve. A `no_verified_match` action marks a recognized request with an empty verified result list.

The runner retains 12 decimal places in cosine scores and breaks ties by listing ID. In the audit report, case `E2-no` shows how a candidate cutoff can hide a verified result. Cases `U1-yes` and `U1-no` show what happens when the complete cohort has only unknown statuses. The synthetic tests cover polarity, out-of-scope wording, unknown or missing results, and separation of gold labels from retrieval. The GitHub Actions job runs the tests and compares fresh reports with both saved reports byte for byte. [Source fixture](fixture.json) · [Saved pilot](results.json) · [Saved shortlist audit](shortlist-audit-results.json) · [Workflow](../../.github/workflows/dutch-amenity-regression.yml)
