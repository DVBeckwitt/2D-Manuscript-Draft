"""Render the September 29 Ewald teaching figure and measured reflectivity profile.

The Ewald example is an explicitly schematic numerical fixture, not a fitted
beam or specimen. The reflectivity figure uses the archived measured arrays
without re-fitting, smoothing, interpolation, or changing their background.
"""
from pathlib import Path
import argparse
import hashlib
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/pixel_intuition_reflectivity_20261007/figure"
OUT.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9,
    "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "pdf.fonttype": 42, "svg.fonttype": "none",
    "mathtext.fontset": "dejavusans", "axes.linewidth": .65,
    "xtick.major.width": .65, "ytick.major.width": .65,
    "axes.spines.top": False, "axes.spines.right": False,
})


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assert_labels_inside(fig):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for label in fig.findobj(matplotlib.text.Text):
        if label.get_visible() and label.get_text():
            box = label.get_window_extent(renderer)
            assert box.x0 >= 0 and box.y0 >= 0, label.get_text()
            assert box.x1 <= fig.bbox.width and box.y1 <= fig.bbox.height, label.get_text()


def save_figure(fig, stem, active_path):
    assert_labels_inside(fig)
    fig.savefig(OUT / (stem + ".pdf"))
    fig.savefig(OUT / (stem + ".png"), dpi=250)
    fig.savefig(OUT / (stem + ".svg"))
    active_path.parent.mkdir(parents=True, exist_ok=True)
    active_path.write_bytes((OUT / (stem + ".pdf")).read_bytes())
    plt.close(fig)


def ewald_example():
    ki = np.array([2., 0.])
    q = np.array([-.9, 0.])
    d = np.array([0., 1.])
    K = np.linalg.norm(ki)
    center = -ki
    A = np.dot(d, d)
    B = 2 * np.dot(d, ki + q)
    C = np.dot(ki + q, ki + q) - K * K
    discriminant = B * B - 4 * A * C
    roots = np.array([(-B + np.sqrt(discriminant)) / (2 * A),
                      (-B - np.sqrt(discriminant)) / (2 * A)])
    Q = q[None, :] + roots[:, None] * d[None, :]
    kf = ki[None, :] + Q
    unsquared_error = np.abs(np.linalg.norm(kf, axis=1) - K)
    closure_error = np.linalg.norm(kf - ki - Q, axis=1)
    np.testing.assert_allclose(unsquared_error, 0., atol=1e-14)
    np.testing.assert_allclose(closure_error, 0., atol=1e-14)
    np.testing.assert_allclose(np.linalg.norm(Q-center, axis=1), K, atol=1e-14)

    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    fig.subplots_adjust(left=.025, right=.985, bottom=.08, top=.99)
    ax.set_aspect("equal")
    ax.set_xlim(-4.35, 1.9)
    ax.set_ylim(-2.20, 2.35)
    ax.axis("off")
    blue = "#256B89"
    orange = "#BA5517"
    green = "#387D54"
    gray = "#666666"
    ax.add_patch(Circle(center, K, facecolor="#EDF4F7", edgecolor=blue, lw=1.4))
    ax.plot([q[0], q[0]], [-2.08, 2.14], color=green, lw=1.7, zorder=2)
    ax.plot([0, Q[1, 0]], [0, Q[1, 1]], color=gray, ls=(0, (3, 3)), lw=.9)

    def arrow(start, end, color, lw=1.8):
        ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>",
                                    mutation_scale=13, color=color, lw=lw,
                                    shrinkA=3, shrinkB=4, zorder=3))

    arrow(center, [0, 0], blue)
    arrow(center, Q[0], blue)
    arrow([0, 0], Q[0], orange)
    ax.scatter([center[0], 0, q[0]], [center[1], 0, q[1]], s=[18, 24, 16],
               color=[blue, "black", green], zorder=4)
    ax.scatter(Q[:, 0], Q[:, 1], s=34, facecolor="white", edgecolor=green, lw=1.5, zorder=5)

    ax.text(-3.17, 1.27, "Ewald circle", color=blue, fontsize=9)
    ax.text(-3.17, .96, r"$|\mathbf{k}_i+\mathbf{Q}|=K$", color=blue, fontsize=10)
    ax.text(-2.09, -.35, r"$E=-\mathbf{k}_i$", ha="right", color=blue)
    ax.text(.13, -.04, r"$O$ (reciprocal origin)", va="center")
    ax.text(-1.12, .16, r"$\mathbf{k}_i$", ha="center", color=blue, fontsize=11)
    ax.text(-1.80, .84, r"$\mathbf{k}_{f,1}$", color=blue, fontsize=11)
    ax.text(-.34, .80, r"$\mathbf{Q}_1$", color=orange, fontsize=11)
    ax.text(-1.10, -.31, r"$\mathbf{q}$ ($L=0$)", ha="right", color=green)
    ax.text(-.70, Q[0, 1]+.08, r"$\mathbf{Q}_1=\mathbf{q}+L_1\mathbf{d}$", color=green)
    ax.text(-.70, Q[1, 1]-.08, r"$\mathbf{Q}_2=\mathbf{q}+L_2\mathbf{d}$", va="top", color=green)
    ax.text(-.90, 2.24, r"Rod $\mathbf{Q}(L)=\mathbf{q}+L\mathbf{d}$", ha="center", color=green)
    ax.text(-3.17, -.97, r"$\mathbf{k}_{f,1}=\mathbf{k}_i+\mathbf{Q}_1$", color=blue)
    ax.text(-3.17, -1.28, r"$|\mathbf{k}_{f,1}|=|\mathbf{k}_i|=K$", color=blue)
    fig.text(.5, .02, "Schematic reciprocal-space section. Both intersections satisfy elastic selection.",
             ha="center", fontsize=8)
    save_figure(fig, "ewald_selection_worked", ROOT / "figures/geometry/ewald_selection_worked.pdf")
    caption = (
        r"Worked Ewald selection for one beam and one oriented reciprocal rod. "
        r"The rod is parameterized by $\mathbf{Q}(L)=\mathbf{q}+L\mathbf{d}$. "
        r"The Ewald circle is centered at $E=-\mathbf{k}_i$ relative to the reciprocal "
        r"origin $O$ and has radius $K=|\mathbf{k}_i|$. Its two intersections with the "
        r"rod determine $L_1$ and $L_2$. The upper intersection illustrates the vector "
        r"triangle $\mathbf{k}_{f,1}=\mathbf{k}_i+\mathbf{Q}_1$, with "
        r"$|\mathbf{k}_{f,1}|=K$. Both roots satisfy the elastic condition. Exit "
        r"propagation and detector acceptance determine which selected rays are recorded. "
        r"The construction uses schematic reciprocal-space units, with "
        r"$\mathbf{k}_i=(2,0)$, $\mathbf{q}=(-0.9,0)$, and $\mathbf{d}=(0,1)$, "
        r"giving $L_{1,2}=\pm\sqrt{2.79}$. It illustrates the selection step preceding "
        r"the detector mapping in Fig.~\ref{fig:ewald_to_detector_mapping}."
    )
    (OUT / "ewald_selection_caption.tex").write_text(caption + "\n", encoding="utf-8")
    return {
        "purpose": "Schematic one-beam, oriented-rod example; no fitted or experimental parameters.",
        "coordinate_units": "arbitrary reciprocal-space units; L dimensionless",
        "ki": ki.tolist(), "q": q.tolist(), "d": d.tolist(), "K": float(K),
        "quadratic_ABC": [float(A), float(B), float(C)], "discriminant": float(discriminant),
        "L_roots": roots.tolist(), "selected_Q": Q.tolist(), "kf": kf.tolist(),
        "unsquared_elastic_error": unsquared_error.tolist(), "vector_closure_error": closure_error.tolist(),
        "detector_acceptance": "Not specified; both roots satisfy elastic selection only.",
        "visual_review": "PNG inspected after generation; labels inside canvas checked programmatically.",
    }


def measured_reflectivity():
    data_root = ROOT / "output/manuscript_figure_drafts_v1/data/ordered"
    source = data_root / "bi2se3_profiles.npz"
    record_path = data_root / "bi2se3_source_record.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    source_hash = sha256(source)
    assert source_hash == next(e["sha256"] for e in record["local_data"] if e["path"] == source.name)
    with np.load(source, allow_pickle=False) as z:
        valid = z["m0_valid"].astype(bool)
        theta = z["m0_theta_deg"]
        measured = z["m0_measured_count_per_px"]
        background = z["m0_background_count_per_px"]
        keep = valid & (theta >= 1) & (theta <= 25)
        x = theta[keep].copy()
        y = (measured-background)[keep].copy()
    archived_display = np.loadtxt(ROOT / "output/figure7_reflectivity_review/real_data_guides_data.csv",
                                  delimiter=",", skiprows=1)
    np.testing.assert_array_equal(np.column_stack([x, y]), archived_display)
    assert len(x) == 240
    assert int(np.sum(y < 0)) == 1

    fig, a = plt.subplots(figsize=(7.2, 2.9))
    fig.subplots_adjust(left=.095, right=.982, bottom=.25, top=.94)
    handle, = a.plot(x, y, "o", ms=2.5, color="black", markeredgewidth=0,
                     label="Measured intensity", zorder=4)
    a.set_yscale("asinh", linear_width=3)
    a.set_ylim(-1.5, 30000)
    a.set_yticks([0, 10, 100, 1000, 10000],
                labels=["0", r"$10^1$", r"$10^2$", r"$10^3$", r"$10^4$"])
    a.minorticks_off()
    a.set_xlabel(r"$2\theta$ (deg)", labelpad=3)
    a.set_axisbelow(True)
    a.set_xlim(1, 25)
    a.set_xticks([1, 5, 10, 15, 20, 25])
    a.set_ylabel(r"Intensity (counts pixel$^{-1}$)", labelpad=5)
    a.text(1.6, 18000, "Reflectivity", fontsize=8, color="black")
    a.text(9.35, 18000, "(003)", ha="center", fontsize=9)
    a.text(18.55, 400, "(006)", ha="center", fontsize=9)
    fig.legend([handle], ["Measured intensity"], loc="lower center",
               bbox_to_anchor=(.54, .012), frameon=False, fontsize=8, handlelength=1.0)
    save_figure(fig, "bi2se3_reflectivity_measured", ROOT / "figures/correlated_effects/fig_bi2se3_reflectivity_profile.pdf")
    output_array = OUT / "reflectivity_measured.csv"
    np.savetxt(output_array, np.column_stack([x, y]), delimiter=",", comments="",
               header="detector_2theta_deg,measured_minus_archived_background_counts_per_pixel")
    np.testing.assert_array_equal(np.loadtxt(output_array, delimiter=",", skiprows=1), archived_display)
    caption = (
        r"Measured axial ($r=0$) scattering from Bi$_2$Se$_3$ at nominal incidence "
        r"$\theta_i=5^\circ$, showing the low-angle reflectivity and "
        r"the $(003)$ and $(006)$ diffraction features. Black points are "
        r"the measured intensity after subtraction of the archived background. "
        r"The intensity axis uses an inverse-hyperbolic-sine "
        r"transform of width 3 counts per pixel, preserving zero and negative "
        r"background-subtracted values. The display contains 240 valid measured "
        r"bins and makes no optical-branch decomposition."
    )
    (OUT / "reflectivity_caption.tex").write_text(caption + "\n", encoding="utf-8")
    return {
        "source": str(source.relative_to(ROOT)), "source_sha256": source_hash,
        "source_record": str(record_path.relative_to(ROOT)), "source_record_sha256": sha256(record_path),
        "measurement": "Valid m0 bins from 1 through 25 degrees; archived background subtracted once.",
        "data_points": len(x), "negative_points_retained": int(np.sum(y < 0)),
        "same_data_as_previous_figure": True, "binary64_csv_roundtrip_exact": True,
        "scale": "asinh, linear_width=3 counts/pixel, limits [-1.5,30000]",
        "panels": 1,
        "author_requested_removal": "Low-angle zoom subplot and its overview shading.",
        "removed": ["empirical optical guide labeled Parratt branch", "empirical kinematic guide", "empirical combined crossover"],
        "reason": "The archived guide-generating formulas are empirical approximations rather than direct physical model outputs.",
        "figure4_same_acquisition": "Unverified; this NPZ source cannot establish identity with the archived Figure4 image crop.",
        "scientific_fit_claim": "None; measured observations only.",
        "visual_review": "PNG inspected after generation; labels inside canvas checked programmatically.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reflectivity-only", action="store_true",
                        help="Update only the measured profile figure.")
    args = parser.parse_args()
    metadata = {} if args.reflectivity_only else {"ewald": ewald_example()}
    metadata["reflectivity"] = measured_reflectivity()
    (OUT / "verification.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(metadata, indent=2))
