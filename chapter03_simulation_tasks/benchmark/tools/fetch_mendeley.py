"""Retrieve selected A03 repeatability series; verify publisher SHA256.

Only data and the accompanying paper/sketch are downloaded, no code execution.
Requires network access. Uses the public dataset API, no credentials.
"""
from __future__ import annotations
import concurrent.futures
import hashlib
import json
from pathlib import Path
import urllib.request
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[1]
BASE='https://data.mendeley.com'
FOLDER='ed1e82fb-8cdd-4db3-92e3-c6ac7ff098a4'


def get(url):
    request=urllib.request.Request(url,headers={'Accept':'application/vnd.mendeley-public-dataset.1+json','User-Agent':'BlastFoam-Benchmark/1.0'})
    with urllib.request.urlopen(request,timeout=45) as response:return response.read()


def main():
    directory=ROOT/'references/experiments/mendeley-zv7y78twd9-v2'
    raw=directory/'raw';raw.mkdir(parents=True,exist_ok=True)
    catalog=json.loads(get(BASE+f'/public-api/datasets/zv7y78twd9/files?folder_id={FOLDER}&version=2&$start=0&$limit=1000'))
    catalog+=json.loads(get(BASE+'/public-api/datasets/zv7y78twd9/files?folder_id=root&version=2&$start=0&$limit=1000'))
    (directory/'file_catalog.json').write_text(json.dumps(catalog,indent=2)+'\n',encoding='utf8')
    def download(f):
        path=raw/f['filename'];info=f['content_details']
        data=path.read_bytes() if path.exists() else get(info['download_url'])
        digest=hashlib.sha256(data).hexdigest()
        if digest!=info['sha256_hash']:raise ValueError('publisher hash mismatch:'+f['filename'])
        path.write_bytes(data)
        return {'path':path.relative_to(ROOT).as_posix(),'sha256':digest,'size_bytes':len(data),
                'url':info['download_url'],'publisher_file_id':f['id'],'publisher_sha256':info['sha256_hash'],
                'retrieved_at':datetime.now(timezone.utc).isoformat(),'license':'CC-BY-4.0',
                'attribution':'Kristoffersen, Martin; Hauge, Knut Ove (2024), Mendeley Data V2, doi:10.17632/zv7y78twd9.2'}
    with concurrent.futures.ThreadPoolExecutor(3) as pool:receipts=list(pool.map(download,catalog))
    (directory/'download_manifest.json').write_text(json.dumps(receipts,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'files':len(receipts),'bytes':sum(f['size_bytes'] for f in receipts),'all_publisher_hashes_match':True}))


if __name__=='__main__':main()
