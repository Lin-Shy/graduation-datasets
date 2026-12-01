"""Fetch newly identified primary sources once, preserving access receipts."""
from pathlib import Path
from datetime import datetime,timezone
import concurrent.futures,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256
out=ROOT/'sources/round5';out.mkdir(exist_ok=True)
sources=[('johansson-msb450-2012.pdf','https://www.mcf.se/siteassets/dokument/amnesomraden/krisberedskap-och-civilt-forsvar/befolkningsskydd/skyddsrum/bebyggelsens-motstandsformaga/explosion-i-gatukorsning.pdf','A05 same-project extended report, distinct2012 publication identity'),
 ('fouchier-nasa-seminar-2020.pdf','https://www.nas.nasa.gov/assets/nas/pdf/ams/2020/AMS_20200728_Fouchier.pdf','A06 author seminar slides, distinct from conference/journal articles'),
 ('hexomax-jwl-publisher.html','https://www.dpi-proceedings.com/index.php/ballistics30/article/view/16921','A02 relevant Hexomax JWL paper landing page; no coefficients inferred from abstract'),
 ('hexomax-jwl-2017.pdf','https://www.dpi-proceedings.com/index.php/ballistics30/article/download/16921/16427','Publisher-declared PDF URL; if access is denied, retain denial and infer no coefficients.'),
 ('fouchier-nasa-seminar-2020-alt-host.pdf','https://nas.nasa.gov/assets/nas/pdf/ams/2020/AMS_20200728_Fouchier.pdf','Official alternate NASA hostname with normal certificate verification; same seminar, distinct source identity.')]
def acquire(spec):
    name,url,scope=spec;p=out/name
    if p.exists() or Path(str(p)+'.receipt.json').exists():
        return {'file':name,'status':'existing_attempt_not_refetched','sha256':sha256(p) if p.exists() else None}
    r=subprocess.run(['curl.exe','-L','--max-time','90','--output',str(p),'--dump-header',str(p)+'.headers.txt','--write-out','%{http_code}\n%{url_effective}\n',url],capture_output=True,text=True)
    raw=p.read_bytes() if p.exists() else b''
    receipt={'requested_url':url,'captured_utc':datetime.now(timezone.utc).isoformat(),'transport_exit_code':r.returncode,
        'http_and_final_url':r.stdout,'stderr':r.stderr,'bytes':len(raw),'sha256':sha256(p) if p.exists() else None,
        'pdf_signature':raw.startswith(b'%PDF-'),'scope':scope,'redistribution_license':'Not established; private research/construction evidence only.'}
    dump(Path(str(p)+'.receipt.json'),receipt)
    if name.endswith('.pdf') and raw.startswith(b'%PDF-') and r.returncode==0:
        text=p.with_suffix('.txt');extract=subprocess.run(['pdftotext','-layout',str(p),str(text)],capture_output=True,text=True)
        dump(Path(str(text)+'.extraction.json'),{'source_pdf_sha256':sha256(p),'exit_code':extract.returncode,
            'text_sha256':sha256(text) if text.exists() else None,'stderr':extract.stderr})
    return {k:receipt[k] for k in ('requested_url','transport_exit_code','http_and_final_url','bytes','pdf_signature')}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    results=list(pool.map(acquire,sources))
dump(out/'new-primary-source-index.json',{'sources':results,'official_task_source_identity_replaced':False})
print(json.dumps(results,ensure_ascii=True))
