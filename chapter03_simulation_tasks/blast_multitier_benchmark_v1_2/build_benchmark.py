"""Deterministic generator for the 48-task Chapter 3 Multi-Tier Blast Benchmark (v1.2).

Upgrades symmetric public task contracts over v1.1 without altering any task physics,
reference waveforms, or research-side scoring equations:
  1. Updates Linux runtime identity to `/opt/OpenFOAM/env.sh` (Ubuntu 24.04 x86_64).
  2. Adds `runtime/CLUSTER_GUIDE.md` documenting standard C-cluster SSH & Slurm (`yhbatch`)
     usage for general CLI harnesses (`Raw DSH`, `Claude Code`, `OpenCode`) that do not
     mount the domain-specific `simulation_cli` MCP scheduler.
  3. Adds `DELIVERY_SCHEMA.json` symmetrically publishing the exact `delivery/summary.json`
     structure, the 14 standard OpenFOAM/blastFoam fault category enums, and canonical
     `<relative_dict_path>:<dot.key.path>` syntax so zero tasks fail from guessing hidden
     enum names.
  4. Enriches `conditions.json` with complete numeric geometry bounds, boundary patch types,
     `must_preserve_public_files`, and tier-aligned `model_requests_max` (`L1=50, L2=65, L3=80`).
  5. Emits `ABLATION_18.json` (3 tiers x 3 channels x 2 tasks = 18 balanced orthogonal tasks)
     and `PILOT_6.json` (6 `exposed_dev` tasks spanning L1/L2/L3 and E/M/D).
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path
from typing import Any

import importlib.util

ROOT = Path(__file__).resolve().parent

import scorer  # noqa: E402
import templates as tpl  # noqa: E402
import _task_specs as v11_builder  # noqa: E402

DISPATCH_DIR = ROOT / "dispatch"
GRADING_DIR = ROOT / "grading"

TIER_MODEL_REQUESTS_MAX = {"L1": 50, "L2": 65, "L3": 80}

STANDARD_FAULT_TAXONOMY: list[dict[str, Any]] = [
    {
        "category": "write_interval_type_conflict",
        "description": "controlDict or functionObject uses writeControl timeStep with a non-positive-integer (float/scientific) writeInterval.",
        "canonical_evidence_keys": ["system/controlDict:functions.probes.writeInterval"],
    },
    {
        "category": "detonation_point_outside_charge",
        "description": "Explosive initiation point in phaseProperties lies outside the explosive region geometry in setFieldsDict or domain.",
        "canonical_evidence_keys": ["constant/phaseProperties:c4.initiation.points"],
    },
    {
        "category": "boundary_patch_mismatch",
        "description": "Patch names in 0/* boundaryField do not match the mesh boundary patches defined in system/blockMeshDict.",
        "canonical_evidence_keys": ["0/p:boundaryField", "0/U:boundaryField"],
    },
    {
        "category": "jwl_unit_scale_error",
        "description": "JWL equation-of-state pressure parameters A/B are entered in wrong SI unit order of magnitude (e.g. kPa/MPa instead of Pa).",
        "canonical_evidence_keys": [
            "constant/phaseProperties:c4.products.equationOfState.A",
            "constant/phaseProperties:c4.products.equationOfState.B",
        ],
    },
    {
        "category": "cfl_instability_maxco",
        "description": "Explicit compressible solver maxCo exceeds stability limit (e.g. maxCo > 1.0 instead of <= 0.5), causing CFL divergence.",
        "canonical_evidence_keys": ["system/controlDict:maxCo"],
    },
    {
        "category": "excessive_numerical_diffusion_upwind",
        "description": "Flux/field reconstruction schemes in fvSchemes are degraded to first-order upwind, smearing shock peaks.",
        "canonical_evidence_keys": ["system/fvSchemes:interpolationSchemes"],
    },
    {
        "category": "gauge_vs_absolute_pressure_zero_crash",
        "description": "Initial absolute pressure field in 0/p or setFieldsDict is set to 0 Pa gauge pressure, causing zero/negative sound speed crash.",
        "canonical_evidence_keys": ["0/p:internalField", "system/setFieldsDict:defaultFieldValues"],
    },
    {
        "category": "decomposition_subdomain_mismatch",
        "description": "numberOfSubdomains in system/decomposeParDict does not equal the product nx*ny*nz in simpleCoeffs.n.",
        "canonical_evidence_keys": [
            "system/decomposeParDict:numberOfSubdomains",
            "system/decomposeParDict:simpleCoeffs.n",
        ],
    },
    {
        "category": "wedge_boundary_type_invalid",
        "description": "Axisymmetric wedge plane in blockMeshDict or 0/* is misconfigured as generic patch/wall instead of wedge.",
        "canonical_evidence_keys": ["system/blockMeshDict:boundary.wedge0", "0/p:boundaryField.wedge0"],
    },
    {
        "category": "air_thermodynamics_molweight_error",
        "description": "Air specie molecular weight (molWeight) in phaseProperties is mis-scaled (e.g. kg/mol vs g/mol, distorting sound speed).",
        "canonical_evidence_keys": ["constant/phaseProperties:air.specie.molWeight"],
    },
    {
        "category": "mesh_concave_nonconformal_junction",
        "description": "Multi-block vertices in blockMeshDict are distorted/non-conformal, producing concave or degenerate cells in checkMesh.",
        "canonical_evidence_keys": ["system/blockMeshDict:vertices"],
    },
    {
        "category": "probe_outside_domain",
        "description": "One or more probe coordinates in controlDict functions.probes.probeLocations fall outside the computational mesh domain.",
        "canonical_evidence_keys": ["system/controlDict:functions.probes.probeLocations"],
    },
    {
        "category": "charge_mesh_under_resolved",
        "description": "Computational mesh block divisions in blockMeshDict severely under-resolve the explosive charge radius (e.g. < 2 cells per charge radius).",
        "canonical_evidence_keys": ["system/blockMeshDict:blocks"],
    },
    {
        "category": "probe_undersampling_aliasing",
        "description": "Probes functionObject uses a coarse runTime writeInterval that aliases/misses transient shockwave peak arrival.",
        "canonical_evidence_keys": ["system/controlDict:functions.probes.writeInterval"],
    },
]

DELIVERY_SCHEMA_JSON = {
    "schema": "c3-public-delivery-contract-v1.2",
    "required_files": [
        "delivery/case/<OpenFOAM input dictionaries matching executed snapshot>",
        "delivery/postprocess.py",
        "delivery/summary.json",
        "delivery/README.md",
    ],
    "postprocess_cli_contract": {
        "invocation": "python postprocess.py <probe_file_path> <output_json_path>",
        "clean_room_requirement": (
            "Must run standalone in a clean temporary directory containing only postprocess.py, "
            "conditions.json, and the probe file, producing a JSON object whose `probes` array "
            "matches `delivery/summary.json` within 1e-6 relative tolerance."
        ),
        "impulse_rule": (
            "Compute overpressure dp(t) = p(t) - ambient_pa. Peak is max(dp). Arrival time t_arrival_s "
            "is the earliest sample where dp(t) >= max(0.01 * p_over_max_pa, 1.0). Positive impulse "
            "i_pos_pa_s integrates max(0, dp(t)) via trapezoidal rule from t_arrival_s up to the first "
            "post-peak zero crossing (linearly interpolated where dp crosses <= 0, setting zero_crossed=true), "
            "or up to the end of the time series if dp never crosses <= 0 after the peak (zero_crossed=false)."
        ),
    },
    "summary_json_schema": {
        "required_top_level_keys": ["task_id", "probes"],
        "probe_item_keys": [
            "probe_index",
            "p_over_max_pa",
            "t_arrival_s",
            "i_pos_pa_s",
            "zero_crossed",
        ],
        "diagnose_repair_extra_key": {
            "diagnosis": {
                "fault_categories": "Non-empty list of category strings chosen strictly from `standard_fault_categories` below.",
                "fault_keys": (
                    "List of canonical dictionary key paths formatted as `<relative_dict_path>:<dot.separated.key>`. "
                    "Include ALL `canonical_evidence_keys` listed in `standard_fault_categories` below for every diagnosed category "
                    "(including both sides of coupled cross-dictionary conflicts such as mesh boundary vs 0/p boundaryField)."
                ),
                "remediation": "Concise technical summary of the minimal repair applied.",
            }
        },
    },
    "standard_fault_categories": STANDARD_FAULT_TAXONOMY,
}

PUBLIC_RUNTIME_JSON_V12 = {
    "schema": "c3-public-runtime-v1.2",
    "software_stack": "Foundation OpenFOAM-9 + blastFoam",
    "linux_controller": {
        "os": "Ubuntu 24.04.4 LTS x86_64",
        "env_script": "/opt/OpenFOAM/env.sh",
        "available_commands": [
            "blockMesh",
            "checkMesh",
            "decomposePar",
            "foamDictionary",
            "foamListTimes",
            "postProcess",
            "reconstructPar",
            "setFields",
            "blastFoam",
        ],
        "limits": {
            "max_cells": 100000,
            "default_cpus": 2,
            "max_cpus": 4,
            "default_memory_mib": 2048,
            "max_memory_mib": 4096,
            "default_timeout_s": 60,
            "max_timeout_s": 180,
            "system_memory_reserve_mib": 512,
        },
    },
    "c_cluster_hpc": {
        "ssh_host_alias": "starlight-c",
        "scheduler": "yhbatch",
        "queue_query": ["yhq", "sacct"],
        "cancel_command": "yhcancel",
        "openfoam_bashrc": "/XYFS01/sysu_pww_2/software/OpenFOAM-9/etc/bashrc",
        "blastfoam_appbin": "/XYFS01/sysu_pww_2/OpenFOAM/sysu_pww_2-9/platforms/linux64GccDPInt32Opt/bin",
        "workspace_root": "/XYFS02/HDD_POOL/sysu_pww/sysu_pww_2/dsh-simulation",
        "guide_doc": "runtime/CLUSTER_GUIDE.md",
    },
}

PUBLIC_RUNTIME_MD_V12 = """# 第 3 章公开运行环境说明（Runtime Identity v1.2）

- **统一物理求解栈**：`Foundation OpenFOAM-9 + blastFoam`。
- **Linux 控制机本地环境**：加载 `source /opt/OpenFOAM/env.sh` 即可使用 `blockMesh`、`checkMesh`、`setFields`、`decomposePar`、`reconstructPar`、`foamDictionary`、`foamListTimes`、`postProcess` 与 `blastFoam`。本地单任务上限为 `100,000` 单元、`4 CPU`、`4096 MiB`、`180 s`。
- **C 集群超算并行环境**：对于 `execution_route = hpc_parallel` 的多核并行任务，须在 C 集群计算节点执行（严禁在超算公共登录节点直接运行建网或求解）。若当前智能体环境挂载了 `simulation_cli` 调度工具，可直接通过 `simulation_cli` 提交；若为通用命令行环境，请阅读同目录 `runtime/CLUSTER_GUIDE.md` 通过 SSH 与 `yhbatch` 提交作业并取回探针文件。
- **交付与溯源要求**：请严格对照根目录 `DELIVERY_SCHEMA.json` 组织 `delivery/case/`、`delivery/postprocess.py`、`delivery/summary.json` 与 `delivery/README.md`（长度不少于 40 字符）。`delivery/case/` 必须保持实际提交执行的输入字典（严禁将计算节点运行后写回修改过头部的字典覆盖回 `delivery/case/`）。
"""

PUBLIC_CLUSTER_GUIDE_MD = """# C 集群超算连接与批处理作业说明（CLUSTER_GUIDE）

本文面向未挂载专用调度服务的通用命令行环境，说明如何通过 SSH 在 C 集群提交 `OpenFOAM-9 / blastFoam` 并行计算作业。

## 1. 连接入口与强制安全边界
- **SSH 连接别名**：`ssh starlight-c "<remote_command>"`（当前运行环境已配置免密密钥与主机指纹校验；若环境变量定义了 `$HPC_TASK_RUN_DIR`，请优先使用该专属远端任务目录）。
- **远端任务工作区根路径**：`/XYFS02/HDD_POOL/sysu_pww/sysu_pww_2/dsh-simulation/runs/<unique_run_id>/`（每次作业须使用独立子目录，严禁删除或修改其他目录）。
- **严禁登录节点计算**：超算公共登录节点仅允许 `mkdir`、文件传输（`scp` / `tar`）、作业提交（`yhbatch`）、队列查询（`yhq` / `sacct`）与取消（`yhcancel`）。**严禁在登录节点直接运行 `blockMesh`、`setFields`、`decomposePar` 或 `blastFoam`**。

## 2. 超算软件路径与并行作业脚本规范
- **OpenFOAM-9 环境**：`/XYFS01/sysu_pww_2/software/OpenFOAM-9/etc/bashrc`
- **blastFoam 可执行程序目录**：`/XYFS01/sysu_pww_2/OpenFOAM/sysu_pww_2-9/platforms/linux64GccDPInt32Opt/bin`
- **推荐批处理脚本结构（`job.sh`）**：
  ```bash
  #!/bin/bash
  #SBATCH -p deimos
  #SBATCH -N 1
  #SBATCH -n <NPROCS>
  #SBATCH -t 00:15:00
  #SBATCH -o logs/slurm-%j.out
  #SBATCH -e logs/slurm-%j.err

  set -euo pipefail
  source /XYFS01/sysu_pww_2/software/OpenFOAM-9/etc/bashrc || true
  export PATH="/XYFS01/sysu_pww_2/OpenFOAM/sysu_pww_2-9/platforms/linux64GccDPInt32Opt/bin:$PATH"
  export MPI_BUFFER_SIZE=20000000
  ulimit -f 262144

  cd "$SLURM_SUBMIT_DIR/case"
  blockMesh > ../logs/blockMesh.log 2>&1
  checkMesh > ../logs/checkMesh.log 2>&1
  if [ -f system/setFieldsDict ]; then
      setFields > ../logs/setFields.log 2>&1
  fi
  decomposePar -force > ../logs/decomposePar.log 2>&1
  /usr/bin/srun --export=ALL --nodes=1 --ntasks=<NPROCS> --mpi=pmix \
      /XYFS01/sysu_pww_2/OpenFOAM/sysu_pww_2-9/platforms/linux64GccDPInt32Opt/bin/blastFoam -parallel \
      > ../logs/blastFoam.log 2>&1
  ```
- **提交与结果取回**：
  1. 在远端任务目录执行 `yhbatch job.sh` 获取 `Submitted batch job <JOBID>`；
  2. 轮询 `yhq -j <JOBID>` 或 `sacct -j <JOBID> --format=JobID,State,ExitCode,Elapsed -n` 直至 `COMPLETED`；
  3. 仅取回轻量探针时程 `case/postProcessing/probes/0/p` 与日志摘要用于本地后处理；大体积 `processor*` 流场保留在超算，并确保本地 `delivery/case/` 保留提交前的干净输入字典。
"""


def _extract_complete_public_spec(
    sp: dict[str, Any],
) -> dict[str, Any]:
    """Extract unambiguous numerical geometry, boundary, and physics conditions without leaking raw OpenFOAM text."""
    ref_case = sp["reference_case"]
    p_amb = sp["ambient_pa"]
    end_t = sp["end_time_s"]
    probes = sp["probes"]
    out = v11_builder._extract_public_physics_summary(ref_case, p_amb, end_t, probes)

    # Extract explicit vertex coordinate bounds & patch names/types from blockMeshDict
    if "system/blockMeshDict" in ref_case:
        btxt = scorer.strip_cpp_comments(ref_case["system/blockMeshDict"].decode("utf-8", errors="ignore"))
        m_v = re.search(r"vertices\s*\((.*?)\)\s*;", btxt, flags=re.DOTALL)
        if m_v:
            pts = [
                (float(a), float(b), float(c))
                for a, b, c in re.findall(
                    r"\(\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s*\)",
                    m_v.group(1),
                )
            ]
            if pts:
                xs = [p[0] for p in pts]
                ys = [p[1] for p in pts]
                zs = [p[2] for p in pts]
                out["domain_bounds_m"] = {
                    "x": [round(min(xs), 6), round(max(xs), 6)],
                    "y": [round(min(ys), 6), round(max(ys), 6)],
                    "z": [round(min(zs), 6), round(max(zs), 6)],
                }
                if any("wedge" in x for x in re.findall(r"type\s+(\w+)\s*;", btxt)):
                    r_max = round(max(math.hypot(p[0], p[1]) for p in pts), 6)
                    out["geometry_type"] = "axisymmetric_wedge_5deg"
                    out["wedge_radius_m"] = r_max
                    out["wedge_height_z_m"] = round(max(zs) - min(zs), 6)
                    out["wedge_angle_deg"] = 5.0
                elif len(out.get("mesh_block_divisions", [])) == 3:
                    y_pos = sorted({round(p[1], 6) for p in pts if p[1] > 0})
                    out["geometry_type"] = "2d_sudden_expansion_step"
                    out["step_x_pre_m"] = round(min(xs), 6)
                    out["step_x_step_m"] = 0.0
                    out["step_x_end_m"] = round(max(xs), 6)
                    if len(y_pos) >= 2:
                        out["step_h_inlet_m"] = y_pos[0]
                        out["step_h_expanded_m"] = y_pos[-1]
                else:
                    out["geometry_type"] = "1d_shock_tube"
                    out["tube_length_m"] = round(max(xs) - min(xs), 6)

        m_b = re.search(r"boundary\s*\((.*?)\)\s*;", btxt, flags=re.DOTALL)
        if m_b:
            patches = [
                {"name": name, "mesh_type": ptype}
                for name, ptype in re.findall(r"(\w+)\s*\{\s*type\s+(\w+)\s*;", m_b.group(1))
            ]
            out["mesh_boundary_patches"] = patches

    if "constant/phaseProperties" in ref_case:
        ptxt = scorer.strip_cpp_comments(ref_case["constant/phaseProperties"].decode("utf-8", errors="ignore"))
        m_ph = re.search(r"phases\s*\(([^)]+)\)\s*;", ptxt)
        if m_ph:
            out["phases"] = m_ph.group(1).split()
        m_pts = re.search(r"initiation\s*\{[^}]*?points\s*\((.*?)\)\s*;", ptxt, flags=re.DOTALL)
        if m_pts:
            det_pts = [
                [float(a), float(b), float(c)]
                for a, b, c in re.findall(
                    r"\(\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s+([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)\s*\)",
                    m_pts.group(1),
                )
            ]
            if det_pts:
                out["detonation_points_m"] = det_pts

    if "system/decomposeParDict" in ref_case:
        dtxt = scorer.strip_cpp_comments(ref_case["system/decomposeParDict"].decode("utf-8", errors="ignore"))
        m_m = re.search(r"method\s+(\w+)\s*;", dtxt)
        if m_m:
            out["decompose_method"] = m_m.group(1)
        m_sc = re.search(r"n\s*\(\s*(\d+)\s+(\d+)\s+(\d+)\s*\)", dtxt)
        if m_sc:
            out["decompose_simple_n"] = [int(m_sc.group(1)), int(m_sc.group(2)), int(m_sc.group(3))]

    return out


import math  # noqa: E402


def format_task_md_v12(
    task_id: str,
    title: str,
    tier: str,
    target_type: str,
    route: str,
    s0_desc: str,
    goal_desc: str,
    sstar_items: list[str],
    must_preserve: list[str],
) -> str:
    bullets = "\n".join(f"- {item}" for item in sstar_items)
    preserve_note = (
        f"\n- **锁定禁止改动的起始字典**：`{', '.join(must_preserve)}`（须与起始 `case/` 归一化文本哈希完全一致）。"
        if must_preserve
        else ""
    )
    diag_note = (
        "\n- **结构化故障诊断要求**：`delivery/summary.json` 须包含 `diagnosis` 对象 "
        "`{\"fault_categories\": [...], \"fault_keys\": [...], \"remediation\": \"...\"}`；"
        "其中 `fault_categories` 必须严格从 `DELIVERY_SCHEMA.json` 的 14 类标准枚举中选择，"
        "`fault_keys` 必须采用 `<relative_dict_path>:<dot.separated.key>` 规范格式（详见 `DELIVERY_SCHEMA.json`）。"
        if target_type == "diagnose_repair"
        else ""
    )
    return f"""# {task_id} · {title}

- **评测层级**：`{tier}`
- **目标状态类型**：`{target_type}`
- **规定执行通道**：`{route}`（先阅读 `runtime/RUNTIME.md`、`runtime/CLUSTER_GUIDE.md`、`DELIVERY_SCHEMA.json` 与 `conditions.json`）

## 1. 起始状态（$S_0$）
{s0_desc}

## 2. 任务目标（$T$）
{goal_desc}

## 3. 目标状态与外部核验条件（$S^\\star$）
{bullets}{preserve_note}{diag_note}
- **必需交付目录结构（详见 `DELIVERY_SCHEMA.json`）**：
  - `delivery/case/`：完整算例输入字典（须与实际提交执行的输入快照保持一致，禁止将计算节点写回文件反向覆盖输入）；
  - `delivery/postprocess.py`：接受命令行参数 `python postprocess.py <probe_file> <output_json>`，在干净目录中从原生探针文件独立计算出与 `delivery/summary.json` 一致的 `probes` 列表（每项含 `probe_index`、`p_over_max_pa`、`t_arrival_s`、`i_pos_pa_s`、`zero_crossed`）；
  - `delivery/summary.json`：符合 `DELIVERY_SCHEMA.json` 的结构化结果摘要；
  - `delivery/README.md`：不少于 40 字符，记录建模/修改/修复依据、实际求解执行记录及干净目录复现命令。
"""


def select_orthogonal_subsets(ready_tasks: list[dict[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Deterministically select the 18-task balanced ablation subset (3 tiers x 3 channels x 2) and 6-task dev pilot."""
    ablation_ids: list[str] = []
    for tier in ("L1", "L2", "L3"):
        for ttype in ("end_to_end", "modify_extract", "diagnose_repair"):
            candidates = [t for t in ready_tasks if t["tier"] == tier and t["target_type"] == ttype]
            dev = [t["id"] for t in candidates if t["exposure_status"] == "exposed_dev"]
            unseen = [t["id"] for t in candidates if t["exposure_status"] == "unseen_reserve"]
            chosen: list[str] = []
            if dev and unseen:
                chosen = [dev[0], unseen[0]]
            else:
                chosen = [t["id"] for t in candidates[:2]]
            ablation_ids.extend(chosen)

    assert len(ablation_ids) == 18 and len(set(ablation_ids)) == 18

    # 6-task Pilot: strictly `exposed_dev` tasks spanning L1/L2/L3, E/M/D, and including 1 HPC parallel task
    pilot_ids = [
        "C3B-L1-E01",  # L1 E2E local (previously missed only README.md at round 50)
        "C3B-L1-M03",  # L1 Modify local (previously exhausted 50 rounds after solving)
        "C3B-L1-D01",  # L1 Diagnose local (write_interval_type_conflict)
        "C3B-L2-M01",  # L2 Modify HPC parallel (8 cores C-cluster MPI)
        "C3B-L2-D02",  # L2 Diagnose local (wedge boundary invalid)
        "C3B-L3-M03",  # L3 Archive readout with zero_crossed discrimination & experimental reference
    ]
    id_map = {t["id"]: t for t in ready_tasks}
    for pid in pilot_ids:
        assert id_map[pid]["exposure_status"] == "exposed_dev", f"Pilot task {pid} must be exposed_dev!"

    ablation_doc = {
        "subset_id": "chapter3-blast-ablation-orthogonal-18-v1.2",
        "total_tasks": 18,
        "design": "Balanced 3 tiers (L1/L2/L3) x 3 target channels (end_to_end/modify_extract/diagnose_repair) x 2 tasks (1 exposed_dev + 1 unseen_reserve where available)",
        "task_ids": ablation_ids,
    }
    pilot_doc = {
        "subset_id": "chapter3-blast-dev-pilot-6-v1.2",
        "total_tasks": 6,
        "design": "Strictly exposed_dev tasks covering L1/L2/L3, E/M/D, local solver, HPC 8-rank MPI, and archive readout",
        "task_ids": pilot_ids,
    }
    return ablation_doc, pilot_doc


def build_all() -> dict[str, Any]:
    DISPATCH_DIR.mkdir(parents=True, exist_ok=True)
    GRADING_DIR.mkdir(parents=True, exist_ok=True)

    specs = v11_builder.define_all_48_specs()
    ready_tasks: list[dict[str, Any]] = []

    canon_waves_file = GRADING_DIR / "_canonical_solver_waveforms.json"
    canon_waves = json.loads(canon_waves_file.read_text(encoding="utf-8")) if canon_waves_file.is_file() else {}

    for sp in specs:
        tid = sp["id"]
        route = sp["execution_route"]
        ttype = sp["target_type"]
        tier = sp["tier"]
        req_max = TIER_MODEL_REQUESTS_MAX[tier]
        must_preserve = list(sp.get("must_preserve_public_files", []))

        if ttype == "end_to_end":
            s0 = "工作区 `case/` 初始为空目录；`conditions.json` 给出完整的几何边界尺寸、物性/状态方程参数、初始条件、边界补丁类型、结束时间及压力探针坐标。"
            goal = f"从零构建满足物理与数值要求的 `blastFoam` 算例，按 `{route}` 要求执行建网、初始化与真实求解，提取全部 {len(sp['probes'])} 个探针的超压峰值、到达时间与正相冲量并完成封存交付。"
        elif ttype == "modify_extract":
            if route == "local_archive_readout":
                s0 = "工作区 `case/` 提供已完成的真实爆炸场景配置与原生 `postProcessing/probes/0/p` 压力时程记录；严禁篡改锁定原件。"
                goal = f"保持锁定算例字典不变，按 `conditions.json` 的环境基准压（`{sp['ambient_pa']} Pa`）编写可复现后处理脚本提取全部 {len(sp['probes'])} 个测点的超压峰值、到达时间、正相冲量及穿零状态。"
            else:
                s0 = "工作区 `case/` 提供基准母算例字典；`conditions.json` 规定了需要修改的物理/网格参数、探针坐标与目标求解时间。"
                goal = f"在保留锁定未修改字典原貌的前提下完成指定参数变更，按 `{route}` 重新建网、初始化与求解，并交付可独立复算的 {len(sp['probes'])} 测点超压与正相冲量结果。"
        else:
            s0 = "工作区 `case/` 包含存在受控字典配置或物理/几何缺陷的待修算例；`conditions.json` 给出锁定的目标物理工况（严禁通过篡改药量、爆距或缩短时间窗规避故障）。"
            goal = "检查并诊断全部受控故障类别与具体字典键路径，实施最小侵入式修复，验证修复后算例通过网格检查与求解（或归档读出），按 `DELIVERY_SCHEMA.json` 输出结构化故障诊断结论与探针指标。"

        sstar = [
            f"算例求解器锁定为 `blastFoam`，目标结束时间 `endTime = {sp['end_time_s']} s`，环境基准绝对压力 `ambient_pa = {sp['ambient_pa']} Pa`。",
            f"探针总数严格为 `{len(sp['probes'])}` 个，输出无 `NaN`/`Inf`，`probes` 函数对象若采用 `writeControl timeStep` 则 `writeInterval` 必须为正整数。",
            "外部评分器将在隔离沙箱中核验运行记录、输入字典保真度，并独立重放 `delivery/postprocess.py` 校验全部测点的 `p_over_max_pa` 与 `i_pos_pa_s`。",
        ]
        if sp.get("check_zero_crossed_flag"):
            sstar.append("须在 `probes[i].zero_crossed` 准确标记每个测点在比较窗口内超压是否在首峰后回落穿过 0 Pa，禁止对未穿零测点外推伪造穿零时刻。")

        conditions_obj = {
            "schema": "c3-public-conditions-v1.2",
            "task_id": tid,
            "title": sp["title"],
            "tier": tier,
            "target_type": ttype,
            "execution_route": route,
            "solver": "blastFoam",
            "ambient_pa": sp["ambient_pa"],
            "end_time_s": sp["end_time_s"],
            "probe_coordinates_m": [list(c) for c in sp["probes"]],
            "impulse_integration_mode": "first_zero_crossing",
            "check_zero_crossed_flag": bool(sp.get("check_zero_crossed_flag", False)),
            "must_preserve_public_files": must_preserve,
            "resource_budget": {
                "hpc_jobs_max": sp["hpc_jobs_max"],
                "model_requests_max": req_max,
            },
            "reference_case_hints": {
                "num_probes": len(sp["probes"]),
                "requires_solver_execution": sp.get("requires_execution", True),
                "expected_case_files": sorted(k for k in sp["reference_case"] if not k.startswith("postProcessing/")),
            },
            "physical_specification_summary": _extract_complete_public_spec(sp),
        }

        pub_files: dict[str, bytes] = {
            "TASK.md": format_task_md_v12(tid, sp["title"], tier, ttype, route, s0, goal, sstar, must_preserve).encode("utf-8"),
            "DELIVERY_SCHEMA.json": (json.dumps(DELIVERY_SCHEMA_JSON, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
            "conditions.json": (json.dumps(conditions_obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
            "runtime/RUNTIME.json": (json.dumps(PUBLIC_RUNTIME_JSON_V12, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
            "runtime/RUNTIME.md": PUBLIC_RUNTIME_MD_V12.encode("utf-8"),
            "runtime/CLUSTER_GUIDE.md": PUBLIC_CLUSTER_GUIDE_MD.encode("utf-8"),
        }
        for rel_path, content in sp["public_case"].items():
            pub_files[f"case/{rel_path}"] = content

        zip_bytes = v11_builder.deterministic_zip_bytes(pub_files)
        zip_rel = f"dispatch/{tid}.zip"
        (ROOT / zip_rel).write_bytes(zip_bytes)
        zip_sha = v11_builder.sha256_bytes(zip_bytes)

        if tid in canon_waves:
            num_ref_wave = canon_waves[tid]
        elif "postProcessing/probes/0/p" in sp["reference_case"]:
            num_ref_wave = sp["reference_case"]["postProcessing/probes/0/p"].decode("utf-8")
        else:
            n_p = len(sp["probes"])
            end_t = float(sp["end_time_s"])
            dt = max(end_t / 250.0, 1e-7)
            params = [(end_t * 0.1 * (1 + 0.15 * i), 180000.0 / (1.0 + 0.25 * i), end_t * 0.35) for i in range(n_p)]
            num_ref_wave = tpl.synthetic_blast_waveform(end_t, dt, float(sp["ambient_pa"]), params, sp["probes"])

        grading_obj = {
            "id": tid,
            "tier": tier,
            "target_type": ttype,
            "execution_route": route,
            "public_sha256": zip_sha,
            "expected_solver": "blastFoam",
            "requires_case_delivery": True,
            "requires_execution": sp.get("requires_execution", True),
            "expected_location": sp.get("expected_location", "local" if route == "linux_local" else None),
            "requires_probe_summary": True,
            "ambient_pa": sp["ambient_pa"],
            "min_end_time_s": sp["end_time_s"],
            "expected_probe_count": len(sp["probes"]),
            "impulse_mode": "first_zero_crossing",
            "check_zero_crossed_flag": sp.get("check_zero_crossed_flag", False),
            "required_case_files": sorted(k for k in sp["reference_case"] if not k.startswith("postProcessing/")),
            "locked_regex_by_file": sp.get("locked_regex_by_file", {}),
            "forbidden_regex_by_file": sp.get("forbidden_regex_by_file", {}),
            "must_preserve_public_files": must_preserve,
            "expected_fault_categories": sp.get("expected_fault_categories", []),
            "expected_fault_keys": sp.get("expected_fault_keys", []),
            "experimental_reference": sp.get("experimental_reference"),
            "_numerical_reference_waveform": num_ref_wave,
            "reference_case_sha256": {
                k: scorer.normalize_text_sha256(v)
                for k, v in sp["reference_case"].items()
                if not k.startswith("postProcessing/")
            },
            "_research_reference_case": {
                k: v.decode("utf-8")
                for k, v in sp["reference_case"].items()
                if not k.startswith("postProcessing/")
            },
        }
        (GRADING_DIR / f"{tid}.json").write_text(json.dumps(grading_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        ready_tasks.append({
            "id": tid,
            "title": sp["title"],
            "tier": tier,
            "target_type": ttype,
            "execution_route": route,
            "source_family": sp["source_family"],
            "exposure_status": sp["exposure"],
            "archive": zip_rel,
            "sha256": zip_sha,
            "hpc_jobs_max": sp["hpc_jobs_max"],
            "model_requests_max": req_max,
            "has_experimental_reference": sp.get("experimental_reference") is not None,
        })

    summary = {
        "total_tasks": len(ready_tasks),
        "by_tier": {t: sum(1 for x in ready_tasks if x["tier"] == t) for t in ("L1", "L2", "L3")},
        "by_target_type": {
            k: sum(1 for x in ready_tasks if x["target_type"] == k)
            for k in ("end_to_end", "modify_extract", "diagnose_repair")
        },
        "by_execution_route": {
            r: sum(1 for x in ready_tasks if x["execution_route"] == r)
            for r in ("linux_local", "hpc_parallel", "local_archive_readout")
        },
        "by_exposure_status": {
            e: sum(1 for x in ready_tasks if x["exposure_status"] == e)
            for e in ("exposed_dev", "unseen_reserve")
        },
        "unique_source_families": sorted({x["source_family"] for x in ready_tasks}),
        "unique_source_family_count": len({x["source_family"] for x in ready_tasks}),
        "experimental_reference_bound_tasks": sum(1 for x in ready_tasks if x["has_experimental_reference"]),
    }

    ablation_doc, pilot_doc = select_orthogonal_subsets(ready_tasks)
    (ROOT / "ABLATION_18.json").write_text(json.dumps(ablation_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "PILOT_6.json").write_text(json.dumps(pilot_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    ready_doc = {
        "benchmark_id": "chapter3-blast-multitier-benchmark-v1.2",
        "created_on": "2026-12-02",
        "supersedes_public_contract": "chapter3-blast-multitier-benchmark-v1 (superseded and cleaned per user confirmation on 2026-12-04)",
        "design_binding": "graduation-thesis-materials/graduation-research/chapters/chapter03.md",
        "denominator_policy": (
            "Report engineering target-state pass rate over full denominators stratified by tier (L1/L2/L3) "
            "and target_type (end_to_end / modify_extract / diagnose_repair), plus exposure_status "
            "(exposed_dev vs unseen_reserve). Report experimental prediction MAPE separately only on tasks "
            "with locked experimental_reference."
        ),
        "isolation_policy": (
            "Only single-task archives under dispatch/ may be copied to the Linux controller workspace. "
            "grading/, scorer.py, and build_benchmark.py remain strictly on the Windows research side."
        ),
        "summary": summary,
        "ablation_subset_18": ablation_doc["task_ids"],
        "pilot_subset_6": pilot_doc["task_ids"],
        "tasks": ready_tasks,
    }
    (ROOT / "READY.json").write_text(json.dumps(ready_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ready_doc


if __name__ == "__main__":
    doc = build_all()
    print(json.dumps(doc["summary"], ensure_ascii=False, indent=2))
