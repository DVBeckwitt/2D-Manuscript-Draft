"""Exact zero-tilt teaching example distinguishing b from the basal rod offset."""
from pathlib import Path
import hashlib
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output' / 'ewald_b_versus_qhk'
DELIVERY = ROOT / 'output' / 'pdf'
STEM = 'Ewald_b_Differs_From_qhk'
INK, GRAY = '#233645', '#71818D'
PURPLE, TEAL, BLUE = '#75469A', '#00867D', '#306EAC'


def arrow(ax, start, end, color, width=2.2):
    ax.annotate('', end, start, arrowprops=dict(arrowstyle='-|>', color=color,
                lw=width, mutation_scale=13, shrinkA=0, shrinkB=0), zorder=5)


def label(ax, text, xy, offset, color=INK, ha='left', size=12):
    ax.annotate(text, xy, xytext=offset, textcoords='offset points',
                color=color, ha=ha, va='center', fontsize=size, zorder=8)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    DELIVERY.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 12,
                         'mathtext.fontset': 'dejavusans', 'pdf.fonttype': 42,
                         'svg.fonttype': 'none', 'text.color': INK})
    ki = np.array([-1., 0., -np.sqrt(3.)])
    q = np.array([np.sqrt(3.), 0., 0.])
    d = np.array([0., 0., 1.])
    v = ki + q
    ki_perp = ki - (ki @ d) * d / (d @ d)
    v_perp = v - (v @ d) * d / (d @ d)
    closest_L = -(v @ d) / (d @ d)
    closest = q + closest_L * d
    K = np.linalg.norm(ki)
    b = np.linalg.norm(v_perp)
    roots = np.sort(np.roots([d @ d, 2 * (v @ d), v @ v - K**2]))
    crossings = q + roots[:, None] * d
    residuals = {
        'q_perpendicular_to_rod': float(abs(q @ d)),
        'v_perpendicular_to_rod': float(abs(v_perp @ d)),
        'vector_projection_identity': float(np.linalg.norm(v_perp - q - ki_perp)),
        'closest_point_identity': float(np.linalg.norm(closest + ki - v_perp)),
        'b_squared_formula': float(abs(b*b - (v @ v - (v @ d)**2 / (d @ d)))),
        'expected_b': float(abs(b - (np.sqrt(3.) - 1))),
        'ewald_crossings': float(np.max(abs(np.linalg.norm(crossings + ki, axis=1) - K))),
        'origin_on_sphere': float(abs(np.linalg.norm(ki) - K)),
    }
    assert max(residuals.values()) < 1e-12
    assert abs(b - np.linalg.norm(q)) > .99
    p2 = lambda a: np.asarray(a)[..., [0, 2]]
    O, E, A, P = np.zeros(2), p2(-ki), p2(q), p2(closest)

    fig = plt.figure(figsize=(10, 6.6), facecolor='white')
    fig.text(.04, .95, 'Same rod, two different perpendicular distances', fontsize=19, weight='bold')
    fig.text(.04, .906, 'The beam is oblique to the rod in this example.', fontsize=12, color=GRAY)
    ax = fig.add_axes([.024, .14, .564, .72])
    ax.add_patch(Circle(E, K, facecolor='#F3F7FA', edgecolor='#ABC2D5', lw=1.2, zorder=0))
    ax.plot([A[0], A[0]], [-.53, 3.95], color=INK, lw=1.45, zorder=2)
    arrow(ax, [A[0], 3.64], [A[0], 3.94], INK, 1.45)
    label(ax, r'rod direction $\mathbf{d}$', [A[0], 3.84], (8, 0), size=11)
    arrow(ax, E, O, GRAY, 1.45)
    arrow(ax, E, A, PURPLE, 1.9)
    arrow(ax, O, A, BLUE, 3.)
    arrow(ax, E, P, TEAL, 3.)
    ax.scatter([O[0], E[0], A[0], P[0]], [O[1], E[1], A[1], P[1]],
               s=[25, 30, 25, 25], color=[INK, INK, BLUE, TEAL], zorder=7)
    for point, color, vertical_offset in [(A, BLUE, -.12), (P, TEAL, .12)]:
        corner = np.array([point + [-.12, 0], point + [-.12, vertical_offset],
                           point + [0, vertical_offset]])
        ax.plot(corner[:, 0], corner[:, 1], color=color, lw=1, zorder=6)
    label(ax, r'$O$', O, (-9, -8), ha='right', size=14)
    label(ax, r'$A$', A, (12, 9), BLUE, size=13)
    label(ax, r'$E$', E, (-10, 11), ha='right', size=14)
    label(ax, r'$P$', P, (10, -1), TEAL, size=13)
    label(ax, r'$\mathbf{q}_{hk}$', (O + A) / 2, (0, -32), BLUE, ha='center', size=17)
    label(ax, r'$\mathbf{v}_{\perp}$', (E + P) / 2, (0, 18), TEAL, ha='center', size=16)
    label(ax, r'$\mathbf{v}$', (E + A) / 2, (11, 0), PURPLE, size=16)
    label(ax, r'$\mathbf{k}_i$', (E + O) / 2, (-12, 0), GRAY, ha='right', size=15)
    ax.text(-.2, 2.97, 'Ewald sphere section', color=GRAY, fontsize=11)
    ax.text(-.2, 2.67, r'$K=2$', color=GRAY, fontsize=12)
    ax.set_xlim(-1.25, 3.3)
    ax.set_ylim(-.64, 4.04)
    ax.set_aspect('equal')
    ax.axis('off')

    fig.text(.623, .78, 'From the origin O', fontsize=15, weight='bold', color=BLUE)
    fig.text(.623, .714, r'$|\mathbf{q}_{hk}|=\sqrt{3}\approx1.732$', fontsize=19, color=BLUE)
    fig.text(.623, .666, 'The long blue arrow reaches the rod.', fontsize=11)
    fig.text(.623, .57, 'From the sphere center E', fontsize=15, weight='bold', color=TEAL)
    fig.text(.623, .503, r'$b=|\mathbf{v}_{\perp}|$', fontsize=19, color=TEAL)
    fig.text(.623, .442, r'$b=\sqrt{3}-1\approx0.732$', fontsize=19, color=TEAL)
    fig.text(.623, .394, 'The short teal arrow reaches the rod.', fontsize=11)
    fig.text(.623, .278, 'Both arrows are perpendicular\nto the same rod.\nTheir starting points differ.',
             fontsize=13, linespacing=1.5, va='top')
    fig.add_artist(plt.Line2D([.04, .96], [.127, .127], transform=fig.transFigure, color='#D9E1E6', lw=1))
    fig.text(.04, .08, r'$\mathbf{v}_{\perp}=\mathbf{q}_{hk}+\mathbf{k}_{i,\perp}$', fontsize=17)
    fig.text(.44, .08, r'Here $\mathbf{k}_{i,\perp}=(-1,0,0)$, so the teal arrow is shorter by 1.', fontsize=12)
    fig.text(.04, .025, r'Schematic $x$-$z$ section; arbitrary reciprocal units.  '
             r'$\mathbf{q}_{hk}=(\sqrt{3},0,0)$,  $\mathbf{d}=(0,0,1)$,  '
             r'$\mathbf{k}_i=(-1,0,-\sqrt{3})$,  $E=-\mathbf{k}_i$.', fontsize=9, color=GRAY)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    outside = []
    for text in fig.findobj(matplotlib.text.Text):
        if text.get_visible() and text.get_text():
            bb = text.get_window_extent(renderer)
            if bb.x0 < 0 or bb.y0 < 0 or bb.x1 > fig.bbox.x1 or bb.y1 > fig.bbox.y1:
                outside.append(text.get_text())
    assert not outside, outside
    for ext in ('pdf', 'png', 'svg'):
        fig.savefig(DELIVERY / f'{STEM}.{ext}', dpi=240, facecolor='white')
    plt.close(fig)
    np.savez(OUT / 'geometry.npz', ki=ki, q_hk=q, d=d, v=v, ki_perp=ki_perp,
             v_perp=v_perp, closest_L=closest_L, closest=closest, K=K, b=b,
             roots=roots, crossings=crossings)
    caption = (
        'Distinct perpendicular distances to one reciprocal rod. The alpha=0 schematic '
        'from Ewald_Tilted_Rod_Examples uses q_hk=(sqrt(3),0,0), d=(0,0,1), '
        'ki=(-1,0,-sqrt(3)) and K=2 in arbitrary reciprocal units. '
        'The blue O->A vector q_hk runs from the reciprocal-space origin to the L=0 point '
        'of Q(L)=q_hk+Ld and has length sqrt(3). The teal E->P vector v_perp runs '
        'from the sphere center E=-ki to its closest rod point P, at L=sqrt(3), '
        'and has length b=sqrt(3)-1. Right-angle marks identify both distances as '
        'perpendicular to the rod. The gray incident vector E->O and blue q_hk '
        'sum to the purple E->A vector v. In this case ki_perp=(-1,0,0), hence '
        'v_perp=q_hk+ki_perp differs from q_hk. The pale circle is the exact Ewald '
        'sphere section. The long dark line is the rod; the arrow indicates increasing L. '
        'This is a geometric teaching example, not measured data or a fitted structure.\n'
    )
    (OUT / 'caption.txt').write_text(caption, encoding='utf-8')
    report = {'schematic': True, 'absolute_residuals': residuals, 'tolerance': 1e-12,
              'b': float(b), 'q_hk_length': float(np.linalg.norm(q)),
              'difference': float(np.linalg.norm(q) - b), 'K': float(K),
              'text_outside_canvas': outside, 'actual_pdf_visual_review': 'pending',
              'pdf_sha256': hashlib.sha256((DELIVERY / f'{STEM}.pdf').read_bytes()).hexdigest()}
    (OUT / 'verification.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
