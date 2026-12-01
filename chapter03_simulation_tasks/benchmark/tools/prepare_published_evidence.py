"""Reproduce factual table transcriptions and geometry, not fabricated waves."""
from __future__ import annotations
import csv
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from evaluator.task_loader import dump,sha256


def a04():
    # Published PDF printed p388, Table 2. Null entries are NOT zero pressure.
    rows=[
      [1,'B1',200,1,1.92,109.5,60.5,2.50,51.0,24.8,True],
      [2,'B1',200,1,1.36,101.1,66.3,2.61,50.1,25.9,True],
      [3,'B1',200,1,1.33,90.5,72.9,2.68,50.5,25.1,False],
      [4,'B2',200,1,1.54,146.,59.3,3.46,21.9,17.8,False],
      [5,'B2',200,1,1.32,99.6,68.6,3.94,30.4,18.6,False],
      [6,'B2',200,1,1.36,131.2,74.2,4.32,25.7,18.2,False],
      [7,'B3',200,1,1.52,137.1,64.5,5.,20.,15.2,False],
      [8,'B3',200,1,1.32,84.1,61.,5.39,17.1,14.7,False],
      [9,'B3',200,1,1.34,86.2,55.3,5.28,14.1,17.1,True],
      [10,'B1',200,2,2.14,71.,53.5,None,None,None,True],
      [11,'B1',200,2,1.33,161.6,52.6,1.81,26.5,24.8,False],
      [12,'B1',200,2,1.35,126.9,59.4,2.29,34.4,25.8,False],
      [13,'B1',400,2,1.16,220.6,82.9,1.94,90.2,41.1,False],
      [14,'B1',400,2,1.13,134.,58.3,1.92,74.1,35.8,False],
      [15,'B1',400,2,1.17,174.,68.6,None,None,None,False],
      [16,'B2',200,2,1.67,108.5,56.4,3.58,28.1,20.7,True],
      [17,'B2',200,2,1.36,73.4,55.2,3.63,28.6,18.5,True],
      [18,'B2',200,2,1.91,79.8,54.2,3.70,20.7,22.3,True],
      [19,'B2',400,2,1.16,203.7,70.1,2.58,41.5,28.8,False],
      [20,'B2',400,2,1.16,256.3,95.7,3.31,42.7,25.8,False],
      [21,'B2',400,2,1.12,151.7,68.3,3.06,41.1,34.4,False],
      [22,'B3',200,2,1.34,94.6,47.7,4.82,23.7,19.2,False],
      [23,'B3',200,2,1.34,111.5,60.9,None,None,None,False],
      [24,'B3',200,2,1.41,140.6,49.2,4.29,13.3,12.4,False],
      [25,'B3',400,2,1.16,335.8,90.4,3.93,34.8,24.2,False],
      [26,'B3',400,2,1.17,176.8,72.7,4.50,36.7,22.1,False],
      [27,'B3',400,2,None,None,None,None,None,None,False]]
    directory=ROOT/'references/experiments/gajewski-2020';directory.mkdir(exist_ok=True)
    path=directory/'published_table2.csv'
    with path.open('w',newline='',encoding='utf8') as f:
        w=csv.writer(f);w.writerow(['trial','position_B','charge_mass_g','day','arrival_A_ms','peak_A_kPa',
             'impulse_A_kPa_ms','arrival_B_ms','peak_B_kPa','impulse_B_kPa_ms','two_peaks_A']);w.writerows(rows)
    dump(directory/'provenance.json',{'source_url':'https://link.springer.com/content/pdf/10.1007/s00193-020-00936-1.pdf',
        'doi':'10.1007/s00193-020-00936-1','source_location':'PDF page 4, printed p388, Table 2; setup Table4 p393',
        'extraction':'manual factual table transcription from publisher PDF text exposed by web tool; not digitized curves or raw measurement files',
        'local_pdf_obtained':False,'rows':len(rows),'sha256':sha256(path),
        'fixed_condition':'day1, 200g TNT, B1, repeat trials1-3; selected before any Agent scoring',
        'license':'CC-BY-4.0','pressure_definition':'incident peak overpressure',
        'time_unit':'ms','pressure_unit':'kPa','impulse_unit':'kPa ms = Pa s',
        'comparison_admitted':False,'human_transcription_review':'pending',
        'limitations':['Published 200g brick dimensions 5 x 2.5 x 10 mm imply 1.6e6 kg/m3, inconsistent with TNT; do not silently change mm to cm.',
            'Published arrival definition is not yet matched to the evaluator threshold crossing.',
            'Positive-phase impulse window needs source-specific definition; table cannot supply curve NRMSE.',
            'Weather day1: 3.8 degC, 1010 hPa, humidity47%, wind0 m/s; day2:20degC,1003hPa,58%,3.4m/s.']})


def a05():
    d=ROOT/'assets/A05';d.mkdir(parents=True,exist_ok=True)
    boxes=[{'id':name,'min_m':[x,y,0.],'max_m':[x+2.3,y+2.3,2.3]}
           for name,x,y in [('A',-3.45,1.15),('B',1.15,1.15),('C',-3.45,-3.45),('D',1.15,-3.45)]]
    sensors=[]
    for b,xc in [('A',-2.3),('B',2.3)]:
        walls=[(1,[xc,3.45,.2],[0,1,0]),(2,[xc+1.15,2.3,.2],[1,0,0]),
               (3,[xc,1.15,.2],[0,-1,0]),(4,[xc-1.15,2.3,.2],[-1,0,0])]
        for n,xyz,normal in walls:
            sensors.append({'sensor_id':f'B{b}{n}L','position_m':xyz,'normal_from_solid_to_fluid':normal})
            if n!=2:sensors.append({'sensor_id':f'B{b}{n}C','position_m':[xyz[0],xyz[1],1.15],'normal_from_solid_to_fluid':normal})
        sensors.append({'sensor_id':f'B{b}5R','position_m':[xc,2.3,2.3],'normal_from_solid_to_fluid':[0,0,1]})
    sensors.extend([
        {'sensor_id':'BA6L','position_m':[-3.25,1.15,.2],'normal_from_solid_to_fluid':[0,-1,0]},
        {'sensor_id':'BA7L','position_m':[-3.45,1.35,.2],'normal_from_solid_to_fluid':[-1,0,0]},
        {'sensor_id':'BC2C','position_m':[-1.15,-2.3,1.15],'normal_from_solid_to_fluid':[1,0,0]},
        {'sensor_id':'BD2C','position_m':[3.45,-2.3,1.15],'normal_from_solid_to_fluid':[1,0,0]}])
    for sid,x,y in [('FF01',-1.15,0),('FF02',-2.3,0),('FF03',-4.6,0),('FF12',-6.9,0),('FF13',-4.6,2.3)]:
        sensors.append({'sensor_id':sid,'position_m':[x,y,0.],'normal_from_solid_to_fluid':[0,0,1],
                        'elevation_note':'nominal ground plane; wooden gauge-board thickness is not stated'})
    dump(d/'geometry_and_sensors.json',{'source':'sources/downloaded/johansson-pdf-20261022.pdf',
        'source_sha256':sha256(ROOT/'sources/downloaded/johansson-pdf-20261022.pdf'),
        'evidence':'PDF pp2-3, Figures1-2; explicit author coordinate transform',
        'coordinate_system':'right-handed: x right, y up in top view, z vertical; origin at source location #4 on ground',
        'condition':'0.4 kg Sprangdeg m/46 at location #4, height0.2m','source_m':[0,0,.2],
        'boxes':boxes,'sensors':sensors,'source_level':'primary paper, factual reconstruction; no raw waves',
        'review':'awaiting independent geometry/transcription review',
        'limitations':['The paper states explosive mixture1500kg/m3 but numerical PETN1770kg/m3; JWL A/B/R coefficients not in Table1.',
                       'Do not mislabel remapped AUTODYN initial states as a blastFoam Gold.',
                       'No source scaling to 1:200; A05 remains1:5.']})
    # Exact closed surface of the four rigid obstacle envelopes, in metres.
    faces=[(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),
           (1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
    lines=[]
    for b in boxes:
        x,y,z=b['min_m'];X,Y,Z=b['max_m']
        verts=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
        lines.append('solid '+b['id'])
        for f in faces:
            a,c,vertex_d=[verts[i] for i in f]
            u=[c[q]-a[q] for q in range(3)];v=[vertex_d[q]-a[q] for q in range(3)]
            normal=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
            length=sum(x*x for x in normal)**.5
            lines.extend(['facet normal '+' '.join(str(x/length) for x in normal),'outer loop',*['vertex '+' '.join(map(str,verts[i])) for i in f],'endloop','endfacet'])
        lines.append('endsolid '+b['id'])
    (d/'four_boxes.stl').write_text('\n'.join(lines)+'\n')
    # Paper Table2 p6, location#4 experiments only; AUTODYN is kept distinct.
    data=[('FF01',431,.56,168,210),('FF02',119,2.43,141,167),('FF03',47,8.02,54,118),
          ('FF12',38,13.73,40,41),('FF13',14,9.63,35,28),('BA1L',12,8.39,32,31),
          ('BA2L',110,2.90,126,147),('BA3L',238,3.,131,191),('BA4L',11,8.45,32,31),
          ('BA6L',113,4.81,118,130),('BA7L',34,5.84,52,60),('BB1L',12,8.12,33,31),
          ('BB2L',12,7.62,37,35),('BB3L',143,2.87,124,144),('BB4L',124,2.86,127,151)]
    ref=ROOT/'references/experiments/johansson-2007';ref.mkdir(exist_ok=True)
    with (ref/'location4_table2.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['sensor_id','peak_overpressure_kPa','arrival_ms','positive_impulse_Pa_s','negative_impulse_magnitude_Pa_s']);w.writerows(data)
    dump(ref/'provenance.json',{'source_pdf':'sources/downloaded/johansson-pdf-20261022.pdf','table':'Table2 PDFp6, location#4, experimental columns',
        'data_form':'published_table_transcribed','window_s':[0,.05],'human_transcription_review':'pending',
        'supported_after_review':['peak_APE','arrival_MAE_if_definition_matched','windowed_impulse_APE'],
        'unsupported':['history_NRMSE_without_digitized_or_raw_history'],
        'pressure_definition':'gauge_static; flush-mounted wall/ground gauges, not free-air side-on pressure'})


if __name__=='__main__':a04();a05()
