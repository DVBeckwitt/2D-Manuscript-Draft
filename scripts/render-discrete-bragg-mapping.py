"""Exact discrete Bragg spheres with a directional mosaic distribution.

Schematic hexagonal geometry, equal reflection weights, straight exit rays.
No radial width, longitudinal profile, disorder or detector smoothing is used.
Each image contains quadrature masses accumulated in finite detector pixels.
"""
from pathlib import Path
import hashlib
import json
import shutil

import numpy as np
from scipy.integrate import quad
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LogNorm
from matplotlib.patches import Circle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/advisor_oct26_revision_20261027/figures/figure10'
ASSET = ROOT / 'figures/geometry/ewald_bragg_to_detector_mapping.pdf'
DEG = np.pi/180
K, INC, SIGMA = 3.4, 20*DEG, 3*DEG
E = np.array([0., np.cos(INC), -np.sin(INC)])
U = np.array([1., 0., 0.])
V = np.cross(U, E)
KI = K*E
REFLECTIONS = np.array([[1., z] for z in [1., 1.5, 2.]]
                       + [[np.sqrt(3), z] for z in [1., 1.5, 2.]]
                       + [[0., 1.5], [0., 3.]])  # (003), (006)
N = 524288
NCOL, NROW = 240, 316
PITCH = 1.8/NCOL
TOP = NROW*PITCH  # Direct beam lies on the lower edge at row 316, below both axial arcs.
# Physical right-handed rotation about the positive detector-column axis U.
DETECTOR_TILTS_DEG = np.array([0., -5.])
# detector() uses the opposite sign in its vertical-basis parameterization.
TILTS = -DETECTOR_TILTS_DEG*DEG
# Right-handed left-right rotation about the upward detector axis after pitch.
YAW_DEG = np.array([0., 15.])
YAWS = YAW_DEG*DEG
def normal_shape(alpha):
    """Pi-periodic Gaussian; omitted images underflow at this fixed 3-degree width."""
    alpha = np.asarray(alpha)
    return sum(np.exp(-.5*((alpha+m*np.pi)/SIGMA)**2) for m in range(-3, 4))


Z = 2*np.pi*quad(lambda a: normal_shape(a)*np.sin(a),
                   0, np.pi, epsabs=1e-13, epsrel=1e-13)[0]
NODE, WEIGHT = np.polynomial.legendre.leggauss(192)
XI, CW = (NODE+1)*np.pi/2, WEIGHT/2
plt.rcParams.update({'font.family':'DejaVu Sans', 'font.size':8,
    'mathtext.fontset':'dejavusans', 'pdf.fonttype':42, 'svg.fonttype':'none',
    'axes.linewidth':.6, 'xtick.major.size':2.5, 'ytick.major.size':2.5})


def density(theta, theta0):
    """Bragg direction probability per solid angle after uniform basal rotation."""
    theta = np.asarray(theta)
    c = np.cos(theta)[..., None]*np.cos(theta0)
    c = c + np.sin(theta)[..., None]*np.sin(theta0)*np.cos(XI)
    a = np.arccos(np.clip(c, -1, 1))
    return (normal_shape(a)/Z) @ CW


def curve(gr, gz, gamma):
    g = np.hypot(gr, gz)
    r = g*np.sqrt(1-(g/(2*K))**2)
    return -g*g/(2*K)*E + r*(np.cos(gamma)[:, None]*U + np.sin(gamma)[:, None]*V)


def detector_frame(tilt, yaw):
    vertical = np.cos(tilt)*V + np.sin(tilt)*E
    pitched_normal = np.cos(tilt)*E - np.sin(tilt)*V
    column = np.cos(yaw)*U + np.sin(yaw)*pitched_normal
    normal = np.cos(yaw)*pitched_normal - np.sin(yaw)*U
    return column, vertical, normal


def detector(d, tilt, yaw):
    column, vertical, normal = detector_frame(tilt, yaw)
    denom = d @ normal
    t = (E@normal)/np.where(abs(denom)>1e-14, denom, np.nan)
    points = t[:, None]*d
    delta = points-E
    col = (delta@column + .9)/PITCH
    row = (TOP-delta@vertical)/PITCH
    valid = (denom>0) & (d[:, 2]>0) & (col>=0) & (col<NCOL) & (row>=0) & (row<NROW)
    return col, row, valid, points


def accumulate(d, mass, tilt, yaw):
    col, row, valid, _ = detector(d, tilt, yaw)
    return np.histogram2d(row[valid], col[valid], bins=[NROW, NCOL],
        range=[[0, NROW], [0, NCOL]], weights=mass[valid])[0]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    gamma = np.arange(N)*2*np.pi/N
    qs, intensities, normalizations, hemisphere_masses, symmetry_errors = [], [], [], [], []
    reflection_maps, accepted_fractions = [], []
    maps = np.zeros((2, NROW, NCOL))
    coarse_maps = np.zeros_like(maps)
    for gr, gz in REFLECTIONS:
        g = np.hypot(gr, gz)
        q = curve(gr, gz, gamma)
        theta0 = np.arctan2(gr, gz)
        theta = np.arccos(np.clip(q[:, 2]/g, -1, 1))
        a = np.concatenate([density(t, theta0) for t in np.array_split(theta, 32)])
        # Coarea gives A/G dgamma for the unsquared Ewald mismatch.
        # Conversion to outgoing solid angle supplies K^-2. Relative units, I_hkl=1.
        intensity = a/(K*K*g)
        mass = intensity*2*np.pi/N
        d = (KI+q)/K
        own_maps, fractions = [], []
        for j, (tilt, yaw) in enumerate(zip(TILTS, YAWS)):
            own = accumulate(d, mass, tilt, yaw)
            maps[j] += own
            own_maps.append(own)
            normal = detector_frame(tilt, yaw)[2]
            eligible = (d@normal>0) & (d[:, 2]>0)
            fractions.append(float(own.sum()/mass[eligible].sum()))
            coarse_maps[j] += accumulate(d[::2], 2*mass[::2], tilt, yaw)
        reflection_maps.append(own_maps)
        accepted_fractions.append(fractions)
        qs.append(q)
        intensities.append(intensity)
        norm = 2*np.pi*quad(lambda th: float(density(th, theta0))*np.sin(th),
            0, np.pi, epsabs=1e-10, epsrel=1e-10)[0]
        normalizations.append(norm)
        hemisphere_masses.append(2*np.pi*quad(
            lambda th: float(density(th, theta0))*np.sin(th),
            0, np.pi/2, epsabs=1e-10, epsrel=1e-10)[0])
        angles = np.linspace(0., np.pi, 301)
        symmetry_errors.append(float(np.max(abs(
            density(angles, theta0)-density(np.pi-angles, theta0)))))
    qs = np.array(qs)
    intensities = np.array(intensities)
    reflection_maps = np.array(reflection_maps)
    accepted_fractions = np.array(accepted_fractions)
    magnitudes = np.linalg.norm(REFLECTIONS, axis=1)
    gerr = float(np.max(abs(np.linalg.norm(qs, axis=-1)-magnitudes[:, None])))
    eerr = float(np.max(abs(np.linalg.norm(qs+KI, axis=-1)-K)))
    # A corresponds to an exact zero-tilt crossing of the (r=1, ell=3) ring.
    gr, gz = 1., 1.5
    qy = (-(gr*gr+gz*gz)/2-KI[2]*gz)/KI[1]
    markq = np.array([np.sqrt(gr*gr-qy*qy), qy, gz])
    markd = (KI+markq)/K
    marks = []
    roundtrip = []
    for tilt, yaw in zip(TILTS, YAWS):
        col, row, valid, p = detector(markd[None, :], tilt, yaw)
        assert valid[0]
        marks.append([float(col[0]), float(row[0])])
        recovered = p[0]/np.linalg.norm(p[0])
        roundtrip.append(float(np.linalg.norm(recovered-markd)))
    assert gerr<1e-12 and eerr<1e-12
    assert max(abs(np.array(normalizations)-1))<1e-10
    assert max(abs(np.array(hemisphere_masses)-.5))<1e-10
    assert max(symmetry_errors)<1e-10
    convergence = abs(coarse_maps.sum(axis=(1, 2))-maps.sum(axis=(1, 2)))/maps.sum(axis=(1, 2))
    assert np.max(convergence)<4e-6, f'Detector total convergence: {convergence.tolist()}'
    assert max(roundtrip)<1e-12
    assert np.all(accepted_fractions[-2]>.99), 'Both detectors must collect the (003) arc.'
    assert np.all(accepted_fractions[-1]>.99), 'Both detectors must collect the (006) arc.'


    # Rebin only for display. Native finite-pixel masses remain saved separately.
    binned_maps = maps.reshape(2, NROW//2, 2, NCOL//2, 2).sum(axis=(2, 4))
    assert np.allclose(binned_maps.sum(axis=(1, 2)), maps.sum(axis=(1, 2)), rtol=1e-14)
    beam_centers = []
    for tilt, yaw in zip(TILTS, YAWS):
        bc, br, _, _ = detector(E[None, :], tilt, yaw)
        beam_centers.append([float(bc[0]), float(br[0])])
    assert np.max(abs(np.array(beam_centers)-[NCOL/2, NROW])) < 1e-10

    fig = plt.figure(figsize=(7.2, 3.2), facecolor='white')
    for x, title in [(.015, '(a)  Ewald sphere'), (.356, '(b)  Reference detector'),
                     (.692, '(c)  Tilted detector')]:
        fig.text(x, .96, title, fontsize=9, va='top')
    fig.text(.72, .88, r'$-5^\circ$, then $15^\circ$', fontsize=6.5, va='bottom')
    sphere = fig.add_axes([.016, .23, .30, .64])
    sphere.set(xlim=(-1.05, 1.05), ylim=(-1.05, 1.05), aspect='equal')
    sphere.axis('off')
    sphere.add_patch(Circle((0, 0), 1, fc='#090716', ec='#707079', lw=.6))
    eye = E+.35*V
    eye /= np.linalg.norm(eye)
    up = np.cross(U, eye)
    camera = np.array([U, up])
    t = np.linspace(0, 2*np.pi, 721)
    for a, b in [(U, E), (V, E), (U, V)]:
        line = np.cos(t)[:, None]*a+np.sin(t)[:, None]*b
        pr = line@camera.T
        pr[line@eye<0] = np.nan
        sphere.plot(pr[:, 0], pr[:, 1], color='#46414e', lw=.5)
    sphere_norm = LogNorm(vmin=intensities.max()*1e-3, vmax=intensities.max())
    for q, weight in zip(qs, intensities):
        display_stride = N//2048
        d = (KI+q[::display_stride])/K
        w = weight[::display_stride]
        pr = d@camera.T
        segments = np.stack([pr[:-1], pr[1:]], axis=1)
        keep = (d[:-1]@eye>0) & (d[1:]@eye>0) & (d[:-1, 2]>0)
        keep &= (w[:-1]>intensities.max()*1e-3)
        lc = LineCollection(segments[keep], cmap='inferno', norm=sphere_norm,
                            linewidths=1.65, capstyle='round')
        lc.set_array(w[:-1][keep])
        sphere.add_collection(lc)
    m = markd@camera.T
    sphere.plot(*m, 'o', ms=3.6, mfc='none', mec='#d8e0e5', mew=.65)
    sphere.annotate('A', m, xytext=(.78, -1.12), color='#46545e', fontsize=7,
        ha='center', annotation_clip=False,
        arrowprops={'arrowstyle':'-', 'color':'#8e969e', 'lw':.45, 'shrinkB':4})
    for idx, label, labelpos in [(-2, '(003)', (-.62, -1.12)),
                                 (-1, '(006)', (.48, 1.10))]:
        peak = int(np.argmax(intensities[idx]))
        pr = ((KI+qs[idx, peak])/K)@camera.T
        sphere.annotate(label, pr, xytext=labelpos, ha='center', color='#46545e',
            fontsize=7, annotation_clip=False,
            arrowprops={'arrowstyle':'-', 'color':'#8e969e', 'lw':.45, 'shrinkB':3})

    display = binned_maps/binned_maps.max()
    norm = LogNorm(vmin=1e-4, vmax=1)
    cmap = plt.get_cmap('inferno').copy()
    cmap.set_bad('#090716')
    for j, x in enumerate([.36, .695]):
        ax = fig.add_axes([x, .27, .287, .60])
        im = ax.imshow(np.ma.masked_less(display[j], 1e-4), cmap=cmap, norm=norm,
            origin='upper', extent=[0, NCOL, NROW, 0], interpolation='none', aspect='equal')
        ax.set_xticks([0, NCOL//2, NCOL])
        ax.set_yticks([0, NROW//2, NROW])
        ax.set_xlabel('Detector column (px)', labelpad=2)
        if j == 0:
            ax.set_ylabel('Row (px)', labelpad=2)
        ax.tick_params(labelsize=7)
        ax.plot(*marks[j], 'o', ms=3.6, mfc='none', mec='#d8e0e5', mew=.65)
        ax.annotate('A', marks[j], xytext=(204, 279), color='#bdc7d1', fontsize=7,
            ha='center', arrowprops={'arrowstyle':'-', 'color':'#89939f', 'lw':.45, 'shrinkB':4})
        for idx, label, labelpos in [(-2, '(003)', (35, 278)), (-1, '(006)', (191, 94))]:
            if j == 1 and idx == -2:
                labelpos = (122, 285)
            if reflection_maps[idx, j].max() == 0:
                ax.text(NCOL/2, 17, label+' outside view', ha='center',
                    color='#bdc7d1', fontsize=7)
                continue
            row, col = np.unravel_index(np.argmax(reflection_maps[idx, j]), (NROW, NCOL))
            ax.annotate(label, (col+.5, row+.5), xytext=labelpos, ha='center',
                color='#bdc7d1', fontsize=7,
                arrowprops={'arrowstyle':'-', 'color':'#89939f', 'lw':.45, 'shrinkB':4})
        ax.plot(*beam_centers[j], 'o', ms=3.5, mfc='none', mec='#bbc5cf', mew=.65, clip_on=False)
        ax.annotate('beam center', beam_centers[j], xytext=(130, 304), color='#bdc7d1',
            fontsize=6, ha='left', arrowprops={'arrowstyle':'-', 'color':'#89939f', 'lw':.4, 'shrinkB':3})
    cbax = fig.add_axes([.458, .11, .42, .026])
    cb = fig.colorbar(im, cax=cbax, orientation='horizontal', ticks=[.0001, .001, .01, .1, 1])
    cb.ax.minorticks_off()
    cb.ax.tick_params(labelsize=7, length=2)
    cb.set_label('Relative intensity', fontsize=8, labelpad=1)
    for ext in ['pdf', 'svg', 'png']:
        fig.savefig(OUT/f'Discrete_Bragg_Detector_Mapping.{ext}', dpi=300)
    shutil.copyfile(OUT/'Discrete_Bragg_Detector_Mapping.pdf', ASSET)
    np.savez_compressed(OUT/'drawn_arrays.npz', gamma=gamma, Gprime=qs,
        line_intensity=intensities, maps=maps, coarse_maps=coarse_maps,
        ki=KI, e=E, u=U, v=V, reflections=REFLECTIONS, tilts=TILTS, yaws=YAWS,
        detector_frames=np.array([detector_frame(t, y) for t, y in zip(TILTS, YAWS)]),
        selected_Gprime=markq, selected_exit_direction=markd,
        selected_pixels=np.array(marks), sphere_camera=camera,
        reflection_maps=reflection_maps, accepted_fractions=accepted_fractions,
        pixel_pitch=PITCH, detector_vertical_top=TOP,
        display_block_sums=binned_maps, beam_centers=np.array(beam_centers))
    checks = {'scope':'Schematic discrete Bragg reflections and mosaicity only',
        'parameters':{'K':K, 'incidence_deg':20, 'normal_sigma_deg':3,
            'basal_reciprocal_unit':1, 'normal_reciprocal_unit':.5,
            'non_specular_r':[1, 3], 'non_specular_ell':[2, 3, 4],
            'axial_hkl':[[0, 0, 3], [0, 0, 6]], 'reflection_intensities':1,
            'common_scale':1,
            'detector_distance':1, 'pixel_pitch':PITCH, 'pixels':[NCOL, NROW],
            'detector_vertical_range':[TOP-NROW*PITCH, TOP],
            'detector_tilt_deg':DETECTOR_TILTS_DEG.tolist(), 'detector_inplane_tilt_deg':YAW_DEG.tolist(), 'projection_parameter_deg':(TILTS/DEG).tolist(), 'display_bin_shape':[2, 2], 'display_log_min':1e-4, 'exit_refraction':0,
            'samples_per_circle':N, 'mosaic_cone_quadrature_nodes':192,
            'normal_profile_period_rad':float(np.pi), 'antipodal':True,
            'normal_image_indices':[-3, 3]},
        'selected_circle_measure':'Relative weight I_hkl*A(alpha_G)/(k^2*G) dgamma, with I_hkl=1 and an implicit common scale. The k^-2 factor is common to this monochromatic illustration.',
        'intensity_factor_relative_to_prior_figure':1/(K*K),
        'bragg_radius_max_error':gerr, 'ewald_radius_max_error':eerr,
        'orientation_normalizations':normalizations,
        'upper_hemisphere_masses':hemisphere_masses,
        'antipodal_symmetry_errors':symmetry_errors,
        'relative_total_intensity_changes_on_doubling':convergence.tolist(),
        'selected_pixel_coordinates':marks, 'ray_roundtrip_errors':roundtrip,
        'beam_center_pixels':beam_centers,
        'forward_exit_intensity_capture_fractions':accepted_fractions.tolist(),
        'total_pixel_intensities':maps.sum(axis=(1, 2)).tolist(),
        'coarse_total_pixel_intensities':coarse_maps.sum(axis=(1, 2)).tolist(),
        'renderer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'asset_sha256':hashlib.sha256(ASSET.read_bytes()).hexdigest()}
    (OUT/'verification.json').write_text(json.dumps(checks, indent=2)+'\n')
    print(json.dumps(checks, indent=2))


if __name__ == '__main__':
    main()
