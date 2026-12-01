"""Prepare A02 feature evidence without fabricating missing physical predictions."""
import csv
import hashlib
import json
import math
import shutil
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'case_reviews/A02'
DIG = ROOT / 'references/experiments/round3-digitization/gavart_IRSN027_figure16'
GEOM = ROOT / 'references/construction/20261025-a02-relative-geometry'
FONT = FontProperties(fname='C:/Windows/Fonts/msyh.ttc')


def load(p):
    return json.loads(p.read_text(encoding='utf-8'))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def main():
    source = load(DIG / 'source_metadata.json')
    assert sha(ROOT / source['source_file']) == source['source_sha256']
    reviewed = load(DIG / 'visual_review_user_confirmation.json')
    for row in reviewed['files']:
        assert sha(ROOT / row['path']) == row['sha256']
    geometry = load(GEOM / 'geometry-and-sensor-evidence.json')
    for row in geometry['files']:
        assert sha(ROOT / row['path']) == row['sha256']
    calibration = load(DIG / 'calibration.json')
    markers = {m['drawing_index']: m for m in load(DIG / 'vector_markers.json')}
    ref = list(csv.DictReader((DIG / 'digitized_scalars.csv').open(encoding='utf-8-sig')))
    assert [int(r['angle_deg']) for r in ref] == [30,60,90,120,150]
    assert len(geometry['sensors']) == len(ref) == 5
    sensors = {s['angle_deg']: s for s in geometry['sensors']}
    a, b = calibration['axis_y']['log10_fit_coefficients_per_pdf_pt']
    results = []
    for row in ref:
        theta = int(row['angle_deg'])
        marker = markers[int(row['drawing_index'])]
        ypt = (marker['rect_pt'][1] + marker['rect_pt'][3]) / 2
        value = 10 ** (a*ypt+b)
        assert math.isclose(value, float(row['peak_overpressure_over_ambient']), rel_tol=1e-13)
        assert math.isclose(4*ypt, float(row['pixel_y']), abs_tol=1e-12)
        assert value > 0
        sensor = sensors[theta]
        xyz = np.array(sensor['position_relative_axis_m'])
        normal = np.array(sensor['outward_normal_toward_fluid'])
        assert np.allclose(xyz, .2*normal, atol=1e-15)
        assert math.isclose(float(np.linalg.norm(normal)), 1, abs_tol=1e-14)
        results.append({'angle_deg': theta, 'paper_sensor_id': sensor['paper_sensor_id'],
            'reference_normalized_peak_overpressure': value, 'reference_unit': '1',
            'simulation_normalized_peak_overpressure': None, 'signed_error': None, 'ape_percent': None,
            'relative_position_m': sensor['position_relative_axis_m'],
            'relative_normal': sensor['outward_normal_toward_fluid'],
            'global_sensor_position_m': None,
            'prediction_status': 'no_complete_task_matched_physical_run'})
    quality = load(DIG / 'digitization_quality.json')
    findings = {
        'task_id': 'A02', 'date': '2026-11-05', 'status': 'awaiting_whole_case_feedback',
        'technical_recommendation': 'defer_currently_missing_material_global_source_conditions_and_physical_run',
        'reference_identity': 'Gavart2023/Figure16/IRSN0.27m/piezoelectric_central_row',
        'reference_source_type': 'R3 published aggregate experimental peak markers, not raw time histories',
        'source_visual_confirmation_historical': reviewed['status'],
        'source_visual_confirmation_is_not_scientific_approval': True,
        'all_five_vector_centres_recalculated': True,
        'pressure_definition': 'peak gauge overpressure / ambient absolute pressure; not absolute-pressure ratio',
        'pressure_definition_evidence': 'PDFpage7/printed293 immediately below equation3',
        'proposed_mandatory_accuracy_metric': 'normalized_peak_overpressure_MAPE',
        'proposed_comparison_sensor_count': 5, 'actual_physical_prediction_count': 0,
        'minimum_reference': min(r['reference_normalized_peak_overpressure'] for r in results),
        'reference_Pa_conversion_used': False, 'assumed_experimental_ambient_pressure_Pa': None,
        'no_Pa_conversion_needed_for_direct_dimensionless_feature_comparison': True,
        'numerical_initial_ambient_and_same_condition_assumptions_must_be_fixed': True,
        'feature_definition_proposal': 'q_sim=max_over_frozen_window(p_abs(t)-p0)/p0; APE_i=100*abs(q_sim_i-q_ref_i)/abs(q_ref_i); MAPE=mean(all5fixed_APE)',
        'peak_mape_percent': None, 'accuracy_band': None,
        'task_completion_pass': None, 'task_execution_status': 'not_run_no_authenticated_physical_attempt',
        'error_reason': 'all5physical_predictions_missing; not zero error or a reduced-denominator score',
        'arrival_metric': 'not_selected; Figure16 contains no time quantity',
        'full_reference_history_required': False,
        'physical_window_s': None, 'source_radius_m': None, 'source_height_m': None,
        'source_local_projection_constraint_m': {'x': -.47, 'y': 0, 'z': None},
        'known_source': {'mass_kg': .0415, 'material': 'Hexomax', 'shape': 'hemisphere',
            'TNT_energy_equivalence': 1.2, 'TNT_equivalence_is_not_EOS': True},
        'geometry_surface_closed': True, 'geometry_is_not_a_fluid_mesh_or_physical_simulation': True,
        'digitization_centre_ratio_bound': quality['uncertainty']['multiplicative_ratio_from_half_pixel'],
        'centre_ratio_bound_is_not_total_experimental_uncertainty': True,
        'experimental_error_bars_not_digitized_as_prediction_error': True,
        'near_zero_rule': 'All5reference_values>0; freeze a justified applicability rule before formal scoring; no epsilon and no point deletion.',
        'rows': results, 'new_solver_runs': 0, 'new_model_calls': 0, 'solver_modifications': 0}
    save(OUT / 'evidence/comparison_and_findings.json', findings)
    with (OUT / 'evidence/comparison_all_5.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(results[0]));w.writeheader();w.writerows(results)
    crops = {'source-pressure-definition.png': (7,(94,548,554,734)),
             'source-figure4-full.png': (4,(96,103,553,456)),
             'source-IRSN-photo-and-support.png': (3,(94,100,553,629)),
             'source-charge-definition.png': (4,(578,660,1038,1063))}
    for name,(page,box) in crops.items():
        Image.open(OUT / f'evidence/source-page-{page:02}.png').crop(box).save(OUT / 'evidence' / name)
    save(OUT / 'evidence/source_crop_provenance.json', {
        name:{'source_pdf_page_1based': p, 'pixel_crop_box': box} for name,(p,box) in crops.items()})

    fig, ax = plt.subplots(figsize=(8,4.4),layout='constrained')
    theta = np.linspace(0, math.pi, 181)
    ax.fill(-.2*np.cos(theta), .2*np.sin(theta), color='#DEEAF2')
    ax.plot(-.2*np.cos(theta), .2*np.sin(theta), color='#476C86',lw=1.5)
    for s in sensors.values():
        x,_,z = s['position_relative_axis_m'];nx,_,nz=s['outward_normal_toward_fluid']
        ax.plot(x,z,'o',color='#326CAC',ms=6)
        ax.arrow(x,z,.026*nx,.026*nz,head_width=.006,head_length=.008,color='#326CAC',length_includes_head=True)
        ax.text(x+.06*nx,z+.06*nz,f"{s['paper_sensor_id']} / {s['angle_deg']}°",ha='center',va='center',fontsize=10)
    ax.set_aspect('equal');ax.set_xlim(-.31,.31);ax.set_ylim(-.015,.31)
    ax.set_xlabel('相对x (m)',fontproperties=FONT);ax.set_ylabel('z (m)')
    ax.set_title('中央排五点：半径0.20m；局部坐标，不是完整源坐标',fontproperties=FONT)
    ax.axhline(0,color='#666666',lw=.8);ax.grid(alpha=.16)
    fig.savefig(OUT/'evidence/relative-sensor-map.png',dpi=160);plt.close(fig)

    manifest=[]
    def archive(src,rel,role):
        dst=OUT/rel;dst.parent.mkdir(parents=True,exist_ok=True)
        if dst.exists() and sha(src)!=sha(dst):
            assert not load(OUT/'case_status.json')['complete_package_archived'],dst
            shutil.copyfile(src,dst)
        elif not dst.exists():
            shutil.copyfile(src,dst)
        manifest.append({'archive_path':rel,'original_path':src.resolve().as_posix(),
            'sha256':sha(src),'bytes':src.stat().st_size,'role':role})
    for rel in ['sources/downloaded/round3-gavart.pdf','sources/downloaded/round3-gavart-fulltext.txt',
                'sources/downloaded/round3-gavart.receipt.json']:
        archive(ROOT/rel,'sources/'+Path(rel).name,'original_publication_or_receipt')
    for src in sorted(DIG.iterdir()):
        if src.is_file():archive(src,'sources/digitization/'+src.name,'source_feature_and_extraction_provenance')
    archive(DIG/'source_figure.png','evidence/source-figure16.png','original_plot_as_previously_reviewed')
    archive(DIG/'digitization_overlay.png','evidence/digitization-overlay.png','selected5vector_centres')
    archive(ROOT/'references/review/round5/source-figures/gavart-figure4-detail.png',
            'evidence/source-figure4.png','original_sensor_and_charge_plan')
    for src in sorted(GEOM.iterdir()):
        if src.is_file():archive(src,'geometry/'+src.name,'relative_geometry_not_full_simulation')
    for rel in ['tasks/A02/task.yaml','references/contracts/A02.yaml','references/gold/A02/reference.yaml',
                'references/review/round6/tasks/A02.json','references/review/round6/temperature/A02.json',
                'references/review/round6/gold-recount.json','references/review/round6/surface-mapping-result.json',
                'references/review/round6/surface-mapping-v2/log.A02-surfaceCheck',
                'references/experiments/round3-digitization/source_physical_audit.json',
                'tools/build_a02_complete_review.py','tools/build_a02_review_pdf.py','tools/build_a03_review_pdf.py']:
        archive(ROOT/rel,'reproduction/'+rel,'reviewed_conditions_or_analysis_recipe')
    save(OUT/'archive_manifest.json',{'task_id':'A02','archived_on':'2026-11-05',
        'purpose':'Private complete review evidence. Missing physical results stay missing.','files':manifest})
    print(json.dumps({'five_reference_values_recalculated':True,'predictions':0,'APE':[None]*5,'MAPE':None,'new_solver_runs':0}))


if __name__=='__main__':
    main()
