"""Figure 6 proposal: bandwidth, mosaic selection, and an archived measured image.

Panels a/b are verified schematic geometry. Panel c is an exact RGB crop from
the same archived measurement shown in current manuscript Figure 5.
No fitted counts, empirical spectrum, or experimental mechanism is inferred.
"""
from pathlib import Path
import hashlib
import io
import json
import zipfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/figure6_radial_redesign_20260930"
DELIVERY = ROOT / "output/pdf"
NAME = "Figure_6_Radial_Mechanisms"
INK, GRAY, PALE = "#222a30", "#77858c", "#d8dfe2"
TEAL, BLUE, AMBER = "#087d88", "#397da4", "#ba7d30"
DEG = np.pi / 180
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8.5,
    "mathtext.fontset": "dejavusans", "pdf.fonttype": 42,
    "svg.fonttype": "none", "text.color": INK,
    "axes.labelcolor": INK, "axes.edgecolor": GRAY,
})


def arrow(ax, start, end, color=INK, lw=.8, size=7):
    ax.annotate("", xy=end, xytext=start, arrowprops={
        "arrowstyle": "-|>", "color": color, "lw": lw,
        "mutation_scale": size, "shrinkA": 0, "shrinkB": 0,
    }, zorder=8)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    DELIVERY.mkdir(parents=True, exist_ok=True)
    fig = plt.figure(figsize=(7.2, 5.05), facecolor="white")
    fig.text(.035, .96, "(a)  Wavelength bandwidth", fontsize=10, va="top")
    fig.text(.535, .96, "(b)  Mosaic weighting", fontsize=10, va="top")
    arrays, checks = {}, {}

    # Equal scales: wavelength changes both Ewald radius and center.
    # Bragg radii are compared using the same fixed incident direction.
    ax = fig.add_axes([.035, .585, .46, .35])
    ax.set_aspect("equal")
    ax.set(xlim=(-2.4, 1.72), ylim=(-.47, 1.98))
    ax.axis("off")
    k0 = 2.
    ratios = np.array([.9, 1., 1.1])
    ks = k0 / ratios
    radii = np.array([.8, 1.6])
    colors = [BLUE, INK, AMBER]
    styles = ["--", "-", ":"]
    t = np.linspace(0, np.pi, 501)
    for g in radii:
        ax.plot(g*np.cos(t), g*np.sin(t), color=PALE, lw=1.05, zorder=1)
    ax.text(.65, .47, r"$G_1$", color=GRAY)
    ax.text(.78, 1.12, r"$G_2=2G_1$", color=GRAY, fontsize=8.2)
    ax.plot([-2.35, 1.64], [0, 0], color=PALE, lw=.6)
    intersections, outgoing, angles, ewald_lines = [], [], [], []
    for k, ratio, color, ls in zip(ks, ratios, colors, styles):
        ang = np.linspace(-.08, 1.15, 401)
        curve = np.column_stack([-k+k*np.cos(ang), k*np.sin(ang)])
        ax.plot(*curve.T, color=color, lw=1., ls=ls, zorder=2)
        ewald_lines.append(curve)
        ax.plot(-k, 0, "o", ms=3, color=color, zorder=4)
        pts, kfs, thetas = [], [], []
        for g in radii:
            x = -g*g/(2*k)
            point = np.array([x, np.sqrt(g*g-x*x)])
            kf = np.array([k, 0])+point
            angle = np.arctan2(kf[1], kf[0])/DEG
            ax.plot(*point, "o", ms=4, color=color, mec="white", mew=.35, zorder=6)
            pts.append(point); kfs.append(kf); thetas.append(angle)
        intersections.append(pts); outgoing.append(kfs); angles.append(thetas)
    intersections, outgoing, angles = map(np.array, (intersections, outgoing, angles))
    ax.plot(0, 0, "o", color=INK, ms=3)
    ax.text(.07, -.13, r"$O$", fontsize=9)
    ax.text(-2.36, -.29, r"$E_\lambda=-\mathbf{k}_i(\lambda)$", fontsize=8)
    ax.annotate("", xy=(-1.56, 0), xytext=(-2.31, 0),
                arrowprops={"arrowstyle": "->", "lw": .7, "color": GRAY})
    ax.text(-2.24, 1.7, "Ewald sections", fontsize=8.5)
    for n, (ratio, color, ls) in enumerate(zip(ratios, colors, styles)):
        yy = 1.45-.28*n
        ax.plot([-2.24, -1.88], [yy, yy], color=color, lw=1., ls=ls)
        ax.text(-1.8, yy, [r"$0.9\lambda_0$", r"$\lambda_0$", r"$1.1\lambda_0$"][n],
                va="center", fontsize=8.3)
    # A common angular scale makes the comparison explicit.
    span = fig.add_axes([.105, .485, .305, .095])
    span.set(xlim=(-6, 6), ylim=(-.6, 1.6))
    span.axis("off")
    widths = angles[-1]-angles[0]
    for j, y in enumerate([1., 0.]):
        delta = angles[:, j]-angles[1, j]
        span.plot([delta[0], delta[2]], [y, y], color=GRAY, lw=.85)
        for d, color in zip(delta, colors):
            span.plot([d, d], [y-.13, y+.13], color=color, lw=1.15)
        span.text(-6.1, y, rf"$G_{j+1}$", ha="right", va="center", fontsize=8)
        span.text(6.1, y, r"$"+f"{widths[j]:.1f}"+r"^\circ$", va="center", fontsize=8)
    fig.text(.251, .465, r"$\Delta(2\theta)$ from each nominal angle",
             ha="center", fontsize=8, color=GRAY)
    arrays.update(bandwidth_lambda_ratio=ratios, bandwidth_k=ks,
                  bandwidth_G=radii, bandwidth_points=intersections,
                  bandwidth_kf=outgoing, bandwidth_two_theta_deg=angles,
                  bandwidth_ewald_lines=np.array(ewald_lines))
    checks["bandwidth_ewald_residual"] = float(np.max(abs(
        np.linalg.norm(outgoing, axis=2)-ks[:, None])))
    checks["bandwidth_bragg_residual"] = float(np.max(abs(
        np.linalg.norm(intersections, axis=2)-radii[None, :])))
    checks["bandwidth_angle_span_deg"] = widths.tolist()
    checks["bandwidth_larger_G_has_larger_absolute_angular_span"] = bool(widths[1]>widths[0])

    # Continuous rod with three displayed L values. Rotating each point keeps
    # its radius fixed. Opacity represents only a declared orientation weight.
    ax = fig.add_axes([.525, .49, .44, .435])
    ax.set_aspect("equal")
    ax.set(xlim=(-2.05, 1.28), ylim=(-.23, 3.12))
    ax.axis("off")
    incidence = 24*DEG
    ki = 2*np.array([np.cos(incidence), -np.sin(incidence)])
    center = -ki
    tilt = np.array([0., -9., -18.])*DEG
    L = 4*np.sin(incidence-tilt)  # |c*| = 1, K = 2.
    points = L[:, None]*np.column_stack([np.sin(tilt), np.cos(tilt)])
    weight = np.exp(-.5*(tilt/(9*DEG))**2)
    circle_angle = np.linspace(-incidence-.12, 1.19, 500)
    circle = center+2*np.column_stack([np.cos(circle_angle), np.sin(circle_angle)])
    ax.plot(*circle.T, color=BLUE, lw=1.1, zorder=2)
    ax.plot(*center, "o", ms=3, color=BLUE)
    ax.text(center[0]-.06, center[1]-.22, r"$E$", color=BLUE)
    ax.text(-1.65, 2.73, "Ewald section", color=BLUE, fontsize=8.2)
    ax.plot([0, 0], [0, 2.95], color=GRAY, lw=1.25, zorder=1)
    arrow(ax, (0, 2.84), (0, 3.02), color=GRAY)
    ax.text(.24, 3.00, r"$(00L)$", fontsize=8.5, va="center")
    a = np.linspace(-28, 28, 401)*DEG
    arc_weights = np.exp(-.5*(a/(9*DEG))**2)
    arc_arrays = []
    for j, radius in enumerate(L):
        curve = radius*np.column_stack([np.sin(a), np.cos(a)])
        segments = np.stack([curve[:-1], curve[1:]], axis=1)
        rgba = np.tile(matplotlib.colors.to_rgba(TEAL), (len(segments), 1))
        shade = .12+.88*.5*(arc_weights[:-1]+arc_weights[1:])
        # Preblend onto white so overlapping round caps do not accumulate opacity.
        rgba[:, :3] = 1-shade[:, None]*(1-rgba[:, :3])
        ax.add_collection(LineCollection(segments, colors=rgba, linewidths=2.9,
                                         capstyle="round", rasterized=True, zorder=3))
        arc_arrays.append(curve)
        ax.plot(0, radius, "o", ms=2.4, color=GRAY, zorder=4)
        ax.text(.11, radius+.1, rf"$L_{j}$", fontsize=8, va="bottom")
        ax.plot([0, points[j, 0]], [0, points[j, 1]], color=GRAY,
                ls=(0, (2.3, 2.3)), lw=.55, zorder=0)
        color = np.array(matplotlib.colors.to_rgb(TEAL))
        blended = (1-(.22+.78*weight[j]))*np.ones(3)+(.22+.78*weight[j])*color
        ax.plot(*points[j], "o", ms=6.2, color=blended,
                mec=INK, mew=.5, zorder=7)
    ax.plot(0, 0, "o", color=INK, ms=3, zorder=6)
    ax.text(.10, -.05, r"$O$")
    for j, xytext in enumerate([(.39, 1.34), (-1.1, 1.93), (-1.55, 2.37)]):
        ax.annotate([r"$\alpha=0$", r"$9^\circ$", r"$18^\circ$"][j],
                    xy=points[j], xytext=xytext, fontsize=8,
                    arrowprops={"arrowstyle": "-", "lw": .55, "color": GRAY})
    fig.text(.748, .475, r"Mosaic weight is largest near $\alpha=0$",
             fontsize=8, ha="center", color=GRAY)
    arrays.update(mosaic_ki=ki, mosaic_ewald_center=center,
                  mosaic_signed_tilt_rad=tilt, mosaic_L=L, mosaic_points=points,
                  mosaic_relative_probability=weight, mosaic_tilt_arc_rad=a,
                  mosaic_tilt_arc_probability=arc_weights,
                  mosaic_arcs=np.array(arc_arrays), mosaic_ewald_circle=circle)
    checks["mosaic_ewald_residual"] = float(np.max(abs(np.linalg.norm(ki+points, axis=1)-2)))
    checks["mosaic_rod_radius_residual"] = float(np.max(abs(np.linalg.norm(points, axis=1)-L)))
    checks["mosaic_incidence_deg"] = 24
    checks["mosaic_selected_L"] = L.tolist()
    checks["mosaic_relative_probability"] = weight.tolist()
    checks["mosaic_scope"] = "Gaussian probability per signed tilt, sigma=9deg; qualitative weight only, not intensity or surface density."

    # Measured pixels: exact crop, with no filtering, recoloring, or fitted axes.
    source_path = ROOT / "figures/results_ordered/starshape.pptx"
    with zipfile.ZipFile(source_path) as z:
        raw = z.read("ppt/media/image2.png")
    source = np.array(Image.open(io.BytesIO(raw)).convert("RGB"))
    box = (80, 32, 195, 67)
    x0, y0, x1, y1 = box
    crop = source[y0:y1, x0:x1].copy()
    Image.fromarray(crop).save(OUT / "measured_003_crop.png")
    assert np.array_equal(crop, np.array(Image.open(OUT / "measured_003_crop.png")))
    fig.text(.035, .403, "(c)  Measured (003)", fontsize=10, va="top")
    ax = fig.add_axes([.16, .135, .68, .245])
    ax.imshow(crop, origin="upper", extent=(x0, x1, y1, y0),
              interpolation="none", aspect="equal")
    ax.set(xlim=(x0, x1), ylim=(y1, y0))
    ax.set_xticks([]); ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_linewidth(.55)
    ax.text(115.5, 35, "(003)", color="white", ha="center", va="top", fontsize=8.5)
    # Bracket below the image: it marks the feature, never an integration ROI.
    ax.plot([120, 120, 171, 171], [69, 72, 72, 69],
            color=TEAL, lw=.9, clip_on=False)
    ax.text(145.5, 75, "Radial streak", color=TEAL, ha="center", va="top",
            fontsize=8.5, clip_on=False)
    ax.annotate("", xy=(193, 75), xytext=(176, 75),
                arrowprops={"arrowstyle": "->", "lw": .85, "color": INK},
                annotation_clip=False)
    ax.text(193, 78, r"$2\theta$", ha="right", va="top", fontsize=8, clip_on=False)
    arrays["measured_crop_rgb"] = crop
    checks["measured_source"] = str(source_path.relative_to(ROOT))
    checks["measured_embedded_image"] = "ppt/media/image2.png"
    checks["measured_source_sha256"] = hashlib.sha256(source_path.read_bytes()).hexdigest()
    checks["measured_embedded_image_sha256"] = hashlib.sha256(raw).hexdigest()
    checks["measured_crop_xyxy"] = list(box)
    checks["measured_pixels_exact"] = True
    checks["measured_display"] = "Original RGB; native aspect ratio; no smoothing, recoloring, intensity reconstruction, or calibrated angular ticks."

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
    assert checks["bandwidth_ewald_residual"] < 1e-12
    assert checks["bandwidth_bragg_residual"] < 1e-12
    assert checks["mosaic_ewald_residual"] < 1e-12
    assert checks["mosaic_rod_radius_residual"] < 1e-12
    for ext in ("pdf", "svg", "png"):
        fig.savefig(OUT / f"{NAME}.{ext}", dpi=600 if ext == "pdf" else 450)
    for ext in ("pdf", "png"):
        (DELIVERY / f"{NAME}.{ext}").write_bytes((OUT / f"{NAME}.{ext}").read_bytes())
    np.savez_compressed(OUT / "drawn_arrays.npz", **arrays)
    caption = r"""Radial scattering: wavelength bandwidth, mosaic weighting and the measured (003) streak. (a) Two Bragg-sphere sections of radii G_1 and G_2=2G_1 meet Ewald circles for three wavelengths. Each wavelength changes both the circle radius K=2pi/lambda and its center E=-k_i, while O remains common. The lower bars show shifts in 2theta relative to each reflection's nominal-wavelength value on one common angular scale. At fixed fractional bandwidth, absolute angular broadening increases with G. (b) Three positions along a continuous (00L) rod acquire angular distributions when the crystallite is tilted. Teal shading represents relative Gaussian angular weight, shown qualitatively. Outlined points mark the Ewald intersections. In this geometry, the lower selected L lies at the mosaic core, while higher L requires larger tilt. The favored rod position follows the incidence through |c*|L*=2K sin(theta_i). Structural strength S_00(L) and the remaining optical and detector factors determine the resulting intensity. (c) An exact RGB crop of the measured image in Figure 5 isolates the (003) region. The external bracket identifies the radial streak. Schematics use arbitrary reciprocal units: (a) K_0=2, G_1=0.8, G_2=1.6 and deliberately enlarged wavelengths 0.9lambda_0, lambda_0 and 1.1lambda_0; (b) K=2, |c*|=1, incidence 24 degrees, Gaussian standard deviation sigma=9 degrees, and displayed signed tilts 0, -9 and -18 degrees. The angles alpha label tilt magnitudes. The schematics explain geometry and weighting. The measured streak's causal decomposition requires a matched quantitative comparison."""
    (OUT / "caption.txt").write_text(caption+"\n", encoding="utf-8")
    (DELIVERY / f"{NAME}_caption.txt").write_text(caption+"\n", encoding="utf-8")
    checks["script_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    checks["pdf_sha256"] = hashlib.sha256((OUT / f"{NAME}.pdf").read_bytes()).hexdigest()
    checks["canvas_inches"] = [7.2, 5.05]
    checks["scope"] = "Standalone Figure6 redesign proposal; no manuscript replacement or experimental attribution."
    (OUT / "verification.json").write_text(json.dumps(checks, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(checks, indent=2))


if __name__ == "__main__":
    main()
