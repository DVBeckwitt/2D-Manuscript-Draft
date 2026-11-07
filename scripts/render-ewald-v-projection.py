"""Exact teaching figure: the rod-offset vector and its perpendicular distance.

Uses the alpha=30-degree schematic fixture in Ewald_Tilted_Rod_Examples.
All displayed geometry is an exact x-z section, in arbitrary reciprocal units.
"""
from pathlib import Path
import hashlib
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output' / 'ewald_v_projection'
DELIVERY = ROOT / 'output' / 'pdf'
STEM = 'Ewald_v_and_Perpendicular_Distance'
INK = '#233645'
MUTED = '#647581'
PURPLE = '#75469A'
TEAL = '#00867D'
BLUE = '#4A79AF'
ORANGE = '#C85F21'


def arrow(ax, start, end, color, width=2.1):
    ax.annotate('', end, start,
                arrowprops=dict(arrowstyle='-|>', color=color, lw=width,
                                mutation_scale=13, shrinkA=0, shrinkB=0),
                zorder=5)


def label(ax, text, xy, offset=(0, 0), color=INK, ha='left', size=12):
    return ax.annotate(text, xy, xytext=offset, textcoords='offset points',
                       color=color, ha=ha, va='center', fontsize=size,
                       zorder=8)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    DELIVERY.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 12,
                         'mathtext.fontset': 'dejavusans', 'pdf.fonttype': 42,
                         'svg.fonttype': 'none', 'text.color': INK})

    ki = np.array([-1., 0., -np.sqrt(3.)])
    q = np.array([1.5, 0., -np.sqrt(3.) / 2])
    d = np.array([.5, 0., np.sqrt(3.) / 2])
    v = ki + q
    radius = np.linalg.norm(ki)
    parallel = (v @ d) * d / (d @ d)
    perpendicular = v - parallel
    closest_L = -(v @ d) / (d @ d)
    closest = q + closest_L * d
    roots = np.sort(np.roots([d @ d, 2 * (v @ d), v @ v - radius**2]))
    intersections = q + roots[:, None] * d
    b2 = perpendicular @ perpendicular
    checks = {
        'projection_orthogonality': float(abs(perpendicular @ d)),
        'vector_sum': float(np.linalg.norm(v - parallel - perpendicular)),
        'distance_formula': float(abs(b2 - (v @ v - (v @ d)**2 / (d @ d)))),
        'closest_displacement': float(np.linalg.norm(closest + ki - perpendicular)),
        'ewald_radius': float(np.max(abs(np.linalg.norm(intersections + ki, axis=1) - radius))),
        'expected_roots': float(np.max(abs(roots - [1., 3.]))),
        'pythagoras': float(abs(v @ v - parallel @ parallel - b2)),
    }
    assert max(checks.values()) < 1e-12, checks
    assert np.allclose([v @ v, parallel @ parallel, b2], [7., 4., 3.], rtol=0, atol=1e-12)

    project = lambda a: np.asarray(a)[..., [0, 2]]
    E, O, A, P, B = project(-ki), np.zeros(2), project(q), project(closest), project(intersections[1])
    dhat = project(d / np.linalg.norm(d))
    bhat = project(perpendicular / np.sqrt(b2))

    fig = plt.figure(figsize=(12, 8.15), facecolor='white')
    fig.text(.045, .954, r'$\mathbf{v}$ locates $L=0$; $b$ is the distance to the rod',
             fontsize=19, weight='bold', va='top')
    fig.text(.045, .903, r'One fixed rod: $\mathbf{Q}(L)=\mathbf{q}+L\mathbf{d}$'
             r'     |     Ewald center: $E=-\mathbf{k}_i$     |     Radius: $K=|\mathbf{k}_i|$',
             fontsize=12, color=MUTED)
    axes = [fig.add_axes([.038, .357, .444, .501]),
            fig.add_axes([.526, .357, .444, .501])]
    for ax in axes:
        ax.add_patch(Circle(E, radius, facecolor='#F3F7FA', edgecolor='#AAC1D3', lw=1.1, zorder=0))
        rod = project(q + np.array([-.08, 4.3])[:, None] * d)
        ax.plot(rod[:, 0], rod[:, 1], color=MUTED, lw=1.2, zorder=2)
        ax.set_xlim(-1.25, 4.45)
        ax.set_ylim(-1.3, 3.96)
        ax.set_aspect('equal')
        ax.axis('off')
        ax.scatter(*E, s=25, color=INK, zorder=7)
        ax.scatter(*A, s=30, color=PURPLE, zorder=7)
        label(ax, r'$E$', E, (-12, 7), ha='right')
        label(ax, r'$A: L=0$', A, (1, -18), PURPLE, ha='center')
        ax.text(0., 3.15, 'Ewald sphere section', fontsize=10, color=MUTED)
    a, b = axes
    a.set_title('(a)  The endpoint determines the vector', fontsize=13, loc='left', pad=12, weight='bold')
    b.set_title('(b)  Resolve v into a right triangle', fontsize=13, loc='left', pad=12, weight='bold')

    arrow(a, E, O, MUTED, 1.55)
    arrow(a, O, A, MUTED, 1.55)
    arrow(a, E, A, PURPLE, 2.6)
    arrow(a, A, B, INK, 1.55)
    arrow(a, E, B, ORANGE, 2.3)
    a.scatter(*O, s=18, color=INK, zorder=7)
    a.scatter(*B, s=38, color=ORANGE, zorder=7)
    label(a, r'$O$', O, (-10, -9), ha='right')
    label(a, r'$\mathbf{k}_i$', (E + O) / 2, (-13, 4), MUTED, ha='right', size=15)
    label(a, r'$\mathbf{q}$', (O + A) / 2, (-10, -10), MUTED, size=15)
    label(a, r'$\mathbf{v}$', E + .52 * (A - E), (-15, 0), PURPLE, ha='right', size=17)
    label(a, r'$L_+\mathbf{d}$', A + .46 * (B - A), (17, -2), size=14)
    label(a, r'$\mathbf{k}_f(L_+)$', (E + B) / 2, (0, 14), ORANGE, ha='center', size=15)
    label(a, r'$B: L=L_+$', B, (8, 2), ORANGE, size=11)
    label(a, 'rod', project(q + 4.05 * d), (8, 2), MUTED, size=10)

    # Head-to-tail decomposition E->P->A: v = v_perp + v_parallel.
    arrow(b, E, A, PURPLE, 2.6)
    arrow(b, E, P, TEAL, 2.6)
    arrow(b, P, A, BLUE, 2.6)
    b.scatter(*P, s=36, color=TEAL, zorder=7)
    corner = np.array([P - .16 * bhat, P - .16 * bhat - .16 * dhat,
                       P - .16 * dhat])
    b.plot(corner[:, 0], corner[:, 1], color=TEAL, lw=1.2, zorder=6)
    label(b, r'$\mathbf{v}$', E + .55 * (A - E), (-15, 0), PURPLE, ha='right', size=17)
    label(b, r'$\mathbf{v}_{\perp}$', E + .48 * (P - E), (-2, 18), TEAL, ha='center', size=15)
    label(b, r'$|\mathbf{v}_{\perp}|=b$', E + .48 * (P - E), (-1, -20), TEAL, ha='center', size=12)
    label(b, r'$\mathbf{v}_{\parallel}$', (P + A) / 2, (21, -7), BLUE, size=15)
    label(b, r'$P$: closest point', P, (13, -4), TEAL, size=11)
    arrow(b, project(q + 3.0 * d), project(q + 3.78 * d), MUTED, 1.25)
    label(b, r'$+\mathbf{d}$', project(q + 3.62 * d), (9, 2), MUTED, size=12)

    fig.text(.056, .334, r'$\mathbf{v}=\mathbf{k}_i+\mathbf{q}$', fontsize=18, color=PURPLE)
    fig.text(.056, .289, r'$\mathbf{k}_f(L)=\mathbf{v}+L\mathbf{d}$', fontsize=18, color=ORANGE)
    fig.text(.056, .247, 'v ends at the rod\'s L = 0 point.\nThe orange arrow ends at an elastic crossing.',
             fontsize=11.5, linespacing=1.5, va='top')

    fig.text(.54, .334, r'$\mathbf{v}_{\parallel}=\dfrac{\mathbf{v}\cdot\mathbf{d}}{|\mathbf{d}|^2}\,\mathbf{d}$',
             fontsize=17, color=BLUE)
    fig.text(.54, .267, r'$|\mathbf{v}|^2=|\mathbf{v}_{\parallel}|^2+b^2$', fontsize=17)
    fig.text(.54, .191, r'$b^2=|\mathbf{v}|^2-\dfrac{(\mathbf{v}\cdot\mathbf{d})^2}{|\mathbf{d}|^2}$',
             fontsize=18, color=TEAL,
             bbox=dict(boxstyle='round,pad=.32', facecolor='#F2FAF8', edgecolor='#B3D8D2', lw=1))

    fig.add_artist(plt.Line2D([.045, .955], [.137, .137], transform=fig.transFigure, color='#D9E1E6', lw=1))
    fig.text(.045, .104, r'Moving along the rod changes only the parallel component.  The closest distance is $b$.',
             fontsize=12)
    fig.text(.045, .066, r'An infinite rod intersects the sphere exactly when $b\leq K$; equality gives tangency.',
             fontsize=12, color=TEAL)
    fig.text(.045, .026, 'Schematic geometry from the 30-degree example; arbitrary reciprocal units. '
             'Here: |v|² = 7, |v' + '\u2225' + '|² = 4, b² = 3, K² = 4.', fontsize=9, color=MUTED)

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    bounds = fig.bbox
    outside = []
    for item in fig.findobj(matplotlib.text.Text):
        if not item.get_visible() or not item.get_text():
            continue
        bb = item.get_window_extent(renderer)
        if bb.x0 < 0 or bb.y0 < 0 or bb.x1 > bounds.x1 or bb.y1 > bounds.y1:
            outside.append(item.get_text())
    assert not outside, outside
    for suffix in ('pdf', 'png', 'svg'):
        fig.savefig(DELIVERY / f'{STEM}.{suffix}', dpi=230, facecolor='white')
    plt.close(fig)
    np.savez(OUT / 'geometry.npz', ki=ki, q=q, d=d, v=v, v_parallel=parallel,
             v_perpendicular=perpendicular, closest_L=closest_L, closest_point=closest,
             roots=roots, intersections=intersections, b_squared=b2, radius=radius)
    caption = (
        'Vector v and the closest distance to an oriented reciprocal rod. '
        'All geometry is the exact x-z section of the schematic alpha=30-degree example '
        'in Ewald_Tilted_Rod_Examples, with ki=(-1,0,-sqrt(3)), '
        'q=(3/2,0,-sqrt(3)/2), d=(1/2,0,sqrt(3)/2) and K=2. '
        '(a) O is the reciprocal-space origin, E=-ki is the sphere center, '
        'A=q is the L=0 rod point, and B=q+L_plus*d is the L_plus=3 crossing. '
        'Gray arrows E->O and O->A construct v=ki+q (purple, E->A). '
        'Adding the dark A->B arrow L_plus*d yields the orange outgoing vector '
        'kf(L_plus)=v+L_plus*d of length K. Algebraically v=kf(0), but this example\'s '
        'L=0 point lies outside the sphere and is not an elastic solution. '
        '(b) P=q+2d is the closest point on the rod to E. '
        'The teal E->P arrow v_perpendicular and blue P->A arrow v_parallel '
        'sum to v and meet at a right angle. Their lengths obey Pythagoras. '
        'The parallel vector is (v dot d)d/|d|^2, so '
        'b^2=|v|^2-(v dot d)^2/|d|^2=7-4=3. '
        'The formula holds for every nonzero d, without assuming a unit vector. '
        'b<=K characterizes intersection of the infinite rod, independently of '
        'additional physical branch or detector acceptance. Both panels use identical scale. '
        'No measured data, fitted parameters or intensity are shown.\n'
    )
    (OUT / 'caption.txt').write_text(caption, encoding='utf-8')
    receipt = {'schematic': True, 'checks_absolute_residuals': checks,
               'tolerance': 1e-12, 'closest_L': float(closest_L), 'roots': roots.tolist(),
               'v_squared': float(v @ v), 'parallel_squared': float(parallel @ parallel),
               'b_squared': float(b2), 'radius_squared': float(radius**2),
               'text_outside_canvas': outside, 'actual_pdf_visual_review': 'pending',
               'pdf_sha256': hashlib.sha256((DELIVERY / f'{STEM}.pdf').read_bytes()).hexdigest()}
    (OUT / 'verification.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
