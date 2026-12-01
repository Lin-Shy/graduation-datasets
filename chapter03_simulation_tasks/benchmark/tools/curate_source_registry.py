"""Curated provenance registry from actual receipts; HTTP 200 is not verification."""
from __future__ import annotations
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,load,sha256,tasks

RECORDS=[
 ('blastfoam','blastFoam 6.2.0','https://github.com/synthetik-technologies/blastfoam','repository','GPL-3.0-or-later','simulation_example','verified','blastfoam-commit','blastfoam-tree','blastfoam-license'),
 ('foambench','CFDLLMBench / FoamBench','https://github.com/NLR-Theseus/cfdllmbench','benchmark','BSD-3-Clause','benchmark_definitions','verified','foam-commit','foam-tree','foam-readme','foam-basic','foam-advanced','foam-scores','foam-nmse','foam-execution','foam-guide'),
 ('agentbench','AgentBench (THUDM)','https://github.com/THUDM/AgentBench','benchmark','Apache-2.0','split_documentation','verified','agentbench-commit','agentbench-readme'),
 ('mendeley','Pressure measurements from internal/confined blast loading using C-4 charges','https://data.mendeley.com/datasets/zv7y78twd9/2','dataset','CC-BY-4.0','raw_timeseries','verified','mendeley'),
 ('kristoffersen','Semi-confined blast loading: experiments and simulations of internal detonations','https://doi.org/10.1007/s00193-024-01161-w','paper','CC-BY-4.0','numeric_table_and_figures','verified','kristoffersen'),
 ('gavart','A two-scale approach to widen a predictive blast propagation model around a hemicylindrical obstacle','https://doi.org/10.1007/s00193-023-01135-4','paper','CC-BY-4.0 (publisher page; PDF not archived)','figure_only','page_verified_fulltext_archive_pending','gavart'),
 ('gajewski','Experimental study of blast loading behind a building corner','https://doi.org/10.1007/s00193-020-00936-1','paper','CC-BY-4.0 (publisher page; PDF not archived)','numeric_table_and_figures','page_verified_fulltext_archive_pending','gajewski'),
 ('fouchier','Experimental investigation of blast wave propagation in an urban environment','https://doi.org/10.1016/j.jlp.2017.06.021','paper','unverified','unverified','metadata_only','fouchier-crossref','fouchier-correct'),
 ('johansson','Explosion at an intersection in an Urban Environment – Experiments and analyses','https://research.chalmers.se/publication/203342','paper','unverified','description_only','metadata_only','johansson'),
 ('brittle','Blast Propagation in a Geometrically Complex Urban Environment (candidate title; identity unresolved)','https://core.ac.uk/download/pdf/155787692.pdf','thesis','unverified','unavailable','unverified','brittle','cityscape'),
 ('reconass','Simulation of the RECONASS 400kg TNT NEQ Explosive Test','https://www.blastfoam.org/examples/reconass-explosive-test.md/','simulation_demonstration','unverified','description_only','page_verified_data_missing','reconass'),
 ('xiao','Investigations of blast loads on a two-storeyed building with a gable roof: Full-scale experiments and numerical study','https://doi.org/10.1016/j.jobe.2021.103111','paper','unverified','unverified','metadata_only','xiao-crossref'),
 ('beyer','Blast Loads Behind Vertical Walls','https://ntrl.ntis.gov/NTRL/dashboard/searchResults/titleDetail/ADP005331.xhtml','report','unverified','description_only','metadata_only','beyer'),
 ('joachim','Airblast Effects Research: Small-Scale Experiments and Calculations','https://apps.dtic.mil/sti/pdfs/ADA367244.pdf','report','unverified','unavailable','unverified','joachim'),
 ('erdc','ERDC Small-Scale High-Explosive Airblast Experiments','https://www.blastfoam.org/examples/erdc-internal-blast-test/','simulation_demonstration','unverified','description_only','page_verified_data_missing','erdc'),
 ('self-designed','Benchmark-owned numerical scenarios, no experimental claim','local:self-designed','design','project-owned','unavailable','pending_design_validation'),
 ('foam-agent','Foam-Agent official repository (related split check only)','https://github.com/csml-rpi/Foam-Agent','repository','MIT','description_only','readme_verified_commit_rate_limited','foam-agent-readme','foam-agent-commit'),
]


def main():
    records=[];items=tasks(ROOT);downloaded=ROOT/'sources/downloaded'
    for sid,title,url,kind,license,form,status,*receipts in RECORDS:
        files=[];attempts=[]
        for name in receipts:
            path=downloaded/(name+'.receipt.json')
            if not path.exists():continue
            receipt=load(path);attempts.append(receipt)
            if receipt.get('path'):
                content=ROOT/receipt['path']
                files.append({k:receipt[k] for k in ('path','sha256','size_bytes')})
                if 'html' in receipt.get('content_type',''):
                    body=content.read_text(encoding='utf8',errors='replace')
                    receipt['challenge_page']=any(x in body for x in ('Client Challenge','Verifying your browser'))
        if sid=='mendeley':files+=load(ROOT/'references/experiments/mendeley-zv7y78twd9-v2/download_manifest.json')
        if sid=='kristoffersen':
            file=ROOT/'references/experiments/mendeley-zv7y78twd9-v2/raw/Kristoffersen et al - 2024 SW - Semi-confined blast loading.pdf'
            files.append({'path':file.relative_to(ROOT).as_posix(),'sha256':sha256(file),'size_bytes':file.stat().st_size})
        record={'source_id':sid,'title':title,'url':url,'source_kind':kind,'license':license,
           'can_redistribute':True if sid in {'blastfoam','foambench','agentbench','mendeley','kristoffersen','self-designed'} else None,
           'verification_status':status,'access_verified':status not in {'unverified','pending_design_validation'},'verified_at':'2026-10-21' if status!='unverified' else None,
           'retrieved_files':files,'access_attempts':attempts,'available_form':form,
           'task_ids':[t['id'] for t in items if sid in t['source_refs'] or sid=='kristoffersen' and t['id']=='A03'],
           'authors_year':{'blastfoam':'blastFoam developers, 2019–2023','foambench':'Nithin Somasekharan et al., 2025 v1 / 2026 publication',
                'agentbench':'Xiao Liu et al., 2023 / ICLR2024','gavart':'R. Gavart, S. Trélat, M.-O. Sturtzer, N. Chaumeix, 2023',
                'gajewski':'T. Gajewski, P. W. Sielicki, 2020','johansson':'Morgan Johansson, Ola Pramm Larsen, L. Laine, 2007',
                'beyer':'M. E. Beyer, 1986','joachim':'C. E. Joachim et al., 1999 (identity not independently verified)',
                'brittle':'M. A. Brittle, 2004 (identity unresolved)','reconass':'Synthetik Applied Technologies, 2019',
                'erdc':'Synthetik Applied Technologies, 2019','self-designed':'Benchmark construction, 2026; not yet validated',
                'foam-agent':'Ling Yue et al., 2025 / current repository update'}.get(sid),
           'doi':None,'version':None,'source_commit':None,
           'experiment_geometry':None,'condition_ids':[],'units':None,'sensor_coordinates':None,'pressure_definition':None,
           'sampling_hz':None,'time_zero_definition':None,'window':None,'extract_method':'not_extracted',
           'limitations':['source availability does not establish a runnable case, condition match, validated Gold or ready task'],
           'license_notes':'Unverified redistribution permission: external reference only; archive metadata/access receipts, no implied data license.' if 'unverified' in license else 'Retain original attribution and applicable license; no downloaded scripts executed.',
           'applicability':'Gold required for every task; experimental metrics require independently frozen conditions and mapping.'}
        if sid=='blastfoam':record.update(source_commit=load(downloaded/'blastfoam-commit.json')['sha'],version='6.2.0')
        if sid=='foambench':record.update(source_commit=load(downloaded/'foam-commit.json')['sha'],version='current V2; local paper is 2025 v1')
        if sid=='agentbench':record.update(source_commit=load(downloaded/'agentbench-commit.json')['sha'],version='current FC repository with original v0.2 description')
        if sid in {'mendeley','kristoffersen'}:
            record.update(doi='10.17632/zv7y78twd9.2' if sid=='mendeley' else '10.1007/s00193-024-01161-w',
                          version=2 if sid=='mendeley' else '2024',authors_year='Kristoffersen & Hauge (dataset, 2024); Kristoffersen et al. (article, 2024)',
                          condition_ids=['Di200mm/series1/20g-repeatability'],units={'raw':'s, Bar','processed':'s, Pa recorded pressure'},
                          sensor_coordinates='references/experiments/mendeley-zv7y78twd9-v2/mapping.yaml (candidate)',
                          sampling_hz=500000,extract_method='raw columns Pi02,Pi03,Pi04; Bar -> Pa; no baseline/time fitting')
        if sid in {'gavart','gajewski'}:
            record['doi']='10.1007/s00193-023-01135-4' if sid=='gavart' else '10.1007/s00193-020-00936-1'
            record['limitations']+=['Publisher full text opened via web tool; local HTTP download returned client challenge, not full text. No raw experimental waveform acquired.']
        if sid=='beyer':record['limitations']+=['ADP005331 is the individual 31-page contribution; AD-A181274 is proceedings volume 1, pp.767–797. NTRL primary page read via web; automated download403.']
        if sid=='brittle':record['limitations']+=['CORE403; conflicting secondhand masters/PhD claims remain unresolved. Do not assert exact thesis identity or real-road reconstruction.']
        if sid=='fouchier':record['doi']='10.1016/j.jlp.2017.06.021'
        if sid=='xiao':record['doi']='10.1016/j.jobe.2021.103111'
        if sid in {'fouchier','xiao'}:
            meta=load(downloaded/('fouchier-crossref.json' if sid=='fouchier' else 'xiao-crossref.json'))['message']
            record['authors_year']=', '.join(a.get('given','')+' '+a['family'] for a in meta['author'])+'; '+str(meta['published']['date-parts'][0][0])
        if sid=='foam-agent':record['limitations']+=['README only examined for split policy; repository commit API returned rate limit403, no pinned commit claim.']
        records.append(record)
    dump(ROOT/'sources/registry.yaml',{'version':'1.0.0','sources':records})
    # Verify snapshot bytes against Git blob IDs at the pinned upstream commit.
    tree={x['path']:x['sha'] for x in load(downloaded/'blastfoam-tree.json')['tree'] if x['type']=='blob'}
    checks=[]
    for path in sorted((ROOT/'parent_cases/snapshots').rglob('*')):
        if not path.is_file():continue
        data=path.read_bytes();relative=path.relative_to(ROOT/'parent_cases/snapshots').as_posix()
        blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        checks.append({'path':path.relative_to(ROOT).as_posix(),'git_blob_sha1':blob,'expected_git_blob_sha1':tree.get('tutorials/blastFoam/'+relative),'matches':blob==tree.get('tutorials/blastFoam/'+relative)})
    dump(ROOT/'parent_cases/upstream_verification.json',{'source_commit':load(downloaded/'blastfoam-commit.json')['sha'],'files':checks,'all_match':all(r['matches'] for r in checks)})
    print(json.dumps({'sources':len(records),'upstream_snapshot_files':len(checks),'all_upstream_bytes_match':all(r['matches'] for r in checks)}))


if __name__=='__main__':main()
