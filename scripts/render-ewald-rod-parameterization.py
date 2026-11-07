"""Draw a schematic Ewald line-sphere intersection and its continuous roots.

The numerical vectors are arbitrary reciprocal-space units. They define a
geometrically consistent section of a rotated basal-offset rod (q dot d = 0),
not a beam calibration or a specimen measurement.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "pdf"
OUT.mkdir(parents=True, exist_ok=True)

KI = np.array([2.0, 0.0])
K = np.linalg.norm(KI)
CENTER = -KI
Q0 = np.array([-0.9, -0.35])
D0 = np.array([-0.35, 0.9]) / np.hypot(0.35, 0.9)

BLUE = "#27698A"
ORANGE = "#B85A1D"
GREEN = "#197A59"
PURPLE = "#8054A1"
GRAY = "#55616C"


def rotated_vectors(delta_degrees):
    angle = np.deg2rad(delta_degrees)
    cosine, sine = np.cos(angle), np.sin(angle)
    rotation = np.array([[cosine, -sine], [sine, cosine]])
    return rotation @ Q0, rotation @ D0


def roots(q, d):
    v = KI + q
    a = np.dot(d, d)
    b = 2 * np.dot(v, d)
    c = np.dot(v, v) - K * K
    discriminant = b * b - 4 * a * c
    if discriminant < 0:
        return None
    return np.array([(-b + np.sqrt(discriminant)) / (2 * a),
                     (-b - np.sqrt(discriminant)) / (2 * a)])


def arrow(ax, start, end, color, lw=1.7, mutation=12, zorder=5):
    ax.add_patch(FancyArrowPatch(
        start, end, arrowstyle="-|>", mutation_scale=mutation,
        lw=lw, color=color, shrinkA=0, shrinkB=1.5, zorder=zorder,
    ))


def main():
    assert abs(np.dot(Q0, D0)) < 1e-14
    selected_l = roots(Q0, D0)
    assert selected_l is not None and selected_l[0] > 0 > selected_l[1]
    selected_q = Q0[None, :] + selected_l[:, None] * D0[None, :]
    np.testing.assert_allclose(np.linalg.norm(KI + selected_q, axis=1), K, atol=1e-14)

    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9,
        "mathtext.fontset": "dejavusans", "pdf.fonttype": 42,
        "axes.linewidth": 0.7, "xtick.major.width": 0.7,
        "ytick.major.width": 0.7,
    })
    fig = plt.figure(figsize=(9.0, 4.5), facecolor="white")
    grid = fig.add_gridspec(1, 2, width_ratios=[1.6, 1],
                           left=0.035, right=0.975, bottom=0.23,
                           top=0.91, wspace=0.20)
    ax = fig.add_subplot(grid[0, 0])
    ax.set_aspect("equal")
    ax.set_xlim(-4.34, 0.42)
    ax.set_ylim(-2.16, 2.30)
    ax.axis("off")
    ax.set_title("a  One oriented rod", loc="left", fontsize=10, weight="bold", pad=5)

    ax.add_patch(Circle(CENTER, K, fc="#F1F7FA", ec=BLUE, lw=1.45, zorder=0))
    line_l = np.array([-1.28, 2.70])
    line_q = Q0[None, :] + line_l[:, None] * D0[None, :]
    ax.plot(line_q[:, 0], line_q[:, 1], color=GREEN, lw=2.1, zorder=2)

    # The vector triangle C -> O -> Q+ and its closure C -> Q+.
    arrow(ax, CENTER, [0, 0], BLUE)
    arrow(ax, [0, 0], selected_q[0], ORANGE, lw=1.9)
    arrow(ax, CENTER, selected_q[0], BLUE, lw=1.8)
    arrow(ax, [0, 0], Q0, ORANGE, lw=1.45)
    arrow(ax, CENTER, Q0, PURPLE, lw=2.25)

    # One unit of L advances the reciprocal point by d.
    arrow(ax, Q0, Q0 + D0, GREEN, lw=2.2, mutation=13, zorder=7)
    ax.scatter(*np.array([CENTER, [0, 0], Q0]).T, s=[21, 24, 31],
               c=[BLUE, "#232323", GREEN], zorder=8)
    ax.scatter(selected_q[:, 0], selected_q[:, 1], s=45,
               facecolor="white", edgecolor=GREEN, lw=1.5, zorder=8)

    ax.text(-3.93, 1.06, "Ewald circle", color=BLUE, fontsize=9)
    ax.text(-3.93, 0.78, r"$|\mathbf{k}_i+\mathbf{Q}|=K$", color=BLUE)
    ax.text(-2.20, -0.23, r"$C=-\mathbf{k}_i$", color=BLUE, ha="right")
    ax.text(0.07, 0.10, r"$O$", fontsize=10)
    ax.text(-1.01, 0.12, r"$\mathbf{k}_i$", color=BLUE, ha="center")
    ax.text(-2.36, 1.23, r"$\mathbf{k}_{f,+}$", color=BLUE)
    ax.text(-0.67, 1.19, r"$\mathbf{Q}_{+}$", color=ORANGE)
    ax.text(-0.49, -0.72, r"$\mathbf{q}$", color=ORANGE)
    ax.text(-1.56, -0.69, r"$\mathbf{v}=\mathbf{k}_i+\mathbf{q}$", color=PURPLE,
            ha="right")
    ax.text(-1.57, 0.71, r"$\mathbf{d}=\partial_L\mathbf{Q}$", color=GREEN,
            ha="right")
    ax.text(-0.55, -0.19, r"$L=0$", color=GREEN)
    ax.text(-1.57, 2.10, r"$L=L_+$", color=GREEN)
    ax.text(-0.85, -1.65, r"$L=L_-$", color=GREEN, ha="center")

    angles = np.linspace(-25, 25, 501)
    branches = np.array([roots(*rotated_vectors(angle)) for angle in angles])
    assert np.all(np.isfinite(branches))
    for q, d, branch in zip(
        (rotated_vectors(angle)[0] for angle in angles),
        (rotated_vectors(angle)[1] for angle in angles),
        branches,
    ):
        np.testing.assert_allclose(np.linalg.norm(KI + q + branch[:, None] * d, axis=1),
                                   K, atol=1e-13)

    ax2 = fig.add_subplot(grid[0, 1])
    ax2.set_title("b  A continuous orientation change", loc="left",
                  fontsize=10, weight="bold", pad=5)
    ax2.plot(angles, branches[:, 0], color=GREEN, lw=2.1, label=r"$L_+$")
    ax2.plot(angles, branches[:, 1], color=GREEN, lw=1.75,
             ls=(0, (4, 2)), label=r"$L_-$")
    ax2.axvline(0, color="#89949D", lw=0.9, ls=(0, (2, 2)))
    ax2.scatter([0, 0], selected_l, s=31, facecolor="white",
                edgecolor=GREEN, lw=1.35, zorder=5)
    ax2.set_xlim(-25, 25)
    ax2.set_xticks([-20, -10, 0, 10, 20])
    ax2.set_xlabel(r"Tilt change $\delta\alpha$ (degrees); $\beta$ fixed")
    ax2.set_ylabel(r"Selected rod coordinate $L$")
    ax2.grid(color="#DDE5E8", linewidth=0.7)
    ax2.spines[["top", "right"]].set_visible(False)
    ax2.legend(frameon=False, loc="center right", fontsize=9)

    fig.text(0.035, 0.145,
             r"$\mathbf{Q}(L)=\mathbf{q}+L\mathbf{d}$"
             r"$\quad\Rightarrow\quad$"
             r"$|\mathbf{v}+L\mathbf{d}|=K$"
             r"$\quad\Rightarrow\quad$"
             r"$\mathbf{Q}^{E}_{\pm}=\mathbf{q}+L_{\pm}\mathbf{d}$",
             fontsize=11, color="#263541")
    fig.text(0.035, 0.075,
             "Schematic reciprocal-space units. The left panel shows one section; "
             "the right panel rotates the same rod smoothly in that section.",
             fontsize=8.3, color=GRAY)

    stem = OUT / "ewald_rod_parameterization"
    fig.savefig(stem.with_suffix(".pdf"))
    fig.savefig(stem.with_suffix(".png"), dpi=240)
    fig.savefig(stem.with_suffix(".svg"))
    plt.close(fig)
    print(f"Saved {stem.with_suffix('.pdf')}")
    print(f"L roots at shown orientation: {selected_l.tolist()}")


if __name__ == "__main__":
    main()
