import bpy, json, pathlib

root = pathlib.Path(__file__).resolve().parents[2]
a = json.loads((root / '07_docs_and_specs/2026-12-14_v3_collision_and_fov_audit.json').read_text(encoding='utf-8'))
b = json.loads((root / '05_cad_manufacturing/v3/bridge_gauge_results.json').read_text(encoding='utf-8'))
O = {o.name: o for o in bpy.context.scene.objects if o.type == 'MESH' and o.name != 'floor'}
assert set(O) == set(a['parts']), (set(O) - set(a['parts']), set(a['parts']) - set(O))
assert all(o.location.length < 1e-5 for o in O.values())
assert all(o.data is not None and len(o.data.polygons) == a['parts'][k]['triangles'] for k, o in O.items())
assert a['illegal_count'] == 0 and len(a['pairs']) == len(O) * (len(O) - 1) // 2
assert len(set(tuple(sorted(i[:2])) for i in a['pairs'])) == len(a['pairs'])
assert not any(c['blocked'] for c in a['tools']['checks'].values())
assert min(a['fov']['lidar_clearance_mm'].values()) > 0 and min(a['fov']['camera_clearance_mm'].values()) > 0
assert all(p['solid_angle_percent'] == 100 for p in a['fov']['overlap_vs_pitch_deg']['0'].values())
assert b['brep_valid'] and not b['max_occlusion']
print('VERIFIED_V3', len(O), len(a['pairs']), len(a['tools']['checks']), len(b['tests']), sum(len(o.data.polygons) for o in O.values()), 'mass_g=', a['mass_g'])
print('PACKED', [(i.name, bool(i.packed_file)) for i in bpy.data.images if i.source == 'FILE'])
