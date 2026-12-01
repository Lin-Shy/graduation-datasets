"""Two predeclared ratio-derived 200 g TNT brick diagnostics, never exact A04."""
import csv, hashlib, json, math, shutil, sys, tarfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cartesian_box_source_mesh import build
from cartesian_supplement_mesh import header, vec

B = Path(__file__).resolve().parents[1]
P = B/'supplementary_simulations/20261105'
TEMPLATE = P/'Denny2022-Corner400g-v1-fullsource-products'
R = B/'case_reviews/A04/followup/ratio_brick_20261106'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(p, d):
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2)+'\n', encoding='utf8')


def make(orientation, ratios):
    package = P/f'A04-200g-ratio-brick-v1-{orientation}'
    assert not package.exists(), 'Existing independent version refused'
    case = package/'case'
    shutil.copytree(TEMPLATE/'case', case)
    mass, rho = .2, 1630.
    scale = (mass/(rho*math.prod(ratios)))**(1/3)
    dimensions = [v*scale for v in ratios]
    centre = [1.7, .5, 1.35]
    bounds = [[c-d/2 for c, d in zip(centre, dimensions)],
              [c+d/2 for c, d in zip(centre, dimensions)]]
    base_axes = [[-2, 0, .35, .7, 1.2, 2.5, 4.7, 7],
                 [-2, 0, .35, 1, 1.5, 2, 2.5, 3, 5, 7.5],
                 [0, .5, 1.2, 1.5, 2.7, 5.5]]
    axes = [sorted(set(ax+[bounds[0][q], centre[q], bounds[1][q]]))
            for q, ax in enumerate(base_axes)]
    counts = []
    for q, axis in enumerate(axes):
        nn = []
        for a, b in zip(axis, axis[1:]):
            mid = (a+b)/2
            source_interval = bounds[0][q] <= mid <= bounds[1][q]
            near = (0 <= mid <= 2.5) if q == 0 else (0 <= mid <= 3) if q == 1 else (0 <= mid <= 2.7)
            spacing = .005 if source_interval else (.04 if q < 2 else .08) if near else .25
            nn.append(max(1, math.ceil(round((b-a)/spacing, 10))))
        counts.append(nn)
    solids = [([.7, 1, 0], [4.7, 5, 2.7])]
    mesh = build(case, axes, counts, solids, centre, dimensions, mass, rho, 'tnt')
    assert mesh['cells'] < 1500000
    p0, temperature, cva = 101000., 276.95, 718.
    ra = p0/(.4*cva*temperature)
    phase = (case/'constant/phaseProperties').read_text()
    (case/'constant/phaseProperties').write_text(phase.replace('B 3.7471e9', 'B 3.747e9'), encoding='utf8')
    for name, value in [('p', p0), ('T', temperature), ('rho.air', ra)]:
        path = case/'0'/name
        text = path.read_text()
        import re
        text = re.sub(r'internalField uniform [^;]+;', f'internalField uniform {value:.17g};', text)
        if name == 'p':
            text = text.replace('value uniform 101330.0;', f'value uniform {p0:.17g};')
        path.write_text(text, encoding='utf8')
    sensors = [{'sensor_id': 'A', 'position_m': [.35, .5, 1.35]},
               {'sensor_id': 'B1', 'position_m': [.35, 1.5, 1.35]}]
    funcs = '\n'.join(s['sensor_id']+' { type probes; libs ("libsampling.so"); fields (p); probeLocations ('+
                        vec(s['position_m'])+'); fixedLocations true; interpolationScheme cellPoint; writeControl timeStep; writeInterval 1; }'
                        for s in sensors)
    (case/'system/controlDict').write_text(header('controlDict')+
        'application blastFoam; startFrom startTime; startTime 0; stopAt endTime; endTime 0.008;\n'
        'deltaT 1e-8; adjustTimeStep yes; maxCo 0.15; maxDeltaT 1e-5;\n'
        'writeControl adjustableRunTime; writeInterval 0.002; purgeWrite 0; writeFormat binary; writePrecision 12; writeCompression off; timePrecision 14; runTimeModifiable false;\nfunctions {\n'+funcs+'\n}\n', encoding='utf8')
    raw = list(csv.DictReader((TEMPLATE/'sources/published_table2.csv').open(encoding='utf8')))
    selected = [r for r in raw if r['trial'] in ('1', '2', '3')]
    assert len(selected) == 3 and all(r['charge_mass_g'] == '200' and r['day'] == '1' and r['position_B'] == 'B1' for r in selected)
    refs = [{'trial': group, 'gauge': gauge, 'peak_pa': str(float(r[column])*1000), 'source_trial': int(r['trial'])}
            for group, gauge, column in [('B1_target_trials1_3', 'B1', 'peak_B_kPa'), ('A_control_trials1_3', 'A', 'peak_A_kPa')]
            for r in selected]
    source = {'mass_kg': mass, 'density_kg_m3': rho, 'centre_m': centre,
              'dimensions_xyz_m': dimensions, 'bounds_m': bounds, 'orientation_id': orientation,
              'ratio_xyz': ratios, 'long_axis': 'global y, normal to front wall',
              'dimension_inference': '200g + published dimensionless ratios + independently sourced TNT density; literal mm dimensions unresolved',
              'products_Cv_J_kgK': 1000., 'E0_J_m3': 6e9,
              'JWL': {'A_Pa': 373.77e9, 'B_Pa': 3.747e9, 'R1': 4.15, 'R2': .9, 'omega': .35},
              'energy_convention': 'total JWL product internal energy per initial explosive volume; no added activation heat'}
    spec = {'case_id': package.name, 'task_id': 'A04', 'status': 'built_not_dispatched',
            'identity': 'independent ratio-derived brick diagnostic; not an exact reproduction or replacement of unresolved original A04',
            'initializer': 'cartesian_products', 'source_phase': 'tnt', 'source': source,
            'initial_air': {'p_Pa': p0, 'rho_kg_m3': ra, 'Cv_J_kgK': cva, 'gamma': 1.4, 'EOS_consistent_T_K': temperature,
                            'experimental_day': 1, 'temperature_C': 3.8, 'humidity_percent': 47, 'humidity_modelled': False, 'wind_m_s': 0},
            'geometry': {'building_exterior_m': solids[0], 'building_dimensions_m': [4, 4, 2.7],
                         'experimental_slab_thickness_m': .2, 'representation': 'rigid closed exterior envelope, slip ground/walls, open far boundaries'},
            'mesh': {**mesh, 'axes_m': axes, 'counts': counts, 'source_spacing_max_m': .005,
                     'near_horizontal_spacing_max_m': .04, 'near_vertical_spacing_max_m': .08,
                     'native_checkMesh': 'pending', 'convergence_established': False},
            'comparison': {'required_sensors': ['A', 'B1'], 'required_prediction_count': 2, 'sensors': sensors,
                           'reference_rows': refs, 'MAPE_groups': {'B1_target_trials1_3': 3, 'A_control_trials1_3': 3},
                           'pooled_MAPE_defined': False, 'pressure_baseline_Pa': p0, 'window_s': [0, .008],
                           'peak_metric_window_s': [0, .004],
                           'peak_window_evidence': 'Fig3 day1 full B1 trace extends8ms; B1 first positive phase ends3.9ms; later A ground/wall wave4.5ms and B secondary5-7ms. Fixed0-4ms early-phase max selected before predictions.',
                           'peak_method': 'maximum native static overpressure in fixed0-4ms early window, eligible only after healthy complete0-8ms A+B1 delivery',
                           'time_zero': 'detonation instant in experiment; instantaneous products at numericalt0; no shifts',
                           'arrival_accuracy': 'not scored until Table2 arrival-definition mapping is established',
                           'MAPE_thresholds_percent': [15, 30], 'source': 'Gajewski2020 Table2 trials1-3, Fig1, Fig3; no best trial or orientation selection'},
            'runtime': {'mpi_ranks': 4, 'memory_budget_GiB': 4, 'wall_budget_s': 604800, 'minimum_free_disk_GiB': 6},
            'predeclared_approximations': [
                'Published literal5mmx2.5mmx10mm at200g is inconsistent; only its dimensionless ratio is retained. Density-based absolute dimensions are a disclosed independent model, not an erratum or exact experiment.',
                'Long horizontal edge normal to front wall is explicit; which short edge is vertical remains unresolved. Both flat and edge orientations are fixed and must be reported; no smaller-error orientation is chosen as exact A04.',
                'TNT JWL family rho1630/E0=6GJm-3 from independently verified Yeo/Tan primaryTable1; not a measured EOS for this charge. Cv1000 is an explicit upstream-template caloric closure.',
                'Instantaneously fully detonated products replace central initiation and finite detonation traversal. Dry ideal air represents day1 pressure/temperature;47percent humidity and weather variation unmodelled.',
                'Nominal source centre and A/B1 mapping from experimental Fig1; reported source oscillation/rotation are not tuned. Rigid closed exterior omits openings, structural motion, probes and mounts.',
                'Fixed0-4ms peak window approximates the reported initial positive phase, and full8ms delivery is mandatory. Both A positive peaks are retained. Arrival and impulse not scored.',
                'First-order HLLC/upwind/Euler, maxCo0.15 and independent mesh; convergence and boundary independence unestablished. Error qualification cannot approve model matching or Gold.'],
            'model_match_approved': False, 'Gold_approved': False, 'human_admission_changed': False}
    (package/'sources').mkdir()
    for name in ['round3-gajewski.pdf', 'published_table2.csv', 'TNT_supporting_primary_table.json', 'native_tnt_caloric_template.txt']:
        shutil.copy2(TEMPLATE/'sources'/name, package/'sources'/name)
    for name in ['initialize_cartesian_products.py', 'run_reference_supplement.py', 'cartesian_supplement_mesh.py',
                 'cartesian_box_source_mesh.py', 'build_a04_brick_supplements.py',
                 'queue_prepare_supplement.py', 'queue_validated_supplement.py', 'validate_cartesian_package.py']:
        shutil.copy2(B/'tools'/name, package/name)
    shutil.copy2(B/'tools/score_reference_supplement.py', package/'score_reference_core_snapshot.py')
    shutil.copy2(B/'tools/score_a04_brick_supplement.py', package/'score_reference_supplement.py')
    shutil.copy2(TEMPLATE/'conservative_source_snapshot.py', package/'conservative_source_snapshot.py')
    shutil.copy2(TEMPLATE/'foam_fields_snapshot.py', package/'foam_fields_snapshot.py')
    shutil.copy2(TEMPLATE/'start.sh', package/'start.sh')
    (package/'validate.sh').write_text('#!/bin/bash\nsource /data/OpenFOAM/OpenFOAM-9/etc/bashrc\nsource /data/OpenFOAM/blastfoam/etc/bashrc\nset -e\ncd "$(dirname "$0")"\nexec /data/miniconda3/bin/python3 validate_cartesian_package.py --package "$PWD"\n', encoding='utf8', newline='\n')
    spec['input_files'] = [{'path': f.relative_to(case).as_posix(), 'sha256': sha(f)} for f in sorted(case.rglob('*')) if f.is_file()]
    spec['package_code'] = [{'path': f.name, 'sha256': sha(f)} for f in sorted([*package.glob('*.py'), *package.glob('*.sh')])]
    spec['source_files'] = [{'path': f.relative_to(package).as_posix(), 'sha256': sha(f)} for f in sorted((package/'sources').iterdir())]
    save(package/'specification.json', spec)
    with tarfile.open(package.with_suffix('.tar.gz'), 'w:gz') as tar:
        tar.add(package, arcname=package.name)
    return {'case_id': package.name, 'mesh': mesh, 'source': source,
            'specification_sha256': sha(package/'specification.json'), 'input_archive_sha256': sha(package.with_suffix('.tar.gz'))}


if __name__ == '__main__':
    result = [make('flat', [5, 10, 2.5]), make('edge', [2.5, 10, 5])]
    R.mkdir(parents=True, exist_ok=True)
    save(R/'build_receipt.json', {'packages': result, 'solver_dispatched': False, 'original_A04_unchanged': True})
    print(json.dumps(result))
