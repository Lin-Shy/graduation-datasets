"""Deploy new immutable reference groups; refuse overwriting any existing group."""
from pathlib import Path
import json
import tarfile

base=Path('/home/agent/principia/benchmark-build')
plan=json.loads((base/'fixed-author-pool.json').read_text())
for group in dict.fromkeys(job['group'] for job in plan['jobs']):
    if not group.startswith('20261022-fixed-b') or '/' in group:raise SystemExit('invalid_group')
    target=base/('continuation-'+group)
    if target.exists():raise SystemExit('existing_group_refused: '+str(target))
    with tarfile.open(base/(group+'-input.tar.gz')) as archive:
        for member in archive.getmembers():
            path=Path(member.name)
            if path.is_absolute() or '..' in path.parts or not (member.isfile() or member.isdir()):
                raise SystemExit('unsafe_archive_member')
        target.mkdir()
        archive.extractall(target,filter='data')
    if not (target/'run_reference.py').is_file():raise SystemExit('missing_runner')
    print('deployed',group)
