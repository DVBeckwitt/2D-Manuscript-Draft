"""Independent numerical checks of the plotted arrays, without renderer imports."""
from pathlib import Path
import json
import numpy as np
from scipy.signal import find_peaks
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/gaussian_bragg_bridge_20261008/figure'
a = np.load(OUT / 'geometry_arrays.npz')
checks = {}
tol = 1e-12

for ell in [1, 2, 3]:
    q = a[f'bragg_ring_L{ell}']
    checks[f'ring_{ell}_sphere_error'] = float(np.max(np.abs(np.linalg.norm(q, axis=1)-np.sqrt(1+ell**2))))
    checks[f'ring_{ell}_cylinder_error'] = float(np.max(np.abs(np.linalg.norm(q[:, :2], axis=1)-1)))
    assert checks[f'ring_{ell}_sphere_error'] < tol
    assert checks[f'ring_{ell}_cylinder_error'] < tol

# Verify the exported Gaussian profile and the absence of secondary fringe peaks.
L, S = a['profile_L'], a['profile_S']
centers = a['profile_centers']
sigma = float(a['profile_sigma_L'])
assert np.array_equal(centers, [1., 2., 3.]) and sigma == .16
def expected_profile(x):
    return sum(norm.pdf(x, center, sigma) for center in centers) / sum(
        norm.pdf(2., center, sigma) for center in centers)
checks['gaussian_profile_error'] = float(np.max(np.abs(expected_profile(L)-S)))
checks['selected_profile_error'] = float(np.max(np.abs(
    expected_profile(a['selected_L'])-a['selected_profile_S'])))
assert checks['gaussian_profile_error'] < tol and checks['selected_profile_error'] < tol
peaks, _ = find_peaks(S, prominence=1e-6)
checks['profile_maxima_L'] = L[peaks].tolist()
assert len(peaks) == 3 and np.max(abs(L[peaks]-centers)) < L[1]-L[0]
widths = []
for center, peak in zip(centers, peaks):
    left = np.flatnonzero((L >= center-.5) & (L <= L[peak]))
    right = np.flatnonzero((L >= L[peak]) & (L <= center+.5))[::-1]
    x_left = np.interp(S[peak]/2, S[left], L[left])
    x_right = np.interp(S[peak]/2, S[right], L[right])
    widths.append(x_right-x_left)
checks['profile_fwhm_L'] = widths
assert np.max(abs(np.array(widths)-2*np.sqrt(2*np.log(2))*sigma)) < 1e-5
assert np.all(S >= 0) and np.max(S) <= 1 and np.max(S) > .999

ki = a['ki']; K = np.linalg.norm(ki)
q = a['selected_q']; valid = a['selected_valid']
checks['selected_points'] = int(valid.sum())
checks['max_ewald_error'] = float(np.max(np.abs(np.linalg.norm(q[valid]+ki, axis=1)-K)))
checks['ewald_origin_error'] = float(abs(np.linalg.norm(a['ewald_center'])-K))
checks['orientation_mass_error'] = float(abs(a['orientation_states'][:, 2].sum()-1))
assert checks['max_ewald_error'] < tol and checks['ewald_origin_error'] < tol
assert checks['orientation_mass_error'] < tol and np.all(a['orientation_states'][:, 2] > 0)

# Invert each rotation using independently constructed Rz Ry Rz^-1 matrices.
radial_error, intrinsic_error = 0., 0.
for i, (alpha, psi, mass) in enumerate(a['orientation_states']):
    ca, sa, cb, sb = np.cos(alpha), np.sin(alpha), np.cos(psi), np.sin(psi)
    rz = np.array([[cb, -sb, 0], [sb, cb, 0], [0, 0, 1]])
    ry = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])
    u = rz @ ry @ rz.T
    for branch in [0, 1]:
        m = valid[i, branch]
        intrinsic = q[i, branch, m] @ u
        radial_error = max(radial_error, float(np.max(np.abs(np.linalg.norm(intrinsic[:, :2], axis=1)-1))))
        intrinsic_error = max(intrinsic_error, float(np.max(np.abs(intrinsic[:, 2]-a['selected_L'][m]))))
checks['max_intrinsic_L_error'] = intrinsic_error
checks['max_cylinder_radius_error'] = radial_error
assert intrinsic_error < tol and radial_error < tol

rep_error = 0.
for j in range(3):
    u = a[f'representative_rotation_{j}']
    assert np.max(np.abs(u.T@u-np.eye(3))) < tol and abs(np.linalg.det(u)-1) < tol
    for k in range(2):
        qq = a[f'representative_locus_{j}_{k}']
        mask = a[f'representative_valid_{j}_{k}']
        rep_error = max(rep_error, float(np.max(np.abs(np.linalg.norm(qq[mask]+ki, axis=1)-K))))
checks['representative_ewald_error'] = rep_error
assert rep_error < tol

# Preserve the archived science inputs, including every selected coordinate.
old = np.load(ROOT/'output/cylinder_bridge_v3/data/model_arrays.npz')
checks['archived_valid_mask_identical'] = bool(np.array_equal(valid, old['valid']))
checks['archived_valid_coordinates_identical'] = bool(np.array_equal(q[valid], old['q'][valid]))
checks['archived_orientation_masses_identical'] = bool(np.array_equal(a['orientation_states'][:, 2], old['orientation_mass']))
assert checks['archived_valid_mask_identical'] and checks['archived_valid_coordinates_identical']
assert checks['archived_orientation_masses_identical']
checks['exit_marker_ewald_error'] = float(abs(np.linalg.norm(a['exit_marker_q']+ki)-K))
assert checks['exit_marker_ewald_error'] < tol

# The drawn vector triangle must connect its actual endpoints, and the normal
# guide must show the same crystallite tilt as the representative cylinder.
transfer = a['transfer_end']-a['transfer_start']
incident = a['incident_vector_end']-a['incident_vector_start']
outgoing = a['outgoing_vector_end']-a['outgoing_vector_start']
checks['vector_triangle_error'] = float(np.max(np.abs(incident+transfer-outgoing)))
checks['incident_vector_error'] = float(np.max(np.abs(incident-ki)))
checks['transfer_selected_point_error'] = float(np.max(np.abs(transfer-a['exit_marker_q'])))
checks['vector_endpoint_error'] = float(max(
    np.max(np.abs(a['transfer_start']-a['incident_vector_end'])),
    np.max(np.abs(a['transfer_end']-a['outgoing_vector_end'])),
    np.max(np.abs(a['incident_vector_start']-a['outgoing_vector_start']))))
normal_s, normal_c = a['tilt_normal_s'], a['tilt_normal_c']
checks['normal_tilt_error'] = float(abs(
    np.arccos(np.clip(normal_s@normal_c, -1, 1))-float(a['tilt_angle_rad'])))
checks['tilted_normal_rotation_error'] = float(np.max(np.abs(
    normal_c-a['representative_rotation_1']@normal_s)))
guide = a['tilt_guide']; radius = np.linalg.norm(guide[0])
checks['tilt_guide_endpoint_error'] = float(max(
    np.max(np.abs(guide[0]/radius-normal_s)),
    np.max(np.abs(guide[-1]/radius-normal_c))))
checks['tilt_guide_radius_error'] = float(np.max(np.abs(np.linalg.norm(guide, axis=1)-radius)))
assert all(checks[key] < tol for key in [
    'vector_triangle_error', 'incident_vector_error', 'transfer_selected_point_error',
    'vector_endpoint_error', 'normal_tilt_error', 'tilted_normal_rotation_error',
    'tilt_guide_endpoint_error', 'tilt_guide_radius_error'])
previous = np.load(ROOT / 'output/g_vector_notation_20261006/cylinder/geometry_arrays.npz')
geometry_keys = [key for key in previous.files if key != 'profile_S']
checks['prior_geometry_arrays_identical'] = all(
    np.array_equal(a[key], previous[key], equal_nan=True) for key in geometry_keys)
checks['prior_geometry_array_count'] = len(geometry_keys)
assert checks['prior_geometry_arrays_identical']
checks['pass'] = True
(OUT/'verification.json').write_text(json.dumps(checks, indent=2)+'\n', encoding='utf-8')
print(json.dumps(checks, indent=2))
