"""Research-side CLI for Chapter 3 multi-tier blast & compressible flow benchmark.

Supports:
  - dispatch <ID> <dest>     : Unpack single-task public inputs into a clean directory
  - grade <ID> <zip>         : Output complete 4-group per-task scorecard JSON
  - aggregate <scorecards>   : Aggregate per-task scorecards into 4-group batch summary JSON
  - summary                  : Print READY.json denominator & stratification metadata

Keep this directory and grading/ strictly outside the Linux agent workspace.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True

import scorer  # noqa: E402

ROOT = Path(__file__).resolve().parent


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_ready() -> dict:
    return json.loads((ROOT / "READY.json").read_text(encoding="utf-8"))


def load_public_members(entry: dict) -> dict[str, bytes]:
    archive_path = ROOT / entry["archive"]
    raw = archive_path.read_bytes()
    if sha256_bytes(raw) != entry["sha256"]:
        raise ValueError(f"Public package SHA256 mismatch for {entry['id']}")
    with zipfile.ZipFile(io.BytesIO(raw), "r") as zf:
        members = {n: zf.read(n) for n in zf.namelist() if not n.endswith("/")}
    for forbidden in ("grading", "score", "reference_table"):
        if any(forbidden in k.lower() for k in members):
            raise ValueError(f"Forbidden grading artifact leaked in {entry['id']}")
    for req in (
        "TASK.md",
        "conditions.json",
        "DELIVERY_SCHEMA.json",
        "runtime/RUNTIME.json",
        "runtime/RUNTIME.md",
        "runtime/CLUSTER_GUIDE.md",
    ):
        if req not in members:
            raise ValueError(f"Missing required public member {req} in {entry['id']}")
    return members


def cmd_dispatch(task_id: str, dest: Path) -> None:
    cat = load_ready()
    entries = {e["id"]: e for e in cat["tasks"]}
    if task_id not in entries:
        raise KeyError(f"Unknown task ID: {task_id}")
    members = load_public_members(entries[task_id])
    dest.mkdir(parents=True, exist_ok=False)
    for rel, content in members.items():
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(content)
    print(json.dumps({"dispatched": task_id, "destination": str(dest), "files": len(members)}))


def cmd_grade(task_id: str, sealed_zip: Path, operator_receipt_path: Path | None, out_json: Path | None) -> int:
    cat = load_ready()
    entries = {e["id"]: e for e in cat["tasks"]}
    if task_id not in entries:
        raise KeyError(f"Unknown task ID: {task_id}")
    entry = entries[task_id]
    public_members = load_public_members(entry)
    grading_spec = json.loads((ROOT / "grading" / f"{task_id}.json").read_text(encoding="utf-8"))
    op_receipt = (
        json.loads(operator_receipt_path.read_text(encoding="utf-8-sig"))
        if operator_receipt_path is not None
        else None
    )
    result = scorer.grade_submission(entry, grading_spec, public_members, sealed_zip, op_receipt)
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0 if result["engineering_pass"] else 1


def cmd_aggregate(source: Path, denominator: int | None, out_json: Path | None) -> None:
    if source.is_dir():
        cards = [
            json.loads(p.read_text(encoding="utf-8"))
            for p in sorted(source.glob("*.json"))
            if p.is_file() and json.loads(p.read_text(encoding="utf-8")).get("schema") == "c3-scorecard-four-group-v1"
        ]
    else:
        raw = json.loads(source.read_text(encoding="utf-8"))
        cards = raw["scorecards"] if isinstance(raw, dict) and "scorecards" in raw else raw
    agg = scorer.aggregate_scorecards(cards, full_denominator=denominator)
    rendered = json.dumps(agg, ensure_ascii=False, indent=2)
    if out_json is not None:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


def main() -> None:
    parser = argparse.ArgumentParser(description="Chapter 3 multi-tier blast benchmark research CLI")
    sub = parser.add_subparsers(dest="op", required=True)

    p_disp = sub.add_parser("dispatch", help="Unpack single-task public inputs into a clean directory")
    p_disp.add_argument("id")
    p_disp.add_argument("path", type=Path)

    p_grade = sub.add_parser("grade", help="Deterministically reconstruct and output 4-group scorecard JSON")
    p_grade.add_argument("id")
    p_grade.add_argument("sealed_zip", type=Path)
    p_grade.add_argument("--operator-receipt", type=Path, default=None)
    p_grade.add_argument("--output", type=Path, default=None)

    p_agg = sub.add_parser("aggregate", help="Aggregate per-task scorecards into 4-group batch summary JSON")
    p_agg.add_argument("source", type=Path, help="Directory of scorecard JSONs or JSON list file")
    p_agg.add_argument("--denominator", type=int, default=None, help="Full task denominator (e.g. 48)")
    p_agg.add_argument("--output", type=Path, default=None)

    sub.add_parser("summary", help="Print denominator and tier/type breakdown of READY.json")

    args = parser.parse_args()
    if args.op == "dispatch":
        cmd_dispatch(args.id, args.path)
        return
    if args.op == "grade":
        sys.exit(cmd_grade(args.id, args.sealed_zip, args.operator_receipt, args.output))
    if args.op == "aggregate":
        cmd_aggregate(args.source, args.denominator, args.output)
        return
    if args.op == "summary":
        cat = load_ready()
        print(json.dumps(cat["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
