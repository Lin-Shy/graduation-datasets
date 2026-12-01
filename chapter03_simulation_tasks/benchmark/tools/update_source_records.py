"""Append continuation evidence; preserve previous access attempts and raw bytes."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256

registry=load(ROOT/'sources/registry.yaml');byid={s['source_id']:s for s in registry['sources']}
mapping={'gajewski':'gajewski','gavart':'gavart','johansson':'johansson','fouchier':'fouchier',
         'cranfield':'brittle','reconass':'reconass'}
for receipt in sorted((ROOT/'sources/downloaded').glob('*20261022.receipt.json')):
    r=load(receipt);sid=next((v for k,v in mapping.items() if r['source_id'].startswith(k)),None)
    if not sid:continue
    s=byid[sid]
    if r.get('path'):
        p=ROOT/r['path']
        data=p.read_bytes()
        r['challenge_page']=bool(not data or b'Client Challenge' in data or b'JavaScript' in data and len(data)<5000)
        r['content_verified_as_pdf']=data.startswith(b'%PDF')
        if r['path'] not in {x['path'] for x in s['retrieved_files']}:
            s['retrieved_files'].append({'path':r['path'],'sha256':sha256(p),'size_bytes':p.stat().st_size})
    if not any(x.get('source_id')==r['source_id'] for x in s['access_attempts']):s['access_attempts'].append(r)


def addfile(sid,relative):
    p=ROOT/relative
    if p.exists():
        s=byid[sid];s['retrieved_files']=[r for r in s['retrieved_files'] if r['path']!=relative]
        s['retrieved_files'].append({'path':relative,'sha256':sha256(p),'size_bytes':p.stat().st_size})


addfile('johansson','sources/downloaded/johansson-pdf-20261022.pdf')
addfile('johansson','sources/downloaded/johansson-pdf-20261022.txt')
addfile('johansson','references/experiments/johansson-2007/location4_table2.csv')
addfile('gajewski','references/experiments/gajewski-2020/published_table2.csv')
addfile('mendeley','references/experiments/mendeley-zv7y78twd9-v2/trigger_and_baseline_audit.json')
addfile('mendeley','references/experiments/mendeley-zv7y78twd9-v2/processed_si_v2/lineage.json')
addfile('fouchier','sources/downloaded/fouchier-conference-web-verification.json')
for relative in ('sources/downloaded/beyer-archive-metadata.json','sources/downloaded/beyer-1986-ADP005331.pdf',
                 'sources/downloaded/beyer-1986-ADP005331.txt','references/experiments/beyer-1986/table5_test4_no_canopy.csv',
                 'references/experiments/beyer-1986/primary_source_verification.json'):
    addfile('beyer',relative)
byid['beyer'].update(authors_year='Mary E. Beyer,1986',available_form='primary_component_paper_and_transcribed_table',
    verification_status='primary_scan_setup_table_verified_scientific_review_pending',
    primary_recovery={'url':'https://archive.org/download/DTIC_ADP005331/DTIC_ADP005331.pdf',
        'component_accession':'ADP005331','compilation_accession':'ADA181274','printed_pages':'767-797',
        'selected_condition':'Test4/8lbC4/no canopy','data_comparison_admitted':False})
for relative in ('sources/downloaded/joachim-archive-metadata.json','sources/downloaded/joachim-1999-ADA367244.pdf',
                 'sources/downloaded/joachim-1999-ADA367244.txt','references/experiments/joachim-1999/tables3-5_0.11kg.csv',
                 'references/experiments/joachim-1999/primary_source_verification.json'):
    addfile('joachim',relative)
byid['joachim'].update(authors_year='Charles E. Joachim, Gordon W. McMahon, Christo V. Lunderman, Sharon B. Garner,1999',
    available_form='primary_report_and_transcribed_tables',verification_status='primary_scan_identity_geometry_pressure_types_verified_review_pending',
    report_number='SL-99-5',primary_recovery={'url':'https://archive.org/download/DTIC_ADA367244/DTIC_ADA367244.pdf',
        'collection':'DTIC/usgovernmentmirrors','source_is_original_report':True,
        'data_comparison_admitted':False,'notes':'Original DTIC403 attempts retained; total/static and long-window mismatch prevent current experiment scoring.'})
byid['fouchier']['continuation_verification']={
    'date':'2026-10-22','conference_primary_fulltext_web_verified':True,
    'local_pdf_downloaded':False,'download_status':403,
    'selected_candidate':'configuration4-PartB/RP83; journal-version equivalence and PETN mass remain unresolved'}
byid['johansson']['continuation_download']={
    'date':'2026-10-22','method':'PowerShell Invoke-WebRequest using Windows trust store',
    'url':'https://www.msb.se/siteassets/dokument/amnesomraden/krisberedskap-och-civilt-forsvar/befolkningsskydd/skyddsrum/vetenskapliga-artiklar/explosion-at-an-intersection-in-an-urban-environment.pdf',
    'status':200,'pdf_magic_verified':True,'size_bytes':(ROOT/'sources/downloaded/johansson-pdf-20261022.pdf').stat().st_size}
byid['gavart']['additional_access_attempt']={
    'date':'2026-10-22','url':'https://theses.univ-orleans.fr/public/2023ORLE1104_va.pdf',
    'result':'Institution maintenance/error response; not a locally obtained thesis PDF'}
byid['johansson'].update(available_form='full_paper_and_published_table',verification_status='primary_pdf_geometry_tables_verified_review_pending',
    experiment_geometry={'boxes':4,'cube_side_m':2.3,'gap_m':2.3,'scale':'1:5'},
    condition_ids=['0.4kg-location4-height0.2m'],sensor_coordinates='assets/A05/geometry_and_sensors.json')
byid['gajewski'].update(available_form='published_table_transcribed',verification_status='publisher_table_transcribed_source_dimensions_unresolved',
    condition_ids=['day1-200g-B1-trials1-3'],extract_method='manual published table transcription; not raw waves')
byid['self-designed'].update(available_form='versioned_case_inputs',verification_status='author_design_inputs_recorded_scientific_validation_pending',
    task_ids=[t['id'] for t in __import__('evaluator.task_loader',fromlist=['tasks']).tasks() if 'self-designed' in t['source_refs']])
commit='e12c418f42d5bdbb8ed7d827f2c820a0a4448dcb'
hist='parent_cases/historical/'+commit
if 'blastfoam-historical' not in byid:
    s={'source_id':'blastfoam-historical','title':'Historical official blastWall and expValidation inputs',
       'url':'https://github.com/synthetik-technologies/blastfoam/tree/'+commit+'/validation',
       'source_kind':'repository','license':'GPL-3.0','can_redistribute':True,
       'verification_status':'git_commit_and_bytes_verified_not_current_tutorials',
       'available_form':'historical_case_inputs','source_commit':commit,
       'task_ids':['B04-1','B04-2','B07-1','B07-2','B10-1','B10-2'],
       'limitations':['Not present at locked solver6.2.0. Legacy EOS schemas require documented migration.',
          'README citations are not independent verification of experimental scaling or pressure definitions.'],
       'retrieved_files':[],'access_attempts':[]}
    registry['sources'].append(s);byid[s['source_id']]=s
for p in (ROOT/hist).rglob('*'):
    if p.is_file():addfile('blastfoam-historical',p.relative_to(ROOT).as_posix())
dump(ROOT/'sources/registry.yaml',registry)
print('registered',len(registry['sources']),'sources; original raw files unchanged')
