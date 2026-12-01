"""Bind further primary-source findings and failed public retrievals."""
from pathlib import Path
from datetime import datetime,timezone
import subprocess,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256
base=ROOT/'sources/round5'
def proof(p):return {'path':p.relative_to(ROOT).as_posix(),'sha256':sha256(p),'bytes':p.stat().st_size}
url='https://reconass.eu/Newsletters/RECONASS%20-%20The%20Pilot%20Test%20(brief_report).pdf'
pdf=base/'reconass-pilot-full-attempt.pdf';second=base/'reconass-pilot-range-second.bin'
r=subprocess.run(['pdfinfo',str(pdf)],capture_output=True,text=True)
dump(base/'reconass-pilot-retrieval-assessment.json',{'assessed_utc':datetime.now(timezone.utc).isoformat(),'url':url,
    'full_request_http_status':200,'range_request':'bytes1048576-2097151','range_response_http_status':200,
    'range_ignored_same_body':sha256(pdf)==sha256(second),'valid_complete_pdf':r.returncode==0,
    'pdfinfo_exit_code':r.returncode,'pdfinfo_stderr':r.stderr,'bodies':[proof(pdf),proof(second)],
    'response_headers':[proof(base/n) for n in ('reconass-pilot-full-attempt.headers.txt','reconass-pilot-range-second.headers.txt')],
    'old_body_sha256':'02699318a3ac7b112553b26eafb1fc32dd2b8adbd34fda20c59013c5f6012344',
    'interpretation':'Ordinary full curl and byte-range requests returned the same incomplete1MiB PDF body as the prior round. No missing bytes invented, no source verification or Gold claimed.'})
context=base/'trelat-sturtzer-2019-context.pdf';txt=context.with_suffix('.txt')
dump(base/'trelat-sturtzer-2019-context.identity.json',{'title':'Predicting explosion and blast effects: a multi-scale experimental approach',
    'authors':['Sophie Trelat','Michel-Olivier Sturtzer'],'year':2019,'doi':'10.2495/SAFE-V9-N4-356-370',
    'primary_url':'https://www.iieta.org/download/file/fid/23385','files':[proof(context),proof(txt)],
    'related_IRSN_free_field_source':{'mass_kg':.0416,'diameter_m':.0466,'density_kg_m3':1580,'source_location':'Table2'},
    'A02_selected_Gavart_source_mass_kg':.0415,'same_experiment_as_selected_A02':False,
    'scope':'Related primary context only. Do not assign its density or free-field source dimensions to the selected Gavart hemisylinder test without same-condition evidence.',
    'redistribution_license':'Not independently established; private construction evidence.'})
dump(base/'additional-source-findings.json',{'updated_utc':datetime.now(timezone.utc).isoformat(),
    'A09':{'publisher_url':'https://www.sciencedirect.com/science/article/pii/S2352710221009694',
        'doi':'10.1016/j.jobe.2021.103111','preview_supports':['five full-scale experiments','33 envelope pressure gauges','essentially closed isolated building','gable-side/eave-side charge conditions'],
        'full_geometry_source_map_or_pressure_data_acquired':False,
        'excluded_related_dissertation':{'url':'https://athene-forschung.unibw.de/doc/127854/127854.pdf','author':'Weifang Xiao','year':2019,
            'title':'Experimental and Numerical Investigations on the Effectiveness of Protective Barriers against Air Blast',
            'same_as_A09_2021_gable_roof_article':False,'not_downloaded_or_used_to_fill_A09_parameters':True}},
    'A02_Hexomax_JWL':{'publisher_url':'https://www.dpi-proceedings.com/index.php/ballistics30/article/view/16921',
        'doi':'10.12783/ballistics2017/16921','pdf_url_returned_login_HTML':True,'coefficients_acquired':False},
    'source_policy':'No old source identity is replaced; no access controls bypassed; engineering metadata are not experimental pressure measurements.'})
print('source identities, incomplete-PDF proof and nonmatching-source exclusions archived')
