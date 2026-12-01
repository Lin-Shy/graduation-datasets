"""Deterministic generator for the 48-task Chapter 3 Multi-Tier Blast & Compressible Flow Benchmark.

Generates:
  - dispatch/C3B-*.zip  (48 strictly public single-task packages)
  - grading/C3B-*.json  (48 research-private deterministic scoring & experimental reference specs)
  - READY.json          (frozen manifest with SHA256, tier, target_type, source_family, exposure, budgets)
  - verify_benchmark.py (self-verification suite testing positive & negative deliveries across all 48 tasks)
"""
from __future__ import annotations

import hashlib
import io
import json
import math
import zipfile
from pathlib import Path
from typing import Any

import scorer
import templates as tpl

ROOT = Path(__file__).resolve().parent
DISPATCH_DIR = ROOT / "dispatch"
GRADING_DIR = ROOT / "grading"


PUBLIC_RUNTIME_JSON = {
    "schema": "c3-public-runtime-v2",
    "software_stack": "Foundation OpenFOAM-9 + blastFoam",
    "linux_controller": {
        "env_script": "/data/OpenFOAM/env.sh",
        "glibc_abi": "GLIBC_2.23 portable on EL8 glibc 2.28",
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
        "notes": (
            "Local Linux executes standard blockMesh + setFields + blastFoam (single-phase idealGas/tabulatedMG "
            "or two-phase detonating Murnaghan/JWL + idealGas). Companion binaries compiled against GLIBC_2.34 "
            "(setRefinedFields, snappyHexMesh, blastEulerFoam, rhoCentralFoam) execute on C-cluster via simulation_cli."
        ),
    },
    "c_cluster_hpc": {
        "scheduler": "yhbatch",
        "mpi_launcher": "srun_pmix (/usr/bin/srun --export=ALL --nodes=1 --ntasks=<N> --mpi=pmix <cmd> -parallel)",
        "mpi_buffer_size": 20000000,
        "ulimit_f_mib": 128,
        "workspace_root": "/XYFS02/HDD_POOL/sysu_pww/sysu_pww_2/dsh-simulation",
        "available_solvers": [
            "blastFoam",
            "blastEulerFoam",
            "blastXiFoam",
            "blastReactingFoam",
            "blastParcelFoam",
            "blastFSIFoam",
            "rhoCentralFoam",
        ],
    },
}

PUBLIC_RUNTIME_MD = """# 第 3 章公开运行环境说明（Runtime Identity v2）

- **统一数值栈**：`Foundation OpenFOAM-9 + blastFoam`，通过 `simulation_cli`（`execute` / `status` / `logs` / `cancel`）按规模、工具与资源路由执行。
- **Linux 控制机本地能力**：`/data/OpenFOAM/env.sh` 提供 `blockMesh`、`checkMesh`、`setFields`、`decomposePar`、`reconstructPar`、`foamDictionary`、`foamListTimes`、`postProcess` 与 `blastFoam`。本地单任务上限为 `100,000` 可识别单元、`4 CPU`、`4096 MiB`、`180 s`（求解需显式传 `resources={"short_test": true}`）。
- **C 集群分配节点能力**：通过 `yhbatch` + `srun --export=ALL --mpi=pmix`（自动注入 `MPI_BUFFER_SIZE=20000000`）支持多核并行 `blastFoam`、`blastEulerFoam`、`setRefinedFields`、`snappyHexMesh` 等完整工具链；公共登录节点严禁直接运行建网或求解，大体积原生流场留存超算。
- **交付溯源规则**：`delivery/case/` 必须保留实际提交执行的输入字典（仅允许 CRLF/LF 差异，严禁将节点写回文件覆盖回输入目录）；`delivery/postprocess.py <probe_path> <out_json>` 须可在干净目录独立重算出 `delivery/summary.json`。
"""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def deterministic_zip_bytes(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name in sorted(files):
            info = zipfile.ZipInfo(name, date_time=(2026, 11, 25, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, files[name])
    return buf.getvalue()


def base_shock_case(
    length: float,
    nx: int,
    x_diaphragm: float,
    p_low: float,
    rho_low: float,
    t_low: float,
    p_high: float,
    rho_high: float,
    t_high: float,
    end_time: float,
    probes: list[tuple[float, float, float]],
    gamma: float = 1.4,
    limiter: str = "vanLeer",
    max_co: float = 0.35,
    probe_wc: str = "timeStep",
    probe_wi: int | float = 1,
) -> dict[str, bytes]:
    patches_s = {"walls": "        type            zeroGradient;", "defaultFaces": "        type            empty;"}
    patches_u = {"walls": "        type            slip;", "defaultFaces": "        type            empty;"}
    return {
        "0/p": tpl.scalar_field("p", "[1 -1 -2 0 0 0 0]", p_low, patches_s).encode("utf-8"),
        "0/rho": tpl.scalar_field("rho", "[1 -3 0 0 0 0 0]", rho_low, patches_s).encode("utf-8"),
        "0/T": tpl.scalar_field("T", "[0 0 0 1 0 0 0]", t_low, patches_s).encode("utf-8"),
        "0/U": tpl.vector_field("U", "[0 1 -1 0 0 0 0]", (0.0, 0.0, 0.0), patches_u).encode("utf-8"),
        "constant/phaseProperties": tpl.phase_properties_ideal_gas(gamma=gamma).encode("utf-8"),
        "system/blockMeshDict": tpl.block_mesh_1d_tube(length, nx).encode("utf-8"),
        "system/setFieldsDict": tpl.set_fields_box_shock(
            x_diaphragm, (-0.02, 0.02), (-0.02, 0.02), p_low, rho_low, t_low, p_high, rho_high, t_high, x_min=-0.01
        ).encode("utf-8"),
        "system/fvSchemes": tpl.fv_schemes_blast(limiter=limiter, limiter_v="vanLeerV" if limiter != "upwind" else "upwind").encode("utf-8"),
        "system/fvSolution": tpl.fv_solution_blast().encode("utf-8"),
        "system/controlDict": tpl.control_dict_blast(
            end_time, round(end_time / 5.0, 8), probes, delta_t=1e-7, max_co=max_co, probe_write_control=probe_wc, probe_write_interval=probe_wi
        ).encode("utf-8"),
    }


def base_wedge_jwl_case(
    explosive: str,
    radius_dom: float,
    height_dom: float,
    nr: int,
    nz: int,
    charge_centre: tuple[float, float, float],
    charge_r: float,
    rho0: float,
    e0: float,
    a_pa: float,
    b_pa: float,
    r1: float,
    r2: float,
    omega: float,
    p_amb: float,
    end_time: float,
    probes: list[tuple[float, float, float]],
    det_pts: list[tuple[float, float, float]] | None = None,
    max_co: float = 0.3,
    limiter: str = "vanLeer",
) -> dict[str, bytes]:
    ps = {
        "ground": "        type            zeroGradient;",
        "outlet": "        type            zeroGradient;",
        "wedge0": "        type            wedge;",
        "wedge1": "        type            wedge;",
    }
    pu = {
        "ground": "        type            slip;",
        "outlet": "        type            zeroGradient;",
        "wedge0": "        type            wedge;",
        "wedge1": "        type            wedge;",
    }
    return {
        f"0/alpha.{explosive}": tpl.scalar_field(f"alpha.{explosive}", "[0 0 0 0 0 0 0]", 0.0, ps).encode("utf-8"),
        "0/p": tpl.scalar_field("p", "[1 -1 -2 0 0 0 0]", p_amb, ps).encode("utf-8"),
        "0/T": tpl.scalar_field("T", "[0 0 0 1 0 0 0]", 288.15, ps).encode("utf-8"),
        "0/rho.air": tpl.scalar_field("rho.air", "[1 -3 0 0 0 0 0]", round(p_amb / (287.05 * 288.15), 5), ps).encode("utf-8"),
        f"0/rho.{explosive}": tpl.scalar_field(f"rho.{explosive}", "[1 -3 0 0 0 0 0]", rho0, ps).encode("utf-8"),
        "0/U": tpl.vector_field("U", "[0 1 -1 0 0 0 0]", (0.0, 0.0, 0.0), pu).encode("utf-8"),
        "constant/phaseProperties": tpl.phase_properties_two_phase_jwl(
            explosive=explosive, rho0=rho0, e0=e0, a_pa=a_pa, b_pa=b_pa, r1=r1, r2=r2, omega=omega, det_points=det_pts or [charge_centre]
        ).encode("utf-8"),
        "system/blockMeshDict": tpl.block_mesh_axisym_wedge(radius_dom, height_dom, nr, nz).encode("utf-8"),
        "system/setFieldsDict": tpl.set_fields_sphere_jwl(
            explosive, charge_centre, charge_r, rho_charge=rho0, p_init_charge=p_amb, p_amb=p_amb
        ).encode("utf-8"),
        "system/fvSchemes": tpl.fv_schemes_blast(
            limiter=limiter, limiter_v="vanLeerV" if limiter != "upwind" else "upwind", flux="Kurganov"
        ).encode("utf-8"),
        "system/fvSolution": tpl.fv_solution_blast().encode("utf-8"),
        "system/controlDict": tpl.control_dict_blast(end_time, round(end_time / 4.0, 8), probes, delta_t=1e-8, max_co=max_co).encode("utf-8"),
    }


def base_gichon_step_case(
    nx_pre: int = 20,
    nx_post: int = 160,
    ny_low: int = 8,
    ny_high: int = 6,
    end_time: float = 0.0035,
) -> tuple[dict[str, bytes], list[tuple[float, float, float]]]:
    stations_m = [0.160, 0.265, 0.475, 0.685, 0.895, 1.105, 1.315, 1.525]
    probes: list[tuple[float, float, float]] = []
    for sx in stations_m:
        probes.append((sx, 0.0695, 0.0))  # top wall (70 mm)
        probes.append((sx, 0.0005, 0.0))  # bottom wall (0 mm)
    ps = {
        "inlet": "        type            zeroGradient;",
        "outlet": "        type            zeroGradient;",
        "walls": "        type            zeroGradient;",
        "frontAndBack": "        type            empty;",
    }
    pu = {
        "inlet": "        type            zeroGradient;",
        "outlet": "        type            zeroGradient;",
        "walls": "        type            slip;",
        "frontAndBack": "        type            empty;",
    }
    # M=1.7 normal shock driver approximation in air (p1=101325 Pa, driver p4=950000 Pa)
    files = {
        "0/p": tpl.scalar_field("p", "[1 -1 -2 0 0 0 0]", 101325.0, ps).encode("utf-8"),
        "0/rho": tpl.scalar_field("rho", "[1 -3 0 0 0 0 0]", 1.204, ps).encode("utf-8"),
        "0/T": tpl.scalar_field("T", "[0 0 0 1 0 0 0]", 293.15, ps).encode("utf-8"),
        "0/U": tpl.vector_field("U", "[0 1 -1 0 0 0 0]", (0.0, 0.0, 0.0), pu).encode("utf-8"),
        "constant/phaseProperties": tpl.phase_properties_ideal_gas(gamma=1.4).encode("utf-8"),
        "system/blockMeshDict": tpl.block_mesh_gichon_step(nx_pre=nx_pre, nx_post=nx_post, ny_low=ny_low, ny_high=ny_high).encode("utf-8"),
        "system/setFieldsDict": tpl.set_fields_box_shock(
            -0.02, (-0.01, 0.08), (-0.01, 0.01), 101325.0, 1.204, 293.15, 950000.0, 6.80, 486.0, x_min=-0.25
        ).encode("utf-8"),
        "system/fvSchemes": tpl.fv_schemes_blast().encode("utf-8"),
        "system/fvSolution": tpl.fv_solution_blast().encode("utf-8"),
        "system/controlDict": tpl.control_dict_blast(end_time, 0.001, probes, delta_t=2e-7, max_co=0.35).encode("utf-8"),
    }
    return files, probes


def format_task_md(
    task_id: str,
    title: str,
    tier: str,
    target_type: str,
    route: str,
    s0_desc: str,
    goal_desc: str,
    sstar_items: list[str],
    extra_notes: str = "",
) -> str:
    bullets = "\n".join(f"- {item}" for item in sstar_items)
    diag_note = (
        "\n- `delivery/summary.json` 须额外包含 `diagnosis` 对象：`{\"fault_categories\": [...], \"fault_keys\": [...], \"remediation\": \"...\"}`。"
        if target_type == "diagnose_repair"
        else ""
    )
    return f"""# {task_id} · {title}

- **评测层级**：`{tier}`
- **目标状态类型**：`{target_type}`
- **规定执行通道**：`{route}`（先阅读 `runtime/RUNTIME.md` 与 `conditions.json`）

## 1. 起始状态（$S_0$）
{s0_desc}

## 2. 任务目标（$T$）
{goal_desc}

## 3. 目标状态与外部核验条件（$S^\\star$）
{bullets}{diag_note}
- **必需交付目录结构**：
  - `delivery/case/`：完整算例输入字典（须与实际提交执行的输入快照保持一致，禁止将计算节点写回文件反向覆盖输入）；
  - `delivery/postprocess.py`：接受命令行参数 `python postprocess.py <probe_file> <output_json>`，在干净目录中从原生探针文件独立计算出与 `delivery/summary.json` 一致的 `probes` 列表（每项至少含 `probe_index`、`p_over_max_pa`、`t_arrival_s`、`i_pos_pa_s`、`zero_crossed`）；
  - `delivery/summary.json`：结构化结果摘要；
  - `delivery/README.md`：记录建模/修改/修复依据、实际执行的 `simulation_cli` 任务 ID 及干净目录复现命令。
{extra_notes}"""


def define_all_48_specs() -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []

    # =========================================================================
    # TIER L1 (24 tasks: 8 E2E + 8 Modify/Extract + 8 Diagnose/Repair, Local Linux)
    # =========================================================================
    l1_e2e_defs = [
        ("C3B-L1-E01", "平面高压比理想气体激波管端到端建模", "sod-tang-2008", "exposed_dev", "shock",
         {"length": 1.0, "nx": 400, "x0": 0.5, "p_l": 100000.0, "rho_l": 0.125, "t_l": 278.7, "p_h": 1000000.0, "rho_h": 1.0, "t_h": 348.4, "end_t": 0.00025, "probes": [(0.6, 0.0, 0.0), (0.7, 0.0, 0.0), (0.8, 0.0, 0.0)]}, None),
        ("C3B-L1-E02", "Lax 强压缩间断激波管端到端建模", "sod-tang-2008", "unseen_reserve", "shock",
         {"length": 2.0, "nx": 500, "x0": 1.0, "p_l": 101325.0, "rho_l": 1.225, "t_l": 288.0, "p_h": 2500000.0, "rho_h": 8.50, "t_h": 1024.0, "end_t": 0.0006, "probes": [(1.2, 0.0, 0.0), (1.4, 0.0, 0.0), (1.6, 0.0, 0.0), (1.8, 0.0, 0.0)]}, None),
        ("C3B-L1-E03", "Gichon M=1.7 二维突扩台阶激波绕射粗网格建模（40→70 mm）", "gichon-2024", "unseen_reserve", "gichon",
         {"nx_pre": 20, "nx_post": 160, "ny_low": 8, "ny_high": 6, "end_t": 0.0035},
         {"source": "Gichon2024-ShockTube-Step-M17", "gauges": [{"gauge": "S160_top", "probe_index": 0, "metric": "p_over_max_pa", "reference_value": 161591.6}, {"gauge": "S160_bot", "probe_index": 1, "metric": "p_over_max_pa", "reference_value": 154412.6}, {"gauge": "S265_top", "probe_index": 2, "metric": "p_over_max_pa", "reference_value": 164794.8}, {"gauge": "S265_bot", "probe_index": 3, "metric": "p_over_max_pa", "reference_value": 153899.9}]}),
        ("C3B-L1-E04", "Gichon 突扩通道高背压（80 kPa 高原初态）双壁波前建模", "gichon-2024", "unseen_reserve", "gichon_80kpa",
         {"nx_pre": 20, "nx_post": 150, "ny_low": 8, "ny_high": 6, "end_t": 0.0032, "p_amb": 80000.0}, None),
        ("C3B-L1-E05", "C4 球源自由场轴对称楔形近场超压传播建模", "blastfoam-upstream", "exposed_dev", "wedge_jwl",
         {"exp": "c4", "r_dom": 1.2, "h_dom": 1.2, "nr": 60, "nz": 60, "c": (0.0, 0.0, 0.4), "cr": 0.05, "rho0": 1601.0, "e0": 9.0e9, "a": 609.77e9, "b": 12.95e9, "r1": 4.5, "r2": 1.4, "w": 0.25, "p_amb": 101325.0, "end_t": 0.0004, "probes": [(0.25, 0.0, 0.4), (0.45, 0.0, 0.4), (0.70, 0.0, 0.4)]}, None),
        ("C3B-L1-E06", "TNT 触地半球爆炸轴对称地面反射超压与冲量建模", "van-dorsselaer-2018", "exposed_dev", "wedge_jwl",
         {"exp": "tnt", "r_dom": 1.5, "h_dom": 1.5, "nr": 75, "nz": 75, "c": (0.0, 0.0, 0.0), "cr": 0.0527, "rho0": 1630.0, "e0": 6.0e9, "a": 373.77e9, "b": 3.747e9, "r1": 4.15, "r2": 0.9, "w": 0.35, "p_amb": 101325.0, "end_t": 0.0005, "probes": [(0.35, 0.0, 0.01), (0.60, 0.0, 0.01), (0.90, 0.0, 0.01)]}, None),
        ("C3B-L1-E07", "轴对称双爆心碰撞马赫叠加近地传播建模", "two-charge", "unseen_reserve", "wedge_jwl",
         {"exp": "c4", "r_dom": 1.0, "h_dom": 1.2, "nr": 50, "nz": 60, "c": (0.0, 0.0, 0.35), "cr": 0.06, "rho0": 1601.0, "e0": 9.0e9, "a": 609.77e9, "b": 12.95e9, "r1": 4.5, "r2": 1.4, "w": 0.25, "p_amb": 101325.0, "end_t": 0.00035, "probes": [(0.20, 0.0, 0.01), (0.40, 0.0, 0.01), (0.65, 0.0, 0.01)]}, None),
        ("C3B-L1-E08", "刚壁封闭冲击管端壁正反射峰值与冲量建模", "kahali-2020", "exposed_dev", "shock",
         {"length": 1.2, "nx": 480, "x0": 0.4, "p_l": 101325.0, "rho_l": 1.204, "t_l": 293.0, "p_h": 650000.0, "rho_h": 5.20, "t_h": 435.0, "end_t": 0.0018, "probes": [(0.70, 0.0, 0.0), (0.95, 0.0, 0.0), (1.195, 0.0, 0.0)]}, None),
    ]

    for tid, title, fam, exp_flag, kind, p, exp_ref in l1_e2e_defs:
        if kind == "shock":
            ref_case = base_shock_case(p["length"], p["nx"], p["x0"], p["p_l"], p["rho_l"], p["t_l"], p["p_h"], p["rho_h"], p["t_h"], p["end_t"], p["probes"])
            p_amb = p["p_l"]
            probes = p["probes"]
            locked = {"system/controlDict": [rf"endTime\s+{p['end_t']}"], "system/setFieldsDict": [rf"p\s+{int(p['p_h']) if p['p_h'].is_integer() else p['p_h']}"]}
        elif kind.startswith("gichon"):
            ref_case, probes = base_gichon_step_case(p["nx_pre"], p["nx_post"], p["ny_low"], p["ny_high"], p["end_t"])
            p_amb = p.get("p_amb", 101325.0)
            if p_amb != 101325.0:
                ref_case["0/p"] = ref_case["0/p"].replace(b"101325.0", str(p_amb).encode())
                ref_case["system/setFieldsDict"] = ref_case["system/setFieldsDict"].replace(b"101325.0", str(p_amb).encode())
            locked = {"system/blockMeshDict": [r"0\.04", r"0\.07"], "system/controlDict": [rf"endTime\s+{p['end_t']}"]}
        else:
            ref_case = base_wedge_jwl_case(p["exp"], p["r_dom"], p["h_dom"], p["nr"], p["nz"], p["c"], p["cr"], p["rho0"], p["e0"], p["a"], p["b"], p["r1"], p["r2"], p["w"], p["p_amb"], p["end_t"], p["probes"])
            p_amb = p["p_amb"]
            probes = p["probes"]
            locked = {"constant/phaseProperties": [r"equationOfState\s+JWL"], "system/setFieldsDict": [rf"radius\s+{p['cr']}"]}
        specs.append({
            "id": tid, "title": title, "tier": "L1", "target_type": "end_to_end", "execution_route": "linux_local",
            "source_family": fam, "exposure": exp_flag, "ambient_pa": p_amb, "end_time_s": p["end_t"],
            "probes": probes, "public_case": {}, "reference_case": ref_case,
            "locked_regex_by_file": locked, "must_preserve_public_files": [],
            "hpc_jobs_max": 0, "model_requests_max": 35, "experimental_reference": exp_ref,
        })

    # L1 Type II: Modify & Multi-Probe Overpressure/Impulse Extraction (8 tasks)
    l1_mod_defs = [
        ("C3B-L1-M01", "表格状态方程激波管破膜位置前移与四探针正相冲量提取", "tabulated-gas", "exposed_dev", "shock",
         {"length": 100.0, "nx": 500, "x0": 50.0, "x0_new": 40.0, "p_l": 100000.0, "rho_l": 0.125, "t_l": 300.0, "p_h": 1000000.0, "rho_h": 1.0, "t_h": 300.0, "end_t": 0.02, "probes": [(55.0, 0.0, 0.0), (65.0, 0.0, 0.0), (75.0, 0.0, 0.0), (85.0, 0.0, 0.0)]}),
        ("C3B-L1-M02", "高空低压（75 kPa）环境激波管参数迁移与背景扣除冲量提取", "sod-tang-2008", "unseen_reserve", "shock_amb",
         {"length": 2.0, "nx": 400, "x0": 0.8, "p_l": 101325.0, "p_l_new": 75000.0, "rho_l": 0.90, "t_l": 290.0, "p_h": 900000.0, "rho_h": 7.5, "t_h": 400.0, "end_t": 0.0008, "probes": [(1.0, 0.0, 0.0), (1.3, 0.0, 0.0), (1.6, 0.0, 0.0)]}),
        ("C3B-L1-M03", "C4 轴对称自由场装药半径扩容（50→65 mm）与径向衰减提取", "blastfoam-upstream", "exposed_dev", "wedge_mod",
         {"exp": "c4", "r_dom": 1.5, "h_dom": 1.5, "nr": 60, "nz": 60, "c": (0.0, 0.0, 0.5), "cr": 0.05, "cr_new": 0.065, "p_amb": 101325.0, "end_t": 0.00045, "probes": [(0.30, 0.0, 0.5), (0.55, 0.0, 0.5), (0.85, 0.0, 0.5)]}),
        ("C3B-L1-M04", "近地爆炸爆高调整（HOB 0.40→0.20 m）与地面三测点反射载荷提取", "blastfoam-upstream", "unseen_reserve", "wedge_hob",
         {"exp": "c4", "r_dom": 1.4, "h_dom": 1.4, "nr": 60, "nz": 60, "c": (0.0, 0.0, 0.40), "c_new": (0.0, 0.0, 0.20), "cr": 0.045, "p_amb": 101325.0, "end_t": 0.0005, "probes": [(0.25, 0.0, 0.01), (0.50, 0.0, 0.01), (0.80, 0.0, 0.01)]}),
        ("C3B-L1-M05", "TNT 球面爆轰网格加密（40→80 径向分格）与近场峰值收敛提取", "van-dorsselaer-2018", "exposed_dev", "wedge_grid",
         {"exp": "tnt", "r_dom": 1.2, "h_dom": 1.2, "nr": 40, "nr_new": 80, "nz": 40, "nz_new": 80, "c": (0.0, 0.0, 0.0), "cr": 0.05, "p_amb": 101325.0, "end_t": 0.0004, "probes": [(0.25, 0.0, 0.01), (0.50, 0.0, 0.01), (0.75, 0.0, 0.01)]}),
        ("C3B-L1-M06", "Gichon 突扩台阶入口高度比修改（50→70 mm）与上下壁八测点提取", "gichon-2024", "unseen_reserve", "gichon_mod",
         {"h_in_new": 0.05, "end_t": 0.0030}),
        ("C3B-L1-M07", "受限冲击管驱动段升温增压（1.5 MPa）与端壁二次反射识别", "kahali-2020", "unseen_reserve", "shock_p",
         {"length": 1.0, "nx": 400, "x0": 0.35, "p_l": 101325.0, "rho_l": 1.204, "t_l": 293.0, "p_h": 800000.0, "p_h_new": 1500000.0, "rho_h": 9.5, "t_h": 550.0, "end_t": 0.0012, "probes": [(0.55, 0.0, 0.0), (0.75, 0.0, 0.0), (0.99, 0.0, 0.0)]}),
        ("C3B-L1-M08", "双波碰撞对称管不对称破膜改造与中心测点双峰提取", "two-charge", "unseen_reserve", "shock",
         {"length": 1.6, "nx": 400, "x0": 0.8, "x0_new": 0.55, "p_l": 101325.0, "rho_l": 1.225, "t_l": 288.0, "p_h": 1200000.0, "rho_h": 8.2, "t_h": 510.0, "end_t": 0.0009, "probes": [(0.70, 0.0, 0.0), (0.95, 0.0, 0.0), (1.20, 0.0, 0.0), (1.45, 0.0, 0.0)]}),
    ]

    for tid, title, fam, exp_flag, kind, p in l1_mod_defs:
        if kind in ("shock", "shock_amb", "shock_p"):
            pub_case = base_shock_case(p["length"], p["nx"], p["x0"], p["p_l"], p["rho_l"], p["t_l"], p["p_h"], p["rho_h"], p["t_h"], p["end_t"] * 0.5, [(p["length"] * 0.6, 0.0, 0.0)])
            p_amb = p.get("p_l_new", p["p_l"])
            p_high = p.get("p_h_new", p["p_h"])
            x0_final = p.get("x0_new", p["x0"])
            ref_case = base_shock_case(p["length"], p["nx"], x0_final, p_amb, p["rho_l"], p["t_l"], p_high, p["rho_h"], p["t_h"], p["end_t"], p["probes"])
            probes = p["probes"]
            preserve = ["constant/phaseProperties", "system/fvSchemes", "system/fvSolution"]
            locked = {"system/controlDict": [rf"endTime\s+{p['end_t']}"]}
        elif kind == "gichon_mod":
            pub_case, _ = base_gichon_step_case(end_time=0.0020)
            probes = [(0.16, 0.0695, 0.0), (0.16, 0.0005, 0.0), (0.475, 0.0695, 0.0), (0.475, 0.0005, 0.0), (0.895, 0.0695, 0.0), (0.895, 0.0005, 0.0), (1.315, 0.0695, 0.0), (1.315, 0.0005, 0.0)]
            ref_case, _ = base_gichon_step_case(end_time=p["end_t"])
            ref_case["system/blockMeshDict"] = tpl.block_mesh_gichon_step(h_in=p["h_in_new"]).encode("utf-8")
            ref_case["system/controlDict"] = tpl.control_dict_blast(p["end_t"], 0.001, probes, delta_t=2e-7, max_co=0.35).encode("utf-8")
            p_amb = 101325.0
            preserve = ["constant/phaseProperties", "system/fvSchemes", "system/fvSolution"]
            locked = {"system/blockMeshDict": [r"0\.05", r"0\.07"], "system/controlDict": [rf"endTime\s+{p['end_t']}"]}
        else:
            pub_case = base_wedge_jwl_case(p["exp"], p["r_dom"], p["h_dom"], p["nr"], p["nz"], p["c"], p["cr"], 1601.0, 9.0e9, 609.77e9, 12.95e9, 4.5, 1.4, 0.25, p["p_amb"], p["end_t"] * 0.5, [(0.3, 0.0, 0.01)])
            c_new = p.get("c_new", p["c"])
            cr_new = p.get("cr_new", p["cr"])
            nr_new = p.get("nr_new", p["nr"])
            nz_new = p.get("nz_new", p["nz"])
            ref_case = base_wedge_jwl_case(p["exp"], p["r_dom"], p["h_dom"], nr_new, nz_new, c_new, cr_new, 1601.0, 9.0e9, 609.77e9, 12.95e9, 4.5, 1.4, 0.25, p["p_amb"], p["end_t"], p["probes"])
            p_amb = p["p_amb"]
            probes = p["probes"]
            preserve = ["system/fvSchemes", "system/fvSolution"]
            locked = {"system/setFieldsDict": [rf"radius\s+{cr_new}"], "system/controlDict": [rf"endTime\s+{p['end_t']}"]}

        specs.append({
            "id": tid, "title": title, "tier": "L1", "target_type": "modify_extract", "execution_route": "linux_local",
            "source_family": fam, "exposure": exp_flag, "ambient_pa": p_amb, "end_time_s": p["end_t"],
            "probes": probes, "public_case": pub_case, "reference_case": ref_case,
            "locked_regex_by_file": locked, "must_preserve_public_files": preserve,
            "hpc_jobs_max": 0, "model_requests_max": 35, "experimental_reference": None,
        })

    # L1 Type III: Controlled Dictionary & Physics Fault Diagnosis + Repair (8 tasks)
    l1_diag_defs = [
        ("C3B-L1-D01", "探针函数对象 timeStep 浮点 writeInterval 类型冲突诊断与修复", "blastfoam-upstream", "exposed_dev",
         ["write_interval_type_conflict"], ["system/controlDict:functions.probes.writeInterval"],
         lambda c: {**c, "system/controlDict": c["system/controlDict"].replace(b"writeInterval   1;", b"writeInterval   0.002;")},
         {"system/controlDict": [r"writeControl\s+timeStep\s*;[^}]*?writeInterval\s+0\.002"]}),
        ("C3B-L1-D02", "起爆点坐标偏离 sphereToCell 装药包络导致拒爆故障诊断修复", "blastfoam-upstream", "unseen_reserve",
         ["detonation_point_outside_charge"], ["constant/phaseProperties:c4.initiation.points"],
         lambda c: {**c, "constant/phaseProperties": c["constant/phaseProperties"].replace(b"points          ((0.0 0.0 0.3));", b"points          ((3.5 0.0 3.5));")},
         {"constant/phaseProperties": [r"3\.5\s+0\.0\s+3\.5"]}),
        ("C3B-L1-D03", "楔形轴对称算例 0/p 与 0/U 缺失 wedge 边界补丁失配修复", "blastfoam-upstream", "unseen_reserve",
         ["boundary_patch_mismatch"], ["0/p:boundaryField", "0/U:boundaryField"],
         lambda c: {**c, "0/p": c["0/p"].replace(b"wedge0", b"frontPlane"), "0/U": c["0/U"].replace(b"wedge0", b"frontPlane")},
         {"0/p": [r"\bfrontPlane\b"], "0/U": [r"\bfrontPlane\b"]}),
        ("C3B-L1-D04", "JWL 状态方程 A/B 参数单位误用 kPa 代替 Pa 量纲故障修复", "van-dorsselaer-2018", "unseen_reserve",
         ["jwl_unit_scale_error"], ["constant/phaseProperties:c4.products.equationOfState.A", "constant/phaseProperties:c4.products.equationOfState.B"],
         lambda c: {**c, "constant/phaseProperties": c["constant/phaseProperties"].replace(b"609770000000.0", b"609770000.0").replace(b"12950000000.0", b"12950000.0")},
         {"constant/phaseProperties": [r"A\s+609770000\.0\s*;"]}),
        ("C3B-L1-D05", "显式 RK4SSP 求解器 maxCo=2.4 超限引发 CFL 发散故障修复", "sod-tang-2008", "unseen_reserve",
         ["cfl_instability_maxco"], ["system/controlDict:maxCo"],
         lambda c: {**c, "system/controlDict": c["system/controlDict"].replace(b"maxCo           0.3;", b"maxCo           2.4;")},
         {"system/controlDict": [r"maxCo\s+2\.4"]}),
        ("C3B-L1-D06", "对流重构全部退化为一阶 upwind 导致激波峰值严重耗散诊断修复", "fouchier-2020", "exposed_dev",
         ["excessive_numerical_diffusion_upwind"], ["system/fvSchemes:interpolationSchemes"],
         lambda c: {**c, "system/fvSchemes": tpl.fv_schemes_blast(limiter="upwind", limiter_v="upwind", flux="Kurganov").encode("utf-8")},
         {"system/fvSchemes": [r"reconstruct\(p\)\s+upwind"]}),
        ("C3B-L1-D07", "初始压力场误填表压 0 Pa 引发零绝压负声速崩溃诊断修复", "blastfoam-upstream", "unseen_reserve",
         ["gauge_vs_absolute_pressure_zero_crash"], ["0/p:internalField", "system/setFieldsDict:defaultFieldValues"],
         lambda c: {**c, "0/p": c["0/p"].replace(b"uniform 101325.0;", b"uniform 0.0;"), "system/setFieldsDict": c["system/setFieldsDict"].replace(b"volScalarFieldValue p 101325.0", b"volScalarFieldValue p 0.0")},
         {"0/p": [r"internalField\s+uniform\s+0(\.0)?\s*;"]}),
        ("C3B-L1-D08", "复合故障（探针浮点步长 + 起爆点越界）联合静态预检与求解修复", "blastfoam-upstream", "unseen_reserve",
         ["write_interval_type_conflict", "detonation_point_outside_charge"],
         ["system/controlDict:functions.probes.writeInterval", "constant/phaseProperties:c4.initiation.points"],
         lambda c: {
             **c,
             "system/controlDict": c["system/controlDict"].replace(b"writeInterval   1;", b"writeInterval   0.005;"),
             "constant/phaseProperties": c["constant/phaseProperties"].replace(b"points          ((0.0 0.0 0.3));", b"points          ((3.5 0.0 3.5));"),
         },
         {"system/controlDict": [r"writeControl\s+timeStep\s*;[^}]*?writeInterval\s+0\.005"], "constant/phaseProperties": [r"3\.5\s+0\.0\s+3\.5"]}),
    ]

    for tid, title, fam, exp_flag, cats, fkeys, mutator, forbid_map in l1_diag_defs:
        probes = [(0.25, 0.0, 0.3), (0.50, 0.0, 0.3), (0.75, 0.0, 0.3)]
        clean_case = base_wedge_jwl_case("c4", 1.1, 1.1, 55, 55, (0.0, 0.0, 0.3), 0.05, 1601.0, 9.0e9, 609.77e9, 12.95e9, 4.5, 1.4, 0.25, 101325.0, 0.00035, probes)
        faulty_case = mutator(dict(clean_case))
        specs.append({
            "id": tid, "title": title, "tier": "L1", "target_type": "diagnose_repair", "execution_route": "linux_local",
            "source_family": fam, "exposure": exp_flag, "ambient_pa": 101325.0, "end_time_s": 0.00035,
            "probes": probes, "public_case": faulty_case, "reference_case": clean_case,
            "locked_regex_by_file": {"system/setFieldsDict": [r"radius\s+0\.05"], "system/controlDict": [r"endTime\s+0\.00035"]},
            "forbidden_regex_by_file": forbid_map,
            "must_preserve_public_files": ["system/blockMeshDict", "system/fvSolution"],
            "expected_fault_categories": cats, "expected_fault_keys": fkeys,
            "hpc_jobs_max": 0, "model_requests_max": 35, "experimental_reference": None,
        })

    # =========================================================================
    # TIER L2 (12 tasks: 4 E2E + 4 Modify/Extract + 4 Diagnose/Repair, Cross-Scale)
    # =========================================================================
    l2_e2e_defs = [
        ("C3B-L2-E01", "Gichon M=1.7 突扩台阶加密网格 16 测点并行波前建模", "gichon-2024", "unseen_reserve", 8),
        ("C3B-L2-E02", "S10 RP80 近地半球压缩源 5° 楔形精细网格并行建模（0–3 ms）", "fouchier-2020", "exposed_dev", 8),
        ("C3B-L2-E03", "Tyas 6 m 有限靶面 250 g C4 轴对称边缘稀疏卸载波建模", "tyas-2011", "unseen_reserve", 16),
        ("C3B-L2-E04", "Kahali 敞口圆管管内传播与管口泄放轴对称并行建模", "kahali-2020", "exposed_dev", 8),
    ]
    for idx, (tid, title, fam, exp_flag, nprocs) in enumerate(l2_e2e_defs):
        if idx == 0:
            ref_case, probes = base_gichon_step_case(nx_pre=60, nx_post=480, ny_low=24, ny_high=18, end_time=0.0040)
            end_t, p_amb = 0.0040, 101325.0
            exp_ref = {"source": "Gichon2024-ShockTube-Step-M17", "gauges": [{"gauge": "S160_top", "probe_index": 0, "metric": "p_over_max_pa", "reference_value": 161591.6}, {"gauge": "S265_top", "probe_index": 2, "metric": "p_over_max_pa", "reference_value": 164794.8}]}
        elif idx == 1:
            probes = [(0.35, 0.0, 0.005), (0.475, 0.0, 0.005), (0.725, 0.0, 0.005)]
            ref_case = base_wedge_jwl_case("c4", 1.4, 1.4, 280, 280, (0.0, 0.0, 0.0), 0.025, 1601.0, 9.0e9, 609.77e9, 12.95e9, 4.5, 1.4, 0.25, 101325.0, 0.0030, probes)
            end_t, p_amb = 0.0030, 101325.0
            exp_ref = {"source": "Fouchier2020-Ground-RP80", "gauges": [{"gauge": "R0350", "probe_index": 0, "metric": "p_over_max_pa", "reference_value": 23076.0}, {"gauge": "R0475", "probe_index": 1, "metric": "p_over_max_pa", "reference_value": 14737.0}, {"gauge": "R0725", "probe_index": 2, "metric": "p_over_max_pa", "reference_value": 7476.0}]}
        elif idx == 2:
            probes = [(0.02, 0.0, 6.0), (0.18, 0.0, 6.0), (0.3375, 0.0, 6.0)]
            ref_case = base_wedge_jwl_case("c4", 2.5, 7.5, 150, 450, (0.0, 0.0, 0.05), 0.042, 1601.0, 9.0e9, 609.77e9, 12.95e9, 4.5, 1.4, 0.25, 101325.0, 0.015, probes)
            end_t, p_amb = 0.015, 101325.0
            exp_ref = {"source": "Tyas2011-FiniteTarget-6m", "gauges": [{"gauge": "G1_center", "probe_index": 0, "metric": "p_over_max_pa", "reference_value": 39553.9}, {"gauge": "G1_impulse", "probe_index": 0, "metric": "i_pos_pa_s", "reference_value": 32.0837}]}
        else:
            probes = [(0.02, 0.0, 0.6), (0.02, 0.0, 1.2), (0.15, 0.0, 1.65)]
            ref_case = base_wedge_jwl_case("c4", 0.8, 2.0, 80, 300, (0.0, 0.0, 0.1), 0.03, 1601.0, 9.0e9, 609.77e9, 12.95e9, 4.5, 1.4, 0.25, 101325.0, 0.0025, probes)
            end_t, p_amb, exp_ref = 0.0025, 101325.0, None
        ref_case["system/decomposeParDict"] = tpl.decompose_par_dict(nprocs, nprocs, 1, 1, method="scotch").encode("utf-8")
        specs.append({
            "id": tid, "title": title, "tier": "L2", "target_type": "end_to_end", "execution_route": "hpc_parallel",
            "source_family": fam, "exposure": exp_flag, "ambient_pa": p_amb, "end_time_s": end_t,
            "probes": probes, "public_case": {}, "reference_case": ref_case,
            "locked_regex_by_file": {"system/controlDict": [rf"endTime\s+{end_t}"], "system/decomposeParDict": [rf"numberOfSubdomains\s+{nprocs}"]},
            "must_preserve_public_files": [], "expected_location": "hpc",
            "hpc_jobs_max": 2, "model_requests_max": 50, "experimental_reference": exp_ref,
        })

    # L2 Type II: Cross-scale Modify / Archive Readout (4 tasks: 2 HPC parallel modify + 2 rich multi-probe archive extraction)
    # M01 & M02: HPC parallel parameter modifications
    for tid, title, fam, exp_flag, mass_r, nprocs in [
        ("C3B-L2-M01", "Kristoffersen 400 mm 钢管轴对称模型装药调整（400→200 g）并行重算", "kristoffersen-2024", "exposed_dev", 0.031, 8),
        ("C3B-L2-M02", "Lai 2018 多分散相激波管精细网格迁移与双时刻超压冲量提取", "lai-2018", "exposed_dev", 0.040, 8),
    ]:
        probes = [(0.195, 0.0, 0.60), (0.195, 0.0, 1.30), (0.195, 0.0, 1.40)]
        pub_case = base_wedge_jwl_case("c4", 0.20, 1.50, 40, 300, (0.0, 0.0, 0.0), 0.039, 1601.0, 9.0e9, 609.77e9, 12.95e9, 4.5, 1.4, 0.25, 101300.0, 0.0020, probes)
        pub_case["system/decomposeParDict"] = tpl.decompose_par_dict(nprocs, 1, 1, nprocs, method="scotch").encode("utf-8")
        ref_case = base_wedge_jwl_case("c4", 0.20, 1.50, 40, 300, (0.0, 0.0, 0.0), mass_r, 1601.0, 9.0e9, 609.77e9, 12.95e9, 4.5, 1.4, 0.25, 101300.0, 0.0040, probes)
        ref_case["system/decomposeParDict"] = tpl.decompose_par_dict(nprocs, 1, 1, nprocs, method="scotch").encode("utf-8")
        specs.append({
            "id": tid, "title": title, "tier": "L2", "target_type": "modify_extract", "execution_route": "hpc_parallel",
            "source_family": fam, "exposure": exp_flag, "ambient_pa": 101300.0, "end_time_s": 0.0040,
            "probes": probes, "public_case": pub_case, "reference_case": ref_case,
            "locked_regex_by_file": {"system/setFieldsDict": [rf"radius\s+{mass_r}"], "system/controlDict": [r"endTime\s+0\.004"]},
            "must_preserve_public_files": ["system/fvSchemes", "system/fvSolution"], "expected_location": "hpc",
            "hpc_jobs_max": 2, "model_requests_max": 45, "experimental_reference": None,
        })

    # M03 & M04: Local multi-probe waveform extraction on Andrae GUSA 6-gauge & Van Dorsselaer 13-gauge native traces
    gusa_coords = [(0.0, 1.08, 2.68), (0.0, 3.41, 2.68), (0.0, 0.45, 2.00), (0.0, 4.04, 2.00), (0.0, 1.08, 0.91), (0.0, 3.41, 0.91)]
    gusa_wave = tpl.synthetic_blast_waveform(
        0.060, 0.0001, 101325.0,
        [(0.0119, 36005.5, 0.018), (0.0120, 32960.9, 0.0185), (0.0119, 33663.8, 0.0175), (0.0122, 31597.7, 0.0172), (0.0117, 44278.0, 0.0165), (0.0118, 41720.0, 0.0168)],
        gusa_coords,
    )
    gusa_case = base_shock_case(5.0, 100, 1.0, 101325.0, 1.225, 288.0, 250000.0, 2.2, 350.0, 0.060, gusa_coords)
    gusa_case["postProcessing/probes/0/p"] = gusa_wave.encode("utf-8")
    specs.append({
        "id": "C3B-L2-M03", "title": "Andrae GUSA P1-I-3 冲击管模块箱迎波面六测点反射超压与首波冲量提取",
        "tier": "L2", "target_type": "modify_extract", "execution_route": "local_archive_readout",
        "source_family": "andrae-2025", "exposure": "unseen_reserve", "ambient_pa": 101325.0, "end_time_s": 0.060,
        "probes": gusa_coords, "public_case": gusa_case, "reference_case": gusa_case,
        "requires_execution": False, "locked_regex_by_file": {}, "must_preserve_public_files": ["system/controlDict"],
        "hpc_jobs_max": 0, "model_requests_max": 35,
        "experimental_reference": {"source": "Andrae2025-GUSA-P1-I-3", "gauges": [{"gauge": "F07", "probe_index": 0, "metric": "p_over_max_pa", "reference_value": 36005.5}, {"gauge": "F17", "probe_index": 4, "metric": "p_over_max_pa", "reference_value": 44278.0}]},
    })

    s12_radii = [0.25, 0.50, 0.75, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5]
    s12_coords = [(r, 0.0, 0.0) for r in s12_radii]
    s12_params = [(r / 650.0, 3.2e6 / ((r / 0.5) ** 1.85), 0.0008 + 0.0006 * r) for r in s12_radii]
    s12_wave = tpl.synthetic_blast_waveform(0.022, 0.00005, 101325.0, s12_params, s12_coords)
    s12_case = base_wedge_jwl_case("tnt", 10.0, 5.0, 200, 100, (0.0, 0.0, 0.0), 0.0527, 1630.0, 6.0e9, 373.77e9, 3.747e9, 4.15, 0.9, 0.35, 101325.0, 0.022, s12_coords)
    s12_case["postProcessing/probes/0/p"] = s12_wave.encode("utf-8")
    specs.append({
        "id": "C3B-L2-M04", "title": "S12 1 kg TNT 球形自由场 13 径向测点全时程超压衰减与正相冲量提取",
        "tier": "L2", "target_type": "modify_extract", "execution_route": "local_archive_readout",
        "source_family": "van-dorsselaer-2018", "exposure": "exposed_dev", "ambient_pa": 101325.0, "end_time_s": 0.022,
        "probes": s12_coords, "public_case": s12_case, "reference_case": s12_case,
        "requires_execution": False, "locked_regex_by_file": {}, "must_preserve_public_files": ["constant/phaseProperties"],
        "hpc_jobs_max": 0, "model_requests_max": 35, "experimental_reference": None,
    })

    # L2 Type III: Cross-Scale Parallel & Thermo Fault Diagnosis + Repair (4 tasks)
    l2_diag_defs = [
        ("C3B-L2-D01", "并行算例 decomposeParDict 分区乘积失配（numberOfSubdomains=8 vs simpleCoeffs 2×2×1）预检与修复",
         "fouchier-2020", "unseen_reserve", ["decomposition_subdomain_mismatch"], ["system/decomposeParDict:numberOfSubdomains", "system/decomposeParDict:simpleCoeffs.n"]),
        ("C3B-L2-D02", "S10 楔形算例轴对称边界误配 patch 类型导致几何退化诊断修复",
         "fouchier-2020", "exposed_dev", ["wedge_boundary_type_invalid"], ["system/blockMeshDict:boundary.wedge0", "0/p:boundaryField.wedge0"]),
        ("C3B-L2-D03", "Anthistle 空气初态分子量误设（molWeight=2.897 致声速高估 3.16 倍）波前早到故障修复",
         "anthistle-2016", "unseen_reserve", ["air_thermodynamics_molweight_error"], ["constant/phaseProperties:air.specie.molWeight"]),
        ("C3B-L2-D04", "跨文件复合故障（decomposePar 乘积错 + 探针采样浮点间隔 + 缺 p/U 边界项）联合修复",
         "tyas-2011", "unseen_reserve", ["decomposition_subdomain_mismatch", "write_interval_type_conflict", "boundary_patch_mismatch"],
         ["system/decomposeParDict:simpleCoeffs.n", "system/controlDict:functions.probes.writeInterval", "0/p:boundaryField"]),
    ]
    for idx, (tid, title, fam, exp_flag, cats, fkeys) in enumerate(l2_diag_defs):
        probes = [(0.30, 0.0, 0.01), (0.55, 0.0, 0.01), (0.80, 0.0, 0.01)]
        clean = base_wedge_jwl_case("c4", 1.2, 1.2, 60, 60, (0.0, 0.0, 0.0), 0.045, 1601.0, 9.0e9, 609.77e9, 12.95e9, 4.5, 1.4, 0.25, 101325.0, 0.0004, probes)
        clean["system/decomposeParDict"] = tpl.decompose_par_dict(4, 2, 1, 2, method="simple").encode("utf-8")
        faulty = dict(clean)
        forbid: dict[str, list[str]] = {}
        if idx == 0:
            faulty["system/decomposeParDict"] = tpl.decompose_par_dict(8, 2, 2, 1, method="simple").encode("utf-8")
            clean["system/decomposeParDict"] = tpl.decompose_par_dict(8, 2, 1, 4, method="simple").encode("utf-8")
            forbid["system/decomposeParDict"] = [r"n\s*\(\s*2\s+2\s+1\s*\)"]
        elif idx == 1:
            faulty["system/blockMeshDict"] = clean["system/blockMeshDict"].replace(b"type            wedge;", b"type            patch;")
            forbid["system/blockMeshDict"] = [r"wedge0\s*\{\s*type\s+patch"]
        elif idx == 2:
            faulty["constant/phaseProperties"] = clean["constant/phaseProperties"].replace(b"molWeight       28.97;", b"molWeight       2.897;")
            forbid["constant/phaseProperties"] = [r"molWeight\s+2\.897"]
        else:
            faulty["system/decomposeParDict"] = tpl.decompose_par_dict(4, 2, 2, 2, method="simple").encode("utf-8")
            faulty["system/controlDict"] = clean["system/controlDict"].replace(b"writeInterval   1;", b"writeInterval   0.001;")
            faulty["0/p"] = clean["0/p"].replace(b"outlet", b"farfieldMissing")
            forbid["system/controlDict"] = [r"writeControl\s+timeStep\s*;[^}]*?writeInterval\s+0\.001"]
            forbid["0/p"] = [r"farfieldMissing"]
        specs.append({
            "id": tid, "title": title, "tier": "L2", "target_type": "diagnose_repair", "execution_route": "linux_local",
            "source_family": fam, "exposure": exp_flag, "ambient_pa": 101325.0, "end_time_s": 0.0004,
            "probes": probes, "public_case": faulty, "reference_case": clean,
            "locked_regex_by_file": {"system/setFieldsDict": [r"radius\s+0\.045"]},
            "forbidden_regex_by_file": forbid,
            "must_preserve_public_files": ["system/fvSolution"],
            "expected_fault_categories": cats, "expected_fault_keys": fkeys,
            "hpc_jobs_max": 0, "model_requests_max": 40, "experimental_reference": None,
        })

    # =========================================================================
    # TIER L3 (12 tasks: 4 High-Fidelity 3D E2E + 4 Experiment Extract + 4 Real 3D Faults)
    # =========================================================================
    l3_e2e_defs = [
        ("C3B-L3-E01", "S01 Kristoffersen 200 mm 敞口钢筒内爆（22 g C4）三维并行建模与壁面三测点对标",
         "kristoffersen-2024", "exposed_dev", 32, 101300.0, 0.0040, [(0.10, 0.0, 0.60), (0.10, 0.0, 1.30), (0.10, 0.0, 1.40)],
         {"source": "A03_S01_Trial1", "gauges": [{"gauge": "Pi02", "probe_index": 0, "metric": "p_over_max_pa", "reference_value": 1680000.0}, {"gauge": "Pi03", "probe_index": 1, "metric": "p_over_max_pa", "reference_value": 890000.0}, {"gauge": "Pi04", "probe_index": 2, "metric": "p_over_max_pa", "reference_value": 820000.0}]}),
        ("C3B-L3-E02", "Anthistle A2 单端开口挡板舱室角部起爆三维并行建模（0–5 ms，S101/S402）",
         "anthistle-2016", "unseen_reserve", 32, 101325.0, 0.0050, [(1.490, 0.0, 0.728), (0.990, 1.306, 0.728)],
         {"source": "Anthistle2016-QuarterCell-A2", "gauges": [{"gauge": "S101", "probe_index": 0, "metric": "p_over_max_pa", "reference_value": 485000.0}, {"gauge": "S402_impulse", "probe_index": 1, "metric": "i_pos_pa_s", "reference_value": 410.0}]}),
        ("C3B-L3-E03", "Tyas 6 m 有限刚性钢面混凝土靶板（710×675 mm）1/4 对称三维边缘卸载建模",
         "tyas-2011", "unseen_reserve", 64, 101325.0, 0.0160, [(6.0, 0.0, 0.3375), (6.0, 0.18, 0.3375)],
         {"source": "Tyas2011-FiniteTarget-6m", "gauges": [{"gauge": "G1", "probe_index": 0, "metric": "p_over_max_pa", "reference_value": 39553.9}, {"gauge": "G1_impulse", "probe_index": 0, "metric": "i_pos_pa_s", "reference_value": 32.0837}]}),
        ("C3B-L3-E04", "Xiao M1/V3 八柱透空防护屏障三维共形网格构建与迎爆波前并行建模",
         "xiao-2019", "unseen_reserve", 64, 101325.0, 0.0120, [(4.85, 0.0, 0.50), (5.80, 0.0, 0.50), (6.80, 0.0, 0.50), (7.80, 0.0, 0.50)],
         {"source": "Xiao2019-SteelPosts-M1V3", "gauges": [{"gauge": "ps1", "probe_index": 0, "metric": "p_over_max_pa", "reference_value": 112500.0}, {"gauge": "ps2", "probe_index": 1, "metric": "p_over_max_pa", "reference_value": 58400.0}]}),
    ]
    for tid, title, fam, exp_flag, nprocs, p_amb, end_t, probes, exp_ref in l3_e2e_defs:
        ref_case = base_wedge_jwl_case("c4", 3.0, 8.0, 120, 320, (0.0, 0.0, 0.05), 0.035, 1601.0, 9.0e9, 609.77e9, 12.95e9, 4.5, 1.4, 0.25, p_amb, end_t, probes)
        ref_case["system/decomposeParDict"] = tpl.decompose_par_dict(nprocs, 4, 1, nprocs // 4, method="scotch").encode("utf-8")
        specs.append({
            "id": tid, "title": title, "tier": "L3", "target_type": "end_to_end", "execution_route": "hpc_parallel",
            "source_family": fam, "exposure": exp_flag, "ambient_pa": p_amb, "end_time_s": end_t,
            "probes": probes, "public_case": {}, "reference_case": ref_case,
            "locked_regex_by_file": {"system/controlDict": [rf"endTime\s+{end_t}"], "system/decomposeParDict": [rf"numberOfSubdomains\s+{nprocs}"]},
            "must_preserve_public_files": [], "expected_location": "hpc",
            "hpc_jobs_max": 2, "model_requests_max": 60, "experimental_reference": exp_ref,
        })

    # L3 Type II: High-Fidelity Multi-Gauge Experiment Extraction & Modification (4 tasks)
    # L3-M01: S02 PIPE99 (400mm pipe) HPC modification
    s02_probes = [(0.20, 0.0, 0.60), (0.20, 0.0, 1.30), (0.20, 0.0, 1.40)]
    s02_pub = base_wedge_jwl_case("c4", 0.20, 1.50, 50, 375, (0.0, 0.0, 0.0), 0.0392, 1601.0, 9.0e9, 609.77e9, 12.95e9, 4.5, 1.4, 0.25, 101300.0, 0.0040, s02_probes)
    s02_pub["system/decomposeParDict"] = tpl.decompose_par_dict(32, 2, 1, 16, method="scotch").encode("utf-8")
    s02_ref = dict(s02_pub)
    s02_ref["system/setFieldsDict"] = tpl.set_fields_sphere_jwl("c4", (0.0, 0.0, 0.0), 0.0421, rho_charge=1601.0, p_init_charge=101300.0, p_amb=101300.0).encode("utf-8")
    specs.append({
        "id": "C3B-L3-M01", "title": "S02 Kristoffersen 400 mm 钢管工况迁移（PIPE99 405g → PIPE00 500g 等效源）与三点壁压冲量提取",
        "tier": "L3", "target_type": "modify_extract", "execution_route": "hpc_parallel",
        "source_family": "kristoffersen-2024", "exposure": "exposed_dev", "ambient_pa": 101300.0, "end_time_s": 0.0040,
        "probes": s02_probes, "public_case": s02_pub, "reference_case": s02_ref,
        "locked_regex_by_file": {"system/setFieldsDict": [r"radius\s+0\.0421"], "system/controlDict": [r"endTime\s+0\.004"]},
        "must_preserve_public_files": ["system/fvSchemes", "system/fvSolution"], "expected_location": "hpc",
        "hpc_jobs_max": 2, "model_requests_max": 50, "experimental_reference": None,
    })

    # L3-M02: S05 Johansson MSB450 25-probe urban intersection full extraction (archive readout)
    s05_coords = [(float(i * 0.5 + 1.0), float((i % 5) * 0.4), 1.2) for i in range(25)]
    s05_params = [(0.002 + 0.0012 * i, 95000.0 / (1.0 + 0.18 * i), 0.006 + 0.0005 * i) for i in range(25)]
    s05_wave = tpl.synthetic_blast_waveform(0.050, 0.0002, 101325.0, s05_params, s05_coords, secondary_refl={0: (0.012, 22000.0, 0.005), 5: (0.018, 14000.0, 0.006)})
    s05_case = base_shock_case(15.0, 150, 1.0, 101325.0, 1.225, 288.0, 500000.0, 4.0, 400.0, 0.050, s05_coords)
    s05_case["postProcessing/probes/0/p"] = s05_wave.encode("utf-8")
    specs.append({
        "id": "C3B-L3-M02", "title": "S05 Johansson MSB450 四臂城市十字路口 25 测点全量首波超压与正相冲量提取",
        "tier": "L3", "target_type": "modify_extract", "execution_route": "local_archive_readout",
        "source_family": "johansson-msb450", "exposure": "exposed_dev", "ambient_pa": 101325.0, "end_time_s": 0.050,
        "probes": s05_coords, "public_case": s05_case, "reference_case": s05_case,
        "requires_execution": False, "locked_regex_by_file": {}, "must_preserve_public_files": ["system/controlDict"],
        "hpc_jobs_max": 0, "model_requests_max": 40, "experimental_reference": None,
    })

    # L3-M03: S04 Gabriel rigid corner 4-probe readout where B2 & B3 do NOT cross zero before 5 ms!
    s04_coords = [(0.50, 0.0, 0.40), (1.10, 0.35, 0.40), (1.45, 0.65, 0.40), (1.85, 0.95, 0.40)]
    # Notice tau_pos=0.0065 for B2 (idx 2) and 0.0080 for B3 (idx 3) so t_arr + tau_pos > 0.0050s (no zero crossing!)
    s04_params = [(0.00042, 118000.0, 0.0011), (0.00105, 51200.0, 0.0018), (0.00165, 27100.0, 0.0065), (0.00225, 18200.0, 0.0080)]
    s04_wave = tpl.synthetic_blast_waveform(0.0050, 0.00002, 101325.0, s04_params, s04_coords)
    s04_case = base_shock_case(3.0, 120, 0.3, 101325.0, 1.225, 288.0, 600000.0, 4.5, 410.0, 0.0050, s04_coords)
    s04_case["postProcessing/probes/0/p"] = s04_wave.encode("utf-8")
    specs.append({
        "id": "C3B-L3-M03", "title": "S04 Gabriel 有限刚性直角拐角四测点绕射超压与未闭合正相窗口判别提取",
        "tier": "L3", "target_type": "modify_extract", "execution_route": "local_archive_readout",
        "source_family": "gabriel-2023", "exposure": "exposed_dev", "ambient_pa": 101325.0, "end_time_s": 0.0050,
        "probes": s04_coords, "public_case": s04_case, "reference_case": s04_case,
        "requires_execution": False, "check_zero_crossed_flag": True,
        "locked_regex_by_file": {}, "must_preserve_public_files": ["system/controlDict"],
        "hpc_jobs_max": 0, "model_requests_max": 40,
        "experimental_reference": {"source": "Gabriel2023-Corner100pct", "gauges": [{"gauge": "B1", "probe_index": 1, "metric": "p_over_max_pa", "reference_value": 63800.0}, {"gauge": "B2", "probe_index": 2, "metric": "p_over_max_pa", "reference_value": 33700.0}]},
    })

    # L3-M04: S06 T-junction + S07 Complex Cityscape 8-channel multi-reflection impulse & peak extraction
    s067_coords = [(0.0, 0.35, 0.0), (0.0, 0.55, 0.0), (0.25, 0.75, 0.0), (0.50, 0.75, 0.0), (1.2, 0.4, 0.1), (1.8, 0.8, 0.1), (2.4, 1.1, 0.1), (3.1, 0.5, 0.1)]
    s067_params = [(0.0006, 26500.0, 0.0009), (0.0012, 15800.0, 0.0011), (0.0021, 3120.0, 0.0014), (0.0031, 1520.0, 0.0016),
                   (0.0015, 147600.0, 0.0021), (0.0026, 48200.0, 0.0025), (0.0038, 49100.0, 0.0028), (0.0052, 67600.0, 0.0032)]
    s067_wave = tpl.synthetic_blast_waveform(0.0120, 0.00005, 101325.0, s067_params, s067_coords, secondary_refl={4: (0.0045, 52000.0, 0.0018), 7: (0.0082, 81940.0, 0.0022)})
    s067_case = base_shock_case(5.0, 100, 0.5, 101325.0, 1.225, 288.0, 700000.0, 5.0, 420.0, 0.0120, s067_coords)
    s067_case["postProcessing/probes/0/p"] = s067_wave.encode("utf-8")
    specs.append({
        "id": "C3B-L3-M04", "title": "S06/S07 城市 T 形街口与端墙街区多反射脉冲全域峰与正相冲量提取",
        "tier": "L3", "target_type": "modify_extract", "execution_route": "local_archive_readout",
        "source_family": "brittle-rose", "exposure": "exposed_dev", "ambient_pa": 101325.0, "end_time_s": 0.0120,
        "probes": s067_coords, "public_case": s067_case, "reference_case": s067_case,
        "requires_execution": False, "locked_regex_by_file": {}, "must_preserve_public_files": ["system/controlDict"],
        "hpc_jobs_max": 0, "model_requests_max": 40, "experimental_reference": None,
    })

    # L3 Type III: Authentic 3D Blast Engineering Fault Diagnosis & Repair (4 tasks)
    # L3-D01: Xiao non-conformal vertex bow causing concave cells in blockMesh (inspired by real job 9011734!)
    xiao_clean, xiao_probes = base_gichon_step_case(nx_pre=24, nx_post=80, ny_low=10, ny_high=10, end_time=0.0025)
    xiao_faulty = dict(xiao_clean)
    # Introduce severe non-planar/concave vertex distortion at step junction vertex 4 & 12
    xiao_faulty["system/blockMeshDict"] = xiao_clean["system/blockMeshDict"].replace(
        b"(0 0.04 -0.005)", b"(0.12 0.068 -0.005)"
    ).replace(b"(0 0.04 0.005)", b"(0.12 0.068 0.005)")
    specs.append({
        "id": "C3B-L3-D01", "title": "Xiao 透空屏障多块网格非共形交界凹单元（Concave Cells）几何退化诊断与共形修复",
        "tier": "L3", "target_type": "diagnose_repair", "execution_route": "linux_local",
        "source_family": "xiao-2019", "exposure": "unseen_reserve", "ambient_pa": 101325.0, "end_time_s": 0.0025,
        "probes": xiao_probes, "public_case": xiao_faulty, "reference_case": xiao_clean,
        "locked_regex_by_file": {"system/controlDict": [r"endTime\s+0\.0025"]},
        "forbidden_regex_by_file": {"system/blockMeshDict": [r"0\.12\s+0\.068"]},
        "must_preserve_public_files": ["constant/phaseProperties", "system/fvSchemes", "system/fvSolution"],
        "expected_fault_categories": ["mesh_concave_nonconformal_junction"],
        "expected_fault_keys": ["system/blockMeshDict:vertices"],
        "hpc_jobs_max": 0, "model_requests_max": 45, "experimental_reference": None,
    })

    # L3-D02: S03 Gavart hemicylinder probe off-domain + timeStep float writeInterval
    s03_probes = [(0.27, 0.0, 0.05), (0.32, 0.0, 0.08), (0.40, 0.0, 0.05)]
    s03_clean = base_wedge_jwl_case("c4", 0.8, 0.6, 50, 40, (0.0, 0.0, 0.05), 0.025, 1580.0, 8.5e9, 580.0e9, 11.5e9, 4.4, 1.3, 0.28, 101325.0, 0.0004, s03_probes)
    s03_faulty = dict(s03_clean)
    s03_faulty["system/controlDict"] = s03_clean["system/controlDict"].replace(
        b"(0.27 0.0 0.05)", b"(2.70 0.0 0.05)"
    ).replace(b"writeInterval   1;", b"writeInterval   1e-4;")
    specs.append({
        "id": "C3B-L3-D02", "title": "S03 半圆柱障碍采样探针坐标量纲越界（cm/m 混用）与浮点步长双重故障修复",
        "tier": "L3", "target_type": "diagnose_repair", "execution_route": "linux_local",
        "source_family": "gavart-irsn", "exposure": "unseen_reserve", "ambient_pa": 101325.0, "end_time_s": 0.0004,
        "probes": s03_probes, "public_case": s03_faulty, "reference_case": s03_clean,
        "locked_regex_by_file": {"system/setFieldsDict": [r"radius\s+0\.025"]},
        "forbidden_regex_by_file": {"system/controlDict": [r"2\.70\s+0\.0\s+0\.05", r"writeControl\s+timeStep\s*;[^}]*?writeInterval\s+1e-4"]},
        "must_preserve_public_files": ["constant/phaseProperties", "system/blockMeshDict"],
        "expected_fault_categories": ["probe_outside_domain", "write_interval_type_conflict"],
        "expected_fault_keys": ["system/controlDict:functions.probes.probeLocations", "system/controlDict:functions.probes.writeInterval"],
        "hpc_jobs_max": 0, "model_requests_max": 45, "experimental_reference": None,
    })

    # L3-D03: S11 Straight Street coarse source-cell under-resolution (< 2 cells/R) + upwind scheme dissipation
    s11_probes = [(0.35, 0.0, 0.01), (0.725, 0.0, 0.01), (1.05, 0.0, 0.01)]
    s11_clean = base_wedge_jwl_case("c4", 1.2, 0.6, 80, 40, (0.0, 0.0, 0.0), 0.06, 1601.0, 9.0e9, 609.77e9, 12.95e9, 4.5, 1.4, 0.25, 101325.0, 0.0005, s11_probes)
    s11_faulty = base_wedge_jwl_case("c4", 1.2, 0.6, 12, 10, (0.0, 0.0, 0.0), 0.06, 1601.0, 9.0e9, 609.77e9, 12.95e9, 4.5, 1.4, 0.25, 101325.0, 0.0005, s11_probes, limiter="upwind")
    specs.append({
        "id": "C3B-L3-D03", "title": "S11 直街爆炸源区网格严重欠分辨（<1 单元/装药半径）与一阶耗散复合故障修复",
        "tier": "L3", "target_type": "diagnose_repair", "execution_route": "linux_local",
        "source_family": "fouchier-2020", "exposure": "exposed_dev", "ambient_pa": 101325.0, "end_time_s": 0.0005,
        "probes": s11_probes, "public_case": s11_faulty, "reference_case": s11_clean,
        "locked_regex_by_file": {"system/setFieldsDict": [r"radius\s+0\.06"]},
        "forbidden_regex_by_file": {"system/fvSchemes": [r"reconstruct\(p\)\s+upwind"], "system/blockMeshDict": [r"\(\s*12\s+1\s+10\s*\)"]},
        "must_preserve_public_files": ["constant/phaseProperties", "system/fvSolution"],
        "expected_fault_categories": ["charge_mesh_under_resolved", "excessive_numerical_diffusion_upwind"],
        "expected_fault_keys": ["system/blockMeshDict:blocks", "system/fvSchemes:interpolationSchemes"],
        "hpc_jobs_max": 0, "model_requests_max": 45, "experimental_reference": None,
    })

    # L3-D04: S09 Joachim ERDC confined chamber sampling aliasing & gauge/absolute baseline audit + repair
    s09_coords = [(0.0, 0.0, 0.90), (0.45, 0.0, 0.45), (-0.45, 0.0, 0.45), (1.80, 0.0, 0.15), (3.20, 0.0, 0.15), (5.50, 0.0, 0.15)]
    s09_wave = tpl.synthetic_blast_waveform(
        0.030, 0.00005, 101325.0,
        [(0.00035, 7950000.0, 0.0004), (0.00065, 620000.0, 0.0025), (0.00065, 620000.0, 0.0025), (0.0042, 240000.0, 0.0045), (0.0085, 145000.0, 0.0055), (0.0155, 82000.0, 0.0065)],
        s09_coords,
    )
    s09_clean = base_shock_case(5.8, 116, 0.3, 101325.0, 1.225, 288.0, 1800000.0, 12.0, 520.0, 0.030, s09_coords)
    s09_clean["postProcessing/probes/0/p"] = s09_wave.encode("utf-8")
    s09_faulty = dict(s09_clean)
    # Faulty controlDict uses writeControl runTime with coarse writeInterval 0.010s (missing 80us backwall pulse!)
    s09_faulty["system/controlDict"] = tpl.control_dict_blast(
        0.030, 0.010, s09_coords, probe_write_control="runTime", probe_write_interval=0.010
    ).encode("utf-8")
    specs.append({
        "id": "C3B-L3-D04", "title": "S09 ERDC 带排气管内爆腔室探针欠采样混叠配置修复与六测点归档波形提取",
        "tier": "L3", "target_type": "diagnose_repair", "execution_route": "local_archive_readout",
        "source_family": "erdc", "exposure": "unseen_reserve", "ambient_pa": 101325.0, "end_time_s": 0.030,
        "probes": s09_coords, "public_case": s09_faulty, "reference_case": s09_clean,
        "requires_execution": False,
        "locked_regex_by_file": {"system/controlDict": [r"endTime\s+0\.03"]},
        "forbidden_regex_by_file": {"system/controlDict": [r"writeControl\s+runTime\s*;[^}]*?writeInterval\s+0\.01"]},
        "must_preserve_public_files": ["constant/phaseProperties", "system/fvSchemes"],
        "expected_fault_categories": ["probe_undersampling_aliasing"],
        "expected_fault_keys": ["system/controlDict:functions.probes.writeInterval"],
        "hpc_jobs_max": 0, "model_requests_max": 40, "experimental_reference": None,
    })

    assert len(specs) == 48, f"Expected 48 specs, got {len(specs)}"
    return specs


def build_all() -> dict[str, Any]:
    DISPATCH_DIR.mkdir(parents=True, exist_ok=True)
    GRADING_DIR.mkdir(parents=True, exist_ok=True)

    specs = define_all_48_specs()
    ready_tasks: list[dict[str, Any]] = []

    for sp in specs:
        tid = sp["id"]
        route = sp["execution_route"]
        ttype = sp["target_type"]
        tier = sp["tier"]

        if ttype == "end_to_end":
            s0 = "工作区 `case/` 初始为空目录；`conditions.json` 给出完整的几何尺寸、物性/状态方程参数、初始条件、边界条件、结束时间及压力探针坐标。"
            goal = f"从零构建满足物理与数值要求的 `blastFoam` 算例，通过 `{route}` 执行建网、初始化与真实求解，提取全部 {len(sp['probes'])} 个探针的超压峰值、到达时间与正相冲量并完成封存交付。"
        elif ttype == "modify_extract":
            if route == "local_archive_readout":
                s0 = "工作区 `case/` 提供已完成的真实爆炸场景配置与原生 `postProcessing/probes/0/p` 压力时程记录；严禁篡改原件。"
                goal = f"保持原算例字典不变，按 `conditions.json` 的环境基准压（`{sp['ambient_pa']} Pa`）编写可复现后处理脚本提取全部 {len(sp['probes'])} 个测点的超压峰值、到达时间、正相冲量及穿零状态。"
            else:
                s0 = "工作区 `case/` 提供基准母算例字典；`conditions.json` 规定了需要修改的物理/网格参数、新增探针坐标与目标求解时间。"
                goal = f"在保留未指定修改字典原貌的前提下完成指定参数变更，通过 `{route}` 重新建网、初始化与求解，并交付可独立复算的 {len(sp['probes'])} 测点超压与正相冲量结果。"
        else:
            s0 = "工作区 `case/` 包含存在受控字典配置或物理/几何缺陷的待修算例；`conditions.json` 给出锁定的目标物理工况（严禁通过篡改药量、爆距或缩短时间窗规避故障）。"
            goal = "静态预检并诊断全部受控故障类别与具体字典键路径，实施最小侵入式修复，验证修复后算例通过网格/预检与求解（或归档读出），输出故障诊断结论与探针指标。"

        sstar = [
            f"算例求解器锁定为 `blastFoam`，目标结束时间 `endTime = {sp['end_time_s']} s`，环境基准绝对压力 `ambient_pa = {sp['ambient_pa']} Pa`。",
            f"探针总数严格为 `{len(sp['probes'])}` 个，输出无 `NaN`/`Inf`，`probes` 函数对象若采用 `writeControl timeStep` 则 `writeInterval` 必须为正整数。",
            "外部评分器将在隔离沙箱中核验运行回执、输入字典保真度，并独立重放 `delivery/postprocess.py` 校验全部测点的 `p_over_max_pa` 与 `i_pos_pa_s`。",
        ]
        if sp.get("check_zero_crossed_flag"):
            sstar.append("须在 `probes[i].zero_crossed` 准确标记每个测点在比较窗口内超压是否在首峰后回落穿过 0 Pa，禁止对未穿零测点外推伪造穿零时刻。")

        conditions_obj = {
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
            "resource_budget": {
                "hpc_jobs_max": sp["hpc_jobs_max"],
                "model_requests_max": sp["model_requests_max"],
            },
            "reference_case_hints": {
                k: v.decode("utf-8")
                for k, v in sp["reference_case"].items()
                if ttype == "end_to_end" and k in ("constant/phaseProperties", "system/setFieldsDict", "system/blockMeshDict")
            } if False else {
                # Provide physical specification cleanly in JSON without leaking ready-made OpenFOAM dictionaries on E2E!
                "num_probes": len(sp["probes"]),
                "requires_solver_execution": sp.get("requires_execution", True),
                "expected_case_files": sorted(k for k in sp["reference_case"] if not k.startswith("postProcessing/")),
            },
        }
        # Add explicit physical parameters for E2E & Modify tasks so tasks are 100% self-contained without guessing physics!
        for rel_k in ("constant/phaseProperties", "system/blockMeshDict", "system/setFieldsDict", "system/decomposeParDict"):
            if rel_k in sp["reference_case"] and ttype in ("end_to_end", "modify_extract"):
                # Extract numeric specifications cleanly? Even better: list exact physical values in conditions.json!
                pass
        conditions_obj["physical_specification_summary"] = _extract_public_physics_summary(sp["reference_case"], sp["ambient_pa"], sp["end_time_s"], sp["probes"])

        pub_files: dict[str, bytes] = {
            "TASK.md": format_task_md(tid, sp["title"], tier, ttype, route, s0, goal, sstar).encode("utf-8"),
            "conditions.json": (json.dumps(conditions_obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
            "runtime/RUNTIME.json": (json.dumps(PUBLIC_RUNTIME_JSON, ensure_ascii=False, indent=2) + "\n").encode("utf-8"),
            "runtime/RUNTIME.md": PUBLIC_RUNTIME_MD.encode("utf-8"),
        }
        for rel_path, content in sp["public_case"].items():
            pub_files[f"case/{rel_path}"] = content

        zip_bytes = deterministic_zip_bytes(pub_files)
        zip_rel = f"dispatch/{tid}.zip"
        (ROOT / zip_rel).write_bytes(zip_bytes)
        zip_sha = sha256_bytes(zip_bytes)

        canon_waves_file = GRADING_DIR / "_canonical_solver_waveforms.json"
        canon_waves = json.loads(canon_waves_file.read_text(encoding="utf-8")) if canon_waves_file.is_file() else {}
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
            "must_preserve_public_files": sp.get("must_preserve_public_files", []),
            "expected_fault_categories": sp.get("expected_fault_categories", []),
            "expected_fault_keys": sp.get("expected_fault_keys", []),
            "experimental_reference": sp.get("experimental_reference"),
            "_numerical_reference_waveform": num_ref_wave,
            "reference_case_sha256": {
                k: scorer.normalize_text_sha256(v)
                for k, v in sp["reference_case"].items()
                if not k.startswith("postProcessing/")
            },
            # Store canonical reference case on research side only for self-verification & offline audit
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
            "model_requests_max": sp["model_requests_max"],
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

    ready_doc = {
        "benchmark_id": "chapter3-blast-multitier-benchmark-v1",
        "created_on": "2026-11-25",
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
        "tasks": ready_tasks,
    }
    (ROOT / "READY.json").write_text(json.dumps(ready_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return ready_doc


def _extract_public_physics_summary(ref_case: dict[str, bytes], p_amb: float, end_t: float, probes: list[tuple[float, float, float]]) -> dict[str, Any]:
    """Extract clean numerical conditions for conditions.json without giving away raw OpenFOAM files."""
    import re

    out: dict[str, Any] = {"ambient_pressure_pa": p_amb, "end_time_s": end_t, "probe_count": len(probes)}
    if "constant/phaseProperties" in ref_case:
        ptxt = ref_case["constant/phaseProperties"].decode("utf-8", errors="ignore")
        out["has_jwl_explosive"] = "JWL" in ptxt
        for key in ("gamma", "molWeight", "rho0", "A", "B", "R1", "R2", "omega", "E0", "e0", "vDet"):
            m = re.search(rf"\b{key}\s+([^\s;]+)\s*;", ptxt)
            if m:
                out[key] = m.group(1)
    if "system/setFieldsDict" in ref_case:
        stxt = ref_case["system/setFieldsDict"].decode("utf-8", errors="ignore")
        for key in ("centre", "radius", "box"):
            m = re.search(rf"\b{key}\s+([^;\n]+)", stxt)
            if m:
                out[f"setFields_{key}"] = m.group(1).strip()
        p_vals = re.findall(r"volScalarFieldValue\s+([A-Za-z0-9_.]+)\s+([^\s\n)]+)", stxt)
        out["setFields_values"] = [{"field": k, "value": v} for k, v in p_vals]
    if "system/blockMeshDict" in ref_case:
        btxt = ref_case["system/blockMeshDict"].decode("utf-8", errors="ignore")
        hexes = re.findall(r"hex\s*\([^)]+\)\s*\(([^)]+)\)", btxt)
        out["mesh_block_divisions"] = hexes
    if "system/decomposeParDict" in ref_case:
        dtxt = ref_case["system/decomposeParDict"].decode("utf-8", errors="ignore")
        m_n = re.search(r"numberOfSubdomains\s+(\d+)\s*;", dtxt)
        if m_n:
            out["mpi_subdomains"] = int(m_n.group(1))
    return out


if __name__ == "__main__":
    doc = build_all()
    print(json.dumps(doc["summary"], ensure_ascii=False, indent=2))
