"""Primary scanned report transcription; preserve printed values and SI lineage."""
from pathlib import Path
from decimal import Decimal
import csv
import math
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256

pdf=ROOT/'sources/downloaded/joachim-1999-ADA367244.pdf'
if pdf.read_bytes()[:5]!=b'%PDF-':raise ValueError('not_pdf')
out=ROOT/'references/experiments/joachim-1999';out.mkdir(exist_ok=True)
gauges=[1,2,3,5,6,7,8,9,10,11,12,13,15,17]
x=['0','.45','1.35','2.61','3.37','3.30','4.37','4.30','5.30','5.61','7.60','8.80','10.60','13.80']
r=['.107','.254','.254','.182','.019','0','.019','0','.182','.182','.182','.182','.182','.182']
types=['chamber','chamber','chamber','side_on','probe_side_on','total','probe_side_on','total','side_on','side_on','free_field_side_on','free_field_side_on','free_field_side_on','free_field_side_on']
trials=[
    ('1','43','35','3',
     '.61 .23 .19 1.18 2.11 1.97 3.24 3.09 4.06 4.47 8.87 11.44 16.44 25.13',
     '.838 1.512 2.210 .887 .697 2.981 .510 2.139 .761 .675 .0794 .0359 .0190 .00869',
     '4191 5585 4829 3318 3670 4837 2988 4632 2293 2248 153.0 99.70 42.70 17.15'),
    ('2','44','36','4',
     '.58 .22 .17 1.25 2.15 2.01 3.33 3.18 4.06 4.47 8.77 11.78 16.24 25.05',
     '1.51 2.08 3.38 1.21 .575 1.92 .492 1.48 .544 .772 .0814 .0375 .0188 .00913',
     '4617 5572 4316 4186 3533 4778 2840 4580 2210 2225 156.4 99.91 41.73 17.17'),
    ('3','45','37','5',
     '.6 .22 .18 1.21 2.08 1.94 3.22 3.08 3.93 4.33 8.58 11.56 15.98 24.75',
     '1.61 1.74 4.86 1.18 .647 2.20 .432 1.85 .588 .736 .167 .0386 .0193 .00965',
     '4628 5482 4280 4095 3511 4732 2790 4547 2204 2233 166.6 93.29 48.46 16.68')]
rows=[]
for trial,page,printed,table,arrival,peak,impulse in trials:
    values=list(zip(arrival.split(),peak.split(),impulse.split()))
    if len(values)!=14:raise ValueError('table_row_count')
    for i,(a,p,imp) in enumerate(values):
        rows.append({'trial':trial,'charge_C4_kg':'0.110000','gauge':'AB-'+str(gauges[i]),
            'x_from_rear_wall_m':x[i],'radial_distance_m':r[i],'measurement_kind':types[i],
            'arrival_printed_ms':a,'peak_printed_MPa':p,'impulse_printed_kPa_ms':imp,
            'arrival_s':str(Decimal(a)*Decimal('.001')),'peak_pa':str(Decimal(p)*Decimal(1000000)),
            'impulse_pa_s':str(Decimal(imp)),'pdf_page':page,'printed_page':printed,'table':table,
            'data_grade':'published_table_transcription_review_pending'})
csvpath=out/'tables3-5_0.11kg.csv'
with csvpath.open('w',encoding='utf8',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
dump(out/'primary_source_verification.json',{
    'source_identity':'Joachim, McMahon, Lunderman and Garner; USACE Waterways Experiment Station; SL-99-5; August1999; ADA367244',
    'primary_scan':{'path':pdf.relative_to(ROOT).as_posix(),'sha256':sha256(pdf),'pages':100,
        'url':'https://archive.org/download/DTIC_ADA367244/DTIC_ADA367244.pdf',
        'origin':'Internet Archive DTIC/usgovernmentmirrors collection; approved for public release printed on original report cover'},
    'geometry':{'chamber_inner_diameter_m':.508,'chamber_length_m':1.8,'chamber_wall_thickness_m':.1524,
        'vent_inner_diameter_m':.364,'vent_length_m':4.,'rear_plate_thickness_m':.0762,
        'charge_centre':'centre of chamber; printedp4/PDF12 precedingTable1',
        'evidence':'printedp2/PDF10; Fig1 printedp6/PDF14'},
    'selected_base_experiments':{'trial_ids':[1,2,3],'charge_mass_C4_kg':.11,'charge_diameter_m':.051,
        'nominal_numeric_sphere_mass_kg':4*math.pi*.0255**3/3*1601,
        'paper_chamber_loading_density_TNT_kg_m3':.404,
        'note':'Nominal radius/density do not assert exact measured0.110kg or voxelised mass; actual mesh integration required.'},
    'scale':{'reported_model_to_CTH_prototype':15.52,'arithmetic_ratio_of_printed_diameters':5.64/.364,
        'note':'Often called1:15; report writes5.64/0.364=15.52, whose rounded operands recompute differently. Preserve reported15.52 and arithmetic discrepancy. Current small-scale case requires no prototype scaling.',
        'evidence':'printedpp9-10/PDF17-18'},
    'pressure_types':{'AB7_AB9':'total at probe fronts, not point static p',
        'AB6_AB8':'side-on in baffled10700mm3 probe chamber70mm behind fronts; not unobstructed centreline p',
        'AB1_AB2_AB3_AB4_AB5_AB10_AB11':'flush wall gauges; current numerical points lie inward and are not identical wall sampling'},
    'clock':{'trigger':'zero-time break wire wrapped around charge; printedp3/PDF11',
        'no_posthoc_shift_permitted':True},
    'transcription':{'path':csvpath.relative_to(ROOT).as_posix(),'sha256':sha256(csvpath),'rows':42,
        'method':'Manual transcription from rendered primary scan Tables3-5, PDF43-45; no graph digitisation.',
        'SI_conversion':'ms*0.001=>s; MPa*1000000=>Pa; kPa*msec=>Pa*s exactly1:1',
        'missing_gauge':'AB4 is inTable1 but absent fromTables3-5; never synthesize its measurements.',
        'independent_review':'pending'},
    'comparison_admission':{'status':'not_evaluable',
        'reasons':['B07variants change source position or tunnel radius; original measurements do not match those variants.',
            'Numerical P6/P7 sample static pressure nearAB7/AB9; total-pressure data cannot score them.',
            '5ms numerical window covers initial internal arrivals, not full published peak/impulse history; appendices span approximately540ms.',
            'Printed integration bounds and arrival definition require further verification; no pressure-history NRMSE from these tables.']},
    'script_sha256':sha256(Path(__file__))})
print('primary report identity, scale, pressure types and42 published values transcribed; scientific comparison not admitted')
