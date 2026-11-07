"""Central sections of the Bragg and Ewald spheres at the reach threshold."""
from pathlib import Path
import json
import shutil

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Circle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/nine_comments_20261008/condition'
ASSET = ROOT / 'figures/geometry/ewald_cut_condition.pdf'
INK, PURPLE, BLUE, TEAL = '#24333e', '#79529d', '#327da6', '#087782'
K = 1.
RADII = np.array([1.2, 2.])
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9,
    'mathtext.fontset': 'dejavusans', 'pdf.fonttype': 42,
    'svg.fonttype': 'none', 'text.color': INK})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(7.2, 2.8), facecolor='white')
    heights = RADII**2/(2*K)
    checks = []
    for j, (g, h) in enumerate(zip(RADII, heights)):
        ax = fig.add_axes([.06+j*.50, .17, .38, .66])
        ax.set(xlim=(-2.65, 3.1), ylim=(-2.55, 2.6), aspect='equal')
        ax.axis('off')
        ax.add_patch(Circle((0, 0), g, fc='#f2eef7', ec=PURPLE, lw=1.3))
        ax.add_patch(Circle((K, 0), K, fc='#d7e8f2', ec=BLUE, lw=1.2, alpha=.75))
        ax.plot([h, h], [-2.4, 2.4], color='#899298', lw=1., ls=(0, (3, 3)))
        ax.plot([0, K], [0, 0], color=INK, lw=.75)
        ax.plot([0, K], [0, 0], 'o', ms=2.5, color=INK)
        ax.annotate('$O$', (0, 0), xytext=(-5, -13), textcoords='offset points', ha='right')
        ax.annotate('$E$', (K, 0), xytext=(4, -13), textcoords='offset points')
        if j == 0:
            z = np.sqrt(g*g-h*h)
            ax.plot([h, h], [-z, z], color=TEAL, lw=2.7)
            p = np.array([[h, -z], [h, z]])
            ax.plot(p[:, 0], p[:, 1], 'o', color=TEAL, ms=4.5)
            ax.annotate('$K$', (K/2, 0), xytext=(0, 7), textcoords='offset points', ha='center')
            tip = g*np.array([np.cos(2.2), np.sin(2.2)])
            ax.annotate('', xy=tip, xytext=(0, 0), arrowprops={'arrowstyle':'-|>', 'color':PURPLE, 'lw':1.})
            ax.text(tip[0]*.62-.2, tip[1]*.62, '$G$', color=PURPLE, ha='right')
            checks.append({'G':float(g), 'plane_distance':float(h),
                'bragg_radius_error':float(np.max(abs(np.linalg.norm(p, axis=1)-g))),
                'ewald_radius_error':float(np.max(abs(np.linalg.norm(p-[K, 0], axis=1)-K)))})
        elif j == 1:
            ax.plot(2*K, 0, 'o', color=TEAL, ms=5)
            checks.append({'G':float(g), 'plane_distance':float(h), 'tangency_error':float(abs(h-g))})
        titles = [r'(a)  $0<G<2K$', r'(b)  $G=2K$']
        subtitles = ['In-plane condition', 'Specular condition']
        fig.text(.25+j*.50, .97, titles[j], ha='center', va='top', fontsize=10)
        fig.text(.25+j*.50, .855, subtitles[j], ha='center', va='top', fontsize=8.5)
        if j == 1:
            fig.text(.75, .805, '(normal incidence)', ha='center', va='top', fontsize=7.5)

    fig.legend(handles=[Line2D([], [], color=PURPLE, lw=1.5, label='Bragg sphere'),
        Line2D([], [], color=BLUE, lw=1.5, label='Ewald sphere'),
        Line2D([], [], color='#899298', ls='--', lw=1, label='Cut plane'),
        Line2D([], [], color=TEAL, lw=2, label='Intersection')],
        loc='lower center', bbox_to_anchor=(.5, .015), ncol=4, frameon=False,
        fontsize=8, handlelength=1.7, columnspacing=1.6)
    assert all(c.get('bragg_radius_error', 0)<1e-12 and c.get('ewald_radius_error', 0)<1e-12 for c in checks)
    assert heights[0] < RADII[0] and heights[1] == RADII[1]
    for ext in ['pdf', 'svg', 'png']:
        fig.savefig(OUT/f'Ewald_Intersection_Condition.{ext}', dpi=250)
    shutil.copyfile(OUT/'Ewald_Intersection_Condition.pdf', ASSET)
    np.savez_compressed(OUT/'geometry.npz', K=K, G=RADII, cut_distance=heights)
    (OUT/'verification.json').write_text(json.dumps(checks, indent=2)+'\n')
    print(json.dumps(checks))


if __name__ == '__main__':
    main()
