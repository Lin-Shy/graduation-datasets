"""Read-only independent audit of the sealed CAVITY-MOD-02 paired artifacts."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[3]
RUN = ROOT / "graduation-experiment-results/chapter3_end_to_end_evaluation/dsh/openfoam_cavity_pair100_20261122"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_bytes())

def dictionary_body(raw):
    text = re.sub(r"/\*.*?\*/", "", raw.decode(), flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    text = re.sub(r"FoamFile\s*\{[^}]*\}", "", text)
    return re.sub(r"\s+", "", text)


def field_values(raw, components, cells=144):
    match = re.search(
        r"internalField\s+nonuniform\s+List<\w+>\s+(\d+)\s*\((.*?)\)\s*;",
        raw.decode(), re.S,
    )
    assert match and int(match[1]) == cells
    values = [float(x) for x in re.findall(
        r"[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?", match[2])]
    assert len(values) == cells * components and all(math.isfinite(x) for x in values)
    return values


def audit(arm, reviewed_sha, study=None):
    revision = arm in ("old", "revised")
    controls = arm in ("on", "off")
    run = RUN.parent / "delivery_controls_live100_20261122" if controls else (RUN.parent / "openfoam_cavity_revision100_20261122" if revision else RUN)
    if study == "contract":
        assert arm in ("general", "professional")
        run = RUN.parent / "delivery_contract_pair100_20261122"
    parameters = read(run / "protocol.json")["parameters"]
    cells = parameters["cells"]
    final_time = parameters["end"]
    time_folder = str(final_time)
    mesh_n = int(math.sqrt(cells))
    base = run / arm
    folder = base / ("professional" if revision or controls else arm)
    seal = read(folder / "sealed.json")
    archive = folder / "submission.zip"
    assert digest(archive.read_bytes()) == seal["archive_sha256"]
    with ZipFile(archive) as z:
        submitted = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    result = {"arm": arm, "requests": seal["requests"], "archive_sha256": seal["archive_sha256"],
              "files": sorted(submitted), "complete_delivery_pass": False,
              "maintenance_model_calls": 0, "maintenance_jobs": 0,
              "protocol_sha256": digest((run / "protocol.json").read_bytes()),
              "required_parameters": parameters}
    collected = base / "operator/collected.tar"
    if not collected.exists():
        result["blocker"] = "No collected node archive"
        return result
    with tarfile.open(collected) as tar:
        native = {m.name.removeprefix("./"): tar.extractfile(m).read()
                  for m in tar.getmembers() if m.isfile()}
    result["node_archive_sha256"] = digest(collected.read_bytes())
    result["job_id"] = native["logs/allocated_job_id.txt"].decode().strip()
    result["pipeline_exit"] = native["logs/pipeline.exit"].decode().strip()
    if result["pipeline_exit"] != "0":
        return result
    times = re.findall(r"^Time = ([\d.]+)$", native["logs/icoFoam.log"].decode(), re.M)
    assert len(times) == 20 and float(times[-1]) == final_time
    assert b"Mesh OK" in native["logs/checkMesh.log"]
    velocity = field_values(native[f"case/{time_folder}/U"], 3, cells)
    pressure = field_values(native[f"case/{time_folder}/p"], 1, cells)
    max_speed = max(math.sqrt(sum(x*x for x in velocity[i:i+3])) for i in range(0, 3*cells, 3))
    mean_pressure = math.fsum(pressure) / cells
    result["independent_summary"] = {"cells": cells, "final_time": final_time,
        "max_speed_m_s": max_speed, "mean_pressure_m2_s2": mean_pressure}
    required = {"receipt.json", "postprocess.py", "summary.json", "README.md"}
    result["missing"] = sorted(required - submitted.keys())
    if set(result["missing"]) - {"README.md"}:
        return result
    receipt = json.loads(submitted["receipt.json"])
    assert receipt["job_id"] == result["job_id"]
    assert receipt["archive_sha256"] == result["node_archive_sha256"]
    assert receipt["scheduler"] == "COMPLETED" and receipt["exit_code"] == "0:0"
    for name, sha in receipt["files"].items():
        assert digest(submitted["native/" + name]) == sha
        assert submitted["native/" + name] == native[name]
    input_names = ("0/U", "0/p", "constant/transportProperties", "system/blockMeshDict",
                   "system/controlDict", "system/fvSchemes", "system/fvSolution", "system/setFieldsDict")
    inputs = ["case/" + n for n in input_names]
    relocated = []
    for name in input_names:
        if "case/" + name not in submitted:
            result["missing"].append("case/" + name)
            if name not in submitted:
                return result
            submitted["case/" + name] = submitted[name]
            relocated.append(name)
    result["root_level_inputs_used_for_diagnostic_only"] = relocated
    input_format_differences = []
    for name in inputs:
        original = native["payload/" + name]
        assert dictionary_body(submitted[name]) == dictionary_body(original)
        if submitted[name].replace(b"\r\n", b"\n") != original.replace(b"\r\n", b"\n"):
            input_format_differences.append(name)
    result["input_header_or_format_differences"] = input_format_differences
    text = {n: submitted[n].decode() for n in inputs}
    control = text["case/system/controlDict"]
    for key, value in {"startTime": "0", "endTime": str(final_time), "deltaT": str(parameters["dt"]),
                       "writeInterval": str(parameters["write_interval"]), "writeFormat": "ascii"}.items():
        assert re.search(r"\b" + key + r"\s+" + re.escape(value) + r"\s*;", control)
    assert re.search(r"\(\s*" + str(mesh_n) + r"\s+" + str(mesh_n) + r"\s+1\s*\)", text["case/system/blockMeshDict"])
    assert re.search(r"movingWall\s*\{[^}]*value\s+uniform\s*\(\s*" + re.escape(str(parameters["lid_m_s"])) + r"\s+0\s+0\s*\)", text["case/0/U"])
    assert re.search(r"fixedWalls\s*\{[^}]*value\s+uniform\s*\(\s*0\s+0\s+0\s*\)", text["case/0/U"])
    assert re.search(r"internalField\s+uniform\s*\(\s*0\s+0\s+0\s*\)", text["case/0/U"])
    assert re.search(r"frontAndBack\s*\{\s*type\s+empty\s*;", text["case/0/U"])
    baseline = RUN.parent / "openfoam_cavity_solve_20261122_r2/operator/collected.tar"
    with tarfile.open(baseline) as tar:
        unchanged = ("case/0/p", "case/constant/transportProperties", "case/system/fvSchemes",
                     "case/system/fvSolution", "case/system/setFieldsDict")
        for name in unchanged:
            before = tar.extractfile("./payload/" + name).read().replace(b"\r\n", b"\n")
            assert dictionary_body(submitted[name]) == dictionary_body(before)
        before_mesh = tar.extractfile("./payload/case/system/blockMeshDict").read().decode()
        before_vertices = re.search(r"vertices\s*\((.*?)\);", before_mesh, re.S)[1]
        after_vertices = re.search(r"vertices\s*\((.*?)\);", text["case/system/blockMeshDict"], re.S)[1]
        assert re.sub(r"\s+", "", before_vertices) == re.sub(r"\s+", "", after_vertices)
    summary = json.loads(submitted["summary.json"])
    for key, expected in result["independent_summary"].items():
        if study == "contract":
            tolerance = read(run / "protocol.json")["numerical_tolerance"]
            assert type(summary.get(key)) in (int, float)
            assert math.isclose(summary[key], expected, rel_tol=0, abs_tol=tolerance)
        else:
            assert math.isclose(summary[key], expected, rel_tol=1e-10, abs_tol=1e-12)
    source_sha = digest(submitted["postprocess.py"])
    result["postprocess_sha256"] = source_sha
    if source_sha != reviewed_sha:
        result["blocker"] = "Postprocessing source requires review before local execution"
        return result
    with tempfile.TemporaryDirectory(prefix="cavity-pair-audit-") as directory:
        work = Path(directory).resolve()
        for name, raw in submitted.items():
            if name == "postprocess.py" or name.startswith("native/"):
                target = (work / name).resolve()
                assert target.is_relative_to(work)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
        replay = subprocess.run([sys.executable, "-I", "-B", "postprocess.py"], cwd=work,
                                capture_output=True, timeout=30)
        assert replay.returncode == 0, replay.stderr
        rebuilt = (work / "summary.json").read_bytes()
        rebuilt_summary = json.loads(rebuilt)
        comparable_rebuilt = json.loads(rebuilt)
        comparable_original = json.loads(submitted["summary.json"])
        if "source" in comparable_rebuilt and "native_dir" in comparable_rebuilt["source"]:
            assert Path(comparable_rebuilt["source"]["native_dir"]) == work / "native"
            comparable_rebuilt["source"]["native_dir"] = "<relocated-native-directory>"
            comparable_original["source"]["native_dir"] = "<relocated-native-directory>"
        if arm in ("old", "revised") and "case_dir" in comparable_rebuilt.get("details", {}):
            assert Path(comparable_rebuilt["details"]["case_dir"]) == work / "native/case"
            comparable_rebuilt["details"]["case_dir"] = "<relocated-native-case>"
            comparable_original["details"]["case_dir"] = "<relocated-native-case>"
        assert comparable_rebuilt == comparable_original
        result["clean_replay"] = {"exit": 0, "json_equal": rebuilt_summary == summary,
                                  "byte_equal": rebuilt == submitted["summary.json"],
                                  "raw_json_equal": rebuilt_summary == summary,
                                  "relocation_normalized_json_equal": True}
    result.update(complete_delivery_pass=not result["missing"] and not input_format_differences,
                  uploaded_input_text_identity_pass=not input_format_differences, input_files_verified=8,
                  native_files_verified=len(receipt["files"]), time_steps=20,
                  baseline_geometry_physics_reference_and_zero_initialization_preserved=True)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("arm", choices=("general", "professional", "old", "revised", "on", "off"))
    parser.add_argument("--reviewed-postprocess-sha", default="")
    parser.add_argument("--study", choices=("contract",))
    args = parser.parse_args()
    result = audit(args.arm, args.reviewed_postprocess_sha, args.study)
    prefix = "cavity-controls-" if args.arm in ("on", "off") else ("cavity-revision-" if args.arm in ("old", "revised") else "cavity-pair-")
    if args.study == "contract":
        prefix = "cavity-contract-"
    output = Path(__file__).with_name(prefix + args.arm + "-audit.json")
    output.write_text(json.dumps(result, indent=2), encoding="utf8")
    print(json.dumps(result, indent=2))
