"""Append an explicit correction; retain original operational receipt bytes."""
from pathlib import Path
import hashlib
import json
base=Path('/home/agent/principia/benchmark-build/continuation-20261022-checks')
original=base/'A01-fine-cancelled.json'
result={'corrects':original.name,'original_sha256':hashlib.sha256(original.read_bytes()).hexdigest(),
    'correction':'Original reason reused a B01-specific sentence. A01 target is1.5e-3s, not5e-4s; its replacement retains the same Cartesian multi-block grid, not the B01 one-block rewrite.',
    'actual_cancellation_reason':'Replace centre-selected source by volume-conservative source for unconfounded spatial-sensitivity comparison; preserve all original results. Cancelled original is not complete Gold.',
    'verified_target_time_s':json.loads((base/'A01-fine-build.json').read_text())['end_time_s']}
(base/'A01-fine-cancelled-correction.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
