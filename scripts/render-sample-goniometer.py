"""Three views of sample rotation, mounting and goniometer alignment.

Panel a is an exact yz projection (x out of page). Panel b shows mounting
at motor zero: Ry(chi) followed by Rz(-psi). Its in-plane y axis turns
with the sample, while azimuth z remains vertical. The full measurement
pose remains Rx(theta_m) Rz(-psi) Ry(chi). Panel c isolates mechanical-axis
yaw and elevation. Every panel uses laboratory axes at pivot C.
"""
from pathlib import Path
import hashlib
import json
import shutil
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/advisor_oct21_revision_20261021/geometry/figure4'
INK, MUTED, EDGE = '#26333F', '#687680', '#9FAEB7'
BLUE, RED, TEAL, PURPLE = '#2369A1', '#B74C38', '#087F83', '#7657A4'
GREEN = '#43805A'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
    'mathtext.fontset': 'dejavusans', 'pdf.fonttype': 42, 'svg.fonttype': 'none',
    'text.color': INK, 'savefig.facecolor': 'white', 'svg.hashsalt': 'sample-goniometer'})
X, Y, Z = np.eye(3)
az, el = np.deg2rad([32., 23.])
PROJ = np.array([[np.cos(az), np.sin(az), 0.],
                 [-np.sin(az)*np.sin(el), np.cos(az)*np.sin(el), np.cos(el)]])


def unit(v):
    return np.asarray(v) / np.linalg.norm(v)


def rotation(axis, angle):
    x, y, z = unit(axis)
    cross = np.array([[0., -z, y], [z, 0., -x], [-y, x, 0.]])
    return np.eye(3)*np.cos(angle) + (1-np.cos(angle))*np.outer(unit(axis), unit(axis)) + np.sin(angle)*cross


def project(v, ax):
    return np.asarray(v) @ ax.projection.T


def line(ax, v, color=INK, lw=.9, ls='-', z=3):
    p = project(v, ax)
    ax.plot(p[:, 0], p[:, 1], color=color, lw=lw, ls=ls, zorder=z)


def arrow(ax, start, end, color=INK, lw=1.1, size=8, z=8, style='-|>'):
    ax.annotate('', xy=project(end, ax), xytext=project(start, ax), arrowprops={
        'arrowstyle': style, 'mutation_scale': size, 'color': color,
        'lw': lw, 'shrinkA': 0, 'shrinkB': 0}, zorder=z)


def label(ax, v, text, offset=(0., 0.), color=INK, size=10, ha='center'):
    return ax.text(*(project(v, ax)+offset), text, fontsize=size, color=color, ha=ha, va='center', zorder=30)


def callout(ax, v, text, position, color=INK, size=10, ha='center'):
    return ax.annotate(text, xy=project(v, ax), xytext=position, color=color,
        fontsize=size, ha=ha, va='center', zorder=30,
        bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': 1.0},
        arrowprops={'arrowstyle': '-', 'color': color, 'lw': .55, 'shrinkA': 3, 'shrinkB': 2})


def circular_arc(axis, start, angle, radius=1., center=None):
    center = np.zeros(3) if center is None else np.asarray(center)
    return center + radius*np.array([rotation(axis, a)@unit(start) for a in np.linspace(0., angle, 90)])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(7.2, 5.5))
    a = fig.add_axes([.015, .49, .46, .43])
    b = fig.add_axes([.52, .49, .47, .43])
    c = fig.add_axes([.23, .025, .54, .37])
    side_projection = np.array([Y, Z])
    for ax, projection in [(a, side_projection), (b, PROJ), (c, PROJ)]:
        ax.projection = projection
        ax.set_aspect('equal')
        ax.axis('off')
    for x, y, title in [(.025, .975, '(a) Incidence and offsets'),
                         (.525, .975, '(b) Mounting at motor zero'),
                         (.235, .435, '(c) Goniometer-axis alignment')]:
        fig.text(x, y, title, fontsize=10, weight='bold', va='top')
    pivot = np.zeros(3)
    corners = np.array([[-1., -.73, 0.], [1., -.73, 0.],
                        [1., .73, 0.], [-1., .73, 0.]])

    def slab(ax, center, pose):
        top = center+corners@pose.T
        bottom = top-.12*pose[:, 2]
        for ids in [[0, 1], [1, 2], [2, 3], [3, 0]]:
            face = np.vstack([top[ids], bottom[ids[::-1]]])
            ax.add_patch(Polygon(project(face, ax), fc='#DCE4E8', ec=EDGE, lw=.65, zorder=2))
        ax.add_patch(Polygon(project(top, ax), fc='#EDF2F5', ec=EDGE, lw=.8, zorder=3))
        return top

    def pivot_mark(ax, offset=(-.14, .16)):
        ax.plot(0, 0, 'o', ms=5, color=INK, mec='white', mew=.7, zorder=25)
        label(ax, pivot, '$C$', offset, size=11)

    def shaft(ax, axis, end):
        line(ax, [-.95*axis, end*axis], color='#E9C4BC', lw=4.3, z=4)
        arrow(ax, -.95*axis, end*axis, color=RED, lw=1.25, size=8, z=7)
        return end*axis

    def lab_yz(ax, y_length=.90, z_length=.90):
        for basis, length, name, offset in [(Y, y_length, 'y', (.08, .04)),
                                           (Z, z_length, 'z', (0., .14))]:
            arrow(ax, pivot, length*basis, color=MUTED, lw=.85, size=6)
            label(ax, length*basis, '$'+name+'$', offset, color=MUTED, size=10)

    chi, psi, theta_m = np.deg2rad([18., 22., 29.])
    zs, zb = 1.30, 1.10
    motor_pose = rotation(X, theta_m)
    mounting_pose = rotation(Z, -psi)@rotation(Y, chi)
    pose = motor_pose@mounting_pose
    normal = pose[:, 2]
    center = -zs*normal

    def previous_outline(ax, previous):
        points = -zs*previous[:, 2]+corners@previous.T
        line(ax, np.vstack([points, points[:1]]), color='#b8c2c9',
             lw=.9, ls=(0, (3, 2)), z=1)
        return points

    def normal_guide(ax, anchor, current, length=.82, offset=(-.09, .14)):
        tip = anchor+length*current[:, 2]
        arrow(ax, anchor, tip, size=7, z=12)
        label(ax, tip, r'$\hat{\mathbf{n}}_s$', offset, size=10.5)

    def guide_arc(ax, axis, start, angle, radius, origin, label_text,
                  color=PURPLE, label_offset=(0., .15), linewidth=1.3):
        arc = circular_arc(axis, start, angle, radius, origin)
        for point in arc[[0, -1]]:
            line(ax, [origin, point], color=EDGE, ls=(0, (3, 2)), lw=.75, z=9)
        line(ax, arc, color=color, lw=linewidth, z=11)
        arrow(ax, arc[-7], arc[-1], color=color, lw=1.1, size=6, z=12)
        label(ax, arc[45], label_text, label_offset, color=color, size=11)
        return arc

    def pivot_to_surface(ax, surface_center):
        endpoints = np.array([pivot, surface_center])
        line(ax, endpoints, color=MUTED, lw=.85, ls=(0, (3, 2)), z=13)
        ax.plot(*project(surface_center, ax), 'o', ms=3, color=MUTED, zorder=14)
        return endpoints

    # Retain the established laboratory ray used in the side-view panel.
    beam_x = center[0]-.10
    beam_start = np.array([beam_x, -2.5, -zb])

    def beam_and_incidence(ax, current, angle_offset, beam_offset):
        n = current[:, 2]
        hit_y = (-zs-n[0]*beam_x+n[2]*zb)/n[1]
        hit = np.array([beam_x, hit_y, -zb])
        arrow(ax, beam_start, hit, color=BLUE, lw=1.6, size=8, z=15)
        label(ax, .68*beam_start+.32*hit, r'$\mathbf{k}_i\parallel y$',
              beam_offset, color=BLUE, size=10)
        ax.plot(*project(hit, ax), 'o', color=BLUE, ms=3, zorder=20)
        tangent = unit(-Y-((-Y)@n)*n)
        incidence = np.arcsin(-Y@n)
        axis = unit(np.cross(-Y, tangent))
        arc = circular_arc(axis, -Y, incidence, .63, hit)
        surface_guide = np.array([hit, hit+1.25*tangent])
        line(ax, surface_guide, color=MUTED, ls=(0, (3, 2)), lw=.9, z=12)
        line(ax, arc, color=BLUE, lw=1.1, z=16)
        label(ax, arc[45], r'$\theta_i$', angle_offset, color=BLUE, size=11)
        return hit, tangent, incidence, axis, arc, surface_guide

    # (a) Exact side view: +x points towards the reader, +y right and +z up.
    top_a = slab(a, -zs*motor_pose[:, 2], motor_pose)
    lab_yz(a, .92, .78)
    a.plot(0, 0, 'o', ms=8, mfc='white', mec=RED, mew=1.25, zorder=24)
    a.plot(0, 0, 'o', ms=2.7, color=RED, zorder=25)
    label(a, pivot, '$C$', (-.22, .14), size=11)
    label(a, pivot, '$x$', (-.19, -.17), color=RED, size=10)
    normal_guide(a, top_a[2], motor_pose, length=.68, offset=(.30, -.15))
    hit_a, tangent_a, incidence_a, incidence_axis_a, incidence_arc_a, incidence_guide_a = beam_and_incidence(
        a, motor_pose, (-.44, -.14), (-.05, -.23))
    drop_a = pivot_to_surface(a, -zs*motor_pose[:, 2])
    # Offset the dimension from the dashed pivot-to-sample guide.
    dimension_shift = .24*motor_pose[:, 1]
    zs_endpoints = drop_a+dimension_shift
    for pt, dim in zip(drop_a, zs_endpoints):
        line(a, [pt, dim], color=GREEN, lw=.6, z=13)
    arrow(a, *zs_endpoints, color=GREEN, lw=1.05, size=6, z=14, style='<->')
    label(a, zs_endpoints.mean(axis=0), '$z_s$', (.20, 0.), color=GREEN, size=11)
    zb_endpoints = np.array([beam_start+zb*Z, beam_start])
    line(a, [pivot, zb_endpoints[0]], color=GREEN, lw=.7, ls=(0, (3, 2)), z=9)
    arrow(a, *zb_endpoints, color=GREEN, lw=1.05, size=6, z=14, style='<->')
    label(a, zb_endpoints.mean(axis=0), '$z_b$', (-.20, 0.), color=GREEN, size=11)
    a.set(xlim=(-2.95, 1.55), ylim=(-1.95, 1.08))

    # (b) Define the mounting rotations before applying the motor rotation.
    # y_s is the carried sample-y direction. It lies in the sample plane and
    # stays fixed during chi; the whole sample and y_s then turn about lab z.
    mounting_normal = mounting_pose[:, 2]
    mounting_center = -zs*mounting_normal
    chi_axis = mounting_pose[:, 1]
    previous_b = previous_outline(b, rotation(Y, chi))
    top_b = slab(b, mounting_center, mounting_pose)
    # Both mounting axes pass through C; retain the signed azimuth
    # directly in this perspective view.
    psi_radius = 1.55
    lab_yz(b, 1.78, 1.32)
    arrow(b, pivot, 1.55*X, color=MUTED, lw=.85, size=6)
    label(b, 1.55*X, '$x$', (.14, -.02), color=MUTED, size=10)
    pivot_mark(b, (-.18, -.18))
    drop_b = pivot_to_surface(b, mounting_center)
    zs_b_endpoints = drop_b-.50*chi_axis
    for pt, dim in zip(drop_b, zs_b_endpoints):
        line(b, [pt, dim], color=GREEN, lw=.6, z=13)
    arrow(b, *zs_b_endpoints, color=GREEN, lw=1.05, size=6, z=14, style='<->')
    label(b, zs_b_endpoints.mean(axis=0), '$z_s$', (-.24, -.01), color=GREEN, size=11)
    normal_guide(b, pivot, mounting_pose, length=1.25, offset=(.18, .02))
    # This axis passes through C, parallel to the sample's in-plane y.
    y_s_axis = np.array([-.70*chi_axis, 1.78*chi_axis])
    arrow(b, *y_s_axis, color=TEAL, lw=1.75, size=8, z=18)
    label(b, y_s_axis[-1], '$y_s$', (.12, -.12), color=TEAL, size=11)
    chi_radius = 1.05
    chi_arc = guide_arc(b, chi_axis, Z, chi, chi_radius, pivot,
                        r'$\chi$', label_offset=(-.22, .10), linewidth=1.8)
    chi_sector = np.vstack([pivot, chi_arc])
    b.add_patch(Polygon(project(chi_sector, b), fc=PURPLE, ec='none', alpha=.12, zorder=8))
    # Azimuth is the actual horizontal turn from initial y to carried y_s.
    psi_arc = guide_arc(b, Z, Y, -psi, psi_radius, pivot,
                        r'$-\psi$', label_offset=(.40, .22), linewidth=2.0)
    psi_sector = np.vstack([pivot, psi_arc])
    b.add_patch(Polygon(project(psi_sector, b), fc=PURPLE, ec='none', alpha=.11, zorder=1))
    b.set(xlim=(-2.03, 2.03), ylim=(-2.00, 1.50))

    # (c) Only the mechanical axis and laboratory reference directions.
    yaw, pitch = np.deg2rad([24., 17.])
    horizontal = rotation(Z, -yaw)@X
    g = np.cos(pitch)*horizontal+np.sin(pitch)*Z
    lab_yz(c, 1.12, .89)
    tip_c = shaft(c, g, 2.65)
    label(c, tip_c, r'$\hat{\mathbf{g}}$', (.12, .13), color=RED, size=11)
    pivot_mark(c, (-.18, .17))
    line(c, [pivot, 2.85*X], color=MUTED, ls=(0, (4, 3)), lw=.85, z=4)
    line(c, [pivot, 2.85*horizontal], color=EDGE, ls=(0, (2, 2)), lw=.75, z=4)
    label(c, 2.85*X, '$x$', (.13, .03), color=MUTED, size=10)
    yaw_arc = circular_arc(Z, X, -yaw, 2.50)
    pitch_axis = unit(np.cross(horizontal, Z))
    pitch_arc = circular_arc(pitch_axis, horizontal, pitch, 2.30)
    for arc in [yaw_arc, pitch_arc]:
        line(c, arc, color=TEAL, lw=1.2, z=10)
        arrow(c, arc[-6], arc[-1], color=TEAL, lw=.9, size=5.5, z=11)
    label(c, yaw_arc[45], r'$\phi_g$', (.15, -.22), color=TEAL, size=10.5)
    label(c, pitch_arc[45], r'$\theta_g$', (.50, .14), color=TEAL, size=10.5)
    c.set(xlim=(-1.38, 2.91), ylim=(-.95, 1.13))

    arrays = dict(projection_3d=PROJ, projection_side=side_projection,
        a_pose=motor_pose, a_slab=top_a,
        a_drop=drop_a, a_hit=hit_a,
        a_beam_start=beam_start, a_incidence_arc=incidence_arc_a,
        a_incidence_surface_guide=incidence_guide_a,
        a_zs_endpoints=zs_endpoints, a_zb_endpoints=zb_endpoints,
        b_pose=mounting_pose, b_slab=top_b, b_previous_slab=previous_b,
        b_normal=mounting_normal, b_surface_center=mounting_center, b_drop=drop_b,
        b_zs_endpoints=zs_b_endpoints,
        b_chi_axis=chi_axis, b_chi_arc=chi_arc, b_angle_origin=pivot,
        b_psi_axis=Z, b_psi_arc=psi_arc, b_psi_start=Y,
        b_psi_origin=pivot, b_chi_axis_line=y_s_axis,
        composed_pose=pose, composed_normal=normal, composed_surface_center=center,
        c_axis=g,
        c_horizontal=horizontal, c_yaw_arc=yaw_arc, c_pitch_arc=pitch_arc)
    errors = {}
    for key, projection in [('side', side_projection), ('3d', PROJ)]:
        errors[key+'_projection_orthonormal'] = float(np.max(abs(projection@projection.T-np.eye(2))))
    errors['side_x_out_of_page'] = float(np.linalg.norm(np.cross(*side_projection)-X))
    for key, current, points, drop in [('a', motor_pose, top_a, drop_a),
                                      ('b', mounting_pose, top_b, drop_b)]:
        errors[key+'_orthonormal'] = float(np.max(abs(current.T@current-np.eye(3))))
        errors[key+'_right_handed'] = float(abs(np.linalg.det(current)-1))
        errors[key+'_surface_plane'] = float(np.max(abs(points@current[:, 2]+zs)))
        errors[key+'_drop_starts_at_C'] = float(np.linalg.norm(drop[0]))
        errors[key+'_drop_ends_at_sample_center'] = float(np.linalg.norm(drop[1]-points.mean(axis=0)))
        errors[key+'_drop_normal_to_sample'] = float(np.linalg.norm((drop[0]-drop[1])/zs-current[:, 2]))
    errors['composed_pose_preserved'] = float(np.max(abs(pose-motor_pose@rotation(Z, -psi)@rotation(Y, chi))))
    def check_arc(key, points, origin, axis, start, angle, radius):
        v = points-origin
        errors[key+'_plane'] = float(np.max(abs(v@axis)))
        errors[key+'_radius'] = float(np.max(abs(np.linalg.norm(v, axis=1)-radius)))
        errors[key+'_start'] = float(np.linalg.norm(v[0]/radius-unit(start)))
        errors[key+'_end'] = float(np.linalg.norm(v[-1]/radius-rotation(axis, angle)@unit(start)))
        errors[key+'_signed_angle'] = float(abs(np.arctan2(
            axis@np.cross(v[0], v[-1]), v[0]@v[-1])-angle))
    check_arc('b_chi', chi_arc, pivot, chi_axis, Z, chi, chi_radius)
    check_arc('b_psi', psi_arc, pivot, Z, Y, -psi, psi_radius)
    check_arc('a_incidence', incidence_arc_a, hit_a, incidence_axis_a, -Y, incidence_a, .63)
    check_arc('c_yaw', yaw_arc, pivot, Z, X, -yaw, 2.50)
    check_arc('c_pitch', pitch_arc, pivot, pitch_axis, horizontal, pitch, 2.30)
    local_hits = {}
    for key, current, hit, tangent in [('a', motor_pose, hit_a, tangent_a)]:
        errors[key+'_beam_direction'] = float(np.linalg.norm(unit(hit-beam_start)-Y))
        errors[key+'_hit_on_surface'] = float(abs(hit@current[:, 2]+zs))
        errors[key+'_tangent_in_surface'] = float(abs(tangent@current[:, 2]))
        local = current.T@(hit+zs*current[:, 2]); local_hits[key] = local.tolist()
        assert abs(local[0]) < 1 and abs(local[1]) < .73
        assert hit[1] > beam_start[1]
    errors.update({
        'a_zs_length': float(abs(np.linalg.norm(zs_endpoints[1]-zs_endpoints[0])-zs)),
        'a_zs_normal_direction': float(np.linalg.norm((zs_endpoints[0]-zs_endpoints[1])/zs-motor_pose[:, 2])),
        'a_zs_plane_endpoint': float(abs(zs_endpoints[1]@motor_pose[:, 2]+zs)),
        'b_zs_length': float(abs(np.linalg.norm(zs_b_endpoints[1]-zs_b_endpoints[0])-zs)),
        'b_zs_normal_direction': float(np.linalg.norm((zs_b_endpoints[0]-zs_b_endpoints[1])/zs-mounting_normal)),
        'b_zs_plane_endpoint': float(abs(zs_b_endpoints[1]@mounting_normal+zs)),
        'a_zb_vertical_direction': float(np.linalg.norm((zb_endpoints[0]-zb_endpoints[1])/zb-Z)),
        'a_zb_top_at_pivot_height': float(abs(zb_endpoints[0, 2])),
        'a_zb_bottom_on_incident_ray': float(np.linalg.norm(zb_endpoints[1]-beam_start)),
        'a_incidence_equals_motor': float(abs(incidence_a-theta_m)),
        'a_incidence_guide_starts_at_hit': float(np.linalg.norm(incidence_guide_a[0]-hit_a)),
        'a_incidence_guide_in_surface': float(np.max(abs(incidence_guide_a@motor_pose[:,2]+zs))),
        'a_incidence_guide_surface_direction': float(np.linalg.norm(unit(incidence_guide_a[1]-hit_a)-tangent_a)),
        'a_incidence_arc_ends_on_guide': float(np.linalg.norm(unit(incidence_arc_a[-1]-hit_a)-tangent_a)),
        'b_chi_reaches_current_normal': float(np.linalg.norm((chi_arc[-1]-pivot)/chi_radius-mounting_normal)),
        'b_chi_axis_through_C': float(np.linalg.norm(np.cross(y_s_axis[0]-pivot, y_s_axis[1]-pivot))),
        'b_chi_axis_in_sample_plane': float(abs(chi_axis@mounting_normal)),
        'b_chi_axis_parallel_to_sample_plane': float(np.max(abs(y_s_axis@mounting_normal))),
        'b_chi_rotates_slab_about_C': float(np.max(abs(
            (rotation(chi_axis, chi)@rotation(Z, -psi)@np.vstack([corners-zs*Z, -zs*Z]).T).T
            -np.vstack([top_b, mounting_center])))),
        'b_psi_rotates_slab_about_C': float(np.max(abs(previous_b@rotation(Z, -psi).T-top_b))),
        'b_chi_axis_carried_by_azimuth': float(np.linalg.norm(chi_axis-rotation(Z, -psi)@Y)),
        'b_psi_reaches_sample_y': float(np.linalg.norm(psi_arc[-1]/psi_radius-chi_axis)),
        'b_mounting_order': float(np.max(abs(mounting_pose-rotation(Z, -psi)@rotation(Y, chi)))),
        'composed_incidence_from_mounting': float(abs(-Y@normal-(
            np.sin(theta_m)*np.cos(chi)+np.cos(theta_m)*np.sin(chi)*np.sin(psi)))),
        'c_axis_unit': float(abs(np.linalg.norm(g)-1)),
        'c_axis_yaw': float(abs(np.arctan2(g[1], g[0])+yaw)),
        'c_axis_pitch': float(abs(np.arcsin(g[2])-pitch))})
    assert max(errors.values()) < 1e-12, errors
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    texts = list(fig.texts)+[t for ax in fig.axes for t in ax.texts if t.get_text()]
    # Annotation extents include the leader. Check the actual text box for
    # callouts, and inspect leader clearance in the rendered page.
    boxes = [(t.get_bbox_patch().get_window_extent(renderer) if t.get_bbox_patch() is not None
              else t.get_window_extent(renderer)) for t in texts]
    clipped = [t.get_text() for t, box in zip(texts, boxes) if
               box.x0 < 0 or box.y0 < 0 or box.x1 > fig.bbox.width or box.y1 > fig.bbox.height]
    overlaps = [(texts[i].get_text(), texts[j].get_text()) for i in range(len(texts))
                for j in range(i+1, len(texts)) if boxes[i].overlaps(boxes[j])]
    assert not clipped, clipped
    assert not overlaps, overlaps
    pdf = OUT/'Sample_Goniometer_Geometry.pdf'
    for ext in ['pdf', 'svg', 'png']:
        fig.savefig(pdf.with_suffix('.'+ext), dpi=300)
    shutil.copyfile(pdf, ROOT/'figures/geometry/sample_goniometer_journal.pdf')
    np.savez_compressed(OUT/'drawn_geometry.npz', **arrays)
    report = {'scope': 'October 21 notes 3-5: show incidence without the motor-angle annotation, add the sample offset in b and isolate the motor axis in c. Schematic checks only.',
              'panel_order': ['yz side view of aligned mounting', 'chi about sample in-plane y and -psi about lab z at motor zero',
                              'axis yaw and pitch without the sample'],
              'coordinate_system': 'Laboratory xyz at C in every panel; x out of page in a, ideal g along x. Teal y_s in b is the sample in-plane y direction after azimuth.',
              'mounting_chi_psi_deg': [18., 22.], 'motor_deg_by_panel': [29., 0., 0.],
              'incidence_a_deg': float(np.rad2deg(incidence_a)),
              'incident_ray': 'Laboratory +y ray shown in a; beam and motor arc omitted from b to isolate mounting.',
              'pivot_guides': 'Dashed C-to-sample-center lines follow the perpendicular offset -zs*n_s.',
              'incidence_guide': 'Dashed tangent through the beam-surface intersection bounds theta_i with the incident beam. The old horizontal sample outline below the beam is removed.',
              'mounting_guides': 'Both rotation axes pass through C. chi turns z to n_s about y_s, parallel to the sample plane. The -psi sector turns laboratory y to y_s about z through C. Gray outline is after chi, before azimuth.',
              'axis_yaw_pitch_deg': [24., 17.], 'z_s': zs, 'z_b': zb,
              'local_hits': local_hits, 'geometry_errors': errors,
              'clipped_text': clipped, 'overlapping_text': overlaps,
              'pdf_sha256': hashlib.sha256(pdf.read_bytes()).hexdigest(),
              'renderer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (OUT/'geometry_verification.json').write_text(json.dumps(report, indent=2)+'\n')
    plt.close(fig)
    print(json.dumps({'max_geometry_error': max(errors.values()), 'checks': len(errors),
                      'clipped': clipped, 'overlaps': overlaps, 'output': str(pdf)}, indent=2))


if __name__ == '__main__':
    main()
