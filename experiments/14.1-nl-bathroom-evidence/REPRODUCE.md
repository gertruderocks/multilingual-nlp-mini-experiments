# Replay the Dutch bathroom evidence pilot

From this directory, run the commands below with Python 3.12. The evaluator uses the standard library, the frozen local fixtures, and Study 14's parser and grammar in the same repository.

```sh
run_dir=$(mktemp -d)
python3.12 -B run.py --catalog catalog.json --queries queries.json --output "$run_dir/results.json"
cmp results.json "$run_dir/results.json"
python3.12 -B -m unittest -v test_evidence.py
```

The catalog includes a link and a short evidence note for each room type. Replay uses those dated labels, so a change to a hotel’s live page leaves the saved comparison valid for the original snapshot. To repeat evidence collection on a later date, review the linked room types and record a new dated catalog.

For each test request, the result records the expected intent, selected action, displayed IDs, and the IDs marked verified by each policy. Use the Dutch query and English gloss to trace a failure, then use the catalog to look up the room evidence. [Catalog](catalog.json) · [Query fixture](queries.json) · [Results](results.json)

## Replay the worked example

The first request matches the wording in Experiment 14’s fixture and sits outside the scored set. The second is NL141-03 from the scored set. This check prints the selected action and the number of verified room types for each policy. [Study 14 fixture](../14-nl-amenity-search/fixture.json#L748-L755)

```sh
python3.12 -B - <<'PY'
import json
from pathlib import Path

from interpret import policies
from run import select_rooms, validate_catalog

catalog = json.loads(Path("catalog.json").read_text(encoding="utf-8"))
room_status = validate_catalog(catalog)
query_set = json.loads(Path("queries.json").read_text(encoding="utf-8"))
fresh_request = next(row["query"] for row in query_set["queries"] if row["id"] == "NL141-03")

for query in ("Een eigen badkamer is verplicht", fresh_request):
    print(query)
    for name, parse in policies().items():
        result = select_rooms(parse(query), room_status)
        print(f"  {name}: {result['action']}, {len(result['verified_room_ids'])} verified")
PY
```

On the earlier request, the exact parser reports `clarify` and the expansion reports `search` with eight verified room types. On NL141-03, both report `clarify` with zero verified room types.
