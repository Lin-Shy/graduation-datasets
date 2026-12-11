"""Batch deterministic grader & comparison table builder for Chapter 3 v2 multi-harness runs.

Strictly runs on the Windows research side against `blast_multitier_benchmark_v1_2/grading/`.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pack
import scorer

ROOT = Path(__file__).resolve().parent


def grade_batch_dir(sealed_dir: Path, variants: list[str], task_ids: list[str] | None, out_dir: Path) -> dict[str, Any]:
    ready = pack.load_ready()
    entries = {t["id"]: t for t in ready["tasks"]}
    selected_ids = task_ids or [t["id"] for t in ready["tasks"]]
    denom = len(selected_ids)

    out_dir.mkdir(parents=True, exist_ok=True)
    full_report: dict[str, Any] = {
        "benchmark_id": ready["benchmark_id"],
        "denominator": denom,
        "task_ids": selected_ids,
        "variants": {},
    }

    for var in variants:
        var_cards_dir = out_dir / "scorecards" / var
        var_cards_dir.mkdir(parents=True, exist_ok=True)
        cards: list[dict[str, Any]] = []
        for tid in selected_ids:
            entry = entries[tid]
            pub_members = pack.load_public_members(entry)
            gspec = json.loads((ROOT / "grading" / f"{tid}.json").read_text(encoding="utf-8"))
            szip = sealed_dir / f"{tid}_{var}_sealed.zip"
            op_p = sealed_dir / f"{tid}_{var}_operator_receipt.json"
            op_rec = json.loads(op_p.read_text(encoding="utf-8-sig")) if op_p.is_file() else None
            card = scorer.grade_submission(entry, gspec, pub_members, szip, op_rec)
            card["variant"] = var
            (var_cards_dir / f"{tid}.json").write_text(json.dumps(card, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            cards.append(card)

        agg = scorer.aggregate_scorecards(cards, full_denominator=denom)
        (out_dir / f"batch_summary_{var}.json").write_text(json.dumps(agg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        full_report["variants"][var] = agg

    (out_dir / "multi_harness_comparison.json").write_text(json.dumps(full_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return full_report


def print_compact_table(report: dict[str, Any]) -> None:
    denom = report["denominator"]
    print(f"\n=== Multi-Harness Evaluation Summary (n={denom}) ===")
    header = f"{'Variant':<26} | {'S1%':>5} | {'S2%':>5} | {'S3%':>5} | {'S4%':>5} | {'S5%':>5} | {'S6(Pass)':>10} | {'Mean%':>6} | {'Reqs':>5} | {'Tok(M)':>7} | {'Err%':>6}"
    print(header)
    print("-" * len(header))
    for var, agg in report["variants"].items():
        ov = agg["overall"]
        ws = ov["workflow_stage_metrics"]
        im = ov["interaction_and_token_metrics"]
        s2 = f"{ws['mesh_and_checkmesh_pass_rate_pct']:.1f}" if ws["mesh_and_checkmesh_pass_rate_pct"] is not None else "N/A"
        s3 = f"{ws['executable_success_rate_pct']:.1f}" if ws["executable_success_rate_pct"] is not None else "N/A"
        s6_str = f"{ws['end_to_end_complete_pass_rate_pct']:.1f}%({ws['end_to_end_solved_count']}/{denom})"
        tok_m = im["tokens_total"]["known_total_tokens"] / 1e6
        print(
            f"{var:<26} | {ws['dict_and_preflight_pass_rate_pct']:>5.1f} | {s2:>5} | {s3:>5} | "
            f"{ws['postprocess_extraction_pass_rate_pct']:>5.1f} | {ws['provenance_and_clean_replay_pass_rate_pct']:>5.1f} | "
            f"{s6_str:>10} | {ws['mean_stage_completion_score_pct']:>6.1f} | "
            f"{im['total_model_request_rounds']:>5} | {tok_m:>7.2f} | {im['tool_calls']['overall_tool_error_rate_pct']:>6.1f}"
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sealed-dir", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--variants", nargs="+", required=True)
    parser.add_argument("--subset-json", type=Path, default=None)
    parser.add_argument("--tasks", nargs="*", default=None)
    args = parser.parse_args()

    tids = args.tasks
    if args.subset_json is not None:
        tids = json.loads(args.subset_json.read_text(encoding="utf-8"))["task_ids"]

    rep = grade_batch_dir(args.sealed_dir, args.variants, tids, args.out_dir)
    print_compact_table(rep)


if __name__ == "__main__":
    main()
