"""Exact illustrative Bragg-point -> Ewald curve -> pixel interval figure.

No measured data or fitted parameters. The spherical orientation law is reused
from the existing Figure 6 renderer. All angular integration uses radians.
Run from any directory with python -B scripts/render-bragg-arc-pixel.py.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import shutil

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import to_rgb
from matplotlib.patches import Circle, Rectangle, Polygon
from scipy.integrate import quad
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/advisor_oct26_revision_20261027/figures/figure9'
ASSET = ROOT / 'figures/mosaic/bragg_arc_pixel_integration.pdf'
LAW = ROOT / 'scripts/render-figure7-fibre.py'
spec = importlib.util.spec_from_file_location('orientation_law', LAW)
law = importlib.util.module_from_spec(spec)
spec.loader.exec_module(law)

INK, MUTED, WIRE = '#24333e', '#657783', '#c7d1d7'
PURPLE, TEAL, ORANGE, BLUE = '#79529d', '#087782', '#c37316', '#477f9e'
DEG = np.pi / 180
G, K, INC, ALPHA0 = 1.6, 2., 3 * DEG, 50 * DEG
E = np.array([-np.cos(INC), 0., -np.sin(INC)])
KI = K * E
EC = -KI
EX = np.array([0., 1., 0.])
EZ = np.cross(EX, E)
H = G**2 / (2*K)
R = G*np.sqrt(1-(G/(2*K))**2)
D = 1.
PIXEL = np.array([.70, .84, .69, .83])  # xmin,xmax,zmin,zmax
SCREEN_SCALE = 3.4  # Direction-guide drawing scale, not a physical reciprocal-space distance.
CAMERA, EYE = law.CAMERA, law.EYE
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9,
                     'mathtext.fontset': 'dejavusans', 'pdf.fonttype': 42,
                     'svg.fonttype': 'none', 'text.color': INK,
                     'axes.labelcolor': INK, 'axes.edgecolor': MUTED,
                     'xtick.color': INK, 'ytick.color': INK})


def antipodal_probability(theta, theta0):
    """Per-steradian components for the normalized pi-periodic normal law.

    Splitting the pi image sum into its even and odd images gives the
    equally weighted directed density and its antipodal reflection. This
    preserves the archived 2*pi renderer while using the full-sphere law.
    """
    theta = np.asarray(theta)
    direct = law.cone_probability(theta, theta0)
    opposite = law.cone_probability(np.pi-theta, theta0)
    return tuple(.5*(a+b) for a, b in zip(direct, opposite))


def mapped(alpha, beta):
    a, b = np.broadcast_arrays(alpha, beta)
    return G*np.stack([np.sin(a)*np.cos(b), np.sin(a)*np.sin(b),
                       np.cos(a)], axis=-1)


def beta_root(alpha):
    alpha = np.asarray(alpha)
    c = (-G/2 - KI[2]*np.cos(alpha))/(abs(KI[0])*np.sin(alpha))
    return np.pi-np.arccos(c)


def branch(alpha):
    return mapped(alpha, beta_root(alpha))


def detector(alpha):
    kf = KI + branch(alpha)
    return D*np.stack([kf @ EX, kf @ EZ], axis=-1)/(kf @ E)[..., None]


def detector_ray(points):
    """Sample-origin real-space ray to a detector point in the no-refraction illustration."""
    points = np.asarray(points)
    return D*E + points[..., 0, None]*EX + points[..., 1, None]*EZ


def screen_guide(points):
    """Translate/scale the real detector only for the reciprocal-space direction guide."""
    return EC + SCREEN_SCALE*detector_ray(points)


def pixel_on_ewald(points):
    rays = detector_ray(points)
    return EC + K*rays/np.linalg.norm(rays, axis=-1)[..., None]


def rectangle_boundary(bounds, count=51):
    x0, x1, z0, z1 = bounds
    corners = np.array([[x0, z0], [x1, z0], [x1, z1], [x0, z1], [x0, z0]])
    return np.concatenate([np.linspace(a, b, count, endpoint=False)
                           for a, b in zip(corners[:-1], corners[1:])] + [corners[:1]])


def density(alpha):
    alpha = np.asarray(alpha)
    c = (-G/2 - KI[2]*np.cos(alpha))/(abs(KI[0])*np.sin(alpha))
    area_density = sum(antipodal_probability(alpha, ALPHA0))
    # The outgoing solid-angle measure supplies 1/K^2. In relative units with I_hkl=1,
    # the Ewald-circle measure is A/(K^2*G) dgamma, then change to alpha_G.
    return area_density/(K*G*abs(KI[0])*np.sqrt(1-c*c))


def circle(t):
    t = np.asarray(t)
    return -H*E + R*(np.cos(t)[..., None]*EX + np.sin(t)[..., None]*EZ)


def xy(points, ax=None):
    return np.asarray(points) @ getattr(ax, 'view_matrix', CAMERA).T


def line3(ax, points, **kw):
    p = xy(points, ax)
    return ax.plot(p[:, 0], p[:, 1], **kw)


def arrow3(ax, start, end, color=INK, lw=1.2, size=8):
    ax.annotate('', xy=xy(end, ax), xytext=xy(start, ax), zorder=8,
                arrowprops={'arrowstyle': '-|>', 'color': color, 'lw': lw,
                            'mutation_scale': size, 'shrinkA': 0, 'shrinkB': 0})


def label3(ax, point, text, offset=(4, 4), color=INK, **kw):
    ax.annotate(text, xy=xy(point, ax), xytext=offset, textcoords='offset points',
                color=color, zorder=10, **kw)


def shaded_spheres(ax):
    """Ray-cast and blend two translucent sphere surfaces in depth order.

    Purple encodes the existing per-steradian mixture on the physical upper
    Bragg hemisphere only. The full density and its normalization are retained.
    Lighting and logarithmic color contrast affect the drawing only.
    """
    extent = (-3.80, 1.68, -2.40, 2.35)
    nx, ny = 1200, 960
    xx, yy = np.meshgrid(np.linspace(extent[0], extent[1], nx),
                         np.linspace(extent[2], extent[3], ny))
    origin = xx[..., None]*CAMERA[0] + yy[..., None]*CAMERA[1]
    polar = np.linspace(0., np.pi, 4097)
    mosaic = sum(antipodal_probability(polar, ALPHA0))
    light = -.40*CAMERA[0] + .65*CAMERA[1] + .65*EYE
    light /= np.linalg.norm(light)
    layers, sphere_errors, display_arrays = [], [], {}
    for center, radius, is_bragg in [(np.zeros(3), G, True), (EC, K, False)]:
        cp = xy(center)
        disc = radius**2 - (xx-cp[0])**2 - (yy-cp[1])**2
        mask = disc >= 0.
        height = np.sqrt(np.maximum(disc, 0.))
        # The near surface carries the existing density display. Transparency
        # exposes the other sphere and the full geometric intersection.
        for sign in [1.]:
            depth = center@EYE + sign*height
            points = origin + depth[..., None]*EYE
            normals = (points-center)/radius
            sphere_errors.append(float(np.max(abs(
                np.linalg.norm(points[mask]-center, axis=1)-radius))))
            diffuse = np.clip(normals@light, 0., 1.)
            if is_bragg:
                alpha = np.arccos(np.clip(normals[..., 2], -1., 1.))
                values = np.interp(alpha, polar, mosaic)
                upper = mask & (points[..., 2] >= 0.)
                shown = np.where(upper, values, 0.)
                display_arrays = {
                    'bragg_surface_z': points[..., 2],
                    'bragg_surface_mask': mask,
                    'bragg_upper_display_mask': upper,
                    'bragg_surface_full_density': np.where(mask, values, 0.),
                    'bragg_surface_display_density': shown,
                }
                contrast = np.log1p(15*shown/mosaic.max())/np.log(16.)
                base = (np.array(to_rgb('#eef0f4'))[None, None, :]*(1-contrast[..., None])
                        + np.array(to_rgb('#744a98'))[None, None, :]*contrast[..., None])
                color = base*(.72+.28*diffuse[..., None])
                opacity = .66*mask.astype(float)
            else:
                color = np.broadcast_to(to_rgb('#d9e8f1'), (*xx.shape, 3)).copy()
                color *= .78+.22*diffuse[..., None]
                opacity = .28*mask.astype(float)
            layers.append((np.where(mask, depth, -np.inf), color, opacity))
    order = np.argsort(np.stack([layer[0] for layer in layers]), axis=0)
    colors = np.stack([layer[1] for layer in layers])
    opacities = np.stack([layer[2] for layer in layers])
    rgb = np.ones((*xx.shape, 3))
    for rank in range(len(layers)):
        idx = order[rank][None, ...]
        color = np.take_along_axis(colors, idx[..., None], axis=0)[0]
        opacity = np.take_along_axis(opacities, idx, axis=0)[0][..., None]
        rgb = color*opacity + rgb*(1-opacity)
    ax.imshow(rgb, extent=extent, origin='lower', interpolation='bilinear', zorder=0)
    # Sparse full great circles clarify both transparent surfaces. Their
    # uniform, faint style is independent of the orientation probability.
    t = np.linspace(0., 2*np.pi, 721)
    for center, radius, color in [(EC, K, '#8eafc2'), (np.zeros(3), G, '#afa4bc')]:
        silhouette = center+radius*(np.cos(t)[:, None]*CAMERA[0]
                                    + np.sin(t)[:, None]*CAMERA[1])
        line3(ax, silhouette, color=color, lw=.65, alpha=.85, zorder=1)
        curves = [center+radius*np.column_stack([np.cos(t), np.sin(t), 0*t])]
        for beta in [0., np.pi/2]:
            curves.append(center+radius*np.column_stack([
                np.sin(t)*np.cos(beta), np.sin(t)*np.sin(beta), np.cos(t)]))
        for points in curves:
            line3(ax, points, color=color, lw=.45, alpha=.40, zorder=1)
    return polar, mosaic, max(sphere_errors), display_arrays


def panel_label(fig, x, y, tag, title):
    fig.text(x, y, f'({tag})', fontsize=10, weight='bold', va='top')
    fig.text(x+.045, y, title, fontsize=10, va='top')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # Four actual pixel edges provide candidate crossings. Test the other
    # coordinate at each root, retaining precisely the edge's finite segment.
    candidates = []
    for coord, limits in [(0, PIXEL[:2]), (1, PIXEL[2:])]:
        for edge in limits:
            a = brentq(lambda a: detector(a)[coord]-edge, ALPHA0-18*DEG, ALPHA0+20*DEG, xtol=1e-14)
            point = detector(a)
            other = PIXEL[2:] if coord == 0 else PIXEL[:2]
            if other[0]-1e-12 <= point[1-coord] <= other[1]+1e-12:
                candidates.append(a)
    amin, amax = sorted(candidates)
    selected_a = np.linspace(amin, amax, 301)
    selected_g = branch(selected_a)
    selected_d = detector(selected_a)
    pixel_edges = rectangle_boundary(PIXEL)
    acceptance_patch = pixel_on_ewald(pixel_edges)
    detector_endpoints = screen_guide(selected_d[[0, -1]])
    full_t = np.linspace(0, 2*np.pi, 1601)
    full_c = circle(full_t)
    samples_a = ALPHA0 + np.deg2rad([-18., -8., 4., 18., 30.])
    samples_b = beta_root(samples_a)
    arc_a = np.linspace(ALPHA0-29*DEG, ALPHA0+38*DEG, 181)
    arcs = np.array([mapped(arc_a, b) for b in samples_b])
    cut_center = -H*E
    cut_radius_tips = np.array([branch(ALPHA0), circle(1.5*np.pi)])

    fig = plt.figure(figsize=(7.2, 6.0), facecolor='white')
    panel_label(fig, .15, .978, 'a', 'Intersection Contributing to Pixel')
    panel_label(fig, .035, .410, 'b', 'Determine Integration of Pixel')
    panel_label(fig, .52, .410, 'c', 'Integrate for Pixel')

    # (a) Pixel boundaries select a patch of outgoing directions on the sphere.
    # Solid k_f vectors have their true reciprocal magnitude. Dashed continuations
    # reach a translated/scaled detector direction guide, not a real-space plane
    # located at reciprocal coordinates. All directions are exact.
    ax = fig.add_axes([.06, .445, .88, .52])
    ax.set(xlim=(-3.88, 3.68), ylim=(-2.43, 3.45), aspect='equal')
    ax.axis('off')
    surface_alpha, surface_density, surface_residual, display_arrays = shaded_spheres(ax)
    ax.add_patch(Polygon(xy(acceptance_patch), fc='#edb963', ec=ORANGE,
                        alpha=.38, lw=.65, zorder=4))
    # One continuous circle denotes elastic geometry. Its line style carries
    # no mosaic probability; orange identifies the accepted pixel segment.
    cut_line, = line3(ax, full_c, color=TEAL, lw=1.7, zorder=5)
    cut_line.set_path_effects([pe.Stroke(linewidth=2.5, foreground='white'), pe.Normal()])
    line3(ax, selected_g, color=ORANGE, lw=3.6, zorder=8)
    for p, label in [(selected_g[0], r'$\alpha_{G,-}$'), (selected_g[-1], r'$\alpha_{G,+}$')]:
        ax.plot(*xy(p), 'o', color=ORANGE, mec='white', mew=.5, ms=4.3, zorder=9)
    # The same two directions connect the curve limits with the actual pixel edges.
    for p, screen in zip(selected_g[[0, -1]], detector_endpoints):
        arrow3(ax, EC, p, ORANGE, 1.1, 6)
        line3(ax, np.array([p, screen]), color=ORANGE, lw=1., ls=(0, (3, 2)), zorder=6)
        ax.plot(*xy(screen), 'o', color=ORANGE, mec='white', mew=.4, ms=3.4, zorder=10)
    label3(ax, .5*(selected_g[0]+detector_endpoints[0]),
           r"$\mathbf{k}_f$", (-8, 13), ORANGE, fontsize=10)
    patch_bounds = [.55, .99, .55, .99]
    ax.add_patch(Polygon(xy(screen_guide(rectangle_boundary(patch_bounds))),
                        fc='#fafbfd', ec=WIRE, lw=.7, zorder=2))
    x0, x1, z0, z1 = PIXEL
    ax.add_patch(Polygon(xy(screen_guide(pixel_edges)), fc='#fff1dd', ec=ORANGE,
                        lw=1., zorder=4))
    detector_trace = detector(np.linspace(ALPHA0-18*DEG, ALPHA0+20*DEG, 501))
    mask = ((detector_trace[:, 0] >= .55) & (detector_trace[:, 0] <= .99) &
            (detector_trace[:, 1] >= .55) & (detector_trace[:, 1] <= .99))
    line3(ax, screen_guide(detector_trace[mask]), color=TEAL, lw=1.2, zorder=5)
    line3(ax, screen_guide(selected_d), color=ORANGE, lw=2.0, zorder=6)
    label3(ax, screen_guide([.77, .99]), 'detector', (-12, 9), MUTED, fontsize=8.5)
    ax.plot(*xy(EC), 'o', color=BLUE, mec='white', mew=.7, ms=5., zorder=11)
    label3(ax, EC, r'$-\mathbf{k}_i$', (-18, -16), BLUE, fontsize=10)
    ax.plot(0, 0, 'o', color=INK, mec='white', mew=.8, ms=5.5, zorder=11)
    label3(ax, np.zeros(3), '$O$', (15, 0), fontsize=10)
    label3(ax, circle(2.0), 'intersection', (-34, 12), TEAL, fontsize=8.5)
    ax.text(-2.96, .86, 'Ewald sphere', color=BLUE, fontsize=8.5)
    ax.text(.05, -1.88, 'Bragg sphere', color=MUTED, fontsize=8.5)
    ax.annotate('mosaic\ndistribution', xy=xy(mapped(ALPHA0, 120*DEG)),
                xytext=(1.85, -.48), textcoords='data', fontsize=8.2,
                color=PURPLE, ha='left', va='center', zorder=10,
                arrowprops={'arrowstyle': '-', 'color': PURPLE, 'lw': .7})

    # (b) Exact ray projection and an enlarged square detector pixel.
    ax = fig.add_axes([.12, .095, .28, .265])
    x0, x1, z0, z1 = PIXEL
    width = x1-x0
    ax.set(xlim=(.63, .91), ylim=(.63, .91), aspect='equal')
    for x in x0+width*np.arange(-2, 4):
        ax.axvline(x, color=WIRE, lw=.65, zorder=0)
    for z in z0+width*np.arange(-2, 4):
        ax.axhline(z, color=WIRE, lw=.65, zorder=0)
    ax.add_patch(Rectangle((x0, z0), width, z1-z0, fc='#fff1dd', ec=ORANGE, lw=1.1, zorder=1))
    det_curve = detector(np.linspace(ALPHA0-18*DEG, ALPHA0+20*DEG, 801))
    ax.plot(*det_curve.T, color=TEAL, lw=1.7, zorder=2)
    ax.plot(*selected_d.T, color=ORANGE, lw=3.0, zorder=3)
    ax.plot(*selected_d[[0, -1]].T, 'o', color=ORANGE, mec='white', mew=.6, ms=5, zorder=4)
    ax.annotate(r'$\alpha_{G,-}$', selected_d[0], xytext=(-15, 0), textcoords='offset points', color=ORANGE, ha='right', va='center')
    ax.annotate(r'$\alpha_{G,+}$', selected_d[-1], xytext=(10, 0), textcoords='offset points', color=ORANGE, ha='left', va='center')
    ax.text(.766, .775, 'pixel', fontsize=10, color=ORANGE)
    ax.text(.649, .875, 'detector', fontsize=9, color=MUTED)
    ax.set_xlabel(r"$x'$", labelpad=1)
    ax.set_ylabel(r"$z'$", labelpad=7, rotation=0)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines[['top', 'right']].set_visible(False)

    # (c) Plot the density in the same radian coordinate used by the integral.
    ax = fig.add_axes([.615, .095, .335, .265])
    plot_a = np.linspace(ALPHA0-18*DEG, ALPHA0+22*DEG, 801)
    plot_i = density(plot_a)
    ax.plot(plot_a, plot_i, color=TEAL, lw=1.9)
    ax.fill_between(selected_a, density(selected_a), color='#ecc88e', alpha=.85)
    for a in [amin, amax]:
        ax.plot([a, a], [0., density(a)], color=ORANGE, lw=1.1)
    ax.set(xlim=(plot_a[0], plot_a[-1]), ylim=(0., max(plot_i)*1.30))
    ax.set_xlabel(r'polar angle $\alpha_G$', labelpad=5)
    ax.set_ylabel(r'$I(\alpha_G)$'+'\n'+r'(relative units rad$^{-1}$)',
                  fontsize=9, labelpad=9)
    ax.set_xticks([amin, amax], [r'$\alpha_{G,-}$', r'$\alpha_{G,+}$'])
    ax.tick_params(axis='x', length=3, pad=3)
    ax.set_yticks([])
    ax.spines[['top', 'right']].set_visible(False)
    ax.text(.49, .90, r'$\int_{\alpha_{G,-}}^{\alpha_{G,+}}I(\alpha_G)\,d\alpha_G$',
            transform=ax.transAxes, fontsize=12, ha='center', color=ORANGE)

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    outside = []
    for text in fig.findobj(matplotlib.text.Text):
        if text.get_visible() and text.get_text():
            bb = text.get_window_extent(renderer)
            if bb.width > 0 and (bb.x0 < -.5 or bb.y0 < -.5 or
                                bb.x1 > fig.bbox.width+.5 or bb.y1 > fig.bbox.height+.5):
                outside.append(text.get_text())
    assert not outside, outside

    # Independent circle-parameter integral and analytic detector edge crossings.
    radius_det = D*R/(K-H)
    independent_d = np.array([[x0, np.sqrt(radius_det**2-x0**2)],
                              [np.sqrt(radius_det**2-z0**2), z0]])
    independent_a = np.arccos((H*np.sin(INC)+(K-H)*np.cos(INC)*independent_d[:, 1]/D)/G)
    tlo, thi = np.sort(np.arctan2(independent_d[:, 1], independent_d[:, 0]))
    alpha_integral = quad(density, amin, amax, epsabs=1e-12, epsrel=1e-12)[0]
    def density_t(t):
        theta = np.arccos(circle(t)[2]/G)
        return float(sum(antipodal_probability(theta, ALPHA0)))/(K*K*G)
    circle_integral = quad(density_t, tlo, thi, epsabs=1e-12, epsrel=1e-12)[0]
    pixel_inside = ((selected_d[:, 0] >= x0-1e-12) & (selected_d[:, 0] <= x1+1e-12) &
                    (selected_d[:, 1] >= z0-1e-12) & (selected_d[:, 1] <= z1+1e-12))
    kf_bounds = KI+selected_g[[0, -1]]
    guide_directions = detector_endpoints-EC
    ray_parallel_error = np.max(np.linalg.norm(np.cross(
        kf_bounds/K, guide_directions/np.linalg.norm(guide_directions, axis=1)[:, None]), axis=1))
    component_masses = [2*np.pi*quad(
        lambda a: float(antipodal_probability(a, ALPHA0)[i])*np.sin(a),
        0., np.pi, epsabs=1e-11, epsrel=1e-11)[0] for i in (0, 1)]
    component_hemisphere_masses = [2*np.pi*quad(
        lambda a: float(antipodal_probability(a, ALPHA0)[i])*np.sin(a),
        0., np.pi/2, epsabs=1e-11, epsrel=1e-11)[0] for i in (0, 1)]
    component_normalization_error = float(np.max(abs(
        np.array(component_masses)-[1-law.FRACTION, law.FRACTION])))
    hemisphere_normalization_error = float(np.max(abs(
        np.array(component_hemisphere_masses)-.5*np.array(component_masses))))
    antipodal_symmetry_error = float(np.max(abs(
        np.array(antipodal_probability(surface_alpha, ALPHA0))
        -np.array(antipodal_probability(np.pi-surface_alpha, ALPHA0)))))
    report = {
        'scope': 'Illustrative Bragg geometry and normalized orientation density. No material data or fit.',
        'rendered_sphere_surface_residual': surface_residual,
        'surface_color': 'Upper-hemisphere per-steradian mosaic density only (physical sample-frame z>=0); log1p(15*A/Amax)/log(16), with surface-normal lighting. Full-sphere Amax and normalization retained. Lower hemisphere remains a neutral surface. Exact orthographic ray-sphere intersections and depth-sorted translucent surfaces, opacity 0.66 for Bragg and 0.28 for Ewald. Uniform solid teal circle denotes geometric intersection; orange denotes the accepted pixel segment.',
        'display_upper_density_error': float(np.max(abs(
            display_arrays['bragg_surface_display_density'][display_arrays['bragg_upper_display_mask']]
            -display_arrays['bragg_surface_full_density'][display_arrays['bragg_upper_display_mask']]))),
        'display_hidden_density_error': float(np.max(abs(
            display_arrays['bragg_surface_display_density'][~display_arrays['bragg_upper_display_mask']]))),
        'parameters': {'G': G, 'K_s': K, 'incidence_deg': 3., 'reference_polar_angle_deg': 50.,
                       'sigma_deg': 5., 'Gamma_deg': 12., 'p_tail': .28,
                       'D': D, 'pixel_xmin_xmax_zmin_zmax': PIXEL.tolist(),
                       'common_scale': 1., 'structural_weight': 1., 'optical_weight': 1., 'exit_refraction': False,
                       'normal_profile_period_rad': float(np.pi), 'antipodal': True},
        'component_full_sphere_masses': component_masses,
        'component_upper_hemisphere_masses': component_hemisphere_masses,
        'component_normalization_error': component_normalization_error,
        'hemisphere_normalization_error': hemisphere_normalization_error,
        'antipodal_symmetry_error': antipodal_symmetry_error,
        'alpha_bounds_deg': (np.array([amin, amax])/DEG).tolist(),
        'pixel_endpoints': selected_d[[0, -1]].tolist(),
        'bragg_sphere_residual': float(np.max(abs(np.linalg.norm(full_c, axis=1)-G))),
        'ewald_sphere_residual': float(np.max(abs(np.linalg.norm(full_c+KI, axis=1)-K))),
        'branch_ewald_residual': float(np.max(abs(np.linalg.norm(selected_g+KI, axis=1)-K))),
        'arcs_fixed_magnitude_residual': float(np.max(abs(np.linalg.norm(arcs, axis=2)-G))),
        'independent_pixel_endpoint_error': float(np.max(abs(independent_d-selected_d[[0, -1]]))),
        'independent_alpha_bound_error_rad': float(np.max(abs(independent_a-[amin, amax]))),
        'selected_interval_inside_pixel': bool(np.all(pixel_inside)),
        'integral_alpha': alpha_integral, 'integral_circle': circle_integral,
        'independent_integral_error': abs(alpha_integral-circle_integral),
        'detector_ray_parallel_error': float(ray_parallel_error),
        'backprojected_pixel_endpoint_error': float(np.max(abs(pixel_on_ewald(selected_d[[0, -1]])-selected_g[[0, -1]]))),
        'pixel_acceptance_ewald_residual': float(np.max(abs(np.linalg.norm(acceptance_patch-EC, axis=1)-K))),
        'intersection_circle_center': cut_center.tolist(),
        'intersection_circle_radius': float(R),
        'circle_center_equidistance_residual': float(np.max(abs(np.linalg.norm(full_c-cut_center, axis=1)-R))),
        'drawn_circle_radii_residual': float(np.max(abs(np.linalg.norm(cut_radius_tips-cut_center, axis=1)-R))),
        'circle_center_plane_residual': float(abs(KI@cut_center+G**2/2)),
        'detector_direction_guide': 'Exact directions, translated to E and scaled by 3.4 for drawing. Physical exit rays start at the sample.',
        'alpha_coordinate_and_density': 'Absolute polar angle alpha_G from the substrate normal in radians; I(alpha_G) is intensity per polar angle in relative units rad^-1. Symbolic axis ticks.',
        'selected_circle_measure': 'Relative weight I_hkl*A(alpha_G)/(k^2*G) dgamma, with I_hkl=1 and an implicit common scale. The conversion to outgoing solid angle contributes k^-2.',
        'intensity_factor_relative_to_prior_figure': 1/(K*K),
        'text_outside_canvas': outside,
    }
    for key, value in report.items():
        if key.endswith('residual') or key.endswith('error') or key.endswith('error_rad'):
            assert value < 1e-11, (key, value)
    assert report['selected_interval_inside_pixel']
    for ext in ['pdf', 'svg', 'png']:
        fig.savefig(OUT/f'Bragg_Arc_Pixel_Integration.{ext}', dpi=220, facecolor='white')
    ASSET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(OUT/'Bragg_Arc_Pixel_Integration.pdf', ASSET)
    np.savez_compressed(OUT/'drawn_arrays.npz', alpha=plot_a, line_density=plot_i,
                        selected_alpha=selected_a, selected_Gprime=selected_g,
                        selected_detector=selected_d, circle=full_c, arcs=arcs,
                        pixel_edges=pixel_edges, acceptance_patch=acceptance_patch,
                        detector_guide_endpoints=detector_endpoints, kf_bounds=kf_bounds,
                        bragg_origin=np.zeros(3), cut_center=cut_center, cut_radius_tips=cut_radius_tips,
                        sampled_alpha=samples_a, sampled_beta=samples_b,
                        camera=CAMERA, incident_ki=KI, pixel=PIXEL,
                        surface_alpha=surface_alpha, surface_density=surface_density,
                        **display_arrays)
    report['renderer_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    report['orientation_law_sha256'] = hashlib.sha256(LAW.read_bytes()).hexdigest()
    report['pdf_sha256'] = hashlib.sha256(ASSET.read_bytes()).hexdigest()
    (OUT/'geometry_verification.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    plt.close(fig)
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
