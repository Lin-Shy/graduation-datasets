"""Transcribe the no-canopy8lb C4 baseline, never relabel as author-case data."""
from pathlib import Path
from decimal import Decimal,localcontext
import csv
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256

pdf=ROOT/'sources/downloaded/beyer-1986-ADP005331.pdf'
out=ROOT/'references/experiments/beyer-1986';out.mkdir(exist_ok=True)
text='''F1-1 2.25 0 29.84 36.0
F1-2 2.25 2.25 29.57 22.0
F2-1 4.50 0 36.00 29.0
F2-2 4.50 2.25 21.83 23.0
F3-1 6.75 0 26.85 32.0
F3-2 6.75 2.25 13.98 28.0
F4-1 9.00 0 16.31 25.0
F4-2 9.00 2.25 7.05 20.0
F6-1 13.50 0 9.70 20.0
F6-2 13.50 2.25 6.79 20.0
F8-1 18.00 0 7.45 18.0
F8-2 18.00 4.50 5.68 18.0
S2-1 4.50 0 28.39 37.0
S2-2 4.50 2.25 missing missing
S4-1 9.00 0 24.40 25.0
S4-2 9.00 2.25 24.59 25.0
S8-1 18.00 0 7.80 14.0
S8-2 18.00 2.25 5.57 16.0'''
rows=[]
with localcontext() as context:
    context.prec=50;psi=Decimal('4.4482216152605')/Decimal('.0254')**2
    for line in text.splitlines():
        gauge,R,h,p,I=line.split()
        rows.append({'test':'4','gauge':gauge,'line_degrees_to_wall_normal':'0' if gauge.startswith('F') else '45',
            'range_printed_ft':R,'height_printed_ft':h,'peak_printed_psi':p,'impulse_printed_psi_ms':I,
            'range_m':str(Decimal(R)*Decimal('.3048')),'height_m':str(Decimal(h)*Decimal('.3048')),
            'peak_pa':str(Decimal(p)*psi) if p!='missing' else '',
            'total_impulse_pa_s':str(Decimal(I)*psi*Decimal('.001')) if I!='missing' else '',
            'status':'reported_missing' if p=='missing' else 'published_table_transcription_review_pending',
            'pdf_page':'16','printed_page':'781','table':'5'})
path=out/'table5_test4_no_canopy.csv'
with path.open('w',encoding='utf8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
dump(out/'primary_source_verification.json',{
    'identity':'Mary E. Beyer; Blast Loads Behind Vertical Walls;22nd DoD Explosives Safety Seminar,26-28Aug1986;pp767-797;ADP005331;component ofADA181274',
    'scan':{'path':pdf.relative_to(ROOT).as_posix(),'sha256':sha256(pdf),'pages':32,
        'url':'https://archive.org/download/DTIC_ADP005331/DTIC_ADP005331.pdf',
        'original_component_notice_preserved':True},
    'fixed_source_condition':{'test':4,'C4_mass_lb':8.,'C4_mass_kg':3.62873896,'canopy':False,
        'wall_height_m':.6858,'wall_length_m':8.738616,'charge_standoff_m':.3048,'charge_height_m':.3048,
        'reported_geometric_scale':'1:6','steel_wall_thickness_m':None,
        'evidence':'Sec3.2 printedp770/PDF5; Table1 p777/PDF12; Table5 p781/PDF16',
        'OCR_correction':'RenderedPDF5 confirms prototype length172ft; archiveOCR says112ft. Original scan governs; no source file altered.'},
    'table':{'path':path.relative_to(ROOT).as_posix(),'sha256':sha256(path),'rows':18,'missing_rows':1,
        'conversion':'1ft=.3048m;1lb=.45359237kg;1psi=4.4482216152605N/(.0254m)^2;psi-ms=>Pa-s multiply .001',
        'decimal_precision':50,'independent_review':'pending',
        'scan_correction':'RenderedPDF16 confirmsS8-1 peak7.80psi; archiveOCRmisreads1.80psi. Transcription follows scan.'},
    'comparison_admission':{'status':'not_evaluable','reasons':[
        'Current B04 author variants differ in source, wall dimensions and sensor geometry; these measurements are not their Gold.',
        'Single-wall experiment does not validate B10 double-wall reflection.',
        'Paper total impulse is not automatically a first-positive-phase integral; integration bounds unverified.',
        'Wall thickness, full sensor Cartesian mapping and independent transcription review remain pending.']},
    'script_sha256':sha256(Path(__file__))})
print('Beyer primary scan and no-canopy8lb test fixed;17 values+1missing preserved; no unmatched experiment score')
