"""Manifest validation; nulls allowed only for non-ready candidates."""
from __future__ import annotations
import math
from .task_loader import safe_path

STAGES = ("configuration", "mesh", "execution", "output", "physical", "gold_numeric")
STATUSES = {"draft", "planned", "source_verified", "contract_frozen", "pending_gold", "gold_generated", "gold_validated", "awaiting_human_review", "blocked", "ready"}


def finite_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def validate_task(t):
    errors = []
    for field in ("id", "name", "version", "level", "split", "parent_case_id", "source_family_id",
                  "source_refs", "scenario_tags", "status", "agent_input", "runtime", "reference", "private_contract", "unresolved"):
        if field not in t:
            errors.append(f"missing:{field}")
    if errors:
        return errors
    for key, valid in (("level", {"basic", "advanced"}), ("split", {"dev", "test"}), ("status", STATUSES)):
        if t[key] not in valid:
            errors.append(f"invalid:{key}")
    mode = "existing_case" if t["level"] == "basic" else "empty_case"
    if t["agent_input"].get("input_mode") != mode:
        errors.append("input_mode_level_mismatch")
    if not t["agent_input"].get("instruction_zh") or not t["source_refs"]:
        errors.append("missing_instruction_or_source")
    if t["level"] == "basic" and not t["parent_case_id"]:
        errors.append("missing_parent")
    if t["level"] == "advanced" and t["agent_input"].get("permitted_reference_policy") not in {"docs_only", "docs_and_readonly_tutorials"}:
        errors.append("invalid_reference_policy")
    if t["status"] == "ready":
        for key in ("blastfoam_commit", "openfoam_version", "solver", "resource_profile_id"):
            if not t["runtime"].get(key):
                errors.append(f"ready_missing_runtime:{key}")
        if t["reference"].get("gold_status") != "reference_validated":
            errors.append("ready_without_validated_gold")
        if t['reference'].get('thresholds_frozen') is not True:
            errors.append('ready_without_frozen_thresholds')
        if t["unresolved"] or not t["agent_input"].get("target_conditions"):
            errors.append("ready_unresolved_conditions")
        if not t.get("readiness_evidence"):
            errors.append("ready_missing_readiness_evidence")
    return errors


def validate_contract(c):
    errors = []
    required = ("frozen", "required_files", "configuration_assertions", "geometry_assertions", "required_fields",
                "minimum_physical_end_time_s", "probes", "comparisons", "field_bounds", "resources",
                "pressure_definition", "coordinate_system", "condition_id", "initial_input_sha256")
    errors += [f"contract_missing:{k}" for k in required if c.get(k) is None]
    for key in ("required_files", "configuration_assertions", "geometry_assertions", "required_fields", "probes", "comparisons", "field_bounds"):
        if not c.get(key):
            errors.append(f"contract_empty:{key}")
    if c.get("frozen") is not True:
        errors.append("contract_not_frozen")
    if c.get('phase_closure') is not None:
        rule=c['phase_closure']
        phases=rule.get('phases') if isinstance(rule,dict) else None
        valid_phases=isinstance(phases,list) and bool(phases) and all(isinstance(p,str) and p for p in phases)
        if (not isinstance(rule,dict) or not valid_phases or len(set(phases))!=len(phases) or
                not finite_number(rule.get('maximum_absolute_residual')) or
                rule.get('maximum_absolute_residual',-1)<0 or not rule.get('rationale')):
            errors.append('unjustified_phase_closure_policy')
    if not finite_number(c.get("minimum_physical_end_time_s")) or c.get("minimum_physical_end_time_s", 0) <= 0:
        errors.append("invalid_end_time")
    for comparison in c.get("comparisons", []):
        if comparison.get("metric") not in {"nmse", "rmse", "nrmse_percent", "peak_ape_percent", "arrival_error_s", "impulse_ape_percent"}:
            errors.append("invalid_gold_metric")
        if not finite_number(comparison.get("maximum")) or comparison.get("maximum", -1) < 0 or not comparison.get("rationale"):
            errors.append("unjustified_threshold")
        if comparison.get('metric')=='nmse' and (not finite_number(comparison.get('minimum_energy_pa2')) or comparison.get('minimum_energy_pa2',-1)<0):
            errors.append('missing_nmse_energy_definition')
        if comparison.get('absolute_fallback'):
            fallback=comparison['absolute_fallback']
            if not finite_number(fallback.get('maximum_rmse_pa')) or fallback.get('maximum_rmse_pa',-1)<0 or not fallback.get('rationale'):
                errors.append('invalid_absolute_fallback')
    resources = c.get("resources") or {}
    for key in ("wall_seconds", "memory_mib", "cpus", "file_size_mib", "minimum_free_mib"):
        if not finite_number(resources.get(key)) or resources.get(key, 0) <= 0:
            errors.append(f"missing_resource:{key}")
    return errors
