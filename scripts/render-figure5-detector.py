"""Figure 5 in native detector coordinates, with the retained measured phi profile.

Display-only revision: direct measured arrays, geometry and extraction are unchanged.
Run from any directory. Installation into the manuscript is a separate copy step.
"""
from pathlib import Path
import hashlib
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import AsinhNorm
from matplotlib.ticker import NullLocator
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'output/figure5_transverse_20260930'
OUT = ROOT / 'output/bragg_components_comments_20261007/detector'
DELIVERY = ROOT / 'output/pdf'
OUT.mkdir(parents=True, exist_ok=True)
DELIVERY.mkdir(parents=True, exist_ok=True)
STEM = 'Figure_5_Detector_View'
DATA = SOURCE / 'measured_profile_data.npz'
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
provenance = json.loads((SOURCE / 'measured_profile_provenance.json').read_text())
assert sha(DATA) == provenance['data_sha256']
z = np.load(DATA)


def native_coordinates(theta_deg, phi_deg):
    """Map calibrated outgoing angles to the retained detector plane."""
    theta, phi = np.deg2rad(np.broadcast_arrays(theta_deg, phi_deg))
    direction = (-np.sin(theta)*np.cos(phi))[..., None]*z['angle_row_down_lab']
    direction += (-np.sin(theta)*np.sin(phi))[..., None]*z['angle_column_right_lab']
    direction += np.cos(theta)[..., None]*z['angle_direct_beam_lab']
    column, row = z['detector_column_step_lab_m'], z['detector_row_step_lab_m']
    normal = np.cross(column, row)
    distance = (normal@(z['detector_zero_lab_m']-z['angle_origin_lab_m']))/(direction@normal)
    offset = z['angle_origin_lab_m']+distance[..., None]*direction-z['detector_zero_lab_m']
    return (offset@row)/(row@row), (offset@column)/(column@column)


# Inverse validation uses every retained calibrated native-pixel corner.
rr, cc = native_coordinates(z['two_theta_corners_deg'], z['phi_corners_deg'])
inverse_error = max(float(np.max(abs(rr-z['row_corners_px']))),
                    float(np.max(abs(cc-z['column_corners_px']))))
assert inverse_error < 1e-9

plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8.5,
    'mathtext.fontset': 'dejavusans', 'pdf.fonttype': 42, 'svg.fonttype': 'none',
    'axes.linewidth': .55, 'xtick.major.width': .55, 'ytick.major.width': .55})
canvas = (7.2, 1.83)
fig = plt.figure(figsize=canvas, facecolor='white')


def axes_inches(left, bottom, width, height):
    return fig.add_axes([left/canvas[0], bottom/canvas[1], width/canvas[0], height/canvas[1]])


overview_left, overview_width = .60, 3.96
height = overview_width*82/310
# Complete native pixels enclosing the previously shown angular region.
detail_row_edges = (1463.5, 1482.5)
detail_column_edges = (1438.5, 1472.5)
detail_width = height*np.ptp(detail_row_edges)/np.ptp(detail_column_edges)
overview = axes_inches(overview_left, .40, overview_width, height)
detail = axes_inches(4.78, .40, detail_width, height)
trace = axes_inches(5.55, .40, 1.09, height)
overview_mesh = overview.pcolormesh(z['row_corners_px'], z['column_corners_px'],
    z['signal_count_per_px'], norm=AsinhNorm(10, vmin=20, vmax=800),
    cmap='magma', shading='flat', rasterized=True)
overview.set(xlim=(1589.5, 1279.5), ylim=(1496.5, 1414.5),
             aspect='equal', xticks=[1300, 1400, 1500], yticks=[1440, 1480])
overview.tick_params(length=2.5, pad=2, labelsize=7.4)
overview.set_xlabel('Detector row (pixel)', labelpad=3, fontsize=8)
overview.set_ylabel('Detector column (pixel)', labelpad=3, fontsize=8)
overview.text(1569, 1424, 'Reflectivity', color='white', fontsize=7.5, va='center')
overview.annotate('', xy=(1582, 1448), xytext=(1569, 1429),
    arrowprops={'arrowstyle': '-', 'color': 'white', 'lw': .55})
overview.text(1473, 1424, '(003)', color='white', fontsize=8, ha='center')
overview.text(1343, 1424, '(006)', color='white', fontsize=8, ha='center')
overview.plot([1510, 1510, 1425, 1425], [1473, 1477, 1477, 1473], color='white', lw=.65)
overview.text(1467.5, 1488, 'Radial streak', color='white', fontsize=7.5, ha='center', va='center')

# White corners identify the exact rectangular detector crop in panel (b).
for row, dr in [(detail_row_edges[0], 3), (detail_row_edges[1], -3)]:
    for column, dc in [(detail_column_edges[0], 3), (detail_column_edges[1], -3)]:
        overview.plot([row+dr, row, row], [column, column, column+dc], color='white', lw=.6)

detail_mesh = detail.pcolormesh(z['row_corners_px'], z['column_corners_px'],
    z['signal_count_per_px'], norm=AsinhNorm(100, vmin=0, vmax=90000),
    cmap='magma', shading='flat', rasterized=True)
detail.set(xlim=detail_row_edges[::-1], ylim=detail_column_edges[::-1],
           aspect='equal', xticks=[], yticks=[])
detail.set_xlabel('(003)', labelpad=15, fontsize=8)

# Map the true angular integration boundary into native detector coordinates.
# Its curved sides and ends are guides only; no image resampling is performed.
phi_min, phi_max = z['phi_edges_deg'][[0, -1]]
theta_min, theta_max = z['two_theta_bounds_deg']
boundary_coordinates = []
for theta, phi in [
    (theta_min, np.linspace(phi_min, phi_max, 201)),
    (theta_max, np.linspace(phi_min, phi_max, 201)),
    (np.linspace(theta_min, theta_max, 201), phi_min),
    (np.linspace(theta_min, theta_max, 201), phi_max),
]:
    row, column = native_coordinates(theta, phi)
    assert np.all((row >= detail_row_edges[0]) & (row <= detail_row_edges[1]))
    assert np.all((column >= detail_column_edges[0]) & (column <= detail_column_edges[1]))
    detail.plot(row, column, color='white', lw=.65, ls=(0, (2.5, 2)))
    boundary_coordinates.append(np.column_stack([row, column]))

line, = trace.plot(z['profile_count_per_px'], z['phi_center_deg'], color='#166B73',
    lw=.8, marker='o', ms=2.2, mec='white', mew=.3)
trace.set(xscale='log', xlim=(50, 80000), xticks=[100, 1000, 10000],
          ylim=(phi_min, phi_max), yticks=[-6, 0, 6])
trace.xaxis.set_minor_locator(NullLocator())
trace.set_xlabel(r'$I$ (counts/pixel)', labelpad=3, fontsize=8)
trace.set_ylabel(r'$\phi_f$ (°)', labelpad=3, fontsize=8.5)
trace.yaxis.tick_right()
trace.yaxis.set_label_position('right')
trace.tick_params(axis='x', length=2.5, pad=2, labelsize=7.4)
trace.tick_params(axis='y', length=2.5, pad=2, labelsize=7.8)
trace.spines[['top', 'left']].set_visible(False)
fig.text(overview_left/canvas[0], 1.65/canvas[1], '(a)', fontsize=8.5, va='center')
fig.text(4.78/canvas[0], 1.65/canvas[1], '(b)', fontsize=8.5, va='center')

fig.canvas.draw()
renderer = fig.canvas.get_renderer()
for label in fig.findobj(matplotlib.text.Text):
    if label.get_visible() and label.get_text():
        bounds = label.get_window_extent(renderer)
        assert bounds.x0 >= 0 and bounds.y0 >= 0 and bounds.x1 <= fig.bbox.width and bounds.y1 <= fig.bbox.height, label.get_text()
for ax in (overview, detail):
    pixel = ax.transData.transform([[1473, 1455], [1474, 1455], [1473, 1456]])
    assert np.isclose(np.linalg.norm(pixel[1]-pixel[0]), np.linalg.norm(pixel[2]-pixel[0]), rtol=1e-12)
for mesh in (overview_mesh, detail_mesh):
    assert np.array_equal(mesh.get_array(), z['signal_count_per_px'])
    assert np.array_equal(mesh.get_coordinates(), np.stack([z['row_corners_px'], z['column_corners_px']], axis=-1))
assert np.array_equal(line.get_xdata(), z['profile_count_per_px'])
assert np.array_equal(line.get_ydata(), z['phi_center_deg'])
for ax in (overview, detail):
    assert np.allclose(np.array(ax.get_position().bounds)[[1, 3]],
                       np.array(trace.get_position().bounds)[[1, 3]], atol=1e-14)
assert not trace.get_shared_y_axes().joined(detail, trace)
assert len(fig.axes) == 3
for ext in ('pdf', 'png'):
    fig.savefig(DELIVERY / f'{STEM}.{ext}', dpi=400)
fig.savefig(OUT / f'{STEM}.svg', dpi=400)
assert sha(DATA) == provenance['data_sha256']
np.savez_compressed(OUT / 'detector_integration_boundaries.npz',
                    detector_boundaries_row_column_px=np.array(boundary_coordinates))
receipt = dict(
    scope='Display-only Figure 5 revision: native detector images and retained phi profile',
    canvas_inches=canvas, source_data_sha256=sha(DATA), source_data_unchanged=True,
    image_values_exact=True, image_geometry='Native row/column corners, with equal pixel scales in both images',
    overview_axis_labels=[overview.get_xlabel(), overview.get_ylabel()],
    overview_row_edge_limits=[1279.5, 1589.5], overview_column_edge_limits=[1414.5, 1496.5],
    detail_row_edge_limits=detail_row_edges, detail_column_edge_limits=detail_column_edges,
    detail_native_shape=[19, 34], detail_crop_markers_exact=True,
    angular_integration_band_deg=[float(theta_min), float(theta_max)],
    phi_range_deg=[float(phi_min), float(phi_max)], phi_bin_width_deg=.5,
    profile_values_exact=True, profile_axis='Independent calibrated phi axis on the right',
    profile_scale='log', profile_points=len(z['phi_center_deg']),
    inverse_corner_max_error_px=inverse_error, integration_boundary_inside_detail=True,
    display_transforms_unchanged=True, intensity_legends_removed=True,
    all_panel_edges_aligned=True, all_text_inside_canvas=True,
    output_pdf_sha256=sha(DELIVERY / f'{STEM}.pdf'))
(OUT / 'verification.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
print(json.dumps(receipt, indent=2))
