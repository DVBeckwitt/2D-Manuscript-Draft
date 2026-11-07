"""Matched planar and three-dimensional views of discrete Ewald selection.

The lattice and scattering angle specify a schematic vector construction,
not a material-specific calculation. All drawing coordinates are in units of k.
"""
from pathlib import Path
import hashlib
import itertools
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/ewald_remove_labels_20261015/figure'
INK, MUTED = '#26333F', '#8A969F'
BLUE, RED, GOLD = '#2369A1', '#B74C38', '#A76912'

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 10,
    'mathtext.fontset': 'dejavusans', 'pdf.fonttype': 42,
    'svg.fonttype': 'none', 'svg.hashsalt': 'ewald-introduction',
    'text.color': INK, 'savefig.facecolor': 'white',
})


def arrow(ax, start, end, color):
    ax.annotate('', xy=end, xytext=start, zorder=8,
                arrowprops={'arrowstyle': '-|>', 'color': color,
                            'lw': 1.65, 'mutation_scale': 10,
                            'shrinkA': 0, 'shrinkB': 0})


def mark_triangle(ax, center, origin, selected):
    arrow(ax, center, origin, BLUE)
    arrow(ax, center, selected, RED)
    arrow(ax, origin, selected, GOLD)
    ax.plot(*center, 'o', ms=4.2, color=INK, zorder=10)
    ax.plot(*origin, 'o', ms=5.2, mfc='white', mec=INK, mew=1., zorder=10)
    ax.plot(*selected, 'o', ms=6.8, color=GOLD, mec='white', mew=.7, zorder=10)


def annotate(ax, point, text, offset, **kwargs):
    return ax.annotate(text, point, xytext=offset, textcoords='offset points',
                       zorder=12, **kwargs)


def embed(points):
    points = np.asarray(points)
    result = np.zeros((*points.shape[:-1], 3))
    result[..., :2] = points
    return result


def shade_sphere(ax):
    """Shade exact near-surface normals; keep the construction above it."""
    coordinate = np.linspace(-1., 1., 901)
    x, y = np.meshgrid(coordinate, coordinate)
    radius2 = x*x + y*y
    inside = radius2 <= 1.
    z = np.sqrt(np.clip(1.-radius2, 0., 1.))
    light = np.array([-.45, .60, .65])
    light /= np.linalg.norm(light)
    diffuse = np.clip(light[0]*x + light[1]*y + light[2]*z, 0., 1.)
    shade = .25 + .75*diffuse
    dark = np.array([.38, .57, .72])
    pale = np.array([.97, .99, 1.])
    rgb = dark + shade[..., None]*(pale-dark)
    rgba = np.dstack([rgb, inside.astype(float)])
    surface = ax.imshow(rgba, extent=(-1., 1., -1., 1.), origin='lower',
                        interpolation='bilinear', zorder=0)
    surface.set_clip_path(Circle((0, 0), 1., transform=ax.transData))
    normal_error = np.max(abs(x[inside]**2+y[inside]**2+z[inside]**2-1.))
    return float(normal_error)


def sphere_arc(ax, center, basis, camera, eye, color, linewidth):
    """Split great circles at exact near/far crossings before projection."""
    a, b = np.asarray(basis)
    root = np.arctan2(-np.dot(a, eye), np.dot(b, eye))
    cuts = np.sort(np.r_[0., np.mod([root, root+np.pi], 2*np.pi), 2*np.pi])
    pieces, errors = [], []
    for left, right in zip(cuts[:-1], cuts[1:]):
        if right-left < 1e-12:
            continue
        t = np.linspace(left, right, 151)
        relative = np.cos(t)[:, None]*a + np.sin(t)[:, None]*b
        points = center + relative
        near = np.dot(np.cos((left+right)/2)*a + np.sin((left+right)/2)*b, eye) >= 0
        projected = relative @ camera.T
        ax.plot(*projected.T, color=color, lw=linewidth if near else .85*linewidth,
                alpha=1. if near else .55, ls='-' if near else (0, (3, 2.5)), zorder=2)
        errors.append(float(np.max(abs(np.linalg.norm(points-center, axis=1)-1.))))
        pieces.append(points)
    return np.concatenate(pieces), max(errors)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    k = 1.
    origin = np.zeros(2)
    incident = np.array([k, 0.])
    center = -incident
    angle = np.deg2rad(60.)
    outgoing = k * np.array([np.cos(angle), np.sin(angle)])
    selected = outgoing - incident
    basis = np.array([selected, .72 * np.array([np.sin(angle), np.cos(angle)])])
    indices = np.array(list(itertools.product(range(-4, 5), repeat=2)))
    all_points = indices @ basis
    shown = ((all_points[:, 0] > -2.16) & (all_points[:, 0] < .70)
             & (all_points[:, 1] > -1.12) & (all_points[:, 1] < 1.12))
    lattice, lattice_indices = all_points[shown], indices[shown]
    is_origin = np.all(lattice_indices == [0, 0], axis=1)
    is_selected = np.all(lattice_indices == [1, 0], axis=1)
    other = ~(is_origin | is_selected)
    sphere_angle = np.linspace(0., 2*np.pi, 721)
    circle = center + k*np.column_stack([np.cos(sphere_angle), np.sin(sphere_angle)])

    errors = {
        'center_plus_incident': float(np.linalg.norm(center + incident)),
        'incident_radius': float(abs(np.linalg.norm(origin-center)-k)),
        'selected_radius': float(abs(np.linalg.norm(selected-center)-k)),
        'vector_closure': float(np.linalg.norm(incident+selected-outgoing)),
        'sphere_section_radius': float(np.max(abs(np.linalg.norm(circle-center, axis=1)-k))),
        'lattice_basis_reconstruction': float(np.max(abs(lattice-lattice_indices@basis))),
        'selected_lattice_point': float(np.linalg.norm(lattice[is_selected][0]-selected)),
    }
    other_separation = np.abs(np.linalg.norm(lattice[other]-center, axis=1)-k)
    assert all(value < 1e-12 for value in errors.values()), errors
    assert is_origin.sum() == is_selected.sum() == 1
    assert np.min(other_separation) > .05*k

    # The old construction is embedded unchanged in the u/v plane. A third
    # reciprocal basis vector supplies depth without altering that section.
    origin3, center3, selected3 = map(embed, [origin, center, selected])
    incident3, outgoing3, circle3 = map(embed, [incident, outgoing, circle])
    basis3 = np.vstack([embed(basis), [0., 0., 1.1*k]])
    section_indices = np.column_stack([lattice_indices, np.zeros(len(lattice_indices), dtype=int)])
    depth_indices = np.array([(m, n, w) for m, n in [(1, -1), (0, 0)] for w in [-1, 1]])
    lattice_indices3 = np.vstack([section_indices, depth_indices])
    lattice3 = lattice_indices3 @ basis3
    is_origin3 = np.all(lattice_indices3 == [0, 0, 0], axis=1)
    is_selected3 = np.all(lattice_indices3 == [1, 0, 0], axis=1)
    other3 = ~(is_origin3 | is_selected3)
    separation3 = np.abs(np.linalg.norm(lattice3[other3]-center3, axis=1)-k)

    eye = np.array([.55, .50, .67])
    eye /= np.linalg.norm(eye)
    right = np.array([1., 0., 0.])-eye[0]*eye
    right /= np.linalg.norm(right)
    up = np.cross(eye, right)
    camera = np.vstack([right, up])
    project = lambda points: (np.asarray(points)-center3) @ camera.T
    origin_screen, selected_screen = map(project, [origin3, selected3])
    lattice_screen = project(lattice3)
    ellipse_singular_values = np.linalg.svd(camera[:, :2], compute_uv=False)
    errors.update({
        '3d_incident_radius': float(abs(np.linalg.norm(origin3-center3)-k)),
        '3d_selected_radius': float(abs(np.linalg.norm(selected3-center3)-k)),
        '3d_vector_closure': float(np.linalg.norm(incident3+selected3-outgoing3)),
        '3d_lattice_reconstruction': float(np.max(abs(lattice3-lattice_indices3@basis3))),
        'original_planar_lattice_embedding': float(np.max(abs(lattice3[:len(lattice)]-embed(lattice)))),
        'camera_orthonormality': float(np.max(abs(camera@camera.T-np.eye(2)))),
        'camera_depth_direction': float(np.max(abs(np.cross(right, up)-eye))),
        'projected_vector_closure': float(np.linalg.norm(origin_screen+selected3@camera.T-selected_screen)),
        'section_ellipse_singular_values': float(np.max(abs(ellipse_singular_values-[1., abs(eye[2])]))),
    })
    assert all(value < 1e-12 for value in errors.values()), errors
    assert np.min(separation3) > .05*k
    assert np.dot(origin3-center3, eye) > 0 and np.dot(selected3-center3, eye) > 0
    assert np.linalg.norm(origin_screen-selected_screen) > .5*k

    fig = plt.figure(figsize=(7.2, 3.65), facecolor='white')
    axes = [fig.add_axes([.015, .045, .47, .84]), fig.add_axes([.515, .045, .47, .84])]
    for ax in axes:
        ax.set(xlim=(-1.24, 1.76), ylim=(-1.20, 1.42), aspect='equal')
        ax.axis('off')
    fig.text(.035, .965, '(a) 2D section', fontsize=11, weight='bold', va='top')
    fig.text(.535, .965, '(b) 3D Ewald sphere', fontsize=11, weight='bold', va='top')

    ax = axes[0]
    ax.add_patch(Circle((0, 0), k, facecolor='#F1F7FB', edgecolor=BLUE,
                       linewidth=1.15, zorder=1))
    planar_screen = lattice-center
    ax.scatter(planar_screen[other, 0], planar_screen[other, 1], s=18,
               color=MUTED, edgecolors='white', linewidths=.45, zorder=3)
    mark_triangle(ax, np.zeros(2), origin-center, selected-center)
    annotate(ax, np.zeros(2), r'$E=-\mathbf{k}_i$', (-8, -15), ha='right', va='top')
    annotate(ax, origin-center, r'$O$', (7, -8), ha='left', va='top')
    annotate(ax, selected-center, 'Bragg point', (6, 9), ha='left', va='bottom', fontsize=9.2)
    ax.text(.52, -.10, r'$\mathbf{k}_i$', color=BLUE, ha='center', va='top', fontsize=11)
    ax.text(.11, .48, r'$\mathbf{k}_f$', color=RED, ha='right', va='center', fontsize=11)
    ax.text(.91, .48, r'$\mathbf{G}_{hk\ell}$', color=GOLD, ha='left', va='center', fontsize=11)

    ax = axes[1]
    shading_error = shade_sphere(ax)
    ax.add_patch(Circle((0, 0), k, facecolor='none', edgecolor=BLUE,
                       linewidth=.9, zorder=1))
    unit = np.eye(3)
    wire_uw, wire_uw_error = sphere_arc(ax, center3, unit[[0, 2]], camera, eye, '#6F98B4', .75)
    wire_vw, wire_vw_error = sphere_arc(ax, center3, unit[[1, 2]], camera, eye, '#6F98B4', .75)
    section_wire, section_error = sphere_arc(ax, center3, unit[[0, 1]], camera, eye, BLUE, 1.25)
    point_depth = (lattice3-center3) @ eye
    for mask, alpha in [(other3 & (point_depth < 0), .42), (other3 & (point_depth >= 0), .85)]:
        ax.scatter(lattice_screen[mask, 0], lattice_screen[mask, 1], s=18,
                   color=MUTED, alpha=alpha, edgecolors='white', linewidths=.45, zorder=3)
    mark_triangle(ax, np.zeros(2), origin_screen, selected_screen)
    annotate(ax, np.zeros(2), r'$E=-\mathbf{k}_i$', (-8, -15), ha='right', va='top')
    annotate(ax, origin_screen, r'$O$', (13, -13), ha='left', va='top')
    annotate(ax, selected_screen, 'Bragg point', (13, 26), ha='left', va='bottom', fontsize=9.2,
             arrowprops={'arrowstyle': '-', 'color': GOLD, 'lw': .6, 'shrinkA': 3, 'shrinkB': 4})
    ax.text(origin_screen[0]/2, -.07, r'$\mathbf{k}_i$', color=BLUE, ha='center', va='top', fontsize=11)
    annotate(ax, selected_screen/2, r'$\mathbf{k}_f$', (8, 0), color=RED, ha='left', va='center', fontsize=11)
    annotate(ax, (origin_screen+selected_screen)/2, r'$\mathbf{G}_{hk\ell}$', (8, 8), color=GOLD,
             ha='left', va='center', fontsize=11)
    errors.update({'shaded_surface_normal': shading_error,
                   'wire_uw_radius': wire_uw_error, 'wire_vw_radius': wire_vw_error,
                   'section_wire_radius': section_error})
    assert max(errors.values()) < 1e-12

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    text_bounds, clipped = [], []
    all_text = list(fig.texts) + [text for ax in axes for text in ax.texts]
    for text in all_text:
        if text.get_text():
            box = text.get_window_extent(renderer)
            text_bounds.append({'text': text.get_text(), 'bounds': list(map(float, box.extents))})
            if box.x0 < 0 or box.y0 < 0 or box.x1 > fig.bbox.width or box.y1 > fig.bbox.height:
                clipped.append(text.get_text())
    overlaps = []
    for a, b in itertools.combinations(text_bounds, 2):
        p, q = a['bounds'], b['bounds']
        if min(p[2], q[2])-max(p[0], q[0]) > 1 and min(p[3], q[3])-max(p[1], q[1]) > 1:
            overlaps.append([a['text'], b['text']])
    assert not clipped, clipped
    assert not overlaps, overlaps
    for extension in ['pdf', 'svg', 'png']:
        fig.savefig(OUT/f'ewald_sphere_introduction.{extension}', dpi=350)
    plt.close(fig)
    np.savez_compressed(OUT/'drawn_geometry.npz', k=k, origin=origin, center=center,
                        incident=incident, outgoing=outgoing, selected=selected,
                        lattice=lattice, lattice_indices=lattice_indices,
                        basis=basis, sphere_section=circle,
                        origin3=origin3, center3=center3, selected3=selected3,
                        incident3=incident3, outgoing3=outgoing3, basis3=basis3,
                        lattice3=lattice3, lattice_indices3=lattice_indices3,
                        section3=circle3, camera=camera, eye=eye,
                        section_wire=section_wire, wire_uw=wire_uw, wire_vw=wire_vw)
    report = {
        'scope': 'Matched 2D section and 3D Ewald sphere; drawing identities only.',
        'schematic_units': 'k=1, scattering angle 60 degrees, in-section transverse basis length 0.72 k, perpendicular basis length 1.1 k',
        'lattice_point_count': len(lattice), 'other_points_off_sphere_minimum_k': float(np.min(other_separation)),
        'lattice3_point_count': len(lattice3), 'other_3d_points_off_sphere_minimum_k': float(np.min(separation3)),
        'section_ellipse_axis_ratio': float(ellipse_singular_values[1]),
        'origin_and_selected_front_depths': [float(np.dot(origin3-center3, eye)), float(np.dot(selected3-center3, eye))],
        'sphere_display': 'Sphere shaded from exact near-surface normals with an upper-left light and darker lower-right rim. Interior vector triangle is visible. Bold central section and orthogonal great circles have dashed far-side arcs.',
        'geometry_tolerance': 1e-12, 'geometry_errors': errors,
        'text_outside': clipped, 'text_overlaps': overlaps,
        'renderer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'figure_sha256': hashlib.sha256((OUT/'ewald_sphere_introduction.pdf').read_bytes()).hexdigest(),
    }
    (OUT/'verification.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
