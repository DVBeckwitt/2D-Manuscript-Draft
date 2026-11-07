"""Symbolic, publication-scale rod -> Ewald-root -> orientation-map figure.

The drawing fixture supplies reproducible geometry, not specimen parameters or
a numerical worked example. All displayed points follow the analytic map.
"""

from pathlib import Path
import hashlib
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Circle, FancyArrowPatch
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output/figure8_ewald_map_20260930"
EXPORT = ROOT / "output/pdf"
STEM = EXPORT / "Figure_8_Ewald_Map"
INK = "#26363F"
GRAY = "#7F8B92"
TEAL = "#237D7D"
BLUE = "#7FA3B7"
ORANGE = "#C66A2F"
PALE = "#E1EFED"

# Same regular chart as the previously verified continuous-surface illustration.
K = 2.0
KI = K * np.array([0., np.cos(np.deg2rad(25.)), -np.sin(np.deg2rad(25.))])
E = -KI
G0 = np.array([.9, -.45, 0.])
CSTAR = np.array([0., 0., 1.])
ALIM = (8., 48.)
BLIM = (-48., -10.)
A0, B0 = np.mean(ALIM), np.mean(BLIM)
VIEW = np.array([.55, 1., .55])
VIEW /= np.linalg.norm(VIEW)
RIGHT = np.cross([0., 0., 1.], VIEW)
RIGHT /= np.linalg.norm(RIGHT)
UP = np.cross(VIEW, RIGHT)
# Mirror horizontal projection for a left-to-right construction.
PROJ = np.stack([-RIGHT, UP], axis=1)


def rod(alpha, beta):
    a, b = np.broadcast_arrays(np.deg2rad(alpha), np.deg2rad(beta))
    sa, ca, sb, cb = np.sin(a), np.cos(a), np.sin(b), np.cos(b)
    u, v = G0[:2]
    q = np.stack([u*ca*cb-v*sb, u*ca*sb+v*cb, -u*sa], axis=-1)
    d = np.stack([sa*cb, sa*sb, ca], axis=-1)
    return q, d


def select(alpha, beta, sign=1):
    q, d = rod(alpha, beta)
    v = KI + q
    a = np.sum(d*d, axis=-1)
    b = 2*np.sum(d*v, axis=-1)
    c = np.sum(v*v, axis=-1)-K*K
    disc = b*b-4*a*c
    if np.any(disc <= 0):
        raise ValueError("Drawing chart must have two distinct real roots")
    ell = (-b+sign*np.sqrt(disc))/(2*a)
    return q+ell[..., None]*d, ell, disc


def project(p):
    return np.asarray(p) @ PROJ


def line(ax, p, **kwargs):
    xy = project(p)
    return ax.plot(xy[..., 0], xy[..., 1], **kwargs)


def arrow(ax, start, end, color=INK, lw=1.25, size=8, **kwargs):
    patch = FancyArrowPatch(project(start), project(end), arrowstyle="-|>",
                            mutation_scale=size, color=color, lw=lw,
                            shrinkA=0, shrinkB=0, zorder=8, **kwargs)
    ax.add_patch(patch)


def dot(ax, p, color=ORANGE, size=22, edge="white"):
    xy = project(p)
    ax.scatter(xy[..., 0], xy[..., 1], s=size, c=color,
               edgecolors=edge, linewidths=.6, zorder=12)


def label(ax, p, text, offset=(0., 0.), color=INK, size=9, **kwargs):
    xy = project(p)+np.array(offset)
    ax.text(*xy, text, fontsize=size, color=color, zorder=14, **kwargs)


def sphere(ax):
    center = project(E)
    ax.add_patch(Circle(center, K, facecolor="#F7FAFB", edgecolor=BLUE,
                        linewidth=.9, zorder=0))
    # A single equator supplies depth without a second tutorial construction.
    t = np.linspace(0, 2*np.pi, 721)
    points = E + K*np.stack([np.cos(t), np.sin(t), np.zeros_like(t)], axis=-1)
    depth = (points-E) @ VIEW
    for visible, style in [(False, (0, (2, 3))), (True, "-")]:
        p = points.copy()
        p[(depth >= 0) != visible] = np.nan
        line(ax, p, color="#C3D5DE", lw=.65, ls=style, zorder=1)
    ax.set_aspect("equal")
    ax.set_xlim(center[0]-2.45, center[0]+2.45)
    ax.set_ylim(center[1]-2.35, center[1]+2.35)
    ax.axis("off")


def verify(aa, bb, qp, lp, disc):
    qm, lm, _ = select(aa, bb, -1)
    q, d = rod(aa, bb)
    all_points = np.concatenate([qp.reshape(-1, 3), qm.reshape(-1, 3)])
    residual = float(np.max(np.abs(np.linalg.norm(KI+all_points, axis=-1)-K)))
    rotation_error, root_error = 0., 0.
    for a in [ALIM[0], A0, ALIM[1]]:
        for b in [BLIM[0], B0, BLIM[1]]:
            ar, br = np.deg2rad([a, b])
            ca, sa, cb, sb = np.cos(ar), np.sin(ar), np.cos(br), np.sin(br)
            ry = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]])
            rz = np.array([[cb, -sb, 0], [sb, cb, 0], [0, 0, 1]])
            qr, dr = rz@ry@G0, rz@ry@CSTAR
            qf, df = rod(a, b)
            rotation_error = max(rotation_error, float(np.linalg.norm(qr-qf)),
                                 float(np.linalg.norm(dr-df)))
            independent = np.sort(np.roots([dr@dr, 2*dr@(KI+qr), (KI+qr)@(KI+qr)-K*K]))
            expected = np.array([select(a, b, -1)[1], select(a, b, 1)[1]])
            root_error = max(root_error, float(np.max(abs(independent-expected))))
    qa = np.gradient(qp, np.deg2rad(aa[0]), axis=1, edge_order=2)
    qb = np.gradient(qp, np.deg2rad(bb[:, 0]), axis=0, edge_order=2)
    area = np.linalg.norm(np.cross(qa, qb), axis=-1)
    assert residual < 1e-12 and rotation_error < 1e-12 and root_error < 1e-12
    assert float(area.min()) > .1 and float(disc.min()) > 0
    assert float(np.min((qp-E)@VIEW)) > 0
    np.savez_compressed(OUT/"geometry.npz", alpha_deg=aa, beta_deg=bb, q=q, d=d,
                        Q_plus=qp, Q_minus=qm, L_plus=lp, L_minus=lm,
                        discriminant=disc, ki=KI, camera=PROJ)
    return {
        "scope": "Symbolic geometric construction. Drawing fixture only; no data, intensity or timing claim.",
        "frame": "C=I; R=Rz(beta)Ry(alpha); one positive-tilt orientation branch",
        "fixture": {"g": G0.tolist(), "cstar": CSTAR.tolist(), "ki": KI.tolist(),
                    "K": K, "alpha_deg": ALIM, "beta_deg": BLIM},
        "roots_checked": len(all_points), "unsquared_Ewald_residual_max": residual,
        "independent_rotation_error_max": rotation_error,
        "independent_root_error_max": root_error,
        "minimum_discriminant": float(disc.min()),
        "minimum_surface_area_element": float(area.min()),
        "selected_chart": "plus root; a local patch, not a global sphere coverage claim",
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    EXPORT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9,
                         "mathtext.fontset": "dejavusans", "pdf.fonttype": 42,
                         "svg.fonttype": "none"})
    aa, bb = np.meshgrid(np.linspace(*ALIM, 241), np.linspace(*BLIM, 221))
    qp, lp, disc = select(aa, bb)
    receipt = verify(aa, bb, qp, lp, disc)
    p0, l0, _ = select(A0, B0)
    m0, lm0, _ = select(A0, B0, -1)
    q0, d0 = rod(A0, B0)

    fig = plt.figure(figsize=(7.2, 3.0), facecolor="white")
    left = fig.add_axes([.025, .235, .205, .535])
    middle = fig.add_axes([.285, .22, .30, .56])
    right = fig.add_axes([.65, .22, .30, .56])
    for x, letter in [(.025, "a"), (.285, "b"), (.65, "c")]:
        fig.text(x, .94, letter, fontsize=10, weight="bold", color=INK)
    fig.text(.13, .855, r"$\mathbf{G}=\mathbf{g}+L\mathbf{c}^{*}$",
             ha="center", fontsize=11, color=INK)
    fig.text(.435, .855, r"$\mathbf{Q}=\mathbf{q}+L\mathbf{d}$",
             ha="center", fontsize=11, color=INK)
    fig.text(.80, .855, r"$\mathbf{Q}^{E}_{+}(\alpha,\beta)$",
             ha="center", fontsize=11, color=INK)

    # a: a single rod and its vector decomposition, at the selected intrinsic L.
    gp = G0 + l0*CSTAR
    line(left, [G0-.28*CSTAR, G0+(l0+.4)*CSTAR], color=TEAL, lw=1.4)
    arrow(left, np.zeros(3), G0, color=INK)
    arrow(left, G0, gp, color=TEAL, lw=1.8)
    arrow(left, np.zeros(3), gp, color=GRAY, lw=1.05)
    dot(left, np.zeros(3), INK, 11, INK)
    dot(left, gp, ORANGE, 26)
    label(left, np.zeros(3), r"$O$", offset=(-.12, -.12), ha="right")
    label(left, G0*.5, r"$\mathbf{g}$", offset=(0, -.23), ha="center")
    label(left, G0+.48*l0*CSTAR, r"$L\mathbf{c}^{*}$", offset=(.13, 0), color=TEAL)
    left.set_aspect("equal")
    left.set_xlim(-.37, 1.64)
    left.set_ylim(-.48, max(project(gp)[1]+.45, 2.2))
    left.axis("off")
    fig.patches.append(FancyArrowPatch((.232, .52), (.28, .52), transform=fig.transFigure,
                       arrowstyle="->", mutation_scale=10, lw=.85, color=GRAY))
    fig.text(.255, .61, r"$R(\alpha,\beta)$", ha="center", fontsize=9, color=INK)

    # b: both geometric roots. No exit-ray triangle or detector details.
    sphere(middle)
    line(middle, [q0+(lm0-.22)*d0, q0+(l0+.22)*d0], color=TEAL, lw=1.5)
    arrow(middle, np.zeros(3), q0, color=INK, lw=1.1, size=7)
    arrow(middle, q0, p0, color=TEAL, lw=1.8, size=8)
    dot(middle, E, BLUE, 10, BLUE)
    dot(middle, np.zeros(3), INK, 12, INK)
    dot(middle, p0, ORANGE, 29)
    dot(middle, m0, "white", 23, TEAL)
    label(middle, E, r"$-\mathbf{k}_i$", offset=(-.13, .12), ha="right", color=GRAY)
    label(middle, np.zeros(3), r"$O$", offset=(-.16, -.02), ha="right")
    label(middle, .50*q0, r"$\mathbf{q}$", offset=(-.06, -.24), ha="center", size=8.5)
    label(middle, q0+.48*l0*d0, r"$L\mathbf{d}$", offset=(-.16, .05), ha="right", color=TEAL)
    label(middle, p0, r"$L_{+}$", offset=(.17, .09), color=ORANGE)
    label(middle, m0, r"$L_{-}$", offset=(.30, -.28), color=TEAL)
    fig.text(.435, .145, r"$|\mathbf{k}_i+\mathbf{q}+L\mathbf{d}|^2=K^2$",
             ha="center", fontsize=10, color=INK)
    fig.text(.435, .045, r"$L=L_{\pm}(\alpha,\beta)$", ha="center", fontsize=10, color=INK)
    fig.patches.append(FancyArrowPatch((.589, .52), (.645, .52), transform=fig.transFigure,
                       arrowstyle="->", mutation_scale=10, lw=.85, color=GRAY))

    # c: a sparse, exact coordinate net on a single regular root branch.
    sphere(right)
    ag, bg = np.meshgrid(np.linspace(*ALIM, 45), np.linspace(*BLIM, 45))
    grid = project(select(ag, bg)[0])
    faces = [grid[j:j+2, i:i+2][[0, 0, 1, 1], [0, 1, 1, 0]]
             for j in range(len(grid)-1) for i in range(len(grid[0])-1)]
    right.add_collection(PolyCollection(faces, facecolors=PALE, edgecolors="none",
                                       antialiased=False, zorder=3))
    al = np.linspace(*ALIM, 241)
    bl = np.linspace(*BLIM, 221)
    for b in np.linspace(*BLIM, 5):
        line(right, select(al, b)[0], color=TEAL, lw=.7, zorder=4)
    for a in np.linspace(*ALIM, 5):
        line(right, select(a, bl)[0], color=TEAL, lw=.7, zorder=4)
    samples_a, samples_b = np.meshgrid(np.linspace(*ALIM, 5), np.linspace(*BLIM, 5))
    dot(right, select(samples_a, samples_b)[0].reshape(-1, 3), TEAL, 5, TEAL)
    dot(right, p0, ORANGE, 29)
    # Offset coordinate-direction guides leave the sampled net unobscured.
    for points, offset, text_offset, symbol in [
        (select(np.array([20., 28., 36.]), BLIM[0])[0],
         np.array([0., .23]), np.array([-.08, .40]), r"$\alpha$"),
        (select(ALIM[0], np.array([-39., -29., -19.]))[0],
         np.array([-.23, 0.]), np.array([-.19, 0.]), r"$\beta$"),
    ]:
        xy = project(points)+offset
        right.add_patch(FancyArrowPatch(xy[0], xy[2], arrowstyle="-|>",
                        mutation_scale=7, lw=1., color=TEAL,
                        connectionstyle="arc3,rad=-.08", zorder=9))
        right.text(*(xy[1]+text_offset), symbol, ha="center", va="center",
                   fontsize=9, color=TEAL)
    fig.text(.80, .145, r"$\mathbf{Q}^{E}_{\pm}=\mathbf{q}+L_{\pm}\mathbf{d}$",
             ha="center", fontsize=10, color=INK)

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for artist in fig.findobj(matplotlib.text.Text):
        if artist.get_visible() and artist.get_text():
            box = artist.get_window_extent(renderer)
            assert box.x0 >= 0 and box.y0 >= 0
            assert box.x1 <= fig.bbox.width and box.y1 <= fig.bbox.height, artist.get_text()
    for suffix in [".pdf", ".svg"]:
        fig.savefig(STEM.with_suffix(suffix))
    fig.savefig(STEM.with_suffix(".png"), dpi=300)
    plt.close(fig)
    receipt["figure_size_inches"] = [7.2, 3.0]
    receipt["labels_inside_canvas"] = True
    receipt["source_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    receipt["pdf_sha256"] = hashlib.sha256(STEM.with_suffix(".pdf").read_bytes()).hexdigest()
    receipt["visual_review"] = "Pending actual-PDF render review"
    (OUT/"verification.json").write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf-8")
    caption = r"""Orientation parameterization of the Ewald surface. (a) The gray reciprocal vector $\mathbf G=\mathbf g+L\mathbf c^*$ terminates on a continuous rod. The black offset $\mathbf g=h\mathbf a^*+k\mathbf b^*$ fixes the rod, $\mathbf c^*$ is the reciprocal basis vector along the crystallite normal, and $L$ is dimensionless. (b) The total orientation rotation $R(\alpha,\beta)$, including the fixed frame alignment, carries both components into the scattering frame: $\mathbf q=R\mathbf g$ and $\mathbf d=R\mathbf c^*$. Black and teal arrows show the offset and displacement along the rod. Substitution into the elastic condition selects the real roots $L_\pm(\alpha,\beta)$. The blue Ewald sphere has center $-\mathbf k_i$ relative to origin $O$ and radius $K=|\mathbf k_i|$. Filled orange and open teal points mark the two crossings. Solid and dashed pale curves indicate the near and far sides of an equatorial guide. (c) Substitution of a selected root gives a continuous orientation map onto an Ewald-surface patch. The teal net follows constant crystallite-orientation angles on the plus branch, with arrows indicating increasing tilt $\alpha$ and azimuth $\beta$. Dots represent direct evaluation at sampled orientations. The orange point is carried through all three panels. Pale shading identifies geometric coverage. The construction uses a fixed real incident wavevector and a regular root branch. Additional branches and accessible angular domains are treated separately. Optical weights and detector acceptance follow geometric selection."""
    (OUT/"caption.tex").write_text(caption+"\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
