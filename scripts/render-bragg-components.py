"""One non-specular Bragg vector, its components and angular coordinates.

Schematic geometry, not a material-specific allowed reflection.
The vertical component is G_z=(2*pi/c)*ell for the discrete Bragg point.
"""
from pathlib import Path
import hashlib
import json
import shutil

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from matplotlib.colors import to_rgb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'output/advisor_notation_simplification_20261027/figures/figure5'
ASSET = ROOT/'figures/geometry/bragg_components_rotation.pdf'
INK, GRAY, LIGHT = '#24333e', '#60676c', '#d4dce1'
PURPLE, TEAL = '#68418c', '#006773'
POLAR_ORANGE = '#b34b00'
SPHERE_HIGHLIGHT, SPHERE_RIM = '#fafafa', '#dedede'
DEG = np.pi/180
RADIUS, HEIGHT = 1.6, 1.8  # Schematic reciprocal units.
ELL = 3
C_STAR = HEIGHT/ELL  # Schematic normal reciprocal unit, not a material value.
YAW, ELEV = 145*DEG, 32*DEG
CAMERA = np.array([[np.cos(YAW), np.sin(YAW), 0.],
                   [-np.sin(YAW)*np.sin(ELEV),
                    np.cos(YAW)*np.sin(ELEV), np.cos(ELEV)]])
VIEWER = np.cross(CAMERA[0], CAMERA[1])  # From the sphere center toward the viewer.
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 12,
                     'mathtext.fontset': 'dejavusans', 'pdf.fonttype': 42,
                     'svg.fonttype': 'none', 'text.color': INK})


def arrow(ax, a, b, color=INK, lw=1.2, size=8):
    ax.annotate('', xy=b, xytext=a, zorder=6,
                arrowprops={'arrowstyle': '-|>', 'color': color, 'lw': lw,
                            'mutation_scale': size, 'shrinkA': 0, 'shrinkB': 0})


def xy(p):
    return np.asarray(p)@CAMERA.T


def line3(ax, p, **kw):
    return ax.plot(*xy(p).T, **kw)


def depth_curve(ax, points, color, lw, near_alpha=1., far_alpha=.5, zorder=2):
    """Solid near hemisphere and dashed far hemisphere of a spherical curve."""
    points = np.asarray(points)
    depth = points@VIEWER
    # Insert exact interpolated crossings so the styles meet at the silhouette.
    expanded = [points[0]]
    for i in range(len(points)-1):
        if depth[i]*depth[i+1] < 0:
            fraction = depth[i]/(depth[i]-depth[i+1])
            expanded.append(points[i]+fraction*(points[i+1]-points[i]))
        expanded.append(points[i+1])
    expanded = np.array(expanded)
    front = ((expanded[:-1]+expanded[1:])/2)@VIEWER >= 0
    breaks = np.r_[0, np.flatnonzero(front[1:] != front[:-1])+1, len(front)]
    for start, stop in zip(breaks[:-1], breaks[1:]):
        near = front[start]
        line3(ax, expanded[start:stop+1], color=color, lw=lw if near else .85*lw,
              alpha=near_alpha if near else far_alpha,
              ls='-' if near else (0, (3.2, 2.7)), zorder=zorder)
    return {'near_segments': int(np.count_nonzero(front)),
            'far_segments': int(np.count_nonzero(~front)),
            'viewer_depth_min': float(depth.min()), 'viewer_depth_max': float(depth.max())}


def sphere_surface(ax, radius):
    """Opaque vector shading, using the displaced highlight of Figure 1.

    Nested circles interpolate between the exact silhouette and the highlight.
    Their centers keep every circle inside the silhouette. The shading conveys
    depth only, not scattering intensity.
    """
    # Neutral shading separates the surface from the colored construction.
    highlight = np.array(to_rgb(SPHERE_HIGHLIGHT))
    rim = np.array(to_rgb(SPHERE_RIM))
    light_position = radius*np.array([-.30, .34])
    for t in np.linspace(1., .002, 256):
        color = highlight+(rim-highlight)*t**1.10
        ax.add_patch(Circle((1-t)*light_position, radius*t,
                            facecolor=color, edgecolor='none', zorder=0))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(5.4, 5.2), facecolor='white')
    g0 = np.array([0., 0., HEIGHT])
    g1 = np.array([RADIUS, 0., HEIGHT])
    beta = np.linspace(0, 2*np.pi, 721)
    ring = np.column_stack([RADIUS*np.cos(beta), RADIUS*np.sin(beta),
                            np.full_like(beta, HEIGHT)])
    b = 100*DEG
    selected = np.array([RADIUS*np.cos(b), RADIUS*np.sin(b), HEIGHT])

    # Evaluate the polar coordinate alpha_G at the illustrated reference vector.
    # Basal rotation keeps this value fixed; mosaic tilts can change it.
    alpha = np.arctan2(RADIUS, HEIGHT)
    normal = np.array([0., 0., 1.])
    polar = np.linspace(0., alpha, 101)
    alpha_guide = .64*np.column_stack([np.sin(polar)*np.cos(b),
                                     np.sin(polar)*np.sin(b), np.cos(polar)])

    ax = fig.add_axes([.035, .04, .93, .93])
    ax.set(xlim=(-2.70, 2.70), ylim=(-2.65, 2.90), aspect='equal')
    ax.axis('off')
    # CAMERA has orthonormal rows, so the sphere silhouette is an exact circle.
    sphere_radius = np.linalg.norm(selected)
    sphere_surface(ax, sphere_radius)
    ax.add_patch(Circle((0., 0.), sphere_radius, facecolor='none',
                        edgecolor=GRAY, lw=.75, alpha=.55, zorder=1))
    depth_styles = {}
    ax.text(-2.3, -2.42, 'Bragg sphere', color=GRAY, fontsize=11)
    arrow(ax, xy([0, 0, 0]), xy([0, 0, 3.02]), GRAY, .75)
    ax.annotate(r'$\hat{\mathbf{n}}_s$', xy=xy([0, 0, 3.02]),
                xytext=(5, -1), textcoords='offset points', fontsize=14)
    depth_styles['reflection_ring'] = depth_curve(ax, ring, PURPLE, 1.6, 1., .85, 3)
    arrow(ax, xy([0, 0, 0]), xy(selected), PURPLE, 1.6)
    arrow(ax, xy([0, 0, 0]), xy(g0), TEAL, .85, 7)
    arrow(ax, xy(g0), xy(selected), TEAL, .85, 7)
    ax.plot(*xy(g1), 'o', color='white', mec=PURPLE, mew=1.2, ms=4.5, zorder=7)
    ax.plot(*xy(selected), 'o', color=PURPLE, ms=5, zorder=7)
    line3(ax, [g0, g1], color=GRAY, lw=.8, ls=(0, (3, 2)), zorder=2)
    t = np.linspace(0, b, 101)
    angle = g0 + .56*np.column_stack([np.cos(t), np.sin(t), np.zeros_like(t)])
    line3(ax, angle, color=PURPLE, lw=1.0, zorder=5)
    arrow(ax, xy(angle[-8]), xy(angle[-1]), PURPLE, 1., 6)
    ax.annotate(r'$\beta$', xy=xy(angle[50]), xytext=(9, -13),
                textcoords='offset points', color=PURPLE, fontsize=15)
    ax.annotate(r'$G_R$', xy=xy((g0+selected)/2), xytext=(4, 5),
                textcoords='offset points', color=TEAL)
    ax.annotate(r"$\mathbf{G}$", xy=xy(selected), xytext=(-3, -35),
                textcoords='offset points', color=PURPLE, fontsize=14, ha='center')
    ax.annotate(r'$G_z$', xy=xy(.65*g0), xytext=(-8, -3),
                textcoords='offset points', color=TEAL, fontsize=13, ha='right')
    line3(ax, alpha_guide, color=POLAR_ORANGE, lw=1.1, zorder=5)
    arrow(ax, xy(alpha_guide[-8]), xy(alpha_guide[-1]), POLAR_ORANGE, 1., 7)
    ax.annotate(r'$\alpha_G$', xy=xy(alpha_guide[50]), xytext=(-4, 7),
                textcoords='offset points', color=POLAR_ORANGE, fontsize=13)
    ax.annotate('$O$', xy=(0, 0), xytext=(-7, -11),
                textcoords='offset points', ha='right')

    checks = {
        'scope': 'One schematic non-specular vector, not a measured material reflection.',
        'sphere_presentation': 'Light neutral-gray opaque vector surface without equatorial or great-circle guides. The near reflection-ring segments are solid; far segments are lighter and dashed. Shading is a depth cue only.',
        'accessibility_presentation': 'Dark purple Bragg vector and basal-angle guide, teal components and orange polar-angle guide on a light neutral sphere. Direct labels, solid/dashed ring segments and open/filled points preserve distinctions without relying on hue.',
        'palette': {'ink': INK, 'guide': GRAY, 'bragg': PURPLE, 'components': TEAL,
                    'polar_angle': POLAR_ORANGE,
                    'sphere_highlight': SPHERE_HIGHLIGHT, 'sphere_rim': SPHERE_RIM},
        'curve_depth_styles': depth_styles,
        'reference_radial_component': RADIUS,
        'illustrative_integer_ell': ELL,
        'schematic_normal_reciprocal_unit': C_STAR,
        'height_convention': 'Vertical component G_z=(2*pi/c)*ell. Both component axes use schematic reciprocal units.',
        'circle_radius_error': float(np.max(abs(np.linalg.norm(ring[:, :2], axis=1)-RADIUS))),
        'circle_height_error': float(np.max(abs(ring[:, 2]-HEIGHT))),
        'magnitude_conservation_error': float(np.max(abs(np.linalg.norm(ring, axis=1)-np.linalg.norm(g1)))),
        'camera_orthonormality_error': float(np.max(abs(CAMERA@CAMERA.T-np.eye(2)))),
        'viewer_unit_error': float(abs(np.linalg.norm(VIEWER)-1)),
        'viewer_projection_error': float(np.max(abs(CAMERA@VIEWER))),
        'sphere_ring_radius_error': float(np.max(abs(np.linalg.norm(ring, axis=1)-sphere_radius))),
        'component_sum_error': float(np.linalg.norm(g0+(selected-g0)-selected)),
        'component_orthogonality_error': float(abs(np.dot(g0, selected-g0))),
        'bragg_height_integer_error': float(abs(HEIGHT/C_STAR-ELL)),
        'beta_angle_error': float(abs(np.arctan2(selected[1], selected[0])-b)),
        'alpha_convention': 'alpha_G is the Bragg-vector polar coordinate from the substrate normal, evaluated here at the illustrated reference vector. Basal rotation keeps this value fixed; mosaic tilts can change it. No separate reference-angle symbol is introduced.',
        'illustrative_alpha_degrees': float(alpha/DEG),
        'alpha_angle_error': float(abs(np.arccos(np.dot(normal, g1)/np.linalg.norm(g1))-alpha)),
        'alpha_guide_angle_error': float(abs(np.arccos(np.dot(alpha_guide[0], alpha_guide[-1])/.64**2)-alpha)),
        'alpha_guide_start_error': float(np.linalg.norm(alpha_guide[0]/.64-normal)),
        'alpha_guide_end_error': float(np.linalg.norm(alpha_guide[-1]/.64-selected/np.linalg.norm(selected))),
    }
    assert max(v for k, v in checks.items() if k.endswith('_error')) < 1e-12
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    outside = []
    for text in fig.findobj(matplotlib.text.Text):
        if text.get_visible() and text.get_text():
            box = text.get_window_extent(renderer)
            if box.x0 < 0 or box.y0 < 0 or box.x1 > fig.bbox.width or box.y1 > fig.bbox.height:
                outside.append(text.get_text())
    assert not outside, outside
    checks['out_of_canvas_text'] = outside
    for ext in ['pdf', 'svg', 'png']:
        fig.savefig(OUT/f'Bragg_Components_and_Rotation.{ext}', dpi=250, facecolor='white')
    ASSET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(OUT/'Bragg_Components_and_Rotation.pdf', ASSET)
    np.savez_compressed(OUT/'drawn_arrays.npz', G_r0=g0, G_r1=g1, beta=beta,
                        Gprime_r1=ring, selected_Gprime=selected,
                        beta_guide=angle, camera=CAMERA,
                        alpha=alpha, normal=normal, alpha_guide=alpha_guide,
                        viewer_direction=VIEWER)
    checks['renderer_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    checks['pdf_sha256'] = hashlib.sha256(ASSET.read_bytes()).hexdigest()
    (OUT/'verification.json').write_text(json.dumps(checks, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(checks, indent=2))


if __name__ == '__main__':
    main()
