"""Split the mosaic panels and clarify the fixed-radius Ewald selection.

Original c,d become a,b in Mosaicity. Original e is the single Ewald view.
The six-panel source and numerical geometry remain unchanged. Both figures use
qualitative density contrast; Figure 7 adds a depth-cued cut and sphere guides.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import shutil

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/figure7_gz_labels_20261012'
SOURCE = ROOT / 'scripts/render-figure7-fibre.py'
spec = importlib.util.spec_from_file_location('mosaic_source', SOURCE)
mosaic = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mosaic)
SELECTED = '#00616c'
CONTINUATION = '#5a949b'
DISPLAY_GAIN = 3000.


def selection_colors(g, l, base):
    """Exaggerate the display contrast, preserving component probabilities."""
    g, l = np.broadcast_arrays(g, l)
    total = g + l
    mix = (g[..., None] * np.array(mosaic.to_rgb(mosaic.PURPLE)) +
           l[..., None] * np.array(mosaic.to_rgb(mosaic.AMBER))) / total[..., None]
    relative = np.clip(total / mosaic.REFERENCE, 0., 1.)
    strength = .18 + .80 * np.log1p(DISPLAY_GAIN * relative) / np.log1p(DISPLAY_GAIN)
    return strength[..., None] * mix + (1 - strength[..., None]) * np.asarray(base)


def band_colors(g, l, base):
    """Increase saturation of the band and cap without changing their weights."""
    g, l = np.broadcast_arrays(g, l)
    total = g + l
    mix = (g[..., None] * np.array(mosaic.to_rgb(mosaic.PURPLE)) +
           l[..., None] * np.array(mosaic.to_rgb(mosaic.AMBER))) / total[..., None]
    relative = np.clip(total / mosaic.REFERENCE, 0., 1.)
    strength = .28 + .70 * np.log1p(DISPLAY_GAIN * relative) / np.log1p(DISPLAY_GAIN)
    return strength[..., None] * mix + (1 - strength[..., None]) * np.asarray(base)


def sphere_illumination(ax, center, radius, color, zorder, opacity):
    """Orthographic spherical lighting for shape only, independent of density."""
    coordinate = np.linspace(-1., 1., 501)
    x, y = np.meshgrid(coordinate, coordinate)
    inside = x * x + y * y <= 1.
    z = np.sqrt(np.maximum(0., 1. - x * x - y * y))
    light = np.array([-.35, .50, .78])
    light /= np.linalg.norm(light)
    diffuse = np.clip(x * light[0] + y * light[1] + z * light[2], 0., 1.)
    white_fraction = .65 * (.15 + .75 * diffuse)
    rgb = np.array(mosaic.to_rgb(color))
    rgba = np.empty((*x.shape, 4))
    rgba[..., :3] = (1. - white_fraction[..., None]) * rgb + white_fraction[..., None]
    rgba[..., 3] = inside * opacity
    cx, cy = mosaic.project(center)
    ax.imshow(rgba, origin='lower', extent=(cx - radius, cx + radius, cy - radius, cy + radius),
              interpolation='bilinear', zorder=zorder)


def depth_guide(ax, points, center, radius, color):
    projected = mosaic.project(points)
    depth = (.5 * (points[:-1] + points[1:]) - center) @ mosaic.EYE
    near = .5 + .5 * np.tanh(4 * depth / radius)
    ink = np.array(mosaic.to_rgb(color))
    pale = np.array(mosaic.to_rgb('#edf1f4'))
    colors = near[:, None] * ink + (1 - near[:, None]) * pale
    ax.add_collection(mosaic.LineCollection(np.stack([projected[:-1], projected[1:]], axis=1),
                      colors=colors, linewidths=.4 + .15 * near, zorder=2))


def selection_clarity(ax, theta0, letter):
    ax.set(xlim=(-3.80, 1.93), ylim=(-2.49, 2.10), aspect='equal')
    ax.axis('off')
    original_colors = mosaic.color_weights
    mosaic.color_weights = selection_colors
    try:
        grid, _, _ = mosaic.surface(ax, theta0, with_ewald=True)
    finally:
        mosaic.color_weights = original_colors
    # Remove the zero-tilt ring, which competes with the actual Ewald cut.
    for line in list(ax.lines):
        line.remove()
    for patch in ax.patches:
        patch.set_facecolor('none')
    sphere_illumination(ax, np.zeros(3), mosaic.Q, '#c5cfd6', 0, 1.)
    sphere_illumination(ax, mosaic.EC, mosaic.K, '#83abc5', 1, .45)
    # One exact great-circle guide per sphere supplies curvature without a grid.
    t = np.linspace(-np.pi, np.pi, 361)
    eq = mosaic.EC + mosaic.K * np.column_stack([np.cos(t), np.sin(t), np.zeros_like(t)])
    meridian = mosaic.Q * np.column_stack([np.sin(t), np.zeros_like(t), np.cos(t)])
    depth_guide(ax, eq, mosaic.EC, mosaic.K, '#a1b8c6')
    depth_guide(ax, meridian, np.zeros(3), mosaic.Q, '#b5bec6')
    mid = .5 * (mosaic.TRACE[:-1] + mosaic.TRACE[1:])
    front = (mid - mosaic.EC) @ mosaic.EYE >= 0
    theta = np.arccos(np.clip(mid[:, 2] / np.linalg.norm(mid, axis=1), -1, 1))
    keep = (theta >= max(0., theta0 - mosaic.AMAX)) & (theta <= theta0 + mosaic.AMAX)
    depth = (mid - mosaic.EC) @ mosaic.EYE
    near = .5 + .5 * np.tanh(4 * depth / mosaic.K)
    selected_colors = near[:, None] * np.array(mosaic.to_rgb(SELECTED)) + (1 - near[:, None]) * np.array(mosaic.to_rgb('#7fa3ac'))
    continuation_colors = near[:, None] * np.array(mosaic.to_rgb(CONTINUATION)) + (1 - near[:, None]) * np.array(mosaic.to_rgb('#91afb7'))
    colors = np.where(keep[:, None], selected_colors, continuation_colors)
    widths = np.where(keep, 1.35 + 1.60 * near, .75 + .30 * near)
    projected = mosaic.project(mosaic.TRACE)
    segments = np.stack([projected[:-1], projected[1:]], axis=1)
    cut = mosaic.LineCollection(segments, colors=colors, linewidths=widths,
                               capstyle='round', zorder=8)
    ax.add_collection(cut)
    assert len(cut.get_segments()) == len(mid)
    candidates = np.flatnonzero(keep & front)
    anchor_index = int(candidates[len(candidates) // 2])
    anchor = mosaic.TRACE[anchor_index]
    ax.annotate(r'$\mathcal{C}$', xy=mosaic.project(anchor), xytext=(10, 4),
                textcoords='offset points', fontsize=12, color=SELECTED,
                ha='left', va='center', zorder=10)
    ax.plot(0, 0, 'o', ms=2, color=mosaic.INK, zorder=9)
    ax.text(.07, -.11, 'O', fontsize=8, zorder=9)
    ce = mosaic.project(mosaic.EC)
    ax.plot(*ce, 'o', ms=2.2, color=mosaic.BLUE, zorder=9)
    ax.text(ce[0] - .08, ce[1] - .16, 'E', fontsize=8, color=mosaic.BLUE, zorder=9)
    mosaic.ARRAYS.update({f'{letter}_surface': grid,
                         f'{letter}_intersection_emphasis': keep,
                         f'{letter}_intersection_front': front,
                         f'{letter}_intersection_depth': depth,
                         f'{letter}_ewald_guide': eq, f'{letter}_bragg_guide': meridian})
    mosaic.AUDIT['checks'].update({
        f'{letter}_all_intersection_segments_drawn_once': len(cut.get_segments()) == len(mid),
        f'{letter}_all_intersection_segments_solid': True,
        f'{letter}_ewald_guide_sphere_residual': float(np.max(abs(np.linalg.norm(eq - mosaic.EC, axis=1) - mosaic.K))),
        f'{letter}_bragg_guide_sphere_residual': float(np.max(abs(np.linalg.norm(meridian, axis=1) - mosaic.Q))),
        f'{letter}_emphasis_polar_range_deg': [float(max(0., theta0 - mosaic.AMAX) / mosaic.DEG),
                                             float((theta0 + mosaic.AMAX) / mosaic.DEG)],
        f'{letter}_selected_exit_kz_min': float(np.min((mosaic.TRACE[:-1][keep] + mosaic.KI)[:, 2])),
        f'{letter}_curve_label_anchor_index': anchor_index,
        f'{letter}_curve_label_anchor_Q': anchor.tolist(),
        f'{letter}_curve_label_on_selected_near_side': bool(keep[anchor_index] and front[anchor_index])})


def make_row(draw, originals, height, xspan, yspan, selected=False):
    width, scale, bottom = 7.2, .53, .38
    fig = mosaic.plt.figure(figsize=(width, height), facecolor='white')
    for cx, theta0, original, letter, title in zip(
            [1.85, 5.35], [50 * mosaic.DEG, 0.], originals, 'ab',
            ['Non-specular', r'$(00\ell)$']):
        fig.text(cx / width, .965, title, ha='center', va='top', fontsize=10)
        ax = fig.add_axes([(cx - xspan * scale / 2) / width, bottom / height,
                           xspan * scale / width, yspan * scale / height])
        draw(ax, theta0, original)
        for label in ax.texts:
            label.set_text(label.get_text().replace("Q_z", "G_z"))
        fig.text((cx - 1.54) / width, (bottom + yspan * scale - .05) / height,
                 f'({letter})', ha='left', va='top', fontsize=10)
    handles = [mosaic.Patch(facecolor=mosaic.PURPLE, edgecolor='none', label='Gaussian'),
               mosaic.Patch(facecolor=mosaic.AMBER, edgecolor='none', label='Lorentzian')]
    if selected:
        handles.append(mosaic.Line2D([0], [0], color=SELECTED, lw=3.3,
                                     label='Selected intersection'))
    fig.legend(handles=handles, loc='lower center', bbox_to_anchor=(.5, .008),
               ncol=len(handles), frameon=False, fontsize=8.5,
               columnspacing=2., handlelength=1.8, handletextpad=.6)
    return fig


def check_text(fig):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    bad = []
    for text in fig.findobj(mosaic.matplotlib.text.Text):
        if text.get_visible() and text.get_text():
            bb = text.get_window_extent(renderer)
            if bb.width > 0 and (bb.x0 < -.5 or bb.y0 < -.5 or
                                bb.x1 > fig.bbox.width + .5 or bb.y1 > fig.bbox.height + .5):
                bad.append(text.get_text())
    assert not bad, bad
    return bad


def make_single_selection():
    width, height, scale, bottom = 5.4, 3.3, .60, .38
    xspan, yspan, center = 5.73, 4.59, width / 2
    fig = mosaic.plt.figure(figsize=(width, height), facecolor='white')
    ax = fig.add_axes([(center - xspan * scale / 2) / width, bottom / height,
                      xspan * scale / width, yspan * scale / height])
    selection_clarity(ax, 50 * mosaic.DEG, 'e')
    fig.legend(handles=[
        mosaic.Patch(facecolor=mosaic.PURPLE, edgecolor='none', label='Gaussian'),
        mosaic.Patch(facecolor=mosaic.AMBER, edgecolor='none', label='Lorentzian'),
        mosaic.Line2D([0], [0], color=SELECTED, lw=2.8, label='Ewald cut')],
        loc='lower center', bbox_to_anchor=(.5, .008), ncol=3, frameon=False,
        fontsize=8.5, columnspacing=1.5, handlelength=1.8, handletextpad=.6)
    return fig


def main(ewald_only=False, band_only=False):
    OUT.mkdir(parents=True, exist_ok=True)
    original_colors = mosaic.color_weights
    mosaic.color_weights = band_colors
    try:
        band = make_row(mosaic.sweep, 'cd', 2.95, 4.24, 3.97)
    finally:
        mosaic.color_weights = original_colors
    selection = make_single_selection()
    alpha = np.linspace(0, np.pi, 3601)
    gaussian, lorentzian = mosaic.probability(alpha)
    mosaic.ARRAYS.update(tilt_full=alpha, weighted_gaussian=gaussian,
                         weighted_lorentzian=lorentzian, probability_sum=gaussian + lorentzian,
                         intersection_Q=mosaic.TRACE, incident_ki=mosaic.KI,
                         ewald_center=mosaic.EC, camera=mosaic.CAMERA, eye=mosaic.EYE)
    original = np.load(ROOT / 'output/mosaic_fibre_revision_20260930/figure7/drawn_arrays.npz')
    # The original verifier compares both band/cap surfaces with their Ewald
    # counterparts. Use the archived axial surface only for that legacy check.
    # It is excluded from the current figure and its exported drawing arrays.
    mosaic.ARRAYS['f_surface'] = original['f_surface']
    try:
        mosaic.verify(band)
    finally:
        del mosaic.ARRAYS['f_surface']
    mosaic.AUDIT['checks']['axial_crossrow_reference'] = 'Archived surface, validation only; absent from Figure 7.'
    identities = {key: bool(np.array_equal(value, original[key]))
                  for key, value in mosaic.ARRAYS.items() if key in original.files}
    assert all(identities.values()), identities
    mosaic.AUDIT['checks']['retained_arrays_identical_to_six_panel_original'] = identities
    mosaic.AUDIT['checks']['selection_out_of_canvas_text'] = check_text(selection)
    mosaic.AUDIT['render'] = {
        'band_cap_inches': list(band.get_size_inches()),
        'ewald_selection_inches': list(selection.get_size_inches()),
        'reciprocal_scale_inches_per_unit': {'band_cap': .53, 'ewald_selection': .60},
        'panel_mapping': {'c': 'band_cap(a)', 'd': 'band_cap(b)',
                          'e': 'single non-specular Ewald selection'},
        'removed_panels': ['original a', 'original b', 'original f / preceding Figure 7(b)'],
        'geometry': 'Unchanged parameters, camera, drawing arrays and limits.',
        'band_cap_shading': 'Weighted component RGB mixture preserved. Common exaggerated display strength = '
                            '0.28 + 0.70 log1p(3000 A/f_m(0))/log1p(3000). Qualitative orientation density.',
        'ewald_shading': 'Weighted component RGB mixture preserved. Exaggerated common display strength = '
                         '0.18 + 0.80 log1p(3000 A/f_m(0))/log1p(3000). Qualitative orientation density.',
        'intersection_styles': 'Continuous solid curve, one pass per segment. Smooth tanh depth fading '
                               'and thickness relative to the Ewald center. No dashes or white understrokes.',
        'shape_cues': 'Orthographic spherical illumination and one exact great-circle guide per sphere. '
                      'Curve symbol C replaces the leader; zero-tilt ring removed. Shape cues carry no intensity weights.',
        'display_window': 'Polar angle within 34 degrees of reference. Full-domain probability and cone integral.'}
    exports = []
    figures = [] if band_only else [(selection, 'Mosaic_Ewald_Selection', 'mosaic_ewald_selection_journal.pdf')]
    if not ewald_only:
        figures.insert(0, (band, 'Mosaic_Band_and_Cap', 'mosaic_band_cap_journal.pdf'))
    for fig, stem, asset in figures:
        for ext in ['pdf', 'svg', 'png']:
            fig.savefig(OUT / f'{stem}.{ext}', dpi=600 if ext != 'png' else 200,
                        facecolor='white')
        shutil.copyfile(OUT / f'{stem}.pdf', ROOT / 'figures/mosaic' / asset)
        exports.append({'asset': f'figures/mosaic/{asset}',
                        'sha256': hashlib.sha256((OUT / f'{stem}.pdf').read_bytes()).hexdigest()})
        mosaic.plt.close(fig)
    if ewald_only:
        mosaic.plt.close(band)
    if band_only:
        mosaic.plt.close(selection)
    else:
        standalone = ROOT / 'output/pdf/Figure_7_Ewald_Selection.pdf'
        standalone.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(OUT / 'Mosaic_Ewald_Selection.pdf', standalone)
    np.savez_compressed(OUT / 'drawn_arrays.npz', **mosaic.ARRAYS)
    mosaic.AUDIT['renderer_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    mosaic.AUDIT['source_renderer_sha256'] = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
    mosaic.AUDIT['exports'] = exports
    (OUT / 'artwork_verification.json').write_text(json.dumps(mosaic.AUDIT, indent=2) + '\n')
    print(json.dumps({'exports': exports, 'retained_arrays': len(identities),
                      'identical': all(identities.values()), 'text_bounds': 'PASS'}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--ewald-only', action='store_true', help='Preserve the installed Figure 6 PDF.')
    scope.add_argument('--band-only', action='store_true', help='Preserve the installed Figure 7 PDF.')
    args = parser.parse_args()
    main(ewald_only=args.ewald_only, band_only=args.band_only)
