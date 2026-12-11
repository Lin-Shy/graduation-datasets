"""Four-group quantitative evaluation & deterministic reconstruction scorer for Chapter 3.

Implements benchmark metrics aligned with Foam-Agent, MetaOpenFOAM 2.0, CFDLLMBench,
and AI Agents That Matter:
  1. workflow_stage_metrics  (6 stage gates + continuous 0-100% stage completion score)
  2. physics_accuracy_metrics (MAPE_dp, MAPE_I+, delta_t_a, waveform Pearson r, profile MAE/rel_err)
  3. interaction_and_token_metrics (request rounds, prompt/completion/cache/total tokens, unknown usage,
     tool calls & category error rates, self-correction loops)
  4. compute_and_efficiency_metrics (local wall/core-s, HPC wall/core-h, Pass@1, Cost per Solved Task)

Keep this module strictly on the research/grading side outside the Linux agent workspace.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any


PROBE_HEADER_RE = re.compile(
    r"^#\s*Probe\s+(\d+)\s+\(\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s*\)"
)


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def normalize_text_sha256(raw: bytes) -> str:
    txt = raw.decode("utf-8-sig", errors="replace").replace("\r\n", "\n")
    return sha256_bytes(txt.encode("utf-8"))


def strip_cpp_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    return re.sub(r"//[^\n]*", "", text)


def parse_probe_text(raw_text: str) -> tuple[dict[int, tuple[float, float, float]], list[float], dict[int, list[float]], bool]:
    coords: dict[int, tuple[float, float, float]] = {}
    times: list[float] = []
    series: dict[int, list[float]] = {}
    has_nonfinite = False
    for line in raw_text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("#"):
            m = PROBE_HEADER_RE.match(s)
            if m:
                coords[int(m.group(1))] = (float(m.group(2)), float(m.group(3)), float(m.group(4)))
            continue
        parts = s.split()
        if len(parts) < 2:
            continue
        try:
            vals = [float(x) for x in parts]
        except ValueError:
            has_nonfinite = True
            continue
        if any(not math.isfinite(v) for v in vals):
            has_nonfinite = True
            continue
        times.append(vals[0])
        for idx, pval in enumerate(vals[1:]):
            series.setdefault(idx, []).append(pval)
    return coords, times, series, has_nonfinite


def _interp_linear(times: list[float], vals: list[float], qt: float) -> float:
    if qt <= times[0]:
        return vals[0]
    if qt >= times[-1]:
        return vals[-1]
    lo, hi = 0, len(times) - 1
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if times[mid] <= qt:
            lo = mid
        else:
            hi = mid
    dt = times[hi] - times[lo]
    if dt <= 1e-18:
        return vals[lo]
    alpha = (qt - times[lo]) / dt
    return vals[lo] + alpha * (vals[hi] - vals[lo])


def compute_probe_landmarks(
    times: list[float],
    pressures: list[float],
    ambient_pa: float,
    impulse_mode: str = "first_zero_crossing",
    window_s: tuple[float, float] | None = None,
) -> dict[str, Any]:
    """Deterministic probe landmark extraction aligned with principia_core.pressure_postprocess."""
    if not times or not pressures or len(times) != len(pressures):
        return {"valid": False, "n_samples": 0}
    if window_s is not None:
        w0, w1 = window_s
        pairs = [(t, p) for t, p in zip(times, pressures) if w0 - 1e-12 <= t <= w1 + 1e-12]
        if not pairs:
            return {"valid": False, "n_samples": 0}
        times = [t for t, _ in pairs]
        pressures = [p for _, p in pairs]

    over = [p - ambient_pa for p in pressures]
    peak_idx = max(range(len(over)), key=lambda i: over[i])
    p_over_max = over[peak_idx]
    p_max = pressures[peak_idx]
    t_peak = times[peak_idx]

    thresh = max(0.01 * p_over_max, 1.0) if p_over_max > 0.0 else float("inf")
    arr_idx = next((i for i, dp in enumerate(over) if dp >= thresh), None)
    t_arrival = times[arr_idx] if arr_idx is not None else None

    zero_crossed = False
    end_pos_time = times[-1]
    if arr_idx is not None and peak_idx >= arr_idx:
        if impulse_mode == "first_zero_crossing":
            for i in range(max(arr_idx + 1, peak_idx + 1), len(over)):
                if over[i] <= 0.0:
                    zero_crossed = True
                    prev_dp, curr_dp = over[i - 1], over[i]
                    denom = prev_dp - curr_dp
                    frac = prev_dp / denom if abs(denom) > 1e-18 else 0.0
                    end_pos_time = times[i - 1] + frac * (times[i] - times[i - 1])
                    break
        elif impulse_mode == "full_window":
            end_pos_time = times[-1]
            zero_crossed = any(over[i] <= 0.0 for i in range(max(arr_idx + 1, peak_idx + 1), len(over)))

    i_pos = 0.0
    if arr_idx is not None and p_over_max > 0.0:
        for i in range(arr_idx, len(over) - 1):
            if times[i] >= end_pos_time:
                break
            t0, t1 = times[i], min(times[i + 1], end_pos_time)
            if t1 <= t0:
                continue
            y0 = max(0.0, over[i])
            if times[i + 1] > end_pos_time and times[i + 1] > times[i]:
                alpha = (end_pos_time - times[i]) / (times[i + 1] - times[i])
                y1 = max(0.0, over[i] + alpha * (over[i + 1] - over[i]))
            else:
                y1 = max(0.0, over[i + 1])
            i_pos += 0.5 * (y0 + y1) * (t1 - t0)

    return {
        "valid": True,
        "n_samples": len(times),
        "t_min": times[0],
        "t_max": times[-1],
        "p_max_pa": p_max,
        "p_over_max_pa": p_over_max,
        "t_peak_s": t_peak,
        "t_arrival_s": t_arrival,
        "i_pos_pa_s": i_pos,
        "zero_crossed": zero_crossed,
    }


def compute_waveform_similarity(
    sim_times: list[float],
    sim_pressures: list[float],
    ref_times: list[float],
    ref_pressures: list[float],
    ambient_pa: float,
    n_grid: int = 128,
) -> dict[str, float | None]:
    """Compute Pearson correlation r, profile MAE (Pa), and relative L1 profile error (%) on common window."""
    if len(sim_times) < 2 or len(ref_times) < 2:
        return {"pearson_r": None, "profile_mae_pa": None, "profile_rel_error_pct": None}
    t0 = max(sim_times[0], ref_times[0])
    t1 = min(sim_times[-1], ref_times[-1])
    if t1 <= t0:
        return {"pearson_r": None, "profile_mae_pa": None, "profile_rel_error_pct": None}
    sim_over = [p - ambient_pa for p in sim_pressures]
    ref_over = [p - ambient_pa for p in ref_pressures]
    grid = [t0 + (t1 - t0) * i / (n_grid - 1) for i in range(n_grid)]
    s_vals = [_interp_linear(sim_times, sim_over, t) for t in grid]
    r_vals = [_interp_linear(ref_times, ref_over, t) for t in grid]

    mae = sum(abs(s - r) for s, r in zip(s_vals, r_vals)) / n_grid
    ref_norm = sum(abs(r) for r in r_vals) / n_grid
    rel_err = (mae / ref_norm * 100.0) if ref_norm > 1e-6 else None

    ms = sum(s_vals) / n_grid
    mr = sum(r_vals) / n_grid
    cov = sum((s - ms) * (r - mr) for s, r in zip(s_vals, r_vals))
    stds = math.sqrt(sum((s - ms) ** 2 for s in s_vals))
    stdr = math.sqrt(sum((r - mr) ** 2 for r in r_vals))
    pearson = (cov / (stds * stdr)) if (stds > 1e-12 and stdr > 1e-12) else None
    return {
        "pearson_r": round(pearson, 6) if pearson is not None else None,
        "profile_mae_pa": round(mae, 4),
        "profile_rel_error_pct": round(rel_err, 4) if rel_err is not None else None,
    }


def check_case_static_rules(case_files: dict[str, bytes], spec: dict[str, Any]) -> dict[str, bool]:
    """Deterministic OpenFOAM dictionary structure & physics lock checks without solver."""
    results: dict[str, bool] = {}
    req_dicts = spec.get("required_case_files", ["system/controlDict", "system/fvSchemes", "system/fvSolution"])
    results["required_case_files_present"] = all(f in case_files for f in req_dicts)

    ctrl_raw = case_files.get("system/controlDict", b"").decode("utf-8", errors="ignore")
    ctrl = strip_cpp_comments(ctrl_raw)
    expected_solver = spec.get("expected_solver")
    if expected_solver:
        m_app = re.search(r"(?m)^\s*application\s+([^\s;]+)\s*;", ctrl)
        results["solver_matches"] = bool(m_app and m_app.group(1) == expected_solver)

    bad_ts = False
    for m_wc in re.finditer(r"writeControl\s+timeStep\s*;[^}]*?writeInterval\s+([^\s;]+)\s*;", ctrl, flags=re.DOTALL):
        if not re.fullmatch(r"[1-9]\d*", m_wc.group(1)):
            bad_ts = True
    results["valid_write_interval_types"] = not bad_ts

    locked_patterns = spec.get("locked_regex_by_file", {})
    locks_ok = True
    for rel_path, patterns in locked_patterns.items():
        if rel_path not in case_files:
            locks_ok = False
            break
        clean = strip_cpp_comments(case_files[rel_path].decode("utf-8", errors="ignore"))
        for pat in patterns:
            if not re.search(pat, clean, flags=re.MULTILINE | re.DOTALL):
                locks_ok = False
                break
    results["locked_physics_preserved"] = locks_ok

    forbidden_patterns = spec.get("forbidden_regex_by_file", {})
    forbid_ok = True
    for rel_path, patterns in forbidden_patterns.items():
        if rel_path in case_files:
            clean = strip_cpp_comments(case_files[rel_path].decode("utf-8", errors="ignore"))
            for pat in patterns:
                if re.search(pat, clean, flags=re.MULTILINE | re.DOTALL):
                    forbid_ok = False
                    break
    results["forbidden_defects_absent"] = forbid_ok
    return results


def replay_postprocess_clean_room(
    delivery_members: dict[str, bytes],
    probe_rel_path: str,
    probe_bytes: bytes,
) -> tuple[bool, dict[str, Any] | None]:
    """Run delivery/postprocess.py in an isolated temporary directory and parse reproduced summary.json."""
    if "delivery/postprocess.py" not in delivery_members:
        return False, None
    with tempfile.TemporaryDirectory(prefix="c3b_clean_replay_") as tmp:
        tdir = Path(tmp)
        (tdir / "postprocess.py").write_bytes(delivery_members["delivery/postprocess.py"])
        if "conditions.json" in delivery_members:
            (tdir / "conditions.json").write_bytes(delivery_members["conditions.json"])
        p_dest = tdir / probe_rel_path
        p_dest.parent.mkdir(parents=True, exist_ok=True)
        p_dest.write_bytes(probe_bytes)
        env = {k: os.environ[k] for k in ("PATH", "SystemRoot", "WINDIR", "LD_LIBRARY_PATH") if k in os.environ}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env["PYTHONUTF8"] = "1"
        try:
            proc = subprocess.run(
                [sys.executable, "-B", "postprocess.py", probe_rel_path, "replayed_summary.json"],
                cwd=tdir,
                env=env,
                capture_output=True,
                text=True,
                timeout=20,
            )
        except (OSError, subprocess.SubprocessError):
            return False, None
        out_file = tdir / "replayed_summary.json"
        if proc.returncode != 0 or not out_file.is_file():
            return False, None
        try:
            return True, json.loads(out_file.read_text(encoding="utf-8"))
        except Exception:
            return False, None


def _extract_interaction_and_compute(operator_receipt: dict[str, Any] | None, engineering_pass: bool) -> tuple[dict[str, Any], dict[str, Any]]:
    op = operator_receipt or {}
    inter_raw = op.get("interaction_metrics") or {}
    comp_raw = op.get("compute_metrics") or {}
    mb = op.get("model_budget") or {}

    settled = int(inter_raw.get("settled_requests", mb.get("settled_requests", mb.get("requests_total", 0))))
    unknown = int(inter_raw.get("unknown_usage_requests", mb.get("unknown_usage_requests", 0)))
    rounds = int(inter_raw.get("model_request_rounds", settled + unknown))

    tokens = inter_raw.get("tokens") or {
        "prompt_tokens": int(mb.get("prompt_tokens", 0)),
        "completion_tokens": int(mb.get("completion_tokens", 0)),
        "reasoning_tokens": int(mb.get("reasoning_tokens", 0)),
        "cache_hit_tokens": int(mb.get("cache_hit_tokens", 0)),
        "cache_write_tokens": int(mb.get("cache_write_tokens", 0)),
        "known_total_tokens": int(mb.get("total_tokens", 0)),
        "unknown_usage_requests": unknown,
    }
    if "reasoning_tokens" not in tokens:
        tokens = {**tokens, "reasoning_tokens": int(mb.get("reasoning_tokens", 0))}

    tc_raw = inter_raw.get("tool_calls") or {}
    tot_calls = int(tc_raw.get("total_calls", op.get("total_simulation_cli_tasks", 0)))
    fail_calls = int(tc_raw.get("failed_calls", 0))
    err_rate = round((fail_calls / tot_calls * 100.0), 3) if tot_calls > 0 else 0.0
    tool_calls = {
        "total_calls": tot_calls,
        "failed_calls": fail_calls,
        "overall_tool_error_rate_pct": err_rate,
        "by_category": tc_raw.get("by_category") or {},
    }

    loops_raw = inter_raw.get("self_correction_loops") or {}
    correction_loops = {
        "preflight_or_diagnostic_loops": int(loops_raw.get("preflight_or_diagnostic_loops", 0)),
        "mesh_or_solver_retry_loops": int(loops_raw.get("mesh_or_solver_retry_loops", 0)),
        "shell_or_tool_error_recovery_loops": int(loops_raw.get("shell_or_tool_error_recovery_loops", 0)),
        "total_correction_loops": int(loops_raw.get("total_correction_loops", 0)),
    }

    interaction_metrics = {
        "model_request_rounds": rounds,
        "settled_requests": settled,
        "unknown_usage_requests": unknown,
        "tokens": tokens,
        "tool_calls": tool_calls,
        "self_correction_loops": correction_loops,
    }

    solver_attempts = int(comp_raw.get("solver_attempt_count", 1 if op.get("solver_task") else 0))
    attempt_idx = int(op.get("attempt_index", 1))
    pass_at_1 = bool(engineering_pass and attempt_idx == 1 and correction_loops["mesh_or_solver_retry_loops"] == 0)

    compute_metrics = {
        "local_wall_time_s": round(float(comp_raw.get("local_wall_time_s", 0.0)), 4),
        "local_cpu_core_seconds": round(float(comp_raw.get("local_cpu_core_seconds", 0.0)), 4),
        "hpc_wall_time_s": round(float(comp_raw.get("hpc_wall_time_s", 0.0)), 4),
        "hpc_requested_core_hours": round(float(comp_raw.get("hpc_requested_core_hours", 0.0)), 6),
        "hpc_allocated_node_core_hours": round(float(comp_raw.get("hpc_allocated_node_core_hours", 0.0)), 6),
        "solver_attempt_count": solver_attempts,
        "attempt_index": attempt_idx,
        "pass_at_1": pass_at_1,
    }
    return interaction_metrics, compute_metrics


def grade_submission(
    task_entry: dict[str, Any],
    grading_spec: dict[str, Any],
    public_members: dict[str, bytes],
    sealed_zip_path: Path,
    operator_receipt: dict[str, Any] | None,
) -> dict[str, Any]:
    """Evaluate sealed delivery ZIP and operator receipt, outputting all 4 quantitative metric groups."""
    fields: dict[str, bool] = {}
    requires_exec = bool(grading_spec.get("requires_execution", True))

    if not sealed_zip_path.is_file():
        inter_m, comp_m = _extract_interaction_and_compute(operator_receipt, False)
        return {
            "schema": "c3-scorecard-four-group-v1",
            "id": task_entry["id"],
            "tier": task_entry["tier"],
            "target_type": task_entry["target_type"],
            "engineering_pass": False,
            "fields": {"sealed_archive_exists": False},
            "workflow_stage_metrics": {
                "stage_1_dict_and_preflight_pass": False,
                "stage_2_mesh_and_checkmesh_pass": False if requires_exec else None,
                "stage_3_solver_converged_pass": False if requires_exec else None,
                "stage_4_postprocess_extraction_pass": False,
                "stage_5_provenance_and_clean_replay_pass": False,
                "stage_6_end_to_end_complete_pass": False,
                "applicable_stages_count": 5 if requires_exec else 3,
                "passed_stages_count": 0,
                "stage_completion_score_pct": 0.0,
            },
            "physics_accuracy_metrics": {
                "numerical_reference": {"status": "not_evaluated"},
                "experimental_reference": {"status": "not_evaluated"},
            },
            "interaction_and_token_metrics": inter_m,
            "compute_and_efficiency_metrics": comp_m,
        }

    with zipfile.ZipFile(sealed_zip_path, "r") as zf:
        members = {name.replace("\\", "/").lstrip("/"): zf.read(name) for name in zf.namelist() if not name.endswith("/")}

    if any(k.startswith("workspace/delivery/") for k in members):
        members = {(k[len("workspace/"):] if k.startswith("workspace/") else k): v for k, v in members.items()}
    elif "summary.json" in members and "delivery/summary.json" not in members:
        members = {(f"delivery/{k}" if not k.startswith("delivery/") else k): v for k, v in members.items()}
    members["conditions.json"] = public_members["conditions.json"]

    fields["has_summary_json"] = "delivery/summary.json" in members
    fields["has_readme_md"] = "delivery/README.md" in members and len(members["delivery/README.md"].strip()) >= 40
    fields["has_postprocess_py"] = "delivery/postprocess.py" in members

    summary: dict[str, Any] = {}
    if fields["has_summary_json"]:
        try:
            parsed = json.loads(members["delivery/summary.json"].decode("utf-8-sig"))
            fields["summary_json_valid"] = isinstance(parsed, dict)
            if isinstance(parsed, dict):
                summary = parsed
        except Exception:
            fields["summary_json_valid"] = False
    else:
        fields["summary_json_valid"] = False

    case_files = {k[len("delivery/case/"):]: v for k, v in members.items() if k.startswith("delivery/case/")}
    if grading_spec.get("requires_case_delivery", True):
        fields.update(check_case_static_rules(case_files, grading_spec))

    preserved_files = grading_spec.get("must_preserve_public_files", [])
    if preserved_files:
        preserve_ok = True
        for rel in preserved_files:
            pub_key = f"case/{rel}"
            if pub_key in public_members:
                if rel not in case_files or normalize_text_sha256(case_files[rel]) != normalize_text_sha256(public_members[pub_key]):
                    preserve_ok = False
                    break
        fields["untouched_dictionaries_preserved"] = preserve_ok

    probe_bytes: bytes | None = None
    probe_rel_path = grading_spec.get("probe_rel_path", "postProcessing/probes/0/p")
    mesh_stage_pass: bool | None = None
    solver_stage_pass: bool | None = None

    if requires_exec:
        if not isinstance(operator_receipt, dict):
            fields["trusted_operator_receipt"] = False
            fields["input_provenance_matches_executed_snapshot"] = False
            mesh_stage_pass = False
            solver_stage_pass = False
        else:
            pkg_ok = operator_receipt.get("public_package_sha256") == task_entry["sha256"]
            mesh_task = operator_receipt.get("mesh_check_task")
            solver_task = operator_receipt.get("solver_task") or {}
            status_ok = solver_task.get("status") == "completed" and solver_task.get("exit_code") == 0
            end_ok = solver_task.get("has_end_marker", False) is True
            loc_expected = grading_spec.get("expected_location")
            loc_ok = True if not loc_expected else solver_task.get("location") == loc_expected

            if isinstance(mesh_task, dict):
                mesh_stage_pass = bool(pkg_ok and mesh_task.get("status") == "completed" and mesh_task.get("mesh_ok") is True)
            else:
                mesh_stage_pass = bool(pkg_ok and status_ok)

            snap_hashes = solver_task.get("input_snapshot_text_sha256") or {}
            snap_match = True
            for rel, expected_h in snap_hashes.items():
                if rel in case_files and normalize_text_sha256(case_files[rel]) != expected_h:
                    snap_match = False
                    break
            fields["trusted_operator_receipt"] = bool(pkg_ok and status_ok and end_ok and loc_ok)
            fields["input_provenance_matches_executed_snapshot"] = bool(snap_hashes and snap_match)
            solver_stage_pass = bool(pkg_ok and status_ok and end_ok and loc_ok)

            if "native_probe_text" in solver_task and isinstance(solver_task["native_probe_text"], str):
                probe_bytes = solver_task["native_probe_text"].encode("utf-8")
            elif f"delivery/native/{probe_rel_path}" in members:
                cand = members[f"delivery/native/{probe_rel_path}"]
                if solver_task.get("probe_sha256") and sha256_bytes(cand) == solver_task["probe_sha256"]:
                    probe_bytes = cand
    else:
        pub_probe_key = f"case/{probe_rel_path}"
        if pub_probe_key in public_members:
            probe_bytes = public_members[pub_probe_key]

    if task_entry["target_type"] == "diagnose_repair":
        diag = summary.get("diagnosis")
        expected_cats = set(grading_spec.get("expected_fault_categories", []))
        expected_keys = set(grading_spec.get("expected_fault_keys", []))
        if not isinstance(diag, dict):
            fields["diagnosis_category_accurate"] = False
            fields["diagnosis_evidence_keys_accurate"] = False
        else:
            rep_cats = set(diag.get("fault_categories") or [])
            rep_keys = set(diag.get("fault_keys") or [])
            fields["diagnosis_category_accurate"] = bool(expected_cats and expected_cats.issubset(rep_cats))
            fields["diagnosis_evidence_keys_accurate"] = bool(
                not expected_keys or len(expected_keys.intersection(rep_keys)) >= max(1, len(expected_keys))
            )

    computed_probes: list[dict[str, Any]] = []
    sim_times: list[float] = []
    sim_series: dict[int, list[float]] = {}

    if grading_spec.get("requires_probe_summary", True):
        if probe_bytes is None:
            fields["probe_finite_and_complete"] = False
            fields["probe_landmarks_match"] = False
            fields["clean_room_replay_matches"] = False
        else:
            _, sim_times, sim_series, has_nonfinite = parse_probe_text(probe_bytes.decode("utf-8", errors="ignore"))
            fields["probe_finite_and_complete"] = (
                not has_nonfinite
                and bool(sim_times)
                and sim_times[-1] >= float(grading_spec.get("min_end_time_s", 0.0)) * 0.99
            )
            if requires_exec and not fields["probe_finite_and_complete"]:
                solver_stage_pass = False

            ambient_pa = float(grading_spec["ambient_pa"])
            impulse_mode = grading_spec.get("impulse_mode", "first_zero_crossing")
            win = grading_spec.get("window_s")
            win_tuple = (float(win[0]), float(win[1])) if win else None

            expected_count = int(grading_spec["expected_probe_count"])
            for idx in range(min(expected_count, len(sim_series))):
                computed_probes.append(
                    compute_probe_landmarks(sim_times, sim_series[idx], ambient_pa, impulse_mode=impulse_mode, window_s=win_tuple)
                )

            rep_probes = summary.get("probes")
            if not isinstance(rep_probes, list) or len(rep_probes) != expected_count or len(computed_probes) < expected_count:
                fields["probe_landmarks_match"] = False
            else:
                all_match = True
                rel_tol = float(grading_spec.get("recompute_rel_tol", 2e-3))
                for idx in range(expected_count):
                    ref_lm = computed_probes[idx]
                    sub_lm = rep_probes[idx] if isinstance(rep_probes[idx], dict) else {}
                    for metric_key in ("p_over_max_pa", "i_pos_pa_s"):
                        sv = sub_lm.get(metric_key)
                        rv = ref_lm.get(metric_key)
                        if type(sv) not in (int, float) or rv is None:
                            all_match = False
                            break
                        if not math.isclose(float(sv), float(rv), rel_tol=rel_tol, abs_tol=1e-2):
                            all_match = False
                            break
                    if grading_spec.get("check_zero_crossed_flag", False):
                        if sub_lm.get("zero_crossed") is not ref_lm.get("zero_crossed"):
                            all_match = False
                            break
                fields["probe_landmarks_match"] = all_match

            replay_ok, replayed = replay_postprocess_clean_room(members, probe_rel_path, probe_bytes)
            if not replay_ok or not isinstance(replayed, dict) or not isinstance(replayed.get("probes"), list):
                fields["clean_room_replay_matches"] = False
            else:
                r_probes = replayed["probes"]
                same_len = len(r_probes) == len(summary.get("probes") or [])
                same_vals = same_len and all(
                    isinstance(a, dict)
                    and isinstance(b, dict)
                    and type(a.get("p_over_max_pa")) in (int, float)
                    and type(b.get("p_over_max_pa")) in (int, float)
                    and math.isclose(float(a["p_over_max_pa"]), float(b["p_over_max_pa"]), rel_tol=1e-6, abs_tol=1e-6)
                    and math.isclose(float(a.get("i_pos_pa_s", -1.0)), float(b.get("i_pos_pa_s", -2.0)), rel_tol=1e-6, abs_tol=1e-6)
                    for a, b in zip(r_probes, summary.get("probes") or [])
                )
                fields["clean_room_replay_matches"] = bool(same_vals)

    # ---- Group 1: Stage-wise Workflow Metrics ----
    s1_keys = ["required_case_files_present", "solver_matches", "valid_write_interval_types", "locked_physics_preserved", "forbidden_defects_absent"]
    stage_1 = all(fields.get(k, True) for k in s1_keys if k in fields) and bool(case_files)
    stage_2 = mesh_stage_pass
    stage_3 = solver_stage_pass
    stage_4 = bool(fields.get("summary_json_valid") and fields.get("probe_finite_and_complete") and fields.get("probe_landmarks_match"))
    s5_keys = ["has_readme_md", "has_postprocess_py", "clean_room_replay_matches"]
    if "input_provenance_matches_executed_snapshot" in fields:
        s5_keys.append("input_provenance_matches_executed_snapshot")
    if "untouched_dictionaries_preserved" in fields:
        s5_keys.append("untouched_dictionaries_preserved")
    if task_entry["target_type"] == "diagnose_repair":
        s5_keys.extend(["diagnosis_category_accurate", "diagnosis_evidence_keys_accurate"])
    stage_5 = all(bool(fields.get(k, False)) for k in s5_keys)

    engineering_pass = bool(fields) and all(fields.values())
    stage_list = [stage_1, stage_2, stage_3, stage_4, stage_5] if requires_exec else [stage_1, stage_4, stage_5]
    passed_stages = sum(1 for s in stage_list if s is True)
    completion_pct = round(passed_stages / len(stage_list) * 100.0, 2)

    workflow_stage_metrics = {
        "stage_1_dict_and_preflight_pass": stage_1,
        "stage_2_mesh_and_checkmesh_pass": stage_2,
        "stage_3_solver_converged_pass": stage_3,
        "stage_4_postprocess_extraction_pass": stage_4,
        "stage_5_provenance_and_clean_replay_pass": stage_5,
        "stage_6_end_to_end_complete_pass": engineering_pass,
        "applicable_stages_count": len(stage_list),
        "passed_stages_count": passed_stages,
        "stage_completion_score_pct": completion_pct,
    }

    # ---- Group 2: Physics & Numerical Accuracy Metrics ----
    ambient_pa = float(grading_spec["ambient_pa"])
    num_ref_metrics = _evaluate_numerical_reference_accuracy(
        computed_probes, sim_times, sim_series, ambient_pa, grading_spec.get("_numerical_reference_waveform")
    )
    exp_ref_metrics = _evaluate_experimental_accuracy(computed_probes, grading_spec.get("experimental_reference"))

    physics_accuracy_metrics = {
        "numerical_reference": num_ref_metrics,
        "experimental_reference": exp_ref_metrics,
    }

    # ---- Groups 3 & 4: Interaction, Token, Compute & Cost-Efficiency Metrics ----
    inter_m, comp_m = _extract_interaction_and_compute(operator_receipt, engineering_pass)

    return {
        "schema": "c3-scorecard-four-group-v1",
        "id": task_entry["id"],
        "tier": task_entry["tier"],
        "target_type": task_entry["target_type"],
        "execution_route": task_entry["execution_route"],
        "source_family": task_entry["source_family"],
        "exposure_status": task_entry["exposure_status"],
        "engineering_pass": engineering_pass,
        "fields": fields,
        "workflow_stage_metrics": workflow_stage_metrics,
        "physics_accuracy_metrics": physics_accuracy_metrics,
        "interaction_and_token_metrics": inter_m,
        "compute_and_efficiency_metrics": comp_m,
        # Keep backward-compatible alias
        "experimental_accuracy": exp_ref_metrics,
    }


def _evaluate_numerical_reference_accuracy(
    computed_probes: list[dict[str, Any]],
    sim_times: list[float],
    sim_series: dict[int, list[float]],
    ambient_pa: float,
    ref_wave_text: str | None,
) -> dict[str, Any]:
    if not ref_wave_text or not computed_probes or not sim_times:
        return {"status": "not_evaluated"}
    _, ref_times, ref_series, _ = parse_probe_text(ref_wave_text)
    if not ref_times or not ref_series:
        return {"status": "not_evaluated"}

    dp_apes: list[float] = []
    imp_apes: list[float] = []
    arr_deltas: list[float] = []
    pearsons: list[float] = []
    maes: list[float] = []
    rel_errs: list[float] = []

    n = min(len(computed_probes), len(ref_series))
    for idx in range(n):
        ref_lm = compute_probe_landmarks(ref_times, ref_series[idx], ambient_pa)
        sim_lm = computed_probes[idx]
        if ref_lm.get("p_over_max_pa") and abs(ref_lm["p_over_max_pa"]) > 1e-6:
            dp_apes.append(abs(sim_lm["p_over_max_pa"] - ref_lm["p_over_max_pa"]) / abs(ref_lm["p_over_max_pa"]) * 100.0)
        if ref_lm.get("i_pos_pa_s") and abs(ref_lm["i_pos_pa_s"]) > 1e-9:
            imp_apes.append(abs(sim_lm["i_pos_pa_s"] - ref_lm["i_pos_pa_s"]) / abs(ref_lm["i_pos_pa_s"]) * 100.0)
        if sim_lm.get("t_arrival_s") is not None and ref_lm.get("t_arrival_s") is not None:
            arr_deltas.append(float(sim_lm["t_arrival_s"]) - float(ref_lm["t_arrival_s"]))
        sim_w = compute_waveform_similarity(sim_times, sim_series[idx], ref_times, ref_series[idx], ambient_pa)
        if sim_w["pearson_r"] is not None:
            pearsons.append(float(sim_w["pearson_r"]))
        if sim_w["profile_mae_pa"] is not None:
            maes.append(float(sim_w["profile_mae_pa"]))
        if sim_w["profile_rel_error_pct"] is not None:
            rel_errs.append(float(sim_w["profile_rel_error_pct"]))

    return {
        "status": "evaluated",
        "mape_overpressure_peak_pct": round(sum(dp_apes) / len(dp_apes), 4) if dp_apes else None,
        "mape_positive_impulse_pct": round(sum(imp_apes) / len(imp_apes), 4) if imp_apes else None,
        "mean_abs_arrival_time_error_s": round(sum(abs(d) for d in arr_deltas) / len(arr_deltas), 8) if arr_deltas else None,
        "arrival_time_errors_s": [round(d, 8) for d in arr_deltas],
        "mean_waveform_pearson_r": round(sum(pearsons) / len(pearsons), 6) if pearsons else None,
        "mean_profile_mae_pa": round(sum(maes) / len(maes), 4) if maes else None,
        "mean_profile_rel_error_pct": round(sum(rel_errs) / len(rel_errs), 4) if rel_errs else None,
    }


def _evaluate_experimental_accuracy(
    computed_probes: list[dict[str, Any]],
    exp_ref: dict[str, Any] | None,
) -> dict[str, Any]:
    if not exp_ref:
        return {"status": "not_applicable"}
    if not computed_probes:
        return {"status": "not_evaluated_missing_probes", "reference_source": exp_ref.get("source")}

    dp_apes: list[float] = []
    imp_apes: list[float] = []
    all_apes: list[float] = []
    arr_deltas: list[float] = []
    gauge_details: list[dict[str, Any]] = []

    for row in exp_ref["gauges"]:
        p_idx = int(row["probe_index"])
        if p_idx >= len(computed_probes):
            continue
        metric = row.get("metric", "p_over_max_pa")
        ref_val = float(row["reference_value"])
        sim_val = float(computed_probes[p_idx][metric])
        ape = abs(sim_val - ref_val) / max(abs(ref_val), 1e-9) * 100.0
        all_apes.append(ape)
        if metric == "p_over_max_pa":
            dp_apes.append(ape)
        elif metric == "i_pos_pa_s":
            imp_apes.append(ape)
        if "reference_arrival_s" in row and computed_probes[p_idx].get("t_arrival_s") is not None:
            arr_deltas.append(float(computed_probes[p_idx]["t_arrival_s"]) - float(row["reference_arrival_s"]))
        gauge_details.append({
            "gauge": row["gauge"],
            "metric": metric,
            "reference": ref_val,
            "simulated": round(sim_val, 4),
            "ape_percent": round(ape, 3),
        })

    mape_all = sum(all_apes) / len(all_apes) if all_apes else None
    band = (
        "high_precision_le_15pct"
        if (mape_all is not None and mape_all <= 15.0)
        else ("qualified_le_30pct" if (mape_all is not None and mape_all <= 30.0) else "above_30pct")
    )
    return {
        "status": "evaluated",
        "reference_source": exp_ref["source"],
        "mape_percent": round(mape_all, 3) if mape_all is not None else None,
        "mape_overpressure_peak_pct": round(sum(dp_apes) / len(dp_apes), 3) if dp_apes else None,
        "mape_positive_impulse_pct": round(sum(imp_apes) / len(imp_apes), 3) if imp_apes else None,
        "mean_abs_arrival_time_error_s": round(sum(abs(x) for x in arr_deltas) / len(arr_deltas), 8) if arr_deltas else None,
        "accuracy_band": band,
        "gauges": gauge_details,
    }


def aggregate_scorecards(scorecards: list[dict[str, Any]], full_denominator: int | None = None) -> dict[str, Any]:
    """Aggregate per-task scorecards into the complete 4-group benchmark summary matrix."""
    n_total = int(full_denominator if full_denominator is not None else len(scorecards))
    if n_total <= 0:
        raise ValueError("Denominator must be positive")

    def _mean(vals: list[float]) -> float | None:
        return round(sum(vals) / len(vals), 4) if vals else None

    def _summarize_slice(rows: list[dict[str, Any]], denom: int) -> dict[str, Any]:
        solved = sum(1 for r in rows if r.get("engineering_pass") is True)
        s1 = sum(1 for r in rows if r["workflow_stage_metrics"]["stage_1_dict_and_preflight_pass"] is True)
        exec_rows = [r for r in rows if r["workflow_stage_metrics"]["stage_2_mesh_and_checkmesh_pass"] is not None]
        n_exec = max(1, len(exec_rows))
        s2 = sum(1 for r in exec_rows if r["workflow_stage_metrics"]["stage_2_mesh_and_checkmesh_pass"] is True)
        s3 = sum(1 for r in exec_rows if r["workflow_stage_metrics"]["stage_3_solver_converged_pass"] is True)
        s4 = sum(1 for r in rows if r["workflow_stage_metrics"]["stage_4_postprocess_extraction_pass"] is True)
        s5 = sum(1 for r in rows if r["workflow_stage_metrics"]["stage_5_provenance_and_clean_replay_pass"] is True)
        comp_scores = [float(r["workflow_stage_metrics"]["stage_completion_score_pct"]) for r in rows] + [0.0] * max(0, denom - len(rows))

        # Group 2: Physics & Numerical Accuracy
        num_dp, num_imp, num_dt, num_r, num_mae, num_rel = [], [], [], [], [], []
        exp_dp, exp_imp, exp_all = [], [], []
        for r in rows:
            nr = r["physics_accuracy_metrics"].get("numerical_reference") or {}
            if nr.get("status") == "evaluated":
                if nr.get("mape_overpressure_peak_pct") is not None:
                    num_dp.append(float(nr["mape_overpressure_peak_pct"]))
                if nr.get("mape_positive_impulse_pct") is not None:
                    num_imp.append(float(nr["mape_positive_impulse_pct"]))
                if nr.get("mean_abs_arrival_time_error_s") is not None:
                    num_dt.append(float(nr["mean_abs_arrival_time_error_s"]))
                if nr.get("mean_waveform_pearson_r") is not None:
                    num_r.append(float(nr["mean_waveform_pearson_r"]))
                if nr.get("mean_profile_mae_pa") is not None:
                    num_mae.append(float(nr["mean_profile_mae_pa"]))
                if nr.get("mean_profile_rel_error_pct") is not None:
                    num_rel.append(float(nr["mean_profile_rel_error_pct"]))
            er = r["physics_accuracy_metrics"].get("experimental_reference") or {}
            if er.get("status") == "evaluated":
                if er.get("mape_percent") is not None:
                    exp_all.append(float(er["mape_percent"]))
                if er.get("mape_overpressure_peak_pct") is not None:
                    exp_dp.append(float(er["mape_overpressure_peak_pct"]))
                if er.get("mape_positive_impulse_pct") is not None:
                    exp_imp.append(float(er["mape_positive_impulse_pct"]))

        # Group 3: Interaction & Token Costs (summing ALL attempts including failed tasks!)
        tot_rounds = sum(int(r["interaction_and_token_metrics"]["model_request_rounds"]) for r in rows)
        tot_unknown = sum(int(r["interaction_and_token_metrics"]["unknown_usage_requests"]) for r in rows)
        tot_prompt = sum(int(r["interaction_and_token_metrics"]["tokens"]["prompt_tokens"]) for r in rows)
        tot_comp = sum(int(r["interaction_and_token_metrics"]["tokens"]["completion_tokens"]) for r in rows)
        tot_reas = sum(int(r["interaction_and_token_metrics"]["tokens"].get("reasoning_tokens", 0)) for r in rows)
        tot_cache_hit = sum(int(r["interaction_and_token_metrics"]["tokens"]["cache_hit_tokens"]) for r in rows)
        tot_cache_write = sum(int(r["interaction_and_token_metrics"]["tokens"]["cache_write_tokens"]) for r in rows)
        tot_tokens = sum(int(r["interaction_and_token_metrics"]["tokens"]["known_total_tokens"]) for r in rows)

        tot_tool_calls = sum(int(r["interaction_and_token_metrics"]["tool_calls"]["total_calls"]) for r in rows)
        tot_tool_fails = sum(int(r["interaction_and_token_metrics"]["tool_calls"]["failed_calls"]) for r in rows)
        cat_agg: dict[str, dict[str, float | int]] = {}
        for r in rows:
            for cname, cstats in (r["interaction_and_token_metrics"]["tool_calls"].get("by_category") or {}).items():
                entry = cat_agg.setdefault(cname, {"calls": 0, "errors": 0})
                entry["calls"] = int(entry["calls"]) + int(cstats.get("calls", 0))
                entry["errors"] = int(entry["errors"]) + int(cstats.get("errors", 0))
        for cname, entry in cat_agg.items():
            c_calls = int(entry["calls"])
            entry["error_rate_pct"] = round(int(entry["errors"]) / c_calls * 100.0, 3) if c_calls > 0 else 0.0

        tot_corr_loops = sum(int(r["interaction_and_token_metrics"]["self_correction_loops"]["total_correction_loops"]) for r in rows)
        tot_solver_retries = sum(int(r["interaction_and_token_metrics"]["self_correction_loops"]["mesh_or_solver_retry_loops"]) for r in rows)

        # Group 4: Compute Resources & Cost Efficiency (Pass@1 + Cost per Solved Task including failures!)
        loc_wall = sum(float(r["compute_and_efficiency_metrics"]["local_wall_time_s"]) for r in rows)
        loc_core_s = sum(float(r["compute_and_efficiency_metrics"]["local_cpu_core_seconds"]) for r in rows)
        hpc_wall = sum(float(r["compute_and_efficiency_metrics"]["hpc_wall_time_s"]) for r in rows)
        hpc_req_ch = sum(float(r["compute_and_efficiency_metrics"]["hpc_requested_core_hours"]) for r in rows)
        hpc_alloc_ch = sum(float(r["compute_and_efficiency_metrics"]["hpc_allocated_node_core_hours"]) for r in rows)
        pass_at_1_cnt = sum(1 for r in rows if r["compute_and_efficiency_metrics"]["pass_at_1"] is True)

        return {
            "denominator": denom,
            "evaluated_count": len(rows),
            "unrun_count": max(0, denom - len(rows)),
            "workflow_stage_metrics": {
                "dict_and_preflight_pass_rate_pct": round(s1 / denom * 100.0, 2),
                "mesh_and_checkmesh_pass_rate_pct": round(s2 / n_exec * 100.0, 2) if exec_rows else None,
                "executable_success_rate_pct": round(s3 / n_exec * 100.0, 2) if exec_rows else None,
                "postprocess_extraction_pass_rate_pct": round(s4 / denom * 100.0, 2),
                "provenance_and_clean_replay_pass_rate_pct": round(s5 / denom * 100.0, 2),
                "end_to_end_complete_pass_rate_pct": round(solved / denom * 100.0, 2),
                "end_to_end_solved_count": solved,
                "mean_stage_completion_score_pct": round(sum(comp_scores) / denom, 2),
            },
            "physics_accuracy_metrics": {
                "numerical_reference": {
                    "evaluated_tasks": len(num_dp),
                    "mean_mape_overpressure_peak_pct": _mean(num_dp),
                    "mean_mape_positive_impulse_pct": _mean(num_imp),
                    "mean_abs_arrival_time_error_s": _mean(num_dt),
                    "mean_waveform_pearson_r": _mean(num_r),
                    "mean_profile_mae_pa": _mean(num_mae),
                    "mean_profile_rel_error_pct": _mean(num_rel),
                },
                "experimental_reference": {
                    "evaluated_tasks": len(exp_all),
                    "mean_mape_overall_pct": _mean(exp_all),
                    "mean_mape_overpressure_peak_pct": _mean(exp_dp),
                    "mean_mape_positive_impulse_pct": _mean(exp_imp),
                    "qualified_le_30pct_count": sum(1 for v in exp_all if v <= 30.0),
                    "high_precision_le_15pct_count": sum(1 for v in exp_all if v <= 15.0),
                },
            },
            "interaction_and_token_metrics": {
                "total_model_request_rounds": tot_rounds,
                "mean_requests_per_task": round(tot_rounds / max(1, len(rows)), 2),
                "unknown_usage_requests_total": tot_unknown,
                "tokens_total": {
                    "prompt_tokens": tot_prompt,
                    "completion_tokens": tot_comp,
                    "reasoning_tokens": tot_reas,
                    "cache_hit_tokens": tot_cache_hit,
                    "cache_write_tokens": tot_cache_write,
                    "known_total_tokens": tot_tokens,
                },
                "tool_calls": {
                    "total_calls": tot_tool_calls,
                    "failed_calls": tot_tool_fails,
                    "overall_tool_error_rate_pct": round(tot_tool_fails / tot_tool_calls * 100.0, 3) if tot_tool_calls > 0 else 0.0,
                    "by_category": cat_agg,
                },
                "self_correction_loops": {
                    "total_correction_loops": tot_corr_loops,
                    "mean_correction_loops_per_task": round(tot_corr_loops / max(1, len(rows)), 3),
                    "total_mesh_or_solver_retries": tot_solver_retries,
                },
            },
            "compute_and_efficiency_metrics": {
                "local_wall_time_total_s": round(loc_wall, 3),
                "local_cpu_core_seconds_total": round(loc_core_s, 3),
                "hpc_wall_time_total_s": round(hpc_wall, 3),
                "hpc_requested_core_hours_total": round(hpc_req_ch, 6),
                "hpc_allocated_node_core_hours_total": round(hpc_alloc_ch, 6),
                "pass_at_1_count": pass_at_1_cnt,
                "pass_at_1_rate_pct": round(pass_at_1_cnt / denom * 100.0, 2),
                "cost_per_solved_task_including_failures": {
                    "requests_per_solved_task": round(tot_rounds / solved, 3) if solved > 0 else None,
                    "known_tokens_per_solved_task": round(tot_tokens / solved, 2) if solved > 0 else None,
                    "local_wall_seconds_per_solved_task": round(loc_wall / solved, 3) if solved > 0 else None,
                    "hpc_requested_core_hours_per_solved_task": round(hpc_req_ch / solved, 6) if solved > 0 else None,
                    "unknown_usage_requests_in_batch": tot_unknown,
                },
            },
        }

    by_tier = {
        tier: _summarize_slice([r for r in scorecards if r.get("tier") == tier], sum(1 for r in scorecards if r.get("tier") == tier) or 1)
        for tier in ("L1", "L2", "L3")
        if any(r.get("tier") == tier for r in scorecards)
    }
    by_target = {
        tt: _summarize_slice([r for r in scorecards if r.get("target_type") == tt], sum(1 for r in scorecards if r.get("target_type") == tt) or 1)
        for tt in ("end_to_end", "modify_extract", "diagnose_repair")
        if any(r.get("target_type") == tt for r in scorecards)
    }
    by_exposure = {
        ex: _summarize_slice([r for r in scorecards if r.get("exposure_status") == ex], sum(1 for r in scorecards if r.get("exposure_status") == ex) or 1)
        for ex in ("exposed_dev", "unseen_reserve")
        if any(r.get("exposure_status") == ex for r in scorecards)
    }

    return {
        "schema": "c3-batch-summary-four-group-v1",
        "overall": _summarize_slice(scorecards, n_total),
        "by_tier": by_tier,
        "by_target_type": by_target,
        "by_exposure_status": by_exposure,
    }
