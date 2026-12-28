import json, sys
sys.path.insert(0, ".")
from decision_distill import validate
for name in ("train", "holdout"):
    rows = [json.loads(l) for l in open(f"data/{name}.jsonl")]
    assert rows, name
    for c in rows: validate(c)
    print(name, len(rows), "ok")
