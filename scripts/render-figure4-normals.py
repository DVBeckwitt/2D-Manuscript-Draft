"""Two-panel Figure 4: crystallite normals and their reciprocal-space tilt.

Illustrative finite rotations only; no fitted orientation law is asserted.
The separate Figure 7 carries the azimuthal sweep and Ewald selection.
"""
from pathlib import Path
import hashlib
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import to_rgb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/advisor_notation_simplification_20261027/figures/figure6"
ASSET = ROOT / "figures/mosaic/mosaic_normals_and_tilt_journal.pdf"
INK, GRAY, LIGHT, TEAL = "#20252a", "#8a939a", "#dce1e5", "#087d88"
DEG = np.pi / 180
EXAMPLES = np.array([-20.0, 0.0, 20.0]) * DEG
THETA0 = 38 * DEG
WINDOW = 30 * DEG
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9,
    "mathtext.fontset": "dejavusans", "pdf.fonttype": 42,
    "svg.fonttype": "none", "text.color": INK,
})


def ry(angle):
    c, s = np.cos(angle), np.sin(angle)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def arrow(ax, start, end, color=INK, lw=1.1, size=8, zorder=6):
    ax.annotate("", xy=end, xytext=start, arrowprops={
        "arrowstyle": "-|>", "color": color, "lw": lw,
        "mutation_scale": size, "shrinkA": 0, "shrinkB": 0,
    }, zorder=zorder)


def angular_arc(ax, origin, theta0, signed_angle, radius):
    t = theta0 + np.linspace(0, signed_angle, 51)
    xy = origin + radius * np.column_stack([np.sin(t), np.cos(t)])
    ax.plot(xy[:, 0], xy[:, 1], color=INK, lw=.8, zorder=7)
    arrow(ax, xy[-4], xy[-1], lw=.7, size=5, zorder=8)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(7.2, 2.65), facecolor="white")
    fig.text(.028, .93, "(a)", fontsize=10, va="top")
    fig.text(.555, .93, "(b)", fontsize=10, va="top")

    ax = fig.add_axes([.035, .12, .46, .74])
    ax.set(xlim=(-1.82, 1.82), ylim=(-.16, 1.61), aspect="equal")
    ax.axis("off")
    ax.plot([-1.70, 1.70], [0, 0], color=GRAY, lw=.9)
    # Right-handed sample axes in this xz section: positive y is into the page.
    axis_origin = (-1.70, 0.)
    arrow(ax, axis_origin, (-1.14, 0.), INK, lw=.8, size=6)
    arrow(ax, axis_origin, (-1.70, .58), INK, lw=.8, size=6)
    ax.plot(*axis_origin, "o", ms=5.0, mfc="white", mec=INK, mew=.7, zorder=8)
    ax.plot(*axis_origin, "x", ms=3.0, color=INK, mew=.7, zorder=9)
    ax.text(-1.14, -.10, r"$x$", fontsize=9, ha="center", va="top")
    ax.text(-1.70, .63, r"$z$", fontsize=9, ha="center")
    ax.text(-1.80, -.07, r"$y$", fontsize=9, ha="right", va="top")
    normals, tangents, layer_endpoints = [], [], []
    for center, angle in zip([-1.08, 0., 1.08], EXAMPLES):
        normal3 = ry(angle) @ np.array([0., 0., 1.])
        tangent3 = ry(angle) @ np.array([1., 0., 0.])
        normal, tangent = normal3[[0, 2]], tangent3[[0, 2]]
        origin = np.array([center, .28])
        normals.append(normal3)
        tangents.append(tangent3)
        for offset in [-.075, 0., .075]:
            midpoint = origin + offset * normal
            endpoints = np.array([midpoint-.30*tangent, midpoint+.30*tangent])
            ax.plot(endpoints[:, 0], endpoints[:, 1], color=GRAY, lw=2.1,
                    solid_capstyle="butt")
            layer_endpoints.append(endpoints)
        if angle != 0:
            ax.plot([center, center], [.28, 1.40], color=LIGHT,
                    lw=.9, ls=(0, (3, 2)))
        arrow(ax, origin, origin+1.05*normal,
              INK if angle == 0 else TEAL, lw=1.2)
        if angle != 0:
            angular_arc(ax, origin, 0., angle, .47)
            label = r"$\alpha$"
            ax.text(center + np.sign(angle)*.15, .96, label,
                    fontsize=8.5, ha="center")
    ax.text(.06, 1.39, r"$\hat{\mathbf{n}}_s$", fontsize=10)
    ax.text(1.52, 1.29, r"$\hat{\mathbf{n}}_c$", fontsize=10, ha="center")

    ax = fig.add_axes([.585, .10, .37, .78])
    ax.set(xlim=(-.12, 1.20), ylim=(-.13, 1.16), aspect="equal")
    ax.axis("off")
    arrow(ax, (0, 0), (1.10, 0), GRAY, lw=.75)
    arrow(ax, (0, 0), (0, 1.08), GRAY, lw=.75)
    ax.text(1.10, -.09, r"$G_R$", fontsize=9, ha="center")
    ax.text(.035, 1.075, r"$G_z$", fontsize=9)
    ax.text(-.045, -.055, "O", fontsize=9, ha="right", va="top")
    g = np.array([np.sin(THETA0), 0, np.cos(THETA0)])
    delta = np.linspace(-WINDOW, WINDOW, 301)
    rotated = np.array([ry(d) @ g for d in delta])
    xy = rotated[:, [0, 2]]
    segments = np.stack([xy[:-1], xy[1:]], axis=1)
    midpoints = (delta[:-1]+delta[1:])/2
    # A generic symmetric schematic weight, distinct from the fitted mixture.
    strength = .15 + .85*np.exp(-np.abs(midpoints)/.18)
    colors = (1-strength[:, None]) + strength[:, None]*np.array(to_rgb(TEAL))
    ax.add_collection(LineCollection(segments, colors=colors, linewidths=6,
                                     capstyle="butt", rasterized=True, zorder=3))
    selected = np.array([ry(d) @ g for d in EXAMPLES])
    for angle, point in zip(EXAMPLES, selected):
        arrow(ax, (0, 0), point[[0, 2]],
              INK if angle == 0 else TEAL, lw=1.15)
    ax.plot(g[0], g[2], "o", color=INK, ms=3.7, zorder=9)
    ax.text(g[0]+.045, g[2]+.055, r"$\mathbf{G}$", fontsize=10)
    # Evaluate the polar coordinate alpha_G at the black reference vector.
    # The same coordinate varies by +/- Delta alpha_G under the shown tilts.
    angular_arc(ax, np.array([0., 0.]), 0., THETA0, .23)
    alpha_label = np.array([-.035, .30])
    ax.text(*alpha_label, r"$\alpha_G$", fontsize=8.5, ha="right", va="center")
    for sign in [-1, 1]:
        angular_arc(ax, np.array([0., 0.]), THETA0, sign*20*DEG, .40)
        theta = THETA0 + sign*10*DEG
        point = .72*np.array([np.sin(theta), np.cos(theta)])
        ax.text(*point, r"$-\Delta\alpha_G$" if sign < 0 else r"$+\Delta\alpha_G$",
                fontsize=8.5, ha="center")
    fig.text(.78, .025, r"Coplanar rotation: $\Delta\alpha_G=\alpha$",
             fontsize=8.5, ha="center", va="bottom")

    normals, tangents = np.array(normals), np.array(tangents)
    reciprocal_changes = np.arctan2(selected[:, 0], selected[:, 2]) - np.arctan2(g[0], g[2])
    normal_tilt_magnitudes = np.abs(np.arctan2(normals[:, 0], normals[:, 2]))
    checks = {
        "scope": "Finite-rotation geometric illustration, not fitted data or model-equivalence evidence",
        "retained_original_panels": ["a", "c"],
        "new_panel_labels": ["a", "b"],
        "normal_tilts_deg": [-20, 0, 20],
        "reciprocal_reference_polar_deg": 38,
        "drawn_signed_tilt_window_deg": [-30, 30],
        "same_rotation_for_normals_and_reciprocal_vectors": True,
        "real_space_axes": "Right-handed xz side view: x right along substrate, z up, positive y into page marked by a circled cross.",
        "reciprocal_horizontal_axis": "G_R = sqrt(G_x^2 + G_y^2); equals positive G_x throughout the illustrated xz arc, where G_y = 0.",
        "angle_label_convention": "alpha is crystallite-normal tilt; alpha_G is the Bragg-vector polar coordinate from the substrate normal, evaluated at the black reference vector in this drawing. Basal rotation keeps its value fixed; mosaic tilts change it by the signed +/- Delta alpha_G shown. The artwork states Delta alpha_G = alpha only for the shown coplanar rotations. No separate reference-angle symbol is introduced.",
        "illustrated_absolute_polar_angles_deg": (np.arctan2(selected[:, 0], selected[:, 2])/DEG).tolist(),
        "drawn_signed_reciprocal_changes_deg": (reciprocal_changes/DEG).tolist(),
        "reciprocal_signed_change_max_error": float(np.max(np.abs(reciprocal_changes-EXAMPLES))),
        "normal_finite_change_magnitude_max_error": float(np.max(np.abs(normal_tilt_magnitudes-np.abs(EXAMPLES)))),
        "normal_layer_orthogonality_max_error": float(np.max(np.abs(np.sum(normals*tangents, axis=1)))),
        "normal_length_max_error": float(np.max(np.abs(np.linalg.norm(normals, axis=1)-1))),
        "reciprocal_length_max_error": float(np.max(np.abs(np.linalg.norm(rotated, axis=1)-1))),
        "signed_weight_symmetry_max_error": float(np.max(np.abs(strength-strength[::-1]))),
        "appearance": "Single teal hue with schematic symmetric lightness; same fonts/colors as Figure7",
        "renderer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    for key in ["normal_layer_orthogonality_max_error", "normal_length_max_error",
                "reciprocal_length_max_error", "signed_weight_symmetry_max_error",
                "reciprocal_signed_change_max_error", "normal_finite_change_magnitude_max_error"]:
        assert checks[key] < 1e-12, (key, checks[key])
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    all_text = list(fig.texts) + [t for ax in fig.axes for t in ax.texts]
    clipped = []
    for text in all_text:
        b = text.get_window_extent(renderer)
        if b.x0 < 0 or b.y0 < 0 or b.x1 > fig.bbox.width or b.y1 > fig.bbox.height:
            clipped.append(text.get_text())
    assert not clipped, clipped
    checks["out_of_canvas_text"] = clipped
    for ext in ["pdf", "png", "svg"]:
        fig.savefig(OUT/f"Figure_4_Normals_and_Tilt.{ext}",
                    dpi=600 if ext in ["pdf", "svg"] else 300, facecolor="white")
    ASSET.write_bytes((OUT/"Figure_4_Normals_and_Tilt.pdf").read_bytes())
    np.savez_compressed(OUT/"drawn_arrays.npz", normal_tilts=EXAMPLES,
                        normals=normals, layer_tangents=tangents,
                        layer_endpoints=layer_endpoints, G=g, signed_tilt=delta,
                        arc=rotated, example_reciprocal_vectors=selected,
                        generic_display_strength=strength)
    (OUT/"verification.json").write_text(json.dumps(checks, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(checks, indent=2))


if __name__ == "__main__":
    main()
