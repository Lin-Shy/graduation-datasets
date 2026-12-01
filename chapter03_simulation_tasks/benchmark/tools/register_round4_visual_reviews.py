"""Record the user's three scoped visual confirmations, without science approval.

Original extraction data/metadata remain immutable. Sidecars bind the event to
the original extraction hashes AND the round-three archived source registry.
"""
from pathlib import Path
from datetime import datetime, timezone
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from evaluator.task_loader import load, dump, sha256

ASSETS = {
    'gavart_IRSN027_figure16': ('A02', 'Figure16 IRSN 0.27m; five Pmax/Patm scalars, logarithmic ordinate'),
    'gajewski_day1_B1_trial2': ('A04', 'Figure3 upper right; day1/B1/trial2 local visible curve only'),
    'johansson_location4_FF02': ('A05', 'Figure6 lower right; location4/FF02 native experimental vector and displayed resampling'),
}


def register():
    archive = ROOT.parents[2]/'graduation-experiment-results/chapter3_end_to_end_evaluation/benchmark_build_v1_20261022_round3'
    manifest_path = archive/'final/benchmark-file-manifest.json'
    registry = load(manifest_path)
    # The extraction manifests are themselves unmodified round-three records.
    rows = []
    for asset, (tid, scope) in ASSETS.items():
        folder = ROOT/'references/experiments/round3-digitization'/asset
        extraction = load(folder/'extraction_provenance.json')
        bindings = [{'path':(folder/name).relative_to(ROOT).as_posix(), 'sha256':digest}
                    for name,digest in extraction['hashes'].items()
                    if name != 'digitization_quality.json']
        if any(not (ROOT/r['path']).is_file() or sha256(ROOT/r['path']) != r['sha256'] for r in bindings):
            raise ValueError('displayed_asset_version_match_unverified:'+asset)
        archived = {}
        if registry:
            archived = {r['path']:r['sha256'] for r in registry['files']}
        # A hash in the archived registry is independent version continuity evidence.
        version_match = bool(archived) and all(archived.get(r['path']) == r['sha256'] for r in bindings)
        path = folder/'visual_review_user_confirmation.json'
        record = {'asset_id':asset, 'task_id':tid,
            'status':'visual_review_user_confirmed' if version_match else 'user_confirmation_received_version_match_pending',
            'event':'用户在对话中确认视觉审核通过；授权任务书第3节转述该事件。',
            'event_time_utc':None, 'event_date_precision':'Exact original conversation time unavailable; no backdating.',
            'recorded_utc':datetime.now(timezone.utc).isoformat(),
            'authority':{'document':'../../../Codex_Chapter03_BlastFoam_Benchmark_Continuation_Round4.md',
                         'sha256':sha256(ROOT.parents[2]/'Codex_Chapter03_BlastFoam_Benchmark_Continuation_Round4.md'), 'section':'3'},
            'scope':scope, 'reviewer_name':None, 'signature':None,
            'version_match':{'status':'verified_against_round3_archive' if version_match else 'pending',
                'extraction_manifest':{'path':(folder/'extraction_provenance.json').relative_to(ROOT).as_posix(),
                                       'sha256':sha256(folder/'extraction_provenance.json')},
                'archive_manifest_path':str(manifest_path),
                'archive_manifest_sha256':sha256(manifest_path)},
            'files':bindings, 'scientific_approval':False, 'formal_scoring_eligible':False,
            'remaining_reviews':['physical condition and sensor mapping','pressure and time definitions',
                                 'extraction uncertainty acceptance','numerical Gold and thresholds'],
            'does_not_cover':['A05 location1','A05 location2','A05 location3','independent repeat digitization','scientific signoff']}
        if path.is_file():
            prior = load(path)
            if prior['files'] != bindings:
                raise ValueError('existing_visual_confirmation_requires_new_version')
            if prior['status'] == record['status']:
                record = prior
            else:
                dump(ROOT/'references/review/round4'/('prior-visual-'+asset+'.json'), prior)
                dump(path, record)
        else:
            dump(path, record)
        rows.append({'task_id':tid, 'asset_id':asset, 'status':record['status'],
                     'evidence':{'path':path.relative_to(ROOT).as_posix(),'sha256':sha256(path)}})
    dump(ROOT/'references/review/round4/visual-review-index.json', {'assets':rows,
         'confirmed_asset_count':sum(r['status']=='visual_review_user_confirmed' for r in rows),
         'scientific_approvals':0, 'formal_scoreable_assets':0})
    print(rows)


if __name__ == '__main__':
    register()
