"""Figure 6: measured radial feature and exact monochromatic rod selection.

Geometry is illustrative, not calibrated to the measured crop. Faint rod guides
and short dark Bragg markers do not encode an intensity or orientation density.
The archived RGB crop is retained exactly, with its original pixel aspect.
"""
from pathlib import Path
import hashlib
import io
import json
import zipfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/figure6_simple_selection_20260930"
DELIVERY = ROOT / "output/pdf"
NAME = "Figure_6_Ewald_Radial_Selection"
INK, GRAY, LIGHT = "#222a30", "#68777f", "#c6ced2"
COLORS = ["#3174a1", "#138273", "#bd7429"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8.5,
                     "mathtext.fontset": "dejavusans", "pdf.fonttype": 42,
                     "svg.fonttype": "none", "text.color": INK})


def arrow(ax, start, end, color=INK, lw=.9, size=7, **kwargs):
    ax.annotate("", xy=end, xytext=start, arrowprops={
        "arrowstyle": "-|>", "color": color, "lw": lw,
        "mutation_scale": size, "shrinkA": 0, "shrinkB": 0}, **kwargs)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    DELIVERY.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(7.2, 3.3), facecolor="white")
    fig.text(.035, .96, "(a)  Measured radial feature", fontsize=10, va="top")
    fig.text(.445, .96, "(b)  Ewald selection", fontsize=10, va="top")

    source_path = ROOT / "figures/results_ordered/starshape.pptx"
    with zipfile.ZipFile(source_path) as archive:
        raw = archive.read("ppt/media/image2.png")
    source = np.array(Image.open(io.BytesIO(raw)).convert("RGB"))
    box = (80, 32, 195, 67)
    x0, y0, x1, y1 = box
    crop = source[y0:y1, x0:x1].copy()
    Image.fromarray(crop).save(OUT / "measured_003_crop.png")
    ax = fig.add_axes([.035, .34, .35, .33])
    ax.imshow(crop, origin="upper", extent=(x0, x1, y1, y0),
              interpolation="none", aspect="equal")
    ax.set(xlim=(x0, x1), ylim=(y1, y0), xticks=[], yticks=[])
    for spine in ax.spines.values():
        spine.set_color(GRAY)
        spine.set_linewidth(.55)
    ax.text(115.5, 35, "(003)", color="white", ha="center", va="top", fontsize=8.5)
    ax.plot([120, 120, 171, 171], [69, 72, 72, 69],
            color=INK, lw=.8, clip_on=False)
    ax.text(145.5, 75, "Radial extension", ha="center", va="top", fontsize=8,
            clip_on=False)
    arrow(ax, (168, 86), (193, 86), annotation_clip=False)
    ax.text(161, 86, r"$2\theta$", ha="right", va="center", fontsize=8, clip_on=False)
    fig.text(.21, .76, r"Bi$_2$Se$_3$  ·  nominal incidence $5^\circ$",
             ha="center", fontsize=8, color=GRAY)

    # One fixed-azimuth meridional slice. Signed tilts straddle the mean normal.
    # Solve |ki + t*d|=K analytically, retaining the nonzero axial-rod root.
    K, cstar = 1., .35
    incidence = np.deg2rad(30.)
    tilt = np.deg2rad(np.array([-8., 0., 8.]))
    ki = K*np.array([np.cos(incidence), -np.sin(incidence)])
    center = -ki
    directions = np.column_stack([np.sin(tilt), np.cos(tilt)])
    radii = -2*(directions @ ki)
    L = radii/cstar
    points = radii[:, None]*directions
    kf = points + ki
    angles = np.arctan2(kf[:, 1], kf[:, 0])
    two_theta = angles + incidence
    detector_radius = 1.40
    detector = center + detector_radius*kf/K

    ax = fig.add_axes([.415, .16, .575, .71])
    ax.set_aspect("equal")
    ax.set(xlim=(-1.05, .95), ylim=(-.16, 1.78))
    ax.axis("off")
    a = np.linspace(-incidence-.045, np.deg2rad(78), 600)
    ewald = center+K*np.column_stack([np.cos(a), np.sin(a)])
    ax.plot(*ewald.T, color=GRAY, lw=1.05, zorder=1)
    ax.text(-.82, 1.56, "Ewald section", color=GRAY, fontsize=8)
    ax.plot(*center, "o", ms=3.1, color=INK)
    ax.text(center[0]-.08, center[1]-.02, r"$E$", ha="right", va="center")
    ax.plot([center[0], 0], [center[1], 0], color=LIGHT, lw=.8, ls=(0, (3, 3)))
    ax.text(-.51, .13, r"$\mathbf{k}_i$", color=GRAY, fontsize=9)
    arrow(ax, center*.30, center*.12, color=GRAY, lw=.75)

    for j, (d, p, det, color) in enumerate(zip(directions, points, detector, COLORS)):
        # Pale lines are geometric supports. Dark short marks schematize the
        # same narrow Bragg maximum at L=3 on every rotated rod.
        ax.plot([0, 1.46*d[0]], [0, 1.46*d[1]], color=color, alpha=.32,
                lw=1.5, zorder=2)
        mark = np.array([3*cstar-.013, 3*cstar+.013])[:, None]*d
        ax.plot(*mark.T, color=INK, lw=3.8, solid_capstyle="butt", zorder=3)
        arrow(ax, center, det, color=color, lw=.85, size=6.5, zorder=2)
        ax.plot(*p, "o", color=color, mec="white", mew=.7, ms=5.2, zorder=6)
        ax.plot(*det, "o", color=color, mec="white", mew=.5, ms=3.8, zorder=6)
    # L1<L2<L3; color connects each selected reciprocal point to its ray only.
    offsets = [(-.13, .04), (.20, -.015), (.09, -.065)]
    for p, label, off, color in zip(points, [r"$L_3$", r"$L_2$", r"$L_1$"], offsets, COLORS):
        ax.text(*(p+off), label, color=color, fontsize=9,
                ha="right" if off[0]<0 else "left", va="center")
    ax.plot(0, 0, "o", ms=3.1, color=INK, zorder=7)
    ax.text(.04, -.085, r"$O$", fontsize=9)
    ax.text(.04, 1.66, r"$00L$ rods", ha="center", fontsize=8)

    # Outgoing directions are extended to an angular guide centred on E.
    # This is an angular coordinate, not a planar detector or reciprocal locus.
    aa = np.linspace(np.deg2rad(7), np.deg2rad(54), 200)
    guide = center+detector_radius*np.column_stack([np.cos(aa), np.sin(aa)])
    ax.plot(*guide.T, color=LIGHT, lw=1.0, zorder=1)
    arrow(ax, guide[-10], guide[-1], color=GRAY, lw=.8, size=6)
    ax.text(.81, 1.10, r"$2\theta$", fontsize=9, ha="center")
    ax.text(.81, .92, "Radial\nangle", fontsize=7.7, ha="center", color=GRAY)
    ax.text(-.71, .96, "Outgoing\nrays", fontsize=8, color=GRAY, ha="center")

    fig.text(.703, .095, "Three orientations from a continuous distribution",
             ha="center", fontsize=7.7, color=GRAY)
    fig.text(.703, .035, "Dark marks indicate narrow Bragg maxima",
             ha="center", fontsize=7.7, color=GRAY)

    # Independent quadratic roots and elastic-scattering angle cross-check.
    independent_L = []
    for d in directions:
        roots = np.roots([cstar*cstar, 2*cstar*np.dot(ki, d), 0.])
        independent_L.append(float(np.max(roots)))
    checks = {
        "ewald_residual": float(np.max(np.abs(np.linalg.norm(kf, axis=1)-K))),
        "root_crosscheck": float(np.max(np.abs(L-independent_L))),
        "angle_crosscheck_rad": float(np.max(np.abs(two_theta-2*np.arcsin(radii/(2*K))))),
        "selected_L": L.tolist(), "two_theta_deg": np.rad2deg(two_theta).tolist(),
        "points_straddle_mean_orientation": bool(L[0]>L[1]>L[2]),
        "source": str(source_path.relative_to(ROOT)), "embedded_image": "ppt/media/image2.png",
        "source_sha256": hashlib.sha256(source_path.read_bytes()).hexdigest(),
        "embedded_image_sha256": hashlib.sha256(raw).hexdigest(),
        "crop_xyxy": list(box),
        "measured_pixels_exact": bool(np.array_equal(crop, np.array(Image.open(OUT / "measured_003_crop.png")))),
        "display": "Original RGB and pixel aspect. No calibrated ticks, filtering or count reconstruction.",
        "fixture": {"K": K, "cstar": cstar, "incidence_deg": 30., "signed_tilts_deg": [-8., 0., 8.],
                    "bragg_marker_L": 3., "bragg_marker_half_length": .013,
                    "angular_guide_radius": detector_radius},
        "scope": "Illustrative geometric selection, independent of experimental calibration. No predicted intensity or probability encoding.",
        "canvas_inches": [7.2, 3.3],
    }
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    outside = []
    for text in fig.findobj(matplotlib.text.Text):
        if text.get_visible() and text.get_text():
            bb = text.get_window_extent(renderer)
            if bb.x0 < -1 or bb.y0 < -1 or bb.x1 > fig.bbox.width+1 or bb.y1 > fig.bbox.height+1:
                outside.append(text.get_text())
    checks["out_of_canvas_text"] = outside
    assert not outside, outside
    assert checks["ewald_residual"] < 1e-12
    assert checks["root_crosscheck"] < 1e-12
    assert checks["angle_crosscheck_rad"] < 1e-12
    assert checks["measured_pixels_exact"]
    assert checks["points_straddle_mean_orientation"]
    for ext in ("pdf", "svg", "png"):
        fig.savefig(OUT / f"{NAME}.{ext}", dpi=300)
        (DELIVERY / f"{NAME}.{ext}").write_bytes((OUT / f"{NAME}.{ext}").read_bytes())
    np.savez_compressed(OUT / "geometry.npz", ki=ki, center=center, directions=directions,
                        L=L, points=points, kf=kf, two_theta=two_theta,
                        detector_angular_guide_points=detector, ewald_curve=ewald,
                        measured_crop_rgb=crop)
    checks["script_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    checks["pdf_sha256"] = hashlib.sha256((OUT / f"{NAME}.pdf").read_bytes()).hexdigest()
    (OUT / "verification.json").write_text(json.dumps(checks, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(checks, indent=2))


if __name__ == "__main__":
    main()
