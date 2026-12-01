"""Replay reviewed submission scripts locally using only the sealed inputs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from audit import DSH, ROUNDS


REVIEWED = {
    "01a7173bc7f965f29c43c83c5bce97e095b7bb229962e4da86edd2af8ca4a701",
    "32142601f63d53ac7d3a5a264aad1c1aba72cbe0b455c2b8f150ce130311e49d",
    "c28a67a2a80dd10f15a4805942c39352424c307ba5f78353cd28573992ae38a2",
    "96c062a0d3d755041280ac60e0f6b6b897d3c317fe1f5631396db3e035e76a2d",
    "82c75f4e9f4616fc48355c6e0eba04d12cab6feed04cad03f2e1e1b61cbcc726",
    "68e8a4ec0c68baff71872bcf242d366f9f4c5706cb35615585758aa9604be196",
    "8b3879eaf49e31e3aed07f66b7bdb26dabb79f27acb1347fb69ad9f38c4573d1",
    "85a0bc32c2a47f91287412d23b38fb064d1eab649aba46929039d87213d77f32",
    "304f0794b348ccef49a6219a5b06397ea6d5cd96274b5813906dac588cc25b24",
    "31502a56c2504b4326195993eff356688fe15ccdf67f8ce915c28edfd1477951",
    "cf38bc837a7fc3c51ef1aed16dc590d5efc6058e0206a2c3bb1deb243ac93baa",
}


def replay(path):
    result = {"run": path.parent.parent.name, "arm": path.parent.name}
    with TemporaryDirectory() as directory, ZipFile(path) as archive:
        work = Path(directory)
        for name in ("profile.csv", "receipt.json"):
            if name in archive.namelist():
                (work / name).write_bytes(archive.read(name))
        generator = "generate_case.py" if "generate_case.py" in archive.namelist() else "discretize.py"
        for script, output in ((generator, "case.json"), ("postprocess.py", "summary.json")):
            if script not in archive.namelist():
                result[script] = "absent"
                continue
            source = archive.read(script)
            if hashlib.sha256(source).hexdigest() not in REVIEWED:
                result[script] = "awaiting source review"
                continue
            (work / script).write_bytes(source)
            cmd = subprocess.run([sys.executable, "-I", "-B", script], cwd=work,
                                 capture_output=True, timeout=30)
            check = {"exit": cmd.returncode}
            if (work / output).is_file() and output in archive.namelist():
                actual = (work / output).read_bytes()
                expected = archive.read(output)
                check["byte_equal"] = actual == expected
                check["json_equal"] = json.loads(actual) == json.loads(expected)
            result[script] = check
    return result


if __name__ == "__main__":
    rows = [replay(seal.parent / "submission.zip") for run in ROUNDS
            for seal in sorted((DSH / run).glob("*/sealed.json"))]
    print(json.dumps(rows, indent=2))
