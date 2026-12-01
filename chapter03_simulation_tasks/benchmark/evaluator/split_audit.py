from __future__ import annotations
from collections import Counter, defaultdict
import hashlib
from .task_loader import tasks, ROOT
from .schemas import validate_task


def audit_splits(root=ROOT, items=None):
    items = tasks(root) if items is None else items
    errors = []
    ids = [t["id"] for t in items]
    counts = {"tasks": len(items), **Counter(t["level"] for t in items), **Counter(t["split"] for t in items)}
    for key, expected in {"tasks": 30, "basic": 20, "advanced": 10, "dev": 6, "test": 24}.items():
        if counts.get(key) != expected:
            errors.append(f"count:{key}:{counts.get(key)}!={expected}")
    if len(set(ids)) != len(ids):
        errors.append("duplicate_id")
    expected_ids = {f"A{i:02}" for i in range(1,11)} | {f"B{i:02}-{j}" for i in range(1,11) for j in (1,2)}
    if set(ids) != expected_ids:
        errors.append("unexpected_id_set")
    groups = defaultdict(list)
    for t in items:
        errors += [f"{t['id']}:{e}" for e in validate_task(t)]
        for field in ("parent_case_id", "source_family_id", "construction_family_id", "experiment_id"):
            if t.get(field):
                groups[(field, t[field])].append(t)
        # A paper family label cannot conceal a shared numerical constructor.
        # Pool both identifiers, including legacy tasks having only one field.
        for family in {t.get('source_family_id'),t.get('construction_family_id')}-{None,''}:
            groups[('source_or_construction_family',family)].append(t)
        for asset in t.get("asset_hashes", []):
            groups[("asset_hash", asset)].append(t)
    parents = {key: group for (field,key),group in groups.items() if field == "parent_case_id"}
    if len(parents) != 10:
        errors.append("parent_count")
    for key, group in parents.items():
        if len(group) != 2 or {t["id"] for t in group} != {key + "-1", key + "-2"}:
            errors.append(f"parent_variants:{key}")
    leakage = []
    for (field, value), group in groups.items():
        if len({t["split"] for t in group}) > 1:
            leakage.append({"field": field, "value": value, "tasks": [t["id"] for t in group]})
    errors += [f"cross_split:{row['field']}:{row['value']}" for row in leakage]
    for split in ("dev", "test"):
        path = root / "splits" / (split + ".txt")
        listed = path.read_text(encoding="utf8").split() if path.exists() else []
        if len(listed) != len(set(listed)) or set(listed) != {t["id"] for t in items if t["split"] == split}:
            errors.append(f"split_file_mismatch:{split}")
    mapping = "\n".join(f"{t['id']}:{t['split']}:{t['source_family_id']}:{t['parent_case_id']}" for t in sorted(items,key=lambda t:t['id']))
    construction_mapping="\n".join(f"{t['id']}:{t['split']}:{t.get('construction_family_id','')}" for t in sorted(items,key=lambda t:t['id']))
    return {"passed": not errors, "counts": counts, "errors": errors, "leakage": leakage,
            "mapping_sha256": hashlib.sha256(mapping.encode()).hexdigest(),
            "construction_family_mapping_sha256":hashlib.sha256(construction_mapping.encode()).hexdigest(),
            "claim": "held-out tasks, source-group-aware split"}
