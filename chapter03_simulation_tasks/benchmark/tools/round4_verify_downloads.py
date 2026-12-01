"""Check acquired PDF integrity; a PDF signature or HTTP200 is insufficient."""
from pathlib import Path
from datetime import datetime,timezone
import subprocess
import sys
import urllib.request
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256


def main():
    out=ROOT/'references/review/round4/source-integrity'
    out.mkdir(parents=True,exist_ok=True)
    rows=[]
    for path in sorted((ROOT/'sources/round4').glob('*/*.body')):
        data=path.read_bytes()
        if not data.startswith(b'%PDF-'):continue
        prefix=out/(path.parent.name+'-'+path.stem)
        text=prefix.with_suffix('.txt')
        cmd=['pdftotext','-layout',str(path),str(text)]
        p=subprocess.run(cmd,capture_output=True,timeout=45)
        stdout=prefix.with_suffix('.stdout.log');stderr=prefix.with_suffix('.stderr.log')
        stdout.write_bytes(p.stdout);stderr.write_bytes(p.stderr)
        rows.append({'path':path.relative_to(ROOT).as_posix(),'sha256':sha256(path),'size_bytes':len(data),
                     'pdf_eof_marker_present':b'%%EOF' in data[-2048:],'parser_argv':cmd,'parser_exit_code':p.returncode,
                     'parser_stderr':{'path':stderr.relative_to(ROOT).as_posix(),'sha256':sha256(stderr)},
                     'complete_readable_pdf':p.returncode==0 and b'%%EOF' in data[-2048:]})
    # One normal public HTTP range request; never concatenate unless server
    # returns a valid Content-Range. A server ignoring Range is recorded as such.
    request=urllib.request.Request('https://reconass.eu/Newsletters/RECONASS%20-%20The%20Pilot%20Test%20(brief_report).pdf',
                                  headers={'Range':'bytes=1048576-2097151','User-Agent':'BlastFoam-Benchmark-Research/1.0'})
    range_result={'requested_utc':datetime.now(timezone.utc).isoformat(),'range_requested':'bytes=1048576-2097151'}
    try:
        with urllib.request.urlopen(request,timeout=35) as response:
            body=response.read(2*1024**2)
            range_result.update(http_status=response.code,headers=dict(response.headers),content_range=response.headers.get('Content-Range'))
        target=out/'pilot-range.body';target.write_bytes(body)
        range_result.update(body_sha256=sha256(target),size_bytes=len(body),
                            assembly_performed=False,reason='No concatenation without a complete and authenticated byte-range chain.')
    except Exception as error:range_result.update(error_type=type(error).__name__,error=str(error))
    dump(out/'verification.json',{'pdf_results':rows,'range_request':range_result,
        'policy':'Unparseable or truncated responses remain acquisition failures, never source_verified full text.'})
    print([(r['size_bytes'],r['complete_readable_pdf']) for r in rows],range_result.get('http_status'),range_result.get('content_range'))


if __name__=='__main__':main()
