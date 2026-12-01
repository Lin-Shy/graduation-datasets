"""Reference provenance gates and standalone Gold/experiment comparisons.

This module never approves a curve or freezes an acceptance threshold. R3
metadata records decisions made outside the metric calculation. File hashes
bind those decisions to the extracted curve and its source artifacts.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from .schemas import finite_number
from .numerical_metrics import time_axis, vector
from .task_loader import ROOT, dump, load, safe_path, sha256

COMPARISON_KINDS = {"agent_vs_gold", "gold_vs_experiment", "agent_vs_experiment"}
DATA_TIERS = {"R0", "R1", "R2", "R3"}


def experimental_applicability_issues(reference, contract, root):
    """Gate formal R1/R2 use independently of numeric metric calculation.

    Equal strings on two payloads cannot establish that either payload matches
    the experiment. R3 has its own stronger digitization/applicability gate.
    """
    if reference.get('data_tier') not in ('R1','R2'):return []
    proof=reference.get('experimental_applicability')
    if not isinstance(proof,dict):return ['experimental_applicability_evidence_required']
    errors=[]
    for key in ('physical_match','sensor_mapping','pressure_basis','time_basis'):
        item=proof.get(key,{})
        if not isinstance(item,dict) or item.get('status')!='verified':
            errors.append('unverified_experimental_'+key);continue
        if not isinstance(item.get('definition'),str) or not item['definition'].strip():
            errors.append('undefined_experimental_'+key)
        errors.extend(key+':'+e for e in verify_records(root,item.get('files')))
    if proof.get('condition_id')!=reference.get('condition_id') or not reference.get('condition_id'):
        errors.append('experimental_applicability_condition_id')
    if proof.get('sensor_id')!=reference.get('sensor_id') or not reference.get('sensor_id'):
        errors.append('experimental_applicability_sensor_id')
    # Every experimental tier forbids fitting time to the prediction.
    if contract.get('alignment_method','fixed_metadata_offset')!='fixed_metadata_offset':
        errors.append('fitted_time_alignment_forbidden')
    offset=contract.get('trigger_offset_s',0.)
    if not finite_number(offset):errors.append('invalid_trigger_offset')
    elif offset:errors.extend('trigger_offset:'+e for e in verify_records(root,contract.get('trigger_offset_evidence')))
    return errors


def csv_curve_samples(rows):
    """Read explicit SI columns or unit-labelled time/pressure aliases.

    Values are never rescaled and the pressure basis is never inferred. Alias
    agreement is checked when both formats are present in the same file.
    """
    times, pressures = [], []
    for row in rows:
        aliases = "time" in row or "pressure" in row
        if aliases and (row.get("time_unit") != "s" or row.get("pressure_unit") != "Pa"):
            raise ValueError("digitized_csv_units_must_be_explicit_SI")
        for key, expected in (("time_unit", "s"), ("pressure_unit", "Pa")):
            if row.get(key) not in (None, "", expected):
                raise ValueError("incomparable_csv_units:" + key)
        t = float(row["time_s"] if "time_s" in row else row["time"])
        p = float(row["overpressure_pa"] if "overpressure_pa" in row else row["pressure"])
        if "time_s" in row and "time" in row and t != float(row["time"]):
            raise ValueError("inconsistent_csv_alias:time")
        if "overpressure_pa" in row and "pressure" in row and p != float(row["pressure"]):
            raise ValueError("inconsistent_csv_alias:pressure")
        times.append(t); pressures.append(p)
    time_axis(times); vector(pressures)
    return times, pressures


def verify_records(root, records):
    if root is None:
        return ["provenance_root_required"]
    if not isinstance(records, list) or not records:
        return ["empty_hash_manifest"]
    errors = []
    for row in records:
        try:
            path = safe_path(root, row["path"])
            if not path.is_file() or sha256(path) != row["sha256"]:
                errors.append("hash_mismatch:" + row["path"])
        except (KeyError, TypeError, ValueError, OSError) as error:
            errors.append("invalid_hash_record:" + str(error))
    return errors


def reference_issues(reference, *, comparison_kind, root=None, default_tier="R0", contract=None):
    """Return reasons a reference cannot support formal numerical comparison.

    Legacy numerical/reference table metadata retains its existing checks in
    the metric functions. A digitized artifact always has to declare R3; it
    cannot gain R1 status simply by changing a label.
    """
    if not isinstance(reference, dict):
        return ["missing_reference"]
    tier = reference.get("data_tier", default_tier)
    errors = []
    if not isinstance(comparison_kind, str) or comparison_kind not in COMPARISON_KINDS:
        errors.append("invalid_comparison_kind")
    if not isinstance(tier, str) or tier not in DATA_TIERS:
        errors.append("invalid_reference_data_tier")
    if comparison_kind == "agent_vs_gold" and tier != "R0":
        errors.append("agent_vs_gold_requires_R0")
    if comparison_kind in {"gold_vs_experiment", "agent_vs_experiment"} and tier == "R0":
        errors.append("experimental_comparison_requires_R1_R2_or_R3")
    if "digitization" in reference and tier != "R3":
        errors.append("digitized_reference_must_be_R3")
    if tier != "R3":
        return errors
    digitization = reference.get("digitization")
    if not isinstance(digitization, dict):
        return errors + ["missing_digitization_metadata"]
    if digitization.get("quality_status") not in ("high_confidence", "moderate_confidence"):
        errors.append("digitization_quality_ineligible")
    review = digitization.get("review", {})
    if not isinstance(review, dict) or review.get("status") != "approved" or not review.get("reviewer"):
        errors.append("digitization_human_review_required")
    else:
        errors += ["review:" + error for error in verify_records(root, review.get("files"))]
    provenance = digitization.get("provenance", [])
    errors += ["provenance:" + error for error in verify_records(root, provenance)]
    if not isinstance(provenance, list):
        provenance = []
    roles = {row["role"] for row in provenance if isinstance(row, dict) and isinstance(row.get("role"), str)}
    for role in ("source_image", "calibration", "picked_points", "digitized_csv"):
        if role not in roles:
            errors.append("missing_provenance_role:" + role)
    csv_hashes = {row["sha256"] for row in provenance if isinstance(row, dict) and row.get("role") == "digitized_csv" and isinstance(row.get("sha256"), str)}
    if not isinstance(review, dict) or not isinstance(review.get("reviewed_curve_sha256"), str) or review.get("reviewed_curve_sha256") not in csv_hashes:
        errors.append("review_not_bound_to_digitized_curve")
    if not reference.get("path"):
        errors.append("missing_digitized_csv_path")
    elif not any(isinstance(row, dict) and row.get("role") == "digitized_csv" and row.get("path") == reference["path"] for row in provenance):
        errors.append("digitized_csv_path_not_bound")
    elif root is not None:
        # Prevent inline samples/observations from replacing the hashed CSV.
        try:
            with safe_path(root, reference["path"]).open(encoding="utf8", newline="") as handle:
                rows = [row for row in csv.DictReader(handle) if row["sensor_id"] == reference["sensor_id"]]
            if not rows:
                raise ValueError("missing_sensor_in_digitized_csv")
            if "observations" in reference:
                actual = [(row["quantity"], float(row["value"]), row["unit"]) for row in rows]
                declared = [(row["quantity"], row["value"], row["unit"]) for row in reference["observations"]]
                if actual != declared:
                    raise ValueError("inline_observations_differ_from_digitized_csv")
            else:
                samples = dict(zip(("time_s", "overpressure_pa"), csv_curve_samples(rows)))
                for key, values in samples.items():
                    if key in reference and values != reference[key]:
                        raise ValueError("inline_samples_differ_from_digitized_csv:" + key)
        except (ValueError, OSError, KeyError, TypeError) as error:
            errors.append("digitized_payload:" + str(error))
    overlay = digitization.get("overlay")
    errors += ["overlay:" + error for error in verify_records(root, [overlay] if isinstance(overlay, dict) else [])]
    for name in ("physical_match", "time_basis", "pressure_basis"):
        proof = digitization.get(name, {})
        if not isinstance(proof, dict) or proof.get("status") != "verified":
            errors.append("unverified_" + name)
            continue
        if name == "physical_match":
            for key in ("condition_id", "sensor_id"):
                if not reference.get(key) or proof.get(key) != reference[key]:
                    errors.append("physical_match_identity:" + key)
        elif not isinstance(proof.get("definition"), str) or not proof["definition"].strip():
            errors.append("undefined_" + name)
        errors += [name + ":" + error for error in verify_records(root, proof.get("evidence"))]
    uncertainty = digitization.get("uncertainty", {})
    if not isinstance(uncertainty, dict) or uncertainty.get("status") != "within_predeclared_limits":
        errors.append("digitization_uncertainty_not_qualified")
    else:
        for name in ("pressure_abs_pa", "time_abs_s"):
            value, limit = uncertainty.get(name), uncertainty.get("maximum_" + name)
            if not finite_number(value) or value < 0 or not finite_number(limit) or limit < 0:
                errors.append("invalid_digitization_uncertainty:" + name)
            elif value > limit:
                errors.append("digitization_uncertainty_exceeds_limit:" + name)
        errors += ["uncertainty_limits:" + error for error in verify_records(root, uncertainty.get("limits_evidence"))]
    if contract:
        if contract.get("alignment_method", "fixed_metadata_offset") != "fixed_metadata_offset":
            errors.append("fitted_time_alignment_forbidden")
        offset = contract.get("trigger_offset_s", 0.)
        if not finite_number(offset):
            errors.append("invalid_trigger_offset")
        elif offset:
            errors += ["trigger_offset:" + error for error in verify_records(root, contract.get("trigger_offset_evidence"))]
        intervals = digitization.get("excluded_intervals_s", [])
        if not isinstance(intervals, list):
            errors.append("invalid_excluded_curve_intervals")
            intervals = []
        windows = [contract.get("window_s")]
        if "impulse" in contract.get("metrics", ["peak", "nrmse", "arrival", "impulse"]):
            windows.append(contract.get("impulse_window_s"))
        windows = [row for row in windows if isinstance(row, (list, tuple)) and len(row) == 2 and all(finite_number(x) for x in row)]
        for interval in intervals:
            try:
                start, end = interval
                if not all(finite_number(x) for x in (start, end)) or end <= start:
                    raise ValueError("invalid_interval")
                if any(start < b and end > a for a, b in windows if a is not None and b is not None):
                    errors.append("unobserved_curve_segment_in_comparison_window")
            except (TypeError, ValueError, KeyError):
                errors.append("invalid_excluded_curve_interval")
    return errors


def require_reference(reference, *, comparison_kind, root=None, default_tier="R0", contract=None):
    issues = reference_issues(reference, comparison_kind=comparison_kind, root=root,
                              default_tier=default_tier, contract=contract)
    if issues:
        raise ValueError("ineligible_reference:" + ";".join(issues))
    return reference.get("data_tier", default_tier)


def load_series(root, target):
    """Read evaluator CSV while retaining tier/uncertainty metadata."""
    if "path" not in target and "time_s" in target and "overpressure_pa" in target:
        return dict(target)
    with safe_path(root, target["path"]).open(encoding="utf8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["sensor_id"] == target["sensor_id"]]
    times, pressures = csv_curve_samples(rows)
    return {**target, "time_s": times, "overpressure_pa": pressures}


def compare_reference(reference, prediction, contract, *, comparison_kind, root=ROOT):
    """Compare a Gold or Agent series without requiring a task to be ready.

    Scientific applicability is checked independently from Benchmark release
    readiness. A blocked R3 result contains no numerical score.
    """
    if not isinstance(reference, dict):
        return {"status": "not_evaluable", "formal_scoring_eligible": False,
                "comparison_kind": comparison_kind, "reasons": ["missing_reference"], "metrics": {}}
    tier = reference.get("data_tier", "R2" if "observations" in reference else "R1")
    ref = {**reference, "data_tier": tier}
    issues = reference_issues(ref, comparison_kind=comparison_kind, root=root, contract=contract)
    if comparison_kind in {'gold_vs_experiment','agent_vs_experiment'}:
        issues += experimental_applicability_issues(ref, contract, root)
    if issues:
        return {"status": "not_evaluable", "formal_scoring_eligible": False,
                "comparison_kind": comparison_kind, "data_tier": tier, "reasons": issues, "metrics": {}}
    try:
        if "observations" in ref:
            from .table_metrics import compare_observations
            result = compare_observations(ref, load_series(root, prediction), contract,
                                          comparison_kind=comparison_kind, root=root)
        else:
            from .experimental_metrics import compare_history
            result = compare_history(load_series(root, ref), load_series(root, prediction), contract,
                                     comparison_kind=comparison_kind, root=root)
        result.setdefault("status", "ok")
        result["formal_scoring_eligible"] = result["status"] == "ok"
        if 'metrics' in result:
            result['formal_metric_eligibility']={name:value.get('status')=='ok' for name,value in result['metrics'].items()}
        else:
            metric_names=('peak_ape_percent','nrmse_percent','impulse_ape_percent','arrival_error_s')
            result['formal_metric_eligibility']={name:(value.get('status')=='ok' if isinstance(value,dict) else finite_number(value))
                for name in metric_names if (value:=result.get(name)) is not None}
        return result
    except (ValueError, OSError, KeyError, TypeError) as error:
        return {"status": "not_evaluable", "formal_scoring_eligible": False,
                "comparison_kind": comparison_kind, "data_tier": tier, "reasons": [str(error)], "metrics": {}}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Independent Gold/experiment or Agent/reference comparison; no Agent run required")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--prediction", type=Path, required=True)
    parser.add_argument("--contract", type=Path, required=True)
    parser.add_argument("--comparison-kind", choices=sorted(COMPARISON_KINDS), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = compare_reference(load(args.reference), load(args.prediction), load(args.contract),
                                   comparison_kind=args.comparison_kind, root=args.root)
    except (ValueError, OSError, KeyError, TypeError) as error:
        result = {"status": "not_evaluable", "comparison_kind": args.comparison_kind,
                  "formal_scoring_eligible": False, "reasons": [str(error)]}
    dump(args.output, result)
    print(json.dumps({key: result.get(key) for key in ("status", "comparison_kind", "data_tier", "formal_scoring_eligible")}, ensure_ascii=False))
    return 0 if result.get("formal_scoring_eligible") else 2


if __name__ == "__main__":
    raise SystemExit(main())
