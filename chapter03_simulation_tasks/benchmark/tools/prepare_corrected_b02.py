"""Use byte-identical v2 B02-2; the v1 source-radius prototype is ineligible."""
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'references/construction/20261022-corrected';out.mkdir(exist_ok=True)
source=ROOT/'references/construction/20261022-v2'
if not (out/'B02-2').exists():
    shutil.copytree(source/'B02-2',out/'B02-2')
    shutil.copyfile(source/'B02-2-build.json',out/'B02-2-build.json')
for name in ('run_reference.py','dispatch_reference.py'):shutil.copyfile(ROOT/'tools'/name,out/name)
print(out)
