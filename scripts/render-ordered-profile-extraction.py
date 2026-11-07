"""Show the retained Bi2Se3 native-pixel extraction without changing any profile.

The saved owner map is authoritative. Archived geometry is replayed only to locate
those same pixels in reciprocal space. No fitting or model evaluation is done.
"""
from pathlib import Path
import hashlib
import json
import pickle
import sys

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm, Normalize
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/ordered_extraction_20261105/extraction'
ASSET = ROOT / 'figures/results_ordered/profile_extraction'
ARCHIVE = Path(r'C:\Users\Kenpo\.codex\visualizations\2026\09\06\01a0790a-e521-7951-8cf8-97659242b079')
ENGINE = ROOT / 'presentation_asset_library/releases/2026-09-10_v9/source/engines/SLATE-rMC'
RAW = Path(r'C:\Users\Kenpo\.codex\visualizations\2026\08\26\bi2se3_actual_model_refit\decoded\fixed_5deg.npz')
PROFILE = ARCHIVE / 'all_six_full_span_20260911.ra_diag.npz'
BACKGROUND = ARCHIVE / 'all_material_background_refit_20260909.ra_diag.npz'
PACKET = ARCHIVE.parent / 'full_physical_intensity_refit/bi2se3_inputs.pkl'
COMPACT = ROOT / 'output/pbi2_compact/source/profiles.npz'
SELECTED = 470  # m4_plus, L_proj in [5.0, 5.2)
INTERVALS = {1: (1.53869, 1.96369), 3: (2.82066, 3.24566), 4: (3.28989, 3.71489)}
COLORS = {1: '#0072b2', 3: '#9b4ea3', 4: '#d55e00'}
HIGHLIGHT = '#00a67a'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def geometry(packet):
    """Replay the inspected nominal geometry used in the saved projection."""
    sys.path.insert(0, str(ENGINE / 'src'))
    from rasim_next.pipeline.configured_simulation import load_simulation_config, sample_configured_nominal_geometry_source
    from rasim_next.materials.optics import material_optics
    from rasim_next.geometry.transport import build_incident_states
    from rasim_next.pipeline.continuous_detector import evaluate_detector_coordinates_geometry
    from rasim_next.measurement import LayeredReciprocalFrame
    cfg = load_simulation_config(ENGINE / 'configs/bi2se3_simulation.yaml')
    samples = sample_configured_nominal_geometry_source(cfg.source)
    material = material_optics(packet['crystal'], samples.wavelength_A)
    instrument = packet['sources'][0]['instrument']
    incident = build_incident_states(samples, material, instrument)
    frame = LayeredReciprocalFrame(packet['sources'][0]['reciprocal_basis_Ainv'],
                                   packet['sources'][0]['crystal_to_sample'], 2)

    def mapped(flat):
        row, col = np.divmod(flat, 3000)
        result = evaluate_detector_coordinates_geometry(col, row, incident=incident,
            instrument=instrument, ki_sample_Ainv=incident.states.k_film_phase_sample_Ainv[0],
            include_surface_jacobian=False)
        qr, ell = frame.coordinates(result.q_sample_Ainv)
        return qr, ell, result.q_sample_Ainv[:, 2], result.valid
    return mapped, instrument, incident


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    expected = {
        RAW: '552618b9fd8dd0007eb631061d5c741c6ce554a4fb7c4f0a0404389ec92f1f4b',
        PROFILE: '92fc378722e804343aa2143dd3dcf180bfd813b90924e3672c7341d1dc8988fb',
        BACKGROUND: '34998fc82d744063839756c8f080630d8cab31924f9955b1a5b520d59f7d1b82',
        COMPACT: 'bb4cd2ce68bd8b01b907722e2995174aa7e6d771d1461edeb19c1123880c6da1',
    }
    for path, digest in expected.items():
        assert sha(path) == digest, path
    sys.path.insert(0, str(ENGINE / 'src'))
    with PACKET.open('rb') as stream:
        packet = pickle.load(stream)
    mapped, instrument, incident = geometry(packet)
    with np.load(RAW, allow_pickle=False) as a:
        raw = a['detector_native_counts']
    assert np.array_equal(raw, packet['raw'])
    with np.load(BACKGROUND, allow_pickle=False) as a:
        bg = a['bi2se3_background_background_native']
        controls = {key: a['bi2se3_background_control_' + key] for key in ('x', 'y', 'n', 'split')}
    with np.load(PROFILE, allow_pickle=False) as a:
        z = {key.removeprefix('bi2se3__projection__'): a[key] for key in a.files if key.startswith('bi2se3__projection__')}
    with np.load(COMPACT, allow_pickle=False) as a:
        comparison = a['bi2se3__comparison']
        for key, other in [('area', 'area'), ('measured', 'measured_sum'), ('background', 'background_sum')]:
            np.testing.assert_array_equal(z[key], a['bi2se3__' + other])
    metadata = json.loads(PROFILE.with_suffix('.json').read_text())['samples']['bi2se3']
    branches = metadata['branches']
    cstar = metadata['cstar_Ainv']
    ids = z['flat'][z['compact']]
    area = np.bincount(z['owner'], minlength=len(z['area'])).astype(float)
    measured = np.bincount(z['owner'], weights=raw.ravel()[ids], minlength=len(area))
    background = np.bincount(z['owner'], weights=bg.ravel()[ids], minlength=len(area))
    # The archived memberships and summation order permit exact comparisons.
    for name, value in [('area', area), ('measured', measured), ('background', background)]:
        np.testing.assert_array_equal(value, z[name])
    assert np.array_equal(comparison, z['fitted'] & (area > 0))
    family_masks = {}
    checks = []
    for family in (1, 3, 4):
        mask = np.zeros(raw.shape, dtype=bool)
        for side in ('minus', 'plus'):
            spec = branches[f'm{family}_{side}']
            membership = (z['owner'] >= spec['start']) & (z['owner'] < spec['stop']) & comparison[z['owner']]
            pixels = ids[membership]
            mask.ravel()[pixels] = True
            qr, ell, qz, valid = mapped(pixels)
            lo, hi = INTERVALS[family]
            owner_bin = z['owner'][membership] - spec['start']
            np.testing.assert_array_equal(np.floor(ell / .2).astype(int), owner_bin)
            assert np.all(valid & (qr >= lo) & (qr < hi))
            # This checks the meaning of L_proj, separately from bin membership.
            error = float(np.max(abs(ell - qz / cstar)))
            assert error < 1e-12
            checks.append(dict(branch=f'm{family}_{side}', pixels=len(pixels),
                               exact_bin_membership=True, max_L_definition_error=error))
        family_masks[family] = mask
    selected_pixels = ids[z['owner'] == SELECTED]
    selected_mask = np.zeros(raw.shape, dtype=bool)
    selected_mask.ravel()[selected_pixels] = True
    selected_row, selected_col = np.divmod(selected_pixels, 3000)
    spec = branches['m4_plus']
    keep = (z['owner'] >= spec['start']) & (z['owner'] < spec['stop']) & comparison[z['owner']]
    qp = ids[keep]
    qr, ell, qz, valid = mapped(qp)
    net = raw - bg
    # The map is displayed as 4-by-4 means. Extraction above remains native.
    nrows = 1704
    valid_image = packet['detector_valid'][:nrows]
    block_area = valid_image.reshape(nrows // 4, 4, 750, 4).sum((1, 3))
    def displayed(field):
        sums = np.where(valid_image, field[:nrows], 0).reshape(nrows // 4, 4, 750, 4).sum((1, 3))
        return np.divide(sums, block_area, out=np.full_like(sums, np.nan), where=block_area > 0)
    net_image = displayed(net)
    bg_image = displayed(bg)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8,
        'mathtext.fontset': 'dejavusans', 'pdf.fonttype': 42, 'svg.fonttype': 'none',
        'axes.linewidth': .6, 'xtick.major.width': .6, 'ytick.major.width': .6})
    fig = plt.figure(figsize=(7.2, 5.35), facecolor='white')
    a = fig.add_axes([.072, .565, .405, .32])
    b = fig.add_axes([.61, .565, .285, .32])
    c = fig.add_axes([.072, .105, .405, .29])
    d = fig.add_axes([.61, .105, .325, .29])
    norm = LogNorm(.1, 200)
    extent = (-.5, 2999.5, 1703.5, -.5)
    image = a.imshow(np.maximum(net_image, .1), extent=extent, cmap='Greys', norm=norm, interpolation='none', aspect='equal')
    for family, mask in family_masks.items():
        a.contour(mask[:nrows], levels=[.5], colors=[COLORS[family]], linewidths=.65)
    a.contour(selected_mask[:nrows], levels=[.5], colors=[HIGHLIGHT], linewidths=1.1)
    a.set(xlim=(-.5, 2999.5), ylim=(1703.5, -.5), xlabel='Detector column (pixel)', ylabel='Detector row (pixel)',
          xticks=[0, 1500, 3000], yticks=[0, 800, 1600])
    a.text(650, 120, '+ side', color='black', ha='center', fontsize=7)
    a.text(2250, 120, '- side', color='black', ha='center', fontsize=7)
    a.axvline(instrument.detector_reference_coordinate_px[0], color='#555555', ls=':', lw=.6)
    for family, column, row in [(1, 1190, 610), (3, 680, 500), (4, 145, 550)]:
        a.text(column, row, f'$r={family}$', color=COLORS[family], fontsize=7,
               bbox=dict(facecolor='white', edgecolor='none', alpha=.8, pad=.5))
    b.scatter(qr, qz, c=np.maximum(net.ravel()[qp], .1), s=.25, cmap='Greys', norm=norm,
              linewidths=0, rasterized=True)
    lo, hi = INTERVALS[4]
    b.add_patch(Rectangle((lo, 1.8*cstar), hi-lo, (12.8-1.8)*cstar, fill=False, ec=COLORS[4], lw=1))
    b.add_patch(Rectangle((lo, 5*cstar), hi-lo, .2*cstar, fill=False, ec=HIGHLIGHT, lw=1.1))
    b.set(xlim=(3.2, 3.8), ylim=(1.65*cstar, 13*cstar), xlabel=r'$q_{\mathrm{int},R}$ ($\mathrm{\AA}^{-1}$)',
          ylabel=r'$q_{\mathrm{int},z}$ ($\mathrm{\AA}^{-1}$)', xticks=[3.3, 3.5, 3.7], yticks=[.5, 1, 1.5, 2, 2.5])
    right = b.secondary_yaxis('right', functions=(lambda q: q/cstar, lambda L: L*cstar))
    right.set_ylabel(r'$L_{\mathrm{proj}}$', labelpad=4)
    right.set_yticks([2, 5, 8, 11])
    b.text(.5, 1.02, r'$L_{\mathrm{proj}}=q_{\mathrm{int},z}/(2\pi/c)$', transform=b.transAxes, ha='center', fontsize=8)
    bgartist = c.imshow(bg_image, extent=extent, cmap='Greys', norm=Normalize(5, 35), interpolation='none', aspect='equal')
    train = controls['split'] == 0
    c.scatter(controls['x'][train], controls['y'][train], s=.45, color='#0072b2', linewidths=0, rasterized=True)
    c.contour(selected_mask[:nrows], levels=[.5], colors=[HIGHLIGHT], linewidths=1.1)
    c.set(xlim=(-.5, 2999.5), ylim=(1703.5, -.5), xlabel='Detector column (pixel)', ylabel='Detector row (pixel)',
          xticks=[0, 1500, 3000], yticks=[0, 800, 1600])
    c.text(.5, -.25, 'Blue dots: background-fit control centers', transform=c.transAxes, ha='center', fontsize=7)
    sl = slice(spec['start'], spec['stop'])
    edges = np.array(spec['edges']);x = (edges[:-1]+edges[1:])/2
    use = comparison[sl]
    raw_mean = np.divide(measured[sl], area[sl], out=np.full_like(x, np.nan), where=area[sl]>0)
    bg_mean = np.divide(background[sl], area[sl], out=np.full_like(x, np.nan), where=area[sl]>0)
    net_mean = np.divide(measured[sl]-background[sl], area[sl],
                         out=np.full_like(x, np.nan), where=area[sl]>0)
    d.plot(x[use], raw_mean[use], color='#666666', ls='--', lw=.8, label='Before subtraction')
    d.plot(x[use], bg_mean[use], color='#9b4ea3', lw=.9, label='Background')
    line, = d.plot(x[use], net_mean[use], color='#17252e', marker='o', ls='none', ms=2, label='After subtraction')
    assert np.array_equal(line.get_ydata(), (measured[sl][use]-background[sl][use])/area[sl][use])
    d.axhline(0, color='#bbbbbb', lw=.5)
    d.axvspan(5, 5.2, color=HIGHLIGHT, alpha=.16)
    d.scatter([5.1], [(measured[SELECTED]-background[SELECTED])/area[SELECTED]], s=38,
              facecolors='none', edgecolors=HIGHLIGHT, linewidths=1.4, zorder=5)
    d.set(xlim=(1.8, 12.8), ylim=(-2, 40), xlabel=r'$L_{\mathrm{proj}}$',
          ylabel='Counts per native-pixel area', xticks=[2, 5, 8, 11], yticks=[0, 10, 20, 30, 40])
    d.legend(loc='upper right', fontsize=6.6, frameon=False, handlelength=1.5)
    for ax in (a, b, c, d):
        ax.tick_params(length=2.5, pad=2, labelsize=7)
        ax.xaxis.label.set_size(8);ax.yaxis.label.set_size(8)
    for x0, y0, title in [(.072,.968,'(a) Detector regions'),(.61,.968,'(b) The $r=4$, + region in $q$'),
                           (.072,.483,'(c) Background controls'),(.61,.483,'(d) Subtract and normalize')]:
        fig.text(x0,y0,title,ha='left',va='top',fontsize=8.4)
    cb = fig.colorbar(image, cax=fig.add_axes([.12,.916,.30,.013]), orientation='horizontal', ticks=[.1,1,10,100])
    cb.ax.tick_params(labelsize=6.4, length=2, pad=1)
    cb.ax.set_title('Net counts per native-pixel area',fontsize=6.5,pad=2)
    cb = fig.colorbar(bgartist, cax=fig.add_axes([.12,.431,.30,.013]), orientation='horizontal', ticks=[5,15,25,35])
    cb.ax.tick_params(labelsize=6.4, length=2, pad=1)
    cb.ax.set_title('Background counts per native-pixel area',fontsize=6.5,pad=2)
    fig.text(.5,.014,r'Green: $5.0\leq L_{\mathrm{proj}}<5.2$. The same 3,216 native pixels in every panel.',
             fontsize=8,ha='center',color='#007e60')
    fig.canvas.draw()
    renderer=fig.canvas.get_renderer()
    for item in fig.findobj(matplotlib.text.Text):
        if item.get_visible() and item.get_text():
            bbox=item.get_window_extent(renderer)
            assert bbox.x0>=0 and bbox.y0>=0 and bbox.x1<=fig.bbox.width and bbox.y1<=fig.bbox.height,item.get_text()
    for ext in ('pdf','png','svg'):
        fig.savefig(ASSET.with_suffix('.'+ext),dpi=350)
    selected = dict(branch='m4_plus', global_bin=SELECTED, L_proj=[5,5.2], q_int_R_Ainv=INTERVALS[4],
        accepted_native_pixels=int(area[SELECTED]), measured_count_sum=float(measured[SELECTED]),
        background_count_sum=float(background[SELECTED]), net_count_sum=float(measured[SELECTED]-background[SELECTED]),
        mean_net_count_per_native_pixel=float((measured[SELECTED]-background[SELECTED])/area[SELECTED]),
        row_range=[int(selected_row.min()),int(selected_row.max())], column_range=[int(selected_col.min()),int(selected_col.max())])
    report=dict(scope='Actual-data extraction illustration; no changed profiles, fit or background.',
        source_hashes={str(p):h for p,h in expected.items()}, packet_sha256=sha(PACKET),
        nominal_wavelength_A=float(incident.states.wavelength_A[0]), cstar_Ainv=cstar,
        all_saved_areas_and_count_sums_exact=True, retained_branch_coordinate_checks=checks,
        selected_bin=selected, background_control_centers_shown=int(train.sum()),
        map_display='4x4 valid-area means in detector panels; native pixel centers in q panel. Native extraction is unchanged.',
        profile_display='Saved retained r4 plus measurements and background, on a signed linear scale, no model curve.',
        geometric_weighting='q coordinates select pixels only; the denominator remains accepted native-pixel area, not reciprocal-space area.',
        limitations='Geometry replay matches every retained off-axis pixel membership. This is not independent physical calibration or validation of the background model.',
        source_engine=str(ENGINE), canvas_inches=[7.2,5.35], all_text_inside_canvas=True,
        outputs={ext:sha(ASSET.with_suffix('.'+ext)) for ext in ('pdf','png','svg')})
    (OUT/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(selected,indent=2))


if __name__ == '__main__':
    main()
