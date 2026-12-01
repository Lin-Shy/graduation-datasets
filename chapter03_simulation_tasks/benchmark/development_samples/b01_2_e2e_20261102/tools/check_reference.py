"""Offline evidence audit only. Never invokes OpenFOAM, SSH or a model."""
from pathlib import Path
import hashlib
import json
import math
import re
import sys

SAMPLE = Path(__file__).resolve().parents[1]
ROOT = SAMPLE.parents[1]
sys.path.insert(0, str(ROOT))
from evaluator.foam_fields import read_field
from evaluator.output_validator import read_probe, read_csv_series
from evaluator.numerical_metrics import positive_impulse
from evaluator.physical_validator import validate_initial_phase_mass


def read(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8-sig"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    reference = read("references/gold/B01-2/reference.yaml")
    contract = read("references/contracts/B01-2.yaml")
    task = read("tasks/B01-2/task.yaml")
    build = read("references/construction/20261022-freefield/B01-2-build.json")
    receipt = read("references/runs/20261022-freefield/B01-2-run.json")
    case = ROOT / reference["case_directory"]
    expected = {}
    def gather(value):
        if isinstance(value, dict):
            if "path" in value and "sha256" in value:
                path = value["path"]
                if path in expected and expected[path] != value["sha256"]:
                    raise ValueError("conflicting stored hashes: " + path)
                expected[path] = value["sha256"]
            for child in value.values():
                gather(child)
        elif isinstance(value, list):
            for child in value:
                gather(child)
    gather(reference)
    # Receipts address output paths relative to the run directory.
    for entry in receipt["output_files"]:
        expected[str((case / entry["path"]).relative_to(ROOT)).replace("\\", "/")] = entry["sha256"]
    for entry in build["input_files"]:
        expected["references/construction/20261022-freefield/B01-2/" + entry["path"]] = entry["sha256"]
    checks = [{"path": p, "expected_sha256": h,
               "actual_sha256": digest(ROOT / p) if (ROOT / p).is_file() else None}
              for p, h in sorted(expected.items())]
    integrity_ok = all(x["actual_sha256"] == x["expected_sha256"] for x in checks)
    baseline = task["agent_input"]["target_conditions"]["initial_state"]["p_absolute_Pa"]
    series = []
    for probe, target in zip(contract["probes"], reference["series"]):
        native = read_probe(case, probe, contract)
        exported = read_csv_series(ROOT, target)
        t, p = native["time_s"], native["overpressure_pa"]
        same_t = t == exported["time_s"]
        max_difference = (max(abs(a-b) for a, b in zip(p, exported["overpressure_pa"]))
                          if len(p) == len(exported["overpressure_pa"]) else None)
        # IEEE754 subtraction/CSV roundtrip tolerance; not a pressure accuracy criterion.
        roundoff = 64 * sys.float_info.epsilon * max(baseline, max(abs(v) for v in p))
        series.append({"sensor_id": probe["sensor_id"], "position_m": native["observed_position_m"],
                       "samples": len(t), "window_s": [t[0], t[-1]],
                       "peak_overpressure_pa": max(p), "time_of_peak_s": t[p.index(max(p))],
                       "positive_impulse_0_to_0_5ms_pa_s": positive_impulse(t, p, 0., 0.0005),
                       "csv_matches_native": same_t and max_difference is not None and max_difference <= roundoff,
                       "max_csv_difference_pa": max_difference, "roundtrip_budget_pa": roundoff})
    sampled = []
    for folder in sorted((p for p in case.iterdir() if p.is_dir() and _number(p.name)), key=lambda p: float(p.name)):
        entry = {"time_s": float(folder.name), "fields": {}}
        for field in ("T", "p", "rho", "alpha.c4", "lambda.c4"):
            if (folder / field).is_file():
                data = read_field(folder / field, contract["binary_layout"])
                values = data["internal"]
                entry["fields"][field] = {"minimum": min(values), "maximum": max(values), "stored_count": data["count"]}
        sampled.append(entry)
    mass_errors = validate_initial_phase_mass(case, contract["initial_phase_mass_constraints"], contract["binary_layout"])
    temperature = read("references/review/round6/temperature/B01-2.json")
    model_shared = "fluxScheme      Kurganov;" in (case / "system/fvSchemes").read_text(encoding="utf-8") and "div(alphaRhoPhi.c4,lambda.c4) Riemann;" in (case / "system/fvSchemes").read_text(encoding="utf-8")
    log = (ROOT / "references/runs/20261022-freefield/B01-2-logs/log.blastFoam").read_text(encoding="utf-8")
    log_times = [float(v) for v in re.findall(r"^Time = ([0-9.eE+-]+)", log, re.M)]
    raw_log_complete = bool(log_times) and log_times[-1] == 0.0005 and bool(re.search(r"^End\s*$", log, re.M))
    complete = raw_log_complete and receipt["solver_completed"] and receipt["last_log_time_s"] == 0.0005 and all(x["window_s"] == [0., 0.0005] for x in series)
    integration_ok = integrity_ok and complete and not mass_errors and all(x["csv_matches_native"] for x in series)
    report = {
        "audit_date": "2026-11-02", "sample_id": "C3-DEV-FF-001", "source_task": "B01-2",
        "method": "Local raw file hashes, native probe coordinates and series, binary internal fields, actual mesh/initial source mass. No new solve or model call.",
        "source_condition_identity_consistent": reference["condition_id"] == contract["condition_id"] == build["condition_id"] == task["agent_input"]["target_conditions"]["condition_id"],
        "historical_run_complete": complete, "historical_solver_wall_seconds": next(x["wall_seconds"] for x in receipt["commands"] if x["argv"] == ["blastFoam"]),
        "native_log_final_time_s": log_times[-1] if log_times else None, "native_log_has_end": raw_log_complete,
        "hashes_checked": len(checks), "hashes_match": integrity_ok, "hash_checks": checks,
        "initial_mass_errors": mass_errors, "native_series": series, "sampled_internal_fields": sampled,
        "model_risk": {"same_Kurganov_Riemann_path": model_shared,
                       "B01_2_nonpositive_temperature_in_saved_fields": any(x["fields"]["T"]["minimum"] <= 0 for x in sampled if "T" in x["fields"]),
                       "B01_2_early_stage_evidence": temperature["early_step_temperature_evidence"],
                       "B01_2_pressure_bias_quantified": False,
                       "other_task_causal_evidence": "B02-1 full-window diagnostic shows pressure sensitivity to enthalpy reset; percentages must not be assigned to B01-2."},
        "engineering_data_usable": integration_ok,
        "allowed_uses": ["development-only workflow integration", "native-to-CSV and metric recomputation checks"],
        "result_accuracy_reference_usable": False, "formal_ready": False,
        "verdict": "engineering_only_accuracy_blocked" if integration_ok else "integrity_or_engineering_failed",
        "blockers": ["Shared model path has unresolved pressure-affecting evidence on B02-1; B01-2-specific transient impact is unknown.",
                     "No B01-2 independent repeat/grid/time-step/boundary acceptance evidence or justified pressure tolerances.",
                     "Input T=300K differs from air EOS-consistent 287.9256437951225K; preserve historical identity and disclose, do not silently change."],
        "stop_rule": "Report blocked accuracy reference; do not repair solver, adopt diagnostics, change model, or launch a new solve.",
    }
    output = SAMPLE / "private/reference_audit.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("hashes_checked", "hashes_match", "historical_run_complete", "initial_mass_errors", "verdict", "result_accuracy_reference_usable")}, ensure_ascii=False))
    if not integration_ok or not report["source_condition_identity_consistent"]:
        raise SystemExit(2)


def _number(value):
    try:
        return math.isfinite(float(value))
    except ValueError:
        return False


if __name__ == "__main__":
    main()
