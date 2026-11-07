"""Standalone proposal: two crossing rods select different structural coordinates.

Schematic geometry follows Ewald_Tilted_Rod_Examples. The profile is a defined
four-repeat, unit-amplitude teaching model, not a measured or fitted material.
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
OUT = ROOT / 'output' / 'ewald_L_selection_proposal'
DELIVERY = ROOT / 'output' / 'pdf'
STEM = 'Ewald_L_Selection_Proposal'
COLORS = ['#087F83', '#D46925']
INK = '#253746'
BLUE = '#457FA8'
GRAY = '#8C969D'
KI = np.array([-1., 0., -np.sqrt(3.)])
Q0 = np.array([np.sqrt(3.), 0., 0.])
D0 = np.array([0., 0., 1.])
N = 4


def state(degrees):
    a = np.deg2rad(degrees)
    rot = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0],
                    [-np.sin(a), 0, np.cos(a)]])
    q, d = rot @ Q0, rot @ D0
    A, B, C = d @ d, d @ (KI + q), q @ q + 2 * KI @ q
    roots = np.array([(-B - np.sqrt(B*B-A*C))/A,
                      (-B + np.sqrt(B*B-A*C))/A])
    points = q + roots[:, None] * d
    residual = np.max(abs(np.linalg.norm(points + KI, axis=1) - np.linalg.norm(KI)))
    independent = np.sort(np.roots([A, 2*B, C]))
    assert residual < 1e-12
    assert np.max(abs(independent - roots)) < 1e-12
    assert abs(q @ d) < 1e-12
    return q, d, roots, points, float(residual)


def intensity(L):
    L = np.asarray(L)
    amplitude = np.exp(2j*np.pi*L[..., None]*np.arange(N)).sum(axis=-1)
    return abs(amplitude)**2/N**2


def annotate(ax, text, point, offset, color=INK, ha='left'):
    return ax.annotate(text, point, xytext=offset, textcoords='offset points',
                       ha=ha, va='center', fontsize=10, color=color)


def geometry_panel(ax, index, degrees, values):
    q, d, roots, points, _ = values
    color = COLORS[index]
    center = -KI[[0, 2]]
    ax.add_patch(Circle(center, 2, facecolor='#ECF3F8', edgecolor=BLUE,
                        linewidth=1, zorder=0))
    rod_L = np.array([-.6, 4.15]) if index == 0 else np.array([-.25, 4.05])
    rod = (q + rod_L[:, None]*d)[:, [0, 2]]
    ax.plot(rod[:, 0], rod[:, 1], color=color, linewidth=1.65, zorder=2)
    ax.scatter([0], [0], s=15, color=INK, zorder=4)
    annotate(ax, r'$O$', [0, 0], [-7, -9], ha='right')
    ax.scatter(*center, s=17, marker='+', color=BLUE, linewidths=1, zorder=4)
    annotate(ax, r'$E$', center, [-7, 3], BLUE, 'right')
    ax.scatter(*points[0, [0, 2]], s=26, color=GRAY, edgecolor='white', linewidth=.5, zorder=5)
    ax.scatter(*points[1, [0, 2]], s=50, marker='o' if index == 0 else 's',
               color=color, edgecolor='white', linewidth=.6, zorder=6)
    ax.annotate('', points[1, [0, 2]], center,
                arrowprops=dict(arrowstyle='->', color=color, linewidth=.85,
                                shrinkA=3, shrinkB=5), zorder=3)
    if index == 0:
        annotate(ax, r'$L_+=3.59$', points[1, [0, 2]], [10, 7], color)
        fixed = (q + 3*d)[[0, 2]]
        ax.scatter(*fixed, s=38, marker='D', facecolor='white', edgecolor=color,
                   linewidth=1, zorder=6)
        annotate(ax, r'$L=3$', fixed, [-22, 1], color, 'right')
        annotate(ax, 'inside', fixed, [-22, -12], GRAY, 'right')
        annotate(ax, r'$L_-=-0.13$', points[0, [0, 2]], [10, -12], GRAY)
        ax.text(-.85, 3.95, 'Ewald section', color=BLUE, fontsize=9)
    else:
        annotate(ax, r'$L_+=3$', points[1, [0, 2]], [8, 7], color)
        annotate(ax, r'$L_-=1$', points[0, [0, 2]], [9, -11], GRAY)
        # Exact original rod direction, translated only as a visual angle guide.
        ax.plot([q[0], q[0]], [q[2], q[2]+1.0], color=GRAY, lw=.65,
                ls=(0, (3, 3)), zorder=1)
        theta = np.linspace(0, np.deg2rad(degrees), 50)
        arc = q[[0, 2]] + .74*np.stack([np.sin(theta), np.cos(theta)], axis=-1)
        ax.plot(arc[:, 0], arc[:, 1], color=color, lw=.8)
        annotate(ax, r'$\alpha$', q[[0, 2]] + [.21, .78], [-1, 7], color)
    ax.set_xlim(-1.35, 4.15)
    ax.set_ylim(-1.35, 4.35)
    ax.set_aspect('equal')
    ax.axis('off')
    ax.set_title(fr'({chr(97+index)})  $\alpha={degrees}^\circ$', loc='left', pad=5, fontsize=11)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    DELIVERY.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':10,
                         'mathtext.fontset':'dejavusans', 'pdf.fonttype':42,
                         'svg.fonttype':'none', 'axes.labelcolor':INK,
                         'text.color':INK, 'axes.edgecolor':INK,
                         'xtick.color':INK, 'ytick.color':INK})
    states = [state(a) for a in [0, 30]]
    selected = np.array([s[2][1] for s in states])
    strengths = intensity(selected)
    L = np.linspace(2.58, 3.87, 1101)
    S = intensity(L)
    pair = (N + 2*sum((N-m)*np.cos(2*np.pi*m*L) for m in range(1,N)))/N**2
    assert np.max(abs(pair-S)) < 1e-12
    assert np.allclose(selected, [np.sqrt(3)+np.sqrt(2*np.sqrt(3)), 3], atol=1e-12, rtol=0)
    assert abs(strengths[1]-1) < 1e-12
    fig = plt.figure(figsize=(9.2, 3.45), facecolor='white')
    axes = [fig.add_axes([.025, .18, .285, .70]),
            fig.add_axes([.335, .18, .285, .70]),
            fig.add_axes([.737, .265, .245, .57])]
    for i, (a, s) in enumerate(zip([0,30], states)):
        geometry_panel(axes[i], i, a, s)
    ax = axes[2]
    ax.plot(L, S, color=INK, lw=1.25)
    for i, (ell, height) in enumerate(zip(selected, strengths)):
        ax.plot([ell, ell], [0, height], color=COLORS[i], lw=.9, ls=(0,(3,3)))
        ax.scatter([ell], [height], s=50, marker='o' if i==0 else 's',
                   color=COLORS[i], edgecolor='white', linewidth=.6, zorder=5)
    ax.annotate(r'$\alpha=30^\circ$', [selected[1], strengths[1]], xytext=[10,-2],
                textcoords='offset points', color=COLORS[1], va='top', fontsize=10)
    ax.annotate(r'$\alpha=0^\circ$', [selected[0], strengths[0]], xytext=[-2,21],
                textcoords='offset points', color=COLORS[0], ha='center', fontsize=10)
    ax.set_xlim(L[0], L[-1])
    ax.set_ylim(0, 1.12)
    ax.set_xticks([3, 3.59], [r'$3$', r'$3.59$'])
    ax.set_yticks([0, .5, 1], [r'$0$', r'$0.5$', r'$1$'])
    ax.set_xlabel(r'$L$', labelpad=3)
    ax.set_ylabel(r'$S_{hk}(L)/S_{\mathrm{max}}$', labelpad=5)
    ax.spines[['top','right']].set_visible(False)
    ax.spines[['left','bottom']].set_linewidth(.7)
    ax.tick_params(width=.7, length=3, labelsize=9)
    ax.set_title('(c)  Structural intensity', loc='left', pad=14, fontsize=11)
    fig.text(.320, .135, 'Both rods intersect the same sphere.', ha='center', fontsize=10.5)
    fig.text(.320, .067, r'The selected $L$ changes with orientation.', ha='center', fontsize=10.5)
    fig.text(.859, .083, 'Illustrative four-repeat profile', ha='center', color=GRAY, fontsize=9)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    outside = []
    for artist in fig.findobj(matplotlib.text.Text):
        if not artist.get_visible() or not artist.get_text():
            continue
        box = artist.get_window_extent(renderer)
        if box.x0 < 0 or box.y0 < 0 or box.x1 > fig.bbox.width or box.y1 > fig.bbox.height:
            outside.append(artist.get_text())
    assert not outside, outside
    for ext in ['pdf', 'svg', 'png']:
        fig.savefig(DELIVERY / f'{STEM}.{ext}', dpi=240, facecolor='white')
    plt.close(fig)
    caption = (
        'Why the Ewald-selected coordinate L must be calculated. '
        '(a,b) Exact xz sections for the same reciprocal rod before and after a 30-degree '
        'rotation about y, with beta=0 and one fixed incident wavevector. The blue circle '
        'is the Ewald section, centered at E=-ki with radius K. O is the reciprocal origin. '
        'Teal and orange lines identify the two orientations. Filled teal circles and orange '
        'squares mark their plus-root crossings. Colored arrows run from E to those points '
        'and represent the outgoing wavevectors. Gray dots mark the other real root in each '
        'panel. The open diamond in (a) marks the L=3 point inside the sphere. That same '
        'intrinsic coordinate reaches the sphere after the tilt in (b). Both orientations '
        'have geometric crossings, but their selected plus roots are L=3.5932605254 and L=3. '
        '(c) Matching symbols locate these roots on one illustrative structural profile. '
        'The profile is the squared coherent sum of four identical unit-amplitude repeats, '
        'S(L)/Smax=|sum(n=0..3) exp(2*pi*i*n*L)|^2/16. Dashed lines locate the sampled L '
        'values. It illustrates structural weighting rather than detector counts or a '
        'material fit. Geometry uses schematic reciprocal units, q0=(sqrt(3),0,0), '
        'd0=(0,0,1), ki=(-1,0,-sqrt(3)), K=2. Orientations, detector acceptance, and '
        'density conversions must be included in a complete intensity calculation. '
        'The figure follows one branch for clarity. It establishes neither universal '
        'intersection at every orientation nor a preferred branch for experiment.\n'
    )
    # Keep the displayed decimal in the caption tied to the calculated root.
    caption = caption.replace('3.5932605254', f'{selected[0]:.10f}')
    (OUT / 'caption.txt').write_text(caption, encoding='utf-8')
    np.savez_compressed(OUT / 'geometry_and_profile.npz', ki=KI, q0=Q0, d0=D0,
                        angles_deg=[0,30], q=np.stack([s[0] for s in states]),
                        d=np.stack([s[1] for s in states]), roots=np.stack([s[2] for s in states]),
                        points=np.stack([s[3] for s in states]), L=L, S=S,
                        selected_L=selected, selected_strength=strengths)
    receipt = {'scope':'Standalone teaching-figure proposal. No measured or fitted quantities.',
               'selected_L':selected.tolist(), 'selected_normalized_strength':strengths.tolist(),
               'all_roots':[s[2].tolist() for s in states],
               'sphere_residual_max':max(s[4] for s in states),
               'coherent_sum_vs_pair_sum_max_error':float(np.max(abs(pair-S))),
               'shared_sphere_radius':2, 'equal_geometry_axes':True,
               'text_outside_canvas':outside, 'visual_review':'Pending actual PDF inspection',
               'source_note_sha256':hashlib.sha256((ROOT/'output/ewald_tilted_rod_examples/Ewald_Tilted_Rod_Examples.tex').read_bytes()).hexdigest()}
    (OUT / 'verification.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
