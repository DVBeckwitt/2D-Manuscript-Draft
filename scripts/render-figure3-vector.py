"""Figure 3: scattering and detector angles in one perspective view.

Distances and selected ray angles are illustrative, not experimental parameters.
The azimuth arc and selected ray share one reference-plane hit. The tilted normal is an overlay
relative to that plane; its own physical plane is not drawn.
The reviewed PDF is installed separately as the manuscript asset.
"""
from pathlib import Path
import hashlib
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from matplotlib.path import Path as MplPath
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/advisor_oct21_revision_20261021/geometry/figure3"
PDF = OUT / "Figure_3_Laboratory_Detector_Geometry.pdf"
INK = "#26333F"
MUTED = "#687680"
EDGE = "#9FAEB7"
GRID = "#DFE6EA"
BLUE = "#2369A1"
RED = "#B74C38"
TEAL = "#087F83"
FACE = "#F3F6F8"
WIDTH, HEIGHT = 1.10, 1.15
FIGURE_SIZE = (7.2, 4.8)

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9,
    "mathtext.fontset": "dejavusans", "text.usetex": False,
    "pdf.fonttype": 42, "svg.fonttype": "none",
    "text.color": INK, "axes.linewidth": .8,
    "savefig.facecolor": "white", "lines.solid_capstyle": "round",
    "lines.dash_capstyle": "butt", "svg.hashsalt": "figure3-vector",
})

# Author-requested smaller azimuth magnitude and moderately larger scattering
# angle. Preserve the SI sign convention, not the preceding example's values.
S = np.zeros(3)
C = np.array([0., 2.35, 0.])
D = C[1]
TARGET_THETA = np.deg2rad(25.)
TARGET_PHI = np.deg2rad(-30.)
RHO = D*np.tan(TARGET_THETA)
H = np.array([-RHO*np.sin(TARGET_PHI), D, RHO*np.cos(TARGET_PHI)])
SI = np.array([0., 1., 0.])
INCIDENT_START = np.array([0., -1.1, 0.])
SF = H / np.linalg.norm(H)
NDET = -SI
THETA = np.arccos(SI @ SF)
PHI = np.arctan2(-SF[0], SF[2])
TRANSVERSE = np.array([H[0], 0., H[2]])
TRANSVERSE /= np.linalg.norm(TRANSVERSE)
elev = np.deg2rad(18)
roll = np.deg2rad(0)
camera = np.array([[.6, .8, 0.], [-.8*np.sin(elev), .6*np.sin(elev), np.cos(elev)]])
PROJ = np.array([[np.cos(roll), -np.sin(roll)],
                 [np.sin(roll), np.cos(roll)]]) @ camera


def project(x):
    return np.asarray(x) @ PROJ.T


def line(ax, xy, color=INK, lw=.8, style="-", z=3):
    xy = np.asarray(xy)
    return ax.plot(xy[:, 0], xy[:, 1], color=color, lw=lw, ls=style, zorder=z)[0]


def line3(ax, xyz, **kwargs):
    return line(ax, project(xyz), **kwargs)


def arrow(ax, start, end, color=INK, lw=1.0, size=7, z=6, double=False):
    ax.annotate("", xy=end, xytext=start, arrowprops={
        "arrowstyle": "<->" if double else "-|>",
        "mutation_scale": size, "color": color, "lw": lw,
        "shrinkA": 0, "shrinkB": 0,
    }, zorder=z)


def arrow3(ax, start, end, **kwargs):
    arrow(ax, project(start), project(end), **kwargs)


def label(ax, x, y, text, color=INK, size=9, ha="left", va="center", **kwargs):
    return ax.text(x, y, text, color=color, fontsize=size, ha=ha, va=va, zorder=20, **kwargs)


def label3(ax, xyz, text, dx=0., dy=0., **kwargs):
    p = project(xyz)
    return label(ax, p[0]+dx, p[1]+dy, text, **kwargs)


def laboratory_axes(ax, origin, beam_axis=False):
    """Translate the same laboratory frame without rotating its basis."""
    length = .35
    ends = origin + length*np.eye(3)
    labels = []
    for end, name in zip(ends, ["x", "y", "z"]):
        # At the beam tail, the blue incident ray itself supplies the +y axis.
        if not (beam_axis and name == "y"):
            arrow3(ax, origin, end, color=MUTED, lw=.75, size=5.8, z=12)
        shift = {"x": (.025, -.065), "y": (.055, .045), "z": (-.02, .065)}[name]
        if beam_axis and name == "y":
            shift = (.0, .08)
        labels.append(label3(ax, end, f"${name}$", dx=shift[0], dy=shift[1],
                             color=MUTED, size=9, ha="center"))
    return ends, labels


def rotation(axis, angle):
    axis = np.asarray(axis, dtype=float)
    axis /= np.linalg.norm(axis)
    x, y, z = axis
    cross = np.array([[0., -z, y], [z, 0., -x], [-y, x, 0.]])
    return np.eye(3)*np.cos(angle)+(1-np.cos(angle))*np.outer(axis, axis)+np.sin(angle)*cross


def normal_angles(ax):
    """Show two exact angular departures, translated to the detector corner.

    gamma rotates n0 about z to an intermediate horizontal normal q; beta
    rotates q about Rz(gamma)x to n. The normal arrow points from its tail
    toward the corner, stopping short so the arrowhead clears the frame.
    The arcs use the opposite rays; their angles are unchanged by reversal.
    """
    beta, gamma = np.deg2rad([10., 12.])
    rz = rotation([0, 0, 1], gamma)
    rot = rz@rotation([1, 0, 0], beta)
    normal = rot@NDET
    intermediate = rz@NDET
    base = np.array([WIDTH, D, HEIGHT])
    scale = 1.25
    tail = base-scale*normal
    head = base-.20*normal
    reference_tip = base-scale*NDET
    intermediate_tip = base-scale*intermediate
    gamma_radius, beta_radius = .87, 1.04
    gamma_arc = np.array([base-gamma_radius*rotation([0, 0, 1], t)@NDET
                          for t in np.linspace(0, gamma, 60)])
    beta_arc = np.array([base-beta_radius*rz@rotation([1, 0, 0], t)@NDET
                         for t in np.linspace(0, beta, 60)])

    line3(ax, [base, reference_tip], color=EDGE, lw=.8,
          style=(0, (3, 2)), z=6)
    line3(ax, [base, intermediate_tip], color=EDGE, lw=.8,
          style=(0, (2, 2)), z=7)
    line3(ax, [head, base], color=EDGE, lw=.7, z=6)
    arrow3(ax, tail, head, color=INK, lw=1.25, size=7.5, z=10)
    normal_label = label3(ax, tail, r"$\hat{\mathbf{n}}_{\mathrm{det}}$", dx=-.04,
                         dy=.22, size=10, ha="right")
    line3(ax, gamma_arc, color=TEAL, lw=1.0, z=11)
    line3(ax, beta_arc, color=TEAL, lw=1.0, z=11)
    label3(ax, gamma_arc[len(gamma_arc)//2], r"$\gamma_D$", dx=.15,
           dy=-.17, size=9.5, color=TEAL, ha="center")
    label3(ax, beta_arc[len(beta_arc)//2], r"$\beta_D$", dx=-.09,
           dy=.20, size=9.5, color=TEAL, ha="center")
    ax.plot(*project(base), "o", ms=2.8, color=INK, zorder=12)
    return {"normal": normal, "intermediate": intermediate,
            "base": base, "tail": tail, "head": head,
            "intermediate_tip": intermediate_tip,
            "reference_tip": reference_tip, "scale": scale,
            "gamma_arc": gamma_arc, "beta_arc": beta_arc,
            "gamma_radius": gamma_radius, "beta_radius": beta_radius,
            "rotation": rot, "angles_rad": np.array([beta, gamma]),
            "normal_label": normal_label}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    PDF.parent.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=FIGURE_SIZE, facecolor="white")
    ax = fig.add_axes([.025, .06, .95, .90])
    ax.set(xlim=(-1.22, 3.95), ylim=(-1.51, 2.08), aspect="equal")
    ax.axis("off")
    front = np.array([[-WIDTH, D, -HEIGHT], [WIDTH, D, -HEIGHT],
                      [WIDTH, D, HEIGHT], [-WIDTH, D, HEIGHT]])
    back = front + [0, .13, 0]
    # Slightly recessed, neutral detector housing. No simulated intensity.
    for ids, fill in [([0, 1], "#CFD8DE"), ([1, 2], "#DBE2E7"), ([2, 3], "#E8EDF0")]:
        i, j = ids
        poly = np.array([front[i], front[j], back[j], back[i]])
        ax.add_patch(Polygon(project(poly), facecolor=fill, edgecolor=EDGE, lw=.7, zorder=1))
    ax.add_patch(Polygon(project(front), facecolor=FACE, edgecolor=INK, lw=1.05, zorder=2))
    # Only major guide lines, avoiding an invented detector pixel count.
    for q in [-.5, .5]:
        line3(ax, [[q, D, -HEIGHT], [q, D, HEIGHT]], color=GRID, lw=.55, z=2.2)
        line3(ax, [[-WIDTH, D, q], [WIDTH, D, q]], color=GRID, lw=.55, z=2.2)
    label(ax, project(C)[0]-.16, project(front)[:, 1].max()+.20,
          "Detector", size=8.8, ha="center")

    # Reference beam and selected scattered ray; equal-magnitude wavevectors
    # are directions along paths here, not a magnitude plot.
    # The D dimension below also marks the direct-beam path from S to C.
    sample = 1.45*np.array([[-.2, -.188, -.068], [.2, -.188, -.068],
                            [.2, .188, .068], [-.2, .188, .068]])
    sample_bottom = sample - [0, 0, .07]
    for i, j in [(0, 1), (1, 2), (2, 3)]:
        ax.add_patch(Polygon(project([sample[i], sample[j], sample_bottom[j], sample_bottom[i]]),
                             facecolor="#929FA8", edgecolor=MUTED, lw=.45, zorder=5))
    ax.add_patch(Polygon(project(sample), facecolor="#CDD7DE", edgecolor=INK, lw=.7, zorder=6))
    arrow3(ax, INCIDENT_START, S, color=BLUE, lw=1.8, size=8.5, z=8)
    arrow3(ax, S, H, color=RED, lw=1.8, size=8.5, z=8)
    label3(ax, [0, -.63, 0], r"$\mathbf{k}_i$", dy=.18, color=BLUE, size=11)
    label3(ax, .43*H, r"$\mathbf{k}_f$", dx=-.04, dy=.20, color=RED, size=11)
    label(ax, -.14, -.42, "Sample", size=9.2, ha="right")
    ax.plot(*project(S), "o", ms=3.3, color=INK, zorder=9)

    # Incidence is measured against the actual drawn surface at the beam hit.
    sample_normal = np.cross(sample[1]-sample[0], sample[3]-sample[0])
    sample_normal /= np.linalg.norm(sample_normal)
    theta_i = np.arcsin(-SI@sample_normal)
    upstream_tangent = -SI+float(SI@sample_normal)*sample_normal
    upstream_tangent /= np.linalg.norm(upstream_tangent)
    incidence_axis = np.cross(-SI, upstream_tangent)
    incidence_axis /= np.linalg.norm(incidence_axis)
    incidence_arc = np.array([.70*rotation(incidence_axis, angle)@(-SI)
                             for angle in np.linspace(0., theta_i, 80)])
    incidence_guide = np.array([S, 1.04*upstream_tangent])
    line3(ax, incidence_guide, color=MUTED, lw=.8, style=(0, (3, 2)), z=7)
    line3(ax, incidence_arc, color=BLUE, lw=1.05, z=10)
    incidence_label = label3(ax, incidence_arc[40], r"$\theta_i$", dx=-.02, dy=-.29,
           color=BLUE, size=10, ha="center")

    # Both angular wedges are computed from the selected ray.
    angles = np.linspace(0, THETA, 80)
    scattering_arc = .88*(np.cos(angles)[:, None]*SI + np.sin(angles)[:, None]*TRANSVERSE)
    wedge = np.vstack([S, scattering_arc, S])
    ax.add_patch(Polygon(project(wedge), facecolor="#E6F1F1", edgecolor="none", zorder=3.5))
    line3(ax, scattering_arc, color=TEAL, lw=1.05, z=9)
    arc_mid = .90*(np.cos(.5*THETA)*SI+np.sin(.5*THETA)*TRANSVERSE)
    label3(ax, arc_mid, r"$2\theta$", dx=.12, dy=.00, color=TEAL, size=10)

    # Reference detector center and its axes.
    ax.plot(*project(C), "o", ms=3.0, mec=INK, mfc="white", mew=.8, zorder=10)
    arrow3(ax, C, C+[.94, 0, 0], color=MUTED, lw=.85, size=6)
    arrow3(ax, C, C+[0, 0, .87], color=MUTED, lw=.85, size=6)
    xprime_label = label3(ax, C+[.94, 0, 0], r"$x'$", dx=-.02, dy=-.16,
                         size=10, ha="center")
    label3(ax, C+[0, 0, .87], r"$z'$", dx=-.12, dy=.015, size=10)
    line3(ax, [C, H], color=TEAL, lw=.8, style=(0, (3, 2)), z=6)
    # phi_f is measured from +z' toward -x'; the displayed ray has phi_f < 0.
    phi_grid = np.linspace(0, PHI, 101)
    azimuth_arc = .55*np.column_stack([-np.sin(phi_grid), np.cos(phi_grid)])
    azimuth_arc3 = C + np.column_stack([azimuth_arc[:, 0],
                                      np.zeros_like(phi_grid), azimuth_arc[:, 1]])
    ax.add_patch(Polygon(project(np.vstack([C, azimuth_arc3, C])),
                         facecolor="#E4F0F0", edgecolor="none", zorder=3))
    line3(ax, azimuth_arc3, color=TEAL, lw=1.0, z=9)
    arrow3(ax, azimuth_arc3[-5], azimuth_arc3[-1], color=TEAL, lw=1., size=5.3, z=9)
    phi_label = label3(ax, azimuth_arc3[len(phi_grid)//2], r"$\phi_f$", dx=.25, dy=-.10,
                       color=TEAL, size=10, ha="center")
    ax.plot(*project(H), "o", ms=5.2, mfc=RED, mec="white", mew=.7, zorder=12)
    p_label = label3(ax, H, r"$P$", dx=.11, dy=-.14, size=10, color=RED)

    tilt = normal_angles(ax)
    normal_axis_ends, normal_axis_labels = laboratory_axes(ax, tilt['reference_tip'])

    # Measure directly between the beam/sample hit and the direct-beam center
    # on the detector reference plane, rather than an offset frame dimension.
    ds, dc = S.copy(), C.copy()
    arrow3(ax, ds, dc, lw=.8, size=6, double=True)
    label3(ax, .5*(ds+dc), r"$D$", dy=-.20, size=10, ha="center")

    # The laboratory origin lies on the incident beam, making +y collinear
    # with k_i. The detector-side triad repeats these same laboratory axes.
    beam_axis_ends, beam_axis_labels = laboratory_axes(ax, INCIDENT_START, beam_axis=True)

    hit2 = H[[0, 2]]
    # Checks bind the in-plane angular arc to the same selected ray.
    theta_tan = np.arctan2(np.hypot(H[0], H[2]), D)
    reconstructed = np.array([-np.sin(THETA)*np.sin(PHI), np.cos(THETA),
                              np.sin(THETA)*np.cos(PHI)])
    assertions = {
        "incidence_surface_normal_error": float(np.max(abs(sample@sample_normal))),
        "incidence_tangent_surface_error": float(abs(upstream_tangent@sample_normal)),
        "incidence_arc_start_error": float(np.linalg.norm(incidence_arc[0]/.70+SI)),
        "incidence_arc_end_error": float(np.linalg.norm(incidence_arc[-1]/.70-upstream_tangent)),
        "incidence_definition_error_rad": float(abs(theta_i-np.arccos(-SI@upstream_tangent))),
        "distance_start_at_sample_error": float(np.linalg.norm(ds-S)),
        "distance_end_at_detector_center_error": float(np.linalg.norm(dc-C)),
        "distance_along_incident_beam_error": float(np.linalg.norm((dc-ds)/D-SI)),
        "distance_length_error": float(abs(np.linalg.norm(dc-ds)-D)),
        "camera_orthonormal_error": float(np.max(np.abs(PROJ@PROJ.T-np.eye(2)))),
        "scattering_angle_error_rad": float(abs(THETA-theta_tan)),
        "exit_direction_reconstruction_error": float(np.max(np.abs(reconstructed-SF))),
        "scattering_arc_endpoint_error": float(np.linalg.norm(scattering_arc[-1]/.88-SF)),
        "azimuth_arc_endpoint_error": float(np.linalg.norm(azimuth_arc[-1]/.55-hit2/np.linalg.norm(hit2))),
        "azimuth_inplane_endpoint_error": float(np.linalg.norm((azimuth_arc3[-1]-C)/.55-TRANSVERSE)),
        "detector_normal_inplane_dot_max": float(max(abs(NDET[0]), abs(NDET[2]))),
        "target_scattering_angle_error_rad": float(abs(THETA-TARGET_THETA)),
        "target_azimuth_error_rad": float(abs(PHI-TARGET_PHI)),
        "tilted_normal_unit_error": float(abs(np.linalg.norm(tilt['normal'])-1)),
        "normal_arrow_direction_error": float(np.linalg.norm((tilt['head']-tilt['tail'])/(tilt['scale']-.20)-tilt['normal'])),
        "normal_anchor_upper_right_error": float(np.linalg.norm(tilt['base']-front[2])),
        "beta_angle_error_rad": float(abs(np.arccos(tilt['normal']@tilt['intermediate'])-tilt['angles_rad'][0])),
        "gamma_angle_error_rad": float(abs(np.arccos(NDET@tilt['intermediate'])-tilt['angles_rad'][1])),
        "beta_arc_end_error": float(np.linalg.norm((tilt['base']-tilt['beta_arc'][-1])/tilt['beta_radius']-tilt['normal'])),
        "gamma_arc_end_error": float(np.linalg.norm((tilt['base']-tilt['gamma_arc'][-1])/tilt['gamma_radius']-tilt['intermediate'])),
        "tilted_normal_own_plane_orthogonality": float(max(abs(tilt['normal']@(tilt['rotation']@v)) for v in [np.array([1., 0., 0.]), np.array([0., 0., 1.])])),
        "beam_y_axis_collinearity": float(np.linalg.norm(np.cross(beam_axis_ends[1]-INCIDENT_START, S-INCIDENT_START))),
        "normal_guide_y_axis_collinearity": float(np.linalg.norm(np.cross(normal_axis_ends[1]-tilt['reference_tip'], tilt['reference_tip']-tilt['base']))),
        "repeated_lab_axis_direction_error": float(np.max(np.abs((normal_axis_ends-tilt['reference_tip'])-(beam_axis_ends-INCIDENT_START)))),
    }
    assert max(assertions.values()) < 1e-12, assertions
    assert NDET @ SF < 0 and PHI < 0
    assert abs(hit2[0]) < WIDTH and abs(hit2[1]) < HEIGHT
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    # Check the specific label/black-frame collision raised during review.
    # The 2 pt margin is measured at the actual exported figure size.
    label_frame_checks = []
    for panel, text_artist, axes, edges in [
        ("perspective", p_label, ax, [project(front[[2, 3]]), project(front[[1, 2]])]),
        ("perspective", xprime_label, ax, [project(front[[1, 2]]), project([C, C+[.94, 0, 0]])]),
        ("perspective", phi_label, ax, [project([S, H]), project([C, H])]),
        ("perspective", incidence_label, ax, [project(incidence_guide),
             project([INCIDENT_START, beam_axis_ends[0]])]),
    ]:
        bounds = text_artist.get_window_extent(renderer).padded(2*fig.dpi/72)
        overlap = any(MplPath(axes.transData.transform(edge)).intersects_bbox(bounds, filled=False)
                      for edge in edges)
        assert not overlap, f"{text_artist.get_text()} label overlaps a checked line"
        label_frame_checks.append({"panel": panel, "label": text_artist.get_text(),
                                   "clearance_margin_pt": 2., "intersects_checked_lines": bool(overlap)})
    all_text = list(fig.texts) + [t for a in fig.axes for t in a.texts if t.get_text()]
    clipped = []
    for t in all_text:
        b = t.get_window_extent(renderer)
        if b.x0 < 0 or b.y0 < 0 or b.x1 > fig.bbox.width or b.y1 > fig.bbox.height:
            clipped.append(t.get_text())
    assert not clipped, clipped
    fig.savefig(PDF)
    fig.savefig(OUT/"Figure_3_Laboratory_Detector_Geometry.svg")
    fig.savefig(OUT/"Figure_3_Laboratory_Detector_Geometry.png", dpi=300)
    checks = {
        "scope": "October 21 note 2: incidence theta_i is drawn at the beam hit against the actual sample-surface tangent. Existing ray, detector, sample and scattering-angle geometry are preserved.",
        "source": "figures/geometry/system_geometry.tex",
        "source_sha256": hashlib.sha256((ROOT/"figures/geometry/system_geometry.tex").read_bytes()).hexdigest(),
        "reference_convention": "2D_Supplemental/sections/s1_geometry.tex: phi_f=atan2(-s_fx,s_fz)",
        "figure_inches": list(FIGURE_SIZE), "minimum_text_pt": 8.8,
        "use_external_latex": False, "manuscript_installed": False,
        "sample": S.tolist(), "detector_center": C.tolist(), "hit": H.tolist(),
        "distance_endpoints": [ds.tolist(), dc.tolist()],
        "distance_definition": "Beam/sample intersection to direct-beam center, along the incident direction in the detector reference pose.",
        "two_theta_deg": float(np.rad2deg(THETA)), "phi_f_deg": float(np.rad2deg(PHI)),
        "incidence_deg": float(np.rad2deg(theta_i)),
        "normal_example_construction": "n=Rz(gamma_D) Rx(beta_D) (-y), beta_D=10 degrees, gamma_D=12 degrees. gamma_D is the azimuth from n0 to the horizontal intermediate direction q=Rz(gamma_D)n0. beta_D is elevation departure from q about the transported axis Rz(gamma_D)x. Arc rays are reversed together to fit above/right of the corner. Illustrative angle construction, not a claim about instrument calibration order.",
        "normal_departure_deg": float(np.rad2deg(np.arccos(tilt['normal']@NDET))),
        "tilted_normal": tilt['normal'].tolist(),
        "normal_angles_deg": np.rad2deg(tilt['angles_rad']).tolist(),
        "normal_components_drawn": False,
        "laboratory_axis_origins": [INCIDENT_START.tolist(), tilt['reference_tip'].tolist()],
        "laboratory_axis_ends": [beam_axis_ends.tolist(), normal_axis_ends.tolist()],
        "geometry_errors": assertions, "out_of_canvas_text": clipped,
        "label_frame_clearance": label_frame_checks,
        "pdf_sha256": hashlib.sha256(PDF.read_bytes()).hexdigest(),
        "renderer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    (OUT/"verification.json").write_text(json.dumps(checks, indent=2)+"\n", encoding="utf-8")
    np.savez_compressed(OUT/"drawn_geometry.npz", sample=S, center=C, hit=H, incident=SI,
                        exit=SF, detector_normal=NDET, projection=PROJ,
                        detector_front=front, sample_vertices=sample,
                        scattering_arc=scattering_arc, azimuth_arc=azimuth_arc,
                        azimuth_arc3=azimuth_arc3, normal_head=tilt['head'],
                        tilted_normal=tilt['normal'], normal_base=tilt['base'],
                        normal_tail=tilt['tail'], normal_intermediate=tilt['intermediate'],
                        beta_arc=tilt['beta_arc'], gamma_arc=tilt['gamma_arc'],
                        normal_reference_tip=tilt['reference_tip'],
                        laboratory_axis_origins=[INCIDENT_START, tilt['reference_tip']],
                        laboratory_axis_ends=[beam_axis_ends, normal_axis_ends],
                        distance_endpoints=[ds, dc], sample_normal=sample_normal,
                        incidence_arc=incidence_arc, incidence_surface_guide=incidence_guide)
    print(json.dumps(checks, indent=2))


if __name__ == "__main__":
    main()
