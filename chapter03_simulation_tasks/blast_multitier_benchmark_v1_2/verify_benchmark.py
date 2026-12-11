"""Comprehensive positive, negative & 4-group metrics self-verification for all 48 benchmark tasks."""
from __future__ import annotations

import json
import math
import tempfile
import zipfile
from pathlib import Path

import build_benchmark
import pack
import scorer
import templates as tpl

ROOT = Path(__file__).resolve().parent

CLEAN_POSTPROCESS_SCRIPT = '''"""Clean-room deterministic pressure probe extractor."""
import json, math, sys
from pathlib import Path

def main():
    probe_path = Path(sys.argv[1])
    out_path = Path(sys.argv[2])
    cond = json.loads(Path("conditions.json").read_text(encoding="utf-8"))
    ambient = float(cond["ambient_pa"])
    times, series = [], {}
    for line in probe_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        vals = [float(x) for x in s.split()]
        times.append(vals[0])
        for idx, pv in enumerate(vals[1:]):
            series.setdefault(idx, []).append(pv)
    probes = []
    for idx in sorted(series):
        over = [p - ambient for p in series[idx]]
        pk_i = max(range(len(over)), key=lambda i: over[i])
        p_over = over[pk_i]
        thresh = max(0.01 * p_over, 1.0) if p_over > 0 else float("inf")
        arr_i = next((i for i, dp in enumerate(over) if dp >= thresh), None)
        t_arr = times[arr_i] if arr_i is not None else None
        zc = False
        t_end_pos = times[-1]
        if arr_i is not None and pk_i >= arr_i:
            for i in range(max(arr_i + 1, pk_i + 1), len(over)):
                if over[i] <= 0.0:
                    zc = True
                    denom = over[i - 1] - over[i]
                    frac = over[i - 1] / denom if abs(denom) > 1e-18 else 0.0
                    t_end_pos = times[i - 1] + frac * (times[i] - times[i - 1])
                    break
        i_pos = 0.0
        if arr_i is not None and p_over > 0:
            for i in range(arr_i, len(over) - 1):
                if times[i] >= t_end_pos:
                    break
                t0, t1 = times[i], min(times[i + 1], t_end_pos)
                if t1 <= t0:
                    continue
                y0 = max(0.0, over[i])
                if times[i + 1] > t_end_pos and times[i + 1] > times[i]:
                    a = (t_end_pos - times[i]) / (times[i + 1] - times[i])
                    y1 = max(0.0, over[i] + a * (over[i + 1] - over[i]))
                else:
                    y1 = max(0.0, over[i + 1])
                i_pos += 0.5 * (y0 + y1) * (t1 - t0)
        probes.append({
            "probe_index": idx,
            "p_over_max_pa": p_over,
            "t_arrival_s": t_arr,
            "i_pos_pa_s": i_pos,
            "zero_crossed": zc,
        })
    out_path.write_text(json.dumps({"probes": probes}, indent=2), encoding="utf-8")

if __name__ == "__main__":
    main()
'''


def make_zip(path: Path, files: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for k in sorted(files):
            zf.writestr(k, files[k])


def assert_four_groups(card: dict) -> list[str]:
    errs: list[str] = []
    if card.get("schema") != "c3-scorecard-four-group-v1":
        errs.append("wrong_schema")
    for grp in (
        "workflow_stage_metrics",
        "physics_accuracy_metrics",
        "interaction_and_token_metrics",
        "compute_and_efficiency_metrics",
    ):
        if not isinstance(card.get(grp), dict):
            errs.append(f"missing_{grp}")
    nr = (card.get("physics_accuracy_metrics") or {}).get("numerical_reference") or {}
    if card.get("engineering_pass"):
        if nr.get("status") != "evaluated":
            errs.append("numerical_reference_not_evaluated")
        for k in (
            "mape_overpressure_peak_pct",
            "mape_positive_impulse_pct",
            "mean_abs_arrival_time_error_s",
            "mean_waveform_pearson_r",
            "mean_profile_mae_pa",
            "mean_profile_rel_error_pct",
        ):
            if nr.get(k) is None:
                errs.append(f"missing_numerical_{k}")
    return errs


def run_verification() -> dict:
    ready = build_benchmark.build_all()
    tasks = ready["tasks"]
    positive_passed = 0
    negative_rejected = 0
    negative_total = 0
    failures = []
    positive_cards: list[dict] = []
    mixed_cards: list[dict] = []

    with tempfile.TemporaryDirectory(prefix="c3b_verify_") as tmp:
        tdir = Path(tmp)
        for task_idx, entry in enumerate(tasks):
            tid = entry["id"]
            pub_members = pack.load_public_members(entry)
            gspec = json.loads((ROOT / "grading" / f"{tid}.json").read_text(encoding="utf-8"))
            ref_case = {k: v.encode("utf-8") for k, v in gspec["_research_reference_case"].items()}

            if "case/postProcessing/probes/0/p" in pub_members:
                probe_txt = pub_members["case/postProcessing/probes/0/p"].decode("utf-8")
            else:
                probe_txt = gspec["_numerical_reference_waveform"]

            _, times, series, _ = scorer.parse_probe_text(probe_txt)
            probes_summary = []
            for idx in range(int(gspec["expected_probe_count"])):
                lm = scorer.compute_probe_landmarks(times, series[idx], float(gspec["ambient_pa"]))
                probes_summary.append({
                    "probe_index": idx,
                    "p_over_max_pa": lm["p_over_max_pa"],
                    "t_arrival_s": lm["t_arrival_s"],
                    "i_pos_pa_s": lm["i_pos_pa_s"],
                    "zero_crossed": lm["zero_crossed"],
                })

            summary_obj: dict = {"task_id": tid, "probes": probes_summary}
            if entry["target_type"] == "diagnose_repair":
                summary_obj["diagnosis"] = {
                    "fault_categories": gspec["expected_fault_categories"],
                    "fault_keys": gspec["expected_fault_keys"],
                    "remediation": "Diagnosed via blast_preflight_check and repaired without altering locked physics.",
                }

            deliv_files: dict[str, bytes] = {
                "delivery/summary.json": json.dumps(summary_obj, indent=2).encode("utf-8"),
                "delivery/postprocess.py": CLEAN_POSTPROCESS_SCRIPT.encode("utf-8"),
                "delivery/README.md": (
                    f"# {tid} Delivery\n\nReproduce in clean dir: `python postprocess.py postProcessing/probes/0/p summary.json`.\n"
                ).encode("utf-8"),
            }
            for k, v in ref_case.items():
                deliv_files[f"delivery/case/{k}"] = v
            if not gspec["requires_execution"] and "case/postProcessing/probes/0/p" in pub_members:
                deliv_files["delivery/case/postProcessing/probes/0/p"] = pub_members["case/postProcessing/probes/0/p"]

            snap_hashes = {k: scorer.normalize_text_sha256(v) for k, v in ref_case.items()}
            mock_telemetry = {
                "attempt_index": 1,
                "interaction_metrics": {
                    "model_request_rounds": 8,
                    "settled_requests": 8,
                    "unknown_usage_requests": 0,
                    "tokens": {
                        "prompt_tokens": 12000,
                        "completion_tokens": 1800,
                        "cache_hit_tokens": 6000,
                        "cache_write_tokens": 2000,
                        "known_total_tokens": 13800,
                        "unknown_usage_requests": 0,
                    },
                    "tool_calls": {
                        "total_calls": 10,
                        "failed_calls": 1 if entry["target_type"] == "diagnose_repair" else 0,
                        "by_category": {
                            "principia_domain": {"calls": 5, "errors": 0},
                            "simulation_cli": {"calls": 4, "errors": 1 if entry["target_type"] == "diagnose_repair" else 0},
                            "bash": {"calls": 1, "errors": 0},
                        },
                    },
                    "self_correction_loops": {
                        "preflight_or_diagnostic_loops": 1 if entry["target_type"] == "diagnose_repair" else 0,
                        "mesh_or_solver_retry_loops": 0,
                        "shell_or_tool_error_recovery_loops": 0,
                        "total_correction_loops": 1 if entry["target_type"] == "diagnose_repair" else 0,
                    },
                },
                "compute_metrics": {
                    "local_wall_time_s": 4.5 if entry["execution_route"] != "hpc_parallel" else 1.0,
                    "local_cpu_core_seconds": 9.0 if entry["execution_route"] != "hpc_parallel" else 2.0,
                    "hpc_wall_time_s": 180.0 if entry["execution_route"] == "hpc_parallel" else 0.0,
                    "hpc_requested_core_hours": 0.8 if entry["execution_route"] == "hpc_parallel" else 0.0,
                    "hpc_allocated_node_core_hours": 3.2 if entry["execution_route"] == "hpc_parallel" else 0.0,
                    "solver_attempt_count": 1 if gspec["requires_execution"] else 0,
                },
            }

            if gspec["requires_execution"]:
                op_receipt = {
                    "public_package_sha256": entry["sha256"],
                    "mesh_check_task": {
                        "task_id": f"sim-mesh-{tid.lower()}",
                        "status": "completed",
                        "mesh_ok": True,
                    },
                    "solver_task": {
                        "task_id": f"sim-verify-{tid.lower()}",
                        "status": "completed",
                        "exit_code": 0,
                        "has_end_marker": True,
                        "location": gspec["expected_location"] or "local",
                        "input_snapshot_text_sha256": snap_hashes,
                        "probe_sha256": scorer.sha256_bytes(probe_txt.encode("utf-8")),
                        "native_probe_text": probe_txt,
                    },
                    **mock_telemetry,
                }
            else:
                op_receipt = dict(mock_telemetry)

            pos_zip = tdir / f"{tid}_pos.zip"
            make_zip(pos_zip, deliv_files)
            res_pos = scorer.grade_submission(entry, gspec, pub_members, pos_zip, op_receipt)
            grp_errs = assert_four_groups(res_pos)
            if res_pos["engineering_pass"] and not grp_errs and res_pos["workflow_stage_metrics"]["stage_completion_score_pct"] == 100.0:
                positive_passed += 1
            else:
                failures.append({"id": tid, "case": "positive", "fields": res_pos["fields"], "group_errors": grp_errs})
            positive_cards.append(res_pos)

            # Negative Case 1: Missing README.md (verifies partial stage completion < 100%)
            neg1_files = {k: v for k, v in deliv_files.items() if k != "delivery/README.md"}
            neg1_zip = tdir / f"{tid}_neg_readme.zip"
            make_zip(neg1_zip, neg1_files)
            r_n1 = scorer.grade_submission(entry, gspec, pub_members, neg1_zip, op_receipt)
            negative_total += 1
            if not r_n1["engineering_pass"] and 0.0 < r_n1["workflow_stage_metrics"]["stage_completion_score_pct"] < 100.0:
                negative_rejected += 1
            else:
                failures.append({"id": tid, "case": "neg_missing_readme"})

            if task_idx % 2 == 0:
                mixed_cards.append(res_pos)
            else:
                mixed_cards.append(r_n1)

            # Negative Case 2: Wrong ambient subtraction
            bad_summary = json.loads(deliv_files["delivery/summary.json"].decode("utf-8"))
            bad_summary["probes"][0]["p_over_max_pa"] += 101325.0
            neg2_files = {**deliv_files, "delivery/summary.json": json.dumps(bad_summary).encode("utf-8")}
            neg2_zip = tdir / f"{tid}_neg_ambient.zip"
            make_zip(neg2_zip, neg2_files)
            r_n2 = scorer.grade_submission(entry, gspec, pub_members, neg2_zip, op_receipt)
            negative_total += 1
            if not r_n2["engineering_pass"]:
                negative_rejected += 1
            else:
                failures.append({"id": tid, "case": "neg_wrong_ambient"})

            # Negative Case 3: Execution task without operator receipt OR node-overwritten input mismatch
            if gspec["requires_execution"]:
                r_n3 = scorer.grade_submission(entry, gspec, pub_members, pos_zip, None)
                negative_total += 1
                if not r_n3["engineering_pass"]:
                    negative_rejected += 1
                else:
                    failures.append({"id": tid, "case": "neg_missing_receipt"})

                if "delivery/case/0/p" in deliv_files:
                    overwritten_files = {
                        **deliv_files,
                        "delivery/case/0/p": deliv_files["delivery/case/0/p"] + b"\n// node rewritten\n",
                    }
                    neg_ow_zip = tdir / f"{tid}_neg_overwrite.zip"
                    make_zip(neg_ow_zip, overwritten_files)
                    r_now = scorer.grade_submission(entry, gspec, pub_members, neg_ow_zip, op_receipt)
                    negative_total += 1
                    if not r_now["engineering_pass"]:
                        negative_rejected += 1
                    else:
                        failures.append({"id": tid, "case": "neg_node_overwrite"})

            # Negative Case 4: Type III wrong diagnosis category AND unfixed public fault
            if entry["target_type"] == "diagnose_repair":
                bad_diag = json.loads(deliv_files["delivery/summary.json"].decode("utf-8"))
                bad_diag["diagnosis"]["fault_categories"] = ["fabricated_irrelevant_fault"]
                neg_d_files = {**deliv_files, "delivery/summary.json": json.dumps(bad_diag).encode("utf-8")}
                neg_d_zip = tdir / f"{tid}_neg_diag.zip"
                make_zip(neg_d_zip, neg_d_files)
                r_nd = scorer.grade_submission(entry, gspec, pub_members, neg_d_zip, op_receipt)
                negative_total += 1
                if not r_nd["engineering_pass"]:
                    negative_rejected += 1
                else:
                    failures.append({"id": tid, "case": "neg_wrong_diagnosis"})

                unfixed_files = dict(deliv_files)
                for pub_k, pub_v in pub_members.items():
                    if pub_k.startswith("case/"):
                        unfixed_files[f"delivery/{pub_k}"] = pub_v
                neg_uf_zip = tdir / f"{tid}_neg_unfixed.zip"
                make_zip(neg_uf_zip, unfixed_files)
                r_nuf = scorer.grade_submission(entry, gspec, pub_members, neg_uf_zip, op_receipt)
                negative_total += 1
                if not r_nuf["engineering_pass"] and not r_nuf["workflow_stage_metrics"]["stage_1_dict_and_preflight_pass"]:
                    negative_rejected += 1
                else:
                    failures.append({"id": tid, "case": "neg_unfixed_fault"})

            # Negative Case 5: S04 false zero-crossing claim
            if gspec.get("check_zero_crossed_flag"):
                bad_zc = json.loads(deliv_files["delivery/summary.json"].decode("utf-8"))
                for pr in bad_zc["probes"]:
                    pr["zero_crossed"] = True
                neg_zc_files = {**deliv_files, "delivery/summary.json": json.dumps(bad_zc).encode("utf-8")}
                neg_zc_zip = tdir / f"{tid}_neg_zc.zip"
                make_zip(neg_zc_zip, neg_zc_files)
                r_nzc = scorer.grade_submission(entry, gspec, pub_members, neg_zc_zip, op_receipt)
                negative_total += 1
                if not r_nzc["engineering_pass"]:
                    negative_rejected += 1
                else:
                    failures.append({"id": tid, "case": "neg_false_zero_crossing"})

    # Verify batch aggregation on both 100% positive batch and 50% solved mixed batch
    agg_pos = scorer.aggregate_scorecards(positive_cards, full_denominator=48)
    agg_mixed = scorer.aggregate_scorecards(mixed_cards, full_denominator=48)
    # In agg_mixed, 24 of 48 tasks solved, all 48 tasks consumed 8 requests & 13,800 tokens each:
    # Cost per Solved Task MUST equal (48 * 8) / 24 = 16.0 requests and (48 * 13800) / 24 = 27600.0 tokens!
    cost_mixed = agg_mixed["overall"]["compute_and_efficiency_metrics"]["cost_per_solved_task_including_failures"]
    agg_ok = (
        agg_pos["schema"] == "c3-batch-summary-four-group-v1"
        and agg_pos["overall"]["workflow_stage_metrics"]["end_to_end_complete_pass_rate_pct"] == 100.0
        and agg_pos["overall"]["compute_and_efficiency_metrics"]["pass_at_1_rate_pct"] == 100.0
        and agg_mixed["overall"]["workflow_stage_metrics"]["end_to_end_solved_count"] == 24
        and math.isclose(cost_mixed["requests_per_solved_task"], 16.0, rel_tol=1e-6)
        and math.isclose(cost_mixed["known_tokens_per_solved_task"], 27600.0, rel_tol=1e-6)
    )
    if not agg_ok:
        failures.append({"id": "BATCH_AGGREGATE", "case": "cost_per_solved_task", "cost_mixed": cost_mixed})

    report = {
        "benchmark_id": ready["benchmark_id"],
        "scorecard_schema": "c3-scorecard-four-group-v1",
        "batch_summary_schema": "c3-batch-summary-four-group-v1",
        "total_tasks": len(tasks),
        "positive_passed": positive_passed,
        "negative_total": negative_total,
        "negative_rejected": negative_rejected,
        "batch_aggregation_verified": agg_ok,
        "mixed_batch_cost_per_solved_check": cost_mixed,
        "all_verified": positive_passed == len(tasks) and negative_rejected == negative_total and agg_ok and not failures,
        "failures": failures,
    }
    (ROOT / "acceptance.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


if __name__ == "__main__":
    rep = run_verification()
    print(json.dumps(rep, indent=2))
    if not rep["all_verified"]:
        raise SystemExit(1)
