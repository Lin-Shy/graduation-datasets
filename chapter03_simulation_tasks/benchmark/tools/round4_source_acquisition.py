"""Bounded legal primary-source requests with status/body/hash receipts.

No authentication, access-control bypass, or replacement of archived sources.
HTTP errors and empty/challenge bodies remain auditable acquisition outcomes.
"""
from pathlib import Path
from datetime import datetime,timezone
import json
import sys
import urllib.request
import urllib.error
from concurrent.futures import ThreadPoolExecutor
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256

REQUESTS=[
 ('A06','conference','https://oaktrust.library.tamu.edu/bitstreams/756be5bb-a470-4115-8ea7-0a3ed40a5b90/download'),
 ('A06','journal-openalex','https://api.openalex.org/works/https://doi.org/10.1016/j.jlp.2017.06.021'),
 ('A07','original-core','https://core.ac.uk/download/pdf/155787692.pdf'),
 ('A07','cranfield-search','https://dspace.lib.cranfield.ac.uk/server/api/discover/search/objects?query=Brittle&size=20'),
 ('A08','cordis-report','https://cordis.europa.eu/project/id/312718/reporting'),
 ('A08','pilot-brief','http://www.reconass.eu/Newsletters/RECONASS%20-%20The%20Pilot%20Test%20(brief_report).pdf'),
 ('A09','openalex','https://api.openalex.org/works/https://doi.org/10.1016/j.jobe.2021.103111'),
 ('A09','publisher','https://www.sciencedirect.com/science/article/pii/S2352710221009694'),
]


def acquire(entry,out):
    tid,label,url=entry
    row={'task_id':tid,'label':label,'url':url,'requested_utc':datetime.now(timezone.utc).isoformat(),
         'license':'Not established by retrieval; source attribution and redistribution review required.'}
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'BlastFoam-Benchmark-Research/1.0'})
        try:response=urllib.request.urlopen(req,timeout=35)
        except urllib.error.HTTPError as error:response=error
        with response:
            body=response.read(32*1024**2+1)
            if len(body)>32*1024**2:raise ValueError('response_exceeds_32MiB_budget')
            row.update(http_status=response.code,final_url=response.url,headers=dict(response.headers))
        path=out/(tid+'-'+label+'.body');path.write_bytes(body)
        row.update(body={'path':path.relative_to(ROOT).as_posix(),'sha256':sha256(path),'size_bytes':len(body)},
                   starts_with_pdf=body.startswith(b'%PDF-'))
        if label.endswith('openalex') and row['http_status']==200:
            data=json.loads(body)
            row['open_access_metadata']={k:data.get(k) for k in ('doi','title','open_access','best_oa_location','locations')}
        row['outcome']='retrieved_body_not_scientific_verification'
    except Exception as error:
        row.update(outcome='request_failed',error_type=type(error).__name__,error=str(error))
    row['finished_utc']=datetime.now(timezone.utc).isoformat()
    dump(out/(tid+'-'+label+'.receipt.json'),row)
    return row


def main():
    out=ROOT/'sources/round4'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out.mkdir(parents=True,exist_ok=False)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(lambda item:acquire(item,out),REQUESTS))
    dump(out/'index.json',{'requests':rows,'new_experimental_scoring_assets':0,
         'policy':'A returned body is not necessarily a paper. Preserve denied/empty responses; never fabricate source measurements.'})
    print([(r['task_id'],r['label'],r.get('http_status'),r.get('error'),r.get('starts_with_pdf')) for r in rows])
    print(out)


if __name__=='__main__':main()
