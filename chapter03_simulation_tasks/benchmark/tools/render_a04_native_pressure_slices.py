"""Read-only scientific display of archived A04 Cartesian cell pressure fields.

This is a bounded DP/Int32 OpenFOAM binary reader, not a solver or scorer.
Every decoded array is checked against native mesh volumes and global addressing.
"""
import datetime
import hashlib
import json
from pathlib import Path
import re
import shutil
import tarfile

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import Rectangle
import numpy as np

B = next(parent for parent in Path(__file__).resolve().parents
         if (parent / 'case_reviews').is_dir() and (parent / 'supplementary_simulations').is_dir())
CASE = B / 'case_reviews/A04'
OUTPUT = CASE / 'followup/native_pressure_slices_20261106'
TIMES = ('0.002', '0.004', '0.006', '0.008')
PLANE_Z = 1.35
TOL = 1e-9


def sha_bytes(value):
    return hashlib.sha256(value).hexdigest()


def sha_file(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for part in iter(lambda: f.read(1024 * 1024), b''):
            h.update(part)
    return h.hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def counted_binary(data, position, dtype, components=1):
    m = re.match(rb'\s*(\d+)\s*\(', data[position:])
    assert m, 'Expected counted binary array'
    count = int(m[1])
    begin = position + m.end()
    end = begin + count * components * np.dtype(dtype).itemsize
    assert data[end:end + 1] == b')', 'Binary width/endian or list boundary mismatch'
    values = np.frombuffer(data, dtype=dtype, count=count * components, offset=begin).copy()
    return values.reshape(count, components) if components > 1 else values, end + 1


def header_end(data, expected_class):
    marker = re.search(rb'FoamFile\s*\{(.*?)\}', data, re.S)
    assert marker and re.search(rb'format\s+binary\s*;', marker[1])
    assert re.search(rb'class\s+' + expected_class.encode() + rb'\s*;', marker[1])
    # Skip the OpenFOAM separator comment, without scanning into binary payload.
    end_line = data.index(b'\n', marker.end())
    while True:
        line_end = data.index(b'\n', end_line + 1)
        line = data[end_line + 1:line_end].strip()
        if not line or line.startswith(b'//'):
            end_line = line_end
        else:
            return end_line + 1


def scalar_field(data, count):
    uniform = re.search(rb'internalField\s+uniform\s+([^;]+);', data[:1500])
    if uniform:
        return np.full(count, float(uniform[1]), dtype=np.float64)
    m = re.search(rb'internalField\s+nonuniform\s+List<scalar>\s*', data[:1500])
    assert m, 'Unexpected scalar field format'
    assert re.search(rb'format\s+binary\s*;', data[:600])
    values, _ = counted_binary(data, m.end(), '<f8')
    assert len(values) == count and np.isfinite(values).all()
    return values


def label_array(data):
    return counted_binary(data, header_end(data, 'labelList'), '<i4')[0]


def mesh_bounds(files, prefix):
    pts_data = files[prefix + '/constant/polyMesh/points']
    points, _ = counted_binary(pts_data, header_end(pts_data, 'vectorField'), '<f8', 3)
    assert np.isfinite(points).all()
    face_data = files[prefix + '/constant/polyMesh/faces']
    offsets, cursor = counted_binary(face_data, header_end(face_data, 'faceCompactList'), '<i4')
    vertices, _ = counted_binary(face_data, cursor, '<i4')
    assert offsets[0] == 0 and offsets[-1] == len(vertices)
    assert (np.diff(offsets) == 4).all(), 'Only all-quadrilateral native mesh supported'
    assert vertices.min() >= 0 and vertices.max() < len(points)
    vertices = vertices.reshape(-1, 4)
    owner = label_array(files[prefix + '/constant/polyMesh/owner'])
    neighbour = label_array(files[prefix + '/constant/polyMesh/neighbour'])
    assert len(owner) == len(vertices) and len(neighbour) < len(owner)
    assert owner.min() >= 0 and neighbour.min() >= 0
    count = int(max(owner.max(), neighbour.max())) + 1
    face_count = np.bincount(owner, minlength=count) + np.bincount(neighbour, minlength=count)
    assert (face_count == 6).all(), 'Only native six-face Cartesian cells supported'
    face_points = points[vertices]
    fmin, fmax = face_points.min(axis=1), face_points.max(axis=1)
    assert ((fmax - fmin > TOL).sum(axis=1) == 2).all(), 'Mesh has non-Cartesian faces'
    lower, upper = np.full((count, 3), np.inf), np.full((count, 3), -np.inf)
    np.minimum.at(lower, owner, fmin)
    np.maximum.at(upper, owner, fmax)
    np.minimum.at(lower, neighbour, fmin[:len(neighbour)])
    np.maximum.at(upper, neighbour, fmax[:len(neighbour)])
    volume = scalar_field(files[prefix + '/0/V'], count)
    assert (volume > 0).all() and (upper > lower).all()
    computed = np.prod(upper - lower, axis=1)
    relative = np.abs(computed - volume) / volume
    assert relative.max() < 1e-8, 'Decoded Cartesian geometry disagrees with native V'
    address = label_array(files[prefix + '/constant/polyMesh/cellProcAddressing'])
    assert len(address) == count and address.min() >= 0
    return lower, upper, volume, address, float(relative.max())


def load_attempt(attempt):
    archive_dir = CASE / 'followup/full_native_fields_20261106' / attempt
    manifest_path = archive_dir / 'export_manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf8'))
    receipt = json.loads((archive_dir / 'collection_receipt.json').read_text(encoding='utf8'))
    archive = archive_dir / 'complete_run_case.tar.gz'
    assert sha_file(archive) == receipt['archive_sha256']
    native = CASE / 'followup/local_runtime_20261106' / attempt / 'evidence'
    spec_path = native / 'specification.json'
    assert sha_file(spec_path) == manifest['specification_sha256']
    spec = json.loads(spec_path.read_text(encoding='utf8'))
    source = spec['source']
    assert source['centre_m'][2] == PLANE_Z
    assert all(s['position_m'][2] == PLANE_Z for s in spec['comparison']['sensors'])
    expected = {r['path']: r['sha256'] for r in manifest['files']}
    selected = {'run-case/0/V'}
    for rank in range(4):
        prefix = f'run-case/processor{rank}'
        selected.update(prefix + '/constant/polyMesh/' + name for name in
                        ('points', 'faces', 'owner', 'neighbour', 'cellProcAddressing'))
        selected.add(prefix + '/0/V')
        selected.update(prefix + '/' + t + '/p' for t in TIMES)
        written = {p.split('/')[2] for p in expected if p.startswith(prefix + '/') and p.endswith('/p')}
        assert written - {'0'} == set(TIMES), 'All stored positive pressure times must be displayed'
    files = {}
    with tarfile.open(archive, 'r|gz') as tar:
        for member in tar:
            if member.name not in selected:
                continue
            assert member.isfile()
            data = tar.extractfile(member).read()
            assert sha_bytes(data) == expected[member.name], member.name
            files[member.name] = data
    assert set(files) == selected
    total = spec['mesh']['cells']
    base_volume = scalar_field(files['run-case/0/V'], total)
    all_addresses, rows, checks = [], [], []
    for rank in range(4):
        prefix = f'run-case/processor{rank}'
        lower, upper, volume, address, relative = mesh_bounds(files, prefix)
        assert np.allclose(volume, base_volume[address], rtol=1e-12, atol=0)
        all_addresses.append(address)
        take = (lower[:, 2] <= PLANE_Z + TOL) & (upper[:, 2] > PLANE_Z + TOL)
        pressure = np.stack([scalar_field(files[prefix + '/' + t + '/p'], len(address)) for t in TIMES])
        assert (pressure > 0).all(), 'Nonpositive native absolute pressure'
        rows.append((lower[take], upper[take], address[take], np.full(take.sum(), rank), pressure[:, take]))
        checks.append({'rank': rank, 'cells': len(address), 'slice_cells': int(take.sum()),
                       'maximum_native_V_relative_error': relative,
                       'global_address_native_volume_match': True})
    address = np.concatenate(all_addresses)
    assert len(address) == total and np.array_equal(np.sort(address), np.arange(total))
    lower = np.concatenate([r[0] for r in rows])
    upper = np.concatenate([r[1] for r in rows])
    cells = np.concatenate([r[2] for r in rows])
    ranks = np.concatenate([r[3] for r in rows])
    pressure = np.concatenate([r[4] for r in rows], axis=1)
    order = np.argsort(cells)
    lower, upper, cells, ranks, pressure = lower[order], upper[order], cells[order], ranks[order], pressure[:, order]
    assert len(np.unique(np.round(np.column_stack([lower[:, :2], upper[:, :2]]), 9), axis=0)) == len(cells)
    area = np.prod(upper[:, :2] - lower[:, :2], axis=1).sum()
    x_axis, y_axis, z_axis = spec['mesh']['axes_m']
    building = np.array(spec['geometry']['building_exterior_m'])
    expected_area = (x_axis[-1] - x_axis[0]) * (y_axis[-1] - y_axis[0]) - np.prod(building[1, :2] - building[0, :2])
    assert abs(area - expected_area) < 1e-8
    expected_volume = (x_axis[-1] - x_axis[0]) * (y_axis[-1] - y_axis[0]) * (z_axis[-1] - z_axis[0]) - np.prod(building[1] - building[0])
    assert abs(base_volume.sum() - expected_volume) < 1e-8
    pressure_over = (pressure - spec['comparison']['pressure_baseline_Pa']) / 1000
    return {'attempt': attempt, 'spec': spec, 'lower': lower, 'upper': upper, 'cells': cells,
            'ranks': ranks, 'pressure': pressure, 'over_kPa': pressure_over,
            'proof': {'archive_sha256': receipt['archive_sha256'], 'export_manifest_sha256': sha_file(manifest_path),
                      'specification_sha256': sha_file(spec_path), 'verified_native_members': len(files),
                      'source_members': [{'path': name, 'sha256': expected[name]} for name in sorted(selected)],
                      'full_cell_count': total, 'global_cell_address_bijection': True,
                      'native_volume_sum_m3': float(base_volume.sum()), 'expected_geometric_volume_m3': expected_volume,
                      'slice_cell_count': len(cells), 'slice_area_m2': float(area), 'expected_slice_area_m2': float(expected_area),
                      'selected_cell_centre_z_range_m': [float(((lower[:, 2] + upper[:, 2]) / 2).min()),
                                                         float(((lower[:, 2] + upper[:, 2]) / 2).max())],
                      'native_pressure_all_finite_positive': True, 'processors': checks,
                      'pressure_ranges_kPa': [{'time_s': float(t), 'min': float(v.min()), 'max': float(v.max())}
                                              for t, v in zip(TIMES, pressure_over)]}}


def main():
    assert not OUTPUT.exists(), 'Keep previous scientific display unchanged; review before any revision'
    scored = CASE / 'followup/both_orientations_result_20261106/comparison.csv'
    original_scores = sha_file(scored)
    results = [load_attempt(a) for a in ('a04-flat-local2', 'a04-edge-local1')]
    OUTPUT.mkdir()
    shutil.copy2(Path(__file__), OUTPUT / Path(__file__).name)
    for result in results:
        np.savez_compressed(OUTPUT / (result['attempt'] + '-slice.npz'),
                            lower_m=result['lower'], upper_m=result['upper'], global_cell=result['cells'],
                            processor=result['ranks'], times_s=np.array(TIMES, dtype=float),
                            native_absolute_pressure_Pa=result['pressure'])
    plt.rcParams.update({'font.sans-serif': ['Microsoft YaHei', 'SimHei', 'DejaVu Sans'],
                         'axes.unicode_minus': False, 'font.size': 10})
    minimum = min(r['over_kPa'].min() for r in results)
    maximum = max(r['over_kPa'].max() for r in results)
    assert minimum < 0 < maximum
    norm = TwoSlopeNorm(vmin=minimum, vcenter=0, vmax=maximum)
    fig, axes = plt.subplots(2, 4, figsize=(17, 10), constrained_layout=True)
    for row, result in enumerate(results):
        lo, hi, spec = result['lower'], result['upper'], result['spec']
        vertices = np.stack([lo[:, :2], np.column_stack([hi[:, 0], lo[:, 1]]),
                             hi[:, :2], np.column_stack([lo[:, 0], hi[:, 1]])], axis=1)
        for col, t in enumerate(TIMES):
            ax = axes[row, col]
            collection = PolyCollection(vertices, array=result['over_kPa'][col], cmap='RdBu_r',
                                        norm=norm, edgecolors='none', rasterized=True)
            ax.add_collection(collection)
            wall = np.array(spec['geometry']['building_exterior_m'])
            ax.add_patch(Rectangle(wall[0, :2], *(wall[1, :2] - wall[0, :2]),
                                   facecolor='#d6dae1', edgecolor='#28374a', lw=1))
            centre = spec['source']['centre_m']
            ax.plot(centre[0], centre[1], '*', color='#b75b09', ms=9, mec='white', mew=.7)
            for sensor in spec['comparison']['sensors']:
                x, y, _ = sensor['position_m']
                ax.plot(x, y, 'o', color='#182d48', mec='white', mew=.8, ms=5)
                ax.annotate(sensor['sensor_id'], (x, y), xytext=(-18, 5), textcoords='offset points', fontsize=9)
            ax.set(xlim=(spec['mesh']['axes_m'][0][0], spec['mesh']['axes_m'][0][-1]),
                   ylim=(spec['mesh']['axes_m'][1][0], spec['mesh']['axes_m'][1][-1]),
                   xlabel='x / m', ylabel='y / m', aspect='equal')
            orientation = '平放' if row == 0 else '立放'
            ax.set_title(f'{orientation}｜t={float(t)*1000:g} ms\n'
                         f'本帧范围 {result["over_kPa"][col].min():.2f}～{result["over_kPa"][col].max():.2f} kPa')
    bar = fig.colorbar(collection, ax=axes.ravel().tolist(), shrink=.86, pad=.02)
    bar.set_label('原生单元平均超压 / kPa\n统一线性色标；零值居中；全范围无截断')
    fig.suptitle('A04｜两种固定朝向的原生压力场\n'
                 '全部已保存正时刻；z=1.35 m上侧单元层，无空间或时间插值；灰色为刚性建筑，★为原爆源中心', fontsize=15)
    fig.savefig(OUTPUT / 'pressure_slices.png', dpi=190)
    fig.savefig(OUTPUT / 'pressure_slices.svg', dpi=190)
    plt.close(fig)
    assert sha_file(scored) == original_scores
    save(OUTPUT / 'verification.json', {
        'created_at_UTC': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'scope': 'Read-only display of existing native pressure fields; no new simulation, interpolation or score',
        'binary_layout': 'little-endian float64 scalars/vectors and int32 labels; exact binary-list terminators checked',
        'slice_plane_m': PLANE_Z, 'side': 'upper cell layer; native cell averages, not point interpolation',
        'all_positive_stored_times_s': [float(t) for t in TIMES], 'pressure_baseline_Pa': 101000,
        'shared_colour_scale_kPa': [float(minimum), 0, float(maximum)], 'colour_clipping': False,
        'cell_geometry_validation': 'All cells: six quadrilateral axis-aligned faces; geometric volume matches native V',
        'attempts': {r['attempt']: r['proof'] for r in results},
        'existing_12_comparison_csv_sha256': original_scores, 'existing_scores_unchanged': True,
        'source_archive_unchanged': True, 'solver_executed': False, 'solver_source_modified': False,
        'model_match_human_or_Gold_approved': False})
    text = '''<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>A04原生压力场</title>
<style>body{max-width:1500px;margin:35px auto;padding:0 24px;font:17px/1.7 system-ui;color:#243147}img{width:100%}a{color:#16647a}</style>
<h1>A04：完整归档中的原生空间压力场</h1>
<p>平放、立放均展示全部已保存正时刻：2、4、6、8 ms。截面使用z=1.35 m上侧网格层的原生单元平均压力；没有空间插值、时间平移或重新求解。超压为原生绝对压力减101 kPa。两朝向共用线性色标，显示全部范围，无颜色截断。</p>
<img src="pressure_slices.png" alt="A04两种朝向全部四个正时刻原生压力场">
<p>切片单元中心高度：平放1.352070473 m、立放1.352484568 m。它们是指定高度上侧的单元平均值；测点评价仍使用原始测点时程，切片不替代测点预测。</p>
<p>原生二进制数组逐文件匹配归档SHA256。全部网格单元的六面体结构、原生体积、分区全局地址一一映射及截面面积均通过核验。图示为已声明近似条件下的仿真传播过程，不是额外实验验证，不能据图证明模型匹配、收敛或精度合格。</p>
<p><a href="verification.json">全部读取与几何核验</a> · <a href="pressure_slices.svg">SVG图件</a> ·
<a href="a04-flat-local2-slice.npz">平放原生切片数组</a> · <a href="a04-edge-local1-slice.npz">立放原生切片数组</a> ·
<a href="../both_orientations_result_20261106/index.html">原文、固定条件和全部12条APE／四组MAPE</a></p>
<p>既有APE/MAPE保持原字节；四组均超过30%。原实验绝对尺寸冲突、模型匹配与Gold未批准状态保持。</p></html>'''
    (OUTPUT / 'index.html').write_text(text, encoding='utf8')
    (OUTPUT / 'README.md').write_text('# A04原生空间压力场\n\n[index.html](index.html)展示两朝向全部已存正时刻的原生单元平均超压。只读后处理，没有重新求解、插值或新增误差。\n\n完整原文与APE/MAPE仍见[双朝向审核](../both_orientations_result_20261106/index.html)。\n', encoding='utf8')
    save(OUTPUT / 'manifest.json', {'created_at_UTC': datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                 'files': [{'path': p.name, 'sha256': sha_file(p), 'bytes': p.stat().st_size}
                                           for p in sorted(OUTPUT.iterdir()) if p.is_file()]})
    print(json.dumps({'output': str(OUTPUT), 'native_members_checked': [r['proof']['verified_native_members'] for r in results],
                      'full_cells': [r['proof']['full_cell_count'] for r in results],
                      'slice_cells': [r['proof']['slice_cell_count'] for r in results],
                      'existing_scores_unchanged': True}))


if __name__ == '__main__':
    main()
