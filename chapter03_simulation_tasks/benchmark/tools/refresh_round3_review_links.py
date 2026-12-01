"""Rebind review indexes after final task metadata reconciliation.

Does not rerun calculations or regenerate scientific figures. Existing
diagnostics and their capture times remain intact; only integration links
to the current task progress snapshot and review manifest are refreshed.
"""
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluator.task_loader import load, dump, sha256


def main():
    folder = ROOT/'references/review/round3-numerical'
    path = folder/'task-scientific-status.json'
    status = load(path)
    progress = load(ROOT/'docs/construction_progress.json')
    byid = {r['task_id']: r for r in progress['tasks']}
    for row in status['tasks']:
        current = byid[row['task_id']]
        row['gold_generated'] = current['gold_generated']
        row['remaining_checks'] = current['blocked_reasons']
    status['progress_sha256'] = sha256(ROOT/'docs/construction_progress.json')
    status['integration_links_refreshed_utc'] = datetime.now(timezone.utc).isoformat()
    status['integration_note'] = 'Only task index links updated after final digitization metadata stabilization; scientific calculations and approvals unchanged.'
    dump(path, status)
    manifest_path = folder/'review-manifest.json'
    manifest = load(manifest_path)
    for item in manifest['files']:
        actual = ROOT/item['path']
        if actual == path:
            item['sha256'] = sha256(actual)
        elif not actual.is_file() or sha256(actual) != item['sha256']:
            raise ValueError('scientific_artifact_changed_outside_link_refresh:' + item['path'])
    manifest['integration_links_refreshed_utc'] = status['integration_links_refreshed_utc']
    dump(manifest_path, manifest)
    print({'task_index_count': len(status['tasks']), 'progress_binding_updated': True, 'new_scientific_calculations': 0})


if __name__ == '__main__':
    main()
