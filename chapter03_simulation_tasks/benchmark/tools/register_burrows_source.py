"""Register a related primary paper without replacing the unresolved Brittle task."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import load,dump,sha256
paths=['sources/downloaded/burrows-2021-cityscape.pdf','sources/downloaded/burrows-2021-cityscape.txt',
    'sources/downloaded/burrows-2021-figure1.png','sources/downloaded/burrows-publisher-20261022.html']
files=[{'path':p,'sha256':sha256(ROOT/p),'size_bytes':(ROOT/p).stat().st_size} for p in paths]
if not (ROOT/paths[0]).read_bytes().startswith(b'%PDF'):raise ValueError('not_pdf')
proof={'doi':'10.2495/CMEM-V9-N4-365-380','primary_files':files,
    'paper_pdf_pages':16,'publisher_url':'https://www.iieta.org/node/14069',
    'pdf_download_url':'https://www.iieta.org/download/file/fid/94790',
    'pdf_retrieval_method':'PowerShell Invoke-WebRequest; PDF magic and pdftotext verified; publisher HTML receipt retained',
    'selected_condition':None,'task_semantic_change_adopted':False,'brittle_original_obtained':False,
    'page_evidence':{'PDF2/printed366':'Figure1: twelve numbered footprints/heights and11 gauges; no exact coordinate table transcribed',
        'PDF3/printed367':{'scale_denominator':50,'PE4_mass_kg':.069,'TNT_equivalent_including_detonator_kg':.0896,
            'charge_centre_height_m':.04,'steel_plate_m':[.004,.2,.2]},
        'PDF4/printed368':'Structural failure limits rigid-model experiment comparisons; published phase detection uses simulation-dependent cutoff, not adopted',
        'references8-10':'Brittle2004 and Smith/Rose/Brittle2005 are earlier work. CORD8175026 belongs to this later study, not identified as Brittle original data.'},
    'data_DOI':'10.17862/cranfield.rd.8175026','raw_data_acquired':False,
    'raw_access_evidence':['sources/downloaded/cranfield-datacite-20261022.receipt.json',
        'sources/downloaded/cranfield-cord-20261022.receipt.json'],
    'limitations':['Original Brittle identity/degree and geometry remain unconfirmed by an original record.',
        'No coordinate digitalisation, pressure digitalisation, EOS, original data or matching blastFoam case is claimed.',
        'A07 is unchanged and blocked; a different experiment cannot silently become its reference.']}
destination=ROOT/'references/experiments/burrows-2021/primary_source_verification.json';dump(destination,proof)
registry=load(ROOT/'sources/registry.yaml');sid='burrows-2021'
source={'source_id':sid,'title':'Partial Validation of CFD Blast Simulation in a Cityscape Environment Featuring Structural Failure',
    'authors_year':'Stephanie Jeanne Burrows; Shaun Anthony Forth; Robert Philip Sheldon,2021',
    'doi':proof['doi'],'url':proof['publisher_url'],'source_kind':'paper','license':'CC-BY-4.0 (publisher page declaration)',
    'can_redistribute':True,'verification_status':'related_primary_fulltext_verified_not_original_task_source',
    'access_verified':True,'verified_at':'2026-10-22','available_form':'primary_paper_figures_not_raw_data',
    'task_ids':['A07'],'retrieved_files':files+[{'path':destination.relative_to(ROOT).as_posix(),
        'sha256':sha256(destination),'size_bytes':destination.stat().st_size}],
    'access_attempts':[load(ROOT/'sources/downloaded/burrows-publisher-20261022.receipt.json')],
    'limitations':proof['limitations'],
    'data_comparison_admitted':False,'task_semantic_change_adopted':False}
registry['sources']=[s for s in registry['sources'] if s['source_id']!=sid]+[source]
dump(ROOT/'sources/registry.yaml',registry);print('registered related primary paper; A07 remains blocked')
