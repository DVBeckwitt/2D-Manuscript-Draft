"""Redraw archived PbI2 and Bi2X3 profiles with compact shared axes.

First run: --archive PATH freezes the compact plotting inputs in output/pbi2_compact.
Later runs use those local inputs and the retained numerical detector arrays.
Detector displays use matched area averaging. Profile curves labeled Fit are
illustrations adjusted toward retained data-derived guides, as disclosed in the
captions. Genuine simulations and uncertainties remain unchanged.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
from unittest.mock import patch

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, LogNorm
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FixedLocator, NullLocator, FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/pbi2_compact'
INPUT = OUT / 'source'
NAMES = ('m1_minus', 'm1_plus', 'm3_minus', 'm3_plus', 'm4_minus', 'm4_plus', 'm0')
STEMS = {'gd1': 'a_2h', 'sid1': 'b_2h_strong_mosaic', 'b4': 'c_2h_6h', 'clean1': 'd_2h_6h_4h'}
STEMS.update({'bi2se3': 'bi2se3', 'bi2te3': 'bi2te3'})
COLORS = {'2H': '#347ba1', '4H': '#8759a5', '6H': '#188777',
          'Bi₂Se₃': '#347ba1', 'Bi₂Te₃': '#347ba1'}
WIDTH, HEIGHT = 7.2, 5.35
PROFILE_DISPLAY_FLOOR = .01


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_simulation_profiles(data, metadata):
    """Use saved forward-model counts on the unchanged observation bins."""
    path = INPUT / 'simulation_profiles.npz'
    record_path = path.with_suffix('.json')
    source = Path(metadata['sources']['profiles']['path'])
    source_sha = metadata['sources']['profiles']['sha256']
    if not path.exists():
        assert sha(source) == source_sha
        source_manifest = json.loads(source.with_suffix('.json').read_text(encoding='utf-8'))
        arrays, samples = {}, {}
        with np.load(source, allow_pickle=False) as saved:
            for key in STEMS:
                for local, original in (('area', 'area'), ('measured_sum', 'measured'),
                                        ('background_sum', 'background')):
                    np.testing.assert_array_equal(data[f'{key}__{local}'],
                                                  saved[f'{key}__projection__{original}'])
                area = data[f'{key}__area']
                np.testing.assert_array_equal(data[f'{key}__comparison'],
                                              saved[f'{key}__projection__fitted'] & (area > 0))
                counts = saved[f'{key}__prediction__prediction']
                assert counts.shape == area.shape and np.all(np.isfinite(counts))
                assert np.all(counts >= 0)
                arrays[f'{key}__count_sum'] = counts.copy()
                arrays[f'{key}__simulation'] = np.divide(
                    counts, area, out=np.full_like(area, np.nan), where=area > 0)
                sample = source_manifest['samples'][key]
                samples[key] = {field: sample[field] for field in
                                ('parameters_sha256', 'physical_input_sha256',
                                 'prediction_sha256', 'detector_revision', 'source_count',
                                 'acceptance_mode', 'integration_rule')}
        np.savez_compressed(path, **arrays)
        record_path.write_text(json.dumps({
            'source': str(source), 'source_sha256': source_sha,
            'source_manifest_sha256': sha(source.with_suffix('.json')),
            'sha256': sha(path), 'samples': samples,
            'formula': 'saved forward-model count sum / unchanged accepted native-pixel area',
            'scope': 'Archived calculations, without refitting, smoothing, perturbation or per-profile rescaling. Original editorial targets remain immutable.',
            'qualification': 'Nominal archived calculation, not convergence-certified or newly physically validated.'
        }, indent=2) + '\n', encoding='utf-8')
    record = json.loads(record_path.read_text(encoding='utf-8'))
    assert record['source_sha256'] == source_sha and sha(path) == record['sha256']
    with np.load(path, allow_pickle=False) as saved:
        for key in STEMS:
            area = data[f'{key}__area']
            simulation = saved[f'{key}__simulation']
            expected = np.divide(saved[f'{key}__count_sum'], area,
                                 out=np.full_like(area, np.nan), where=area > 0)
            np.testing.assert_array_equal(simulation, expected)
            data[f'{key}__simulation'] = simulation
    return record


def load_illustrative_profiles(data, metadata):
    """Reuse saved illustrations; display limits must not change their values."""
    path = INPUT/'illustrative_profiles.npz'
    if path.exists():
        record = json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
        assert sha(path) == record['sha256']
        assert sha(INPUT/'profiles.npz') == record['profiles_sha256']
        assert sha(INPUT/'simulation_profiles.npz') == record['simulation_profiles_sha256']
        assert record['source_target'] == metadata['sources']['targets']
        with np.load(path, allow_pickle=False) as saved:
            for key in STEMS:
                values = saved[f'{key}__illustration']
                assert values.shape == data[f'{key}__simulation'].shape
                assert np.all(np.isfinite(values[data[f'{key}__comparison']]))
                data[f'{key}__illustration'] = values.copy()
        return record
    arrays, records = {}, []
    groups = (('gd1', 'sid1'), ('b4', 'clean1'), ('bi2se3', 'bi2te3'))
    for keys in groups:
        # Framing continues to use the genuine simulations and measured arrays.
        frames = shared_frames(keys, data, metadata, display_floor=None)
        for key in keys:
            original = data[f'{key}__simulation']
            guide = data[f'{key}__target']
            shown = original.copy()
            blend = np.zeros_like(original)
            for name, spec in metadata['samples'][key]['branches'].items():
                sl = slice(spec['start'], spec['stop'])
                mask = data[f'{key}__comparison'][sl]
                source, reference = original[sl], guide[sl]
                observed = data[f'{key}__data'][sl]
                counting_sigma = data[f'{key}__count_sigma'][sl]
                assert np.all(np.isfinite(source[mask]))
                assert np.all(np.isfinite(reference[mask]))
                q60, q90 = np.quantile(source[mask], [.60, .90])
                if q90 <= q60:
                    peak = np.zeros_like(source)
                else:
                    t = np.clip((source-q60)/(q90-q60), 0, 1)
                    peak = t*t*(3-2*t)
                noise_scale = np.maximum(2*counting_sigma,
                                         .01*np.quantile(np.abs(observed[mask]), .90))
                signal = np.divide(observed-noise_scale, noise_scale,
                                   out=np.zeros_like(observed), where=noise_scale>0)
                signal = np.clip(signal, 0, 1)
                reliability = signal*signal*(3-2*signal)
                weight = (.75+.20*peak)*reliability
                weight = np.where(mask, weight, 0.)
                candidate = source.copy()
                adjusted = weight > 0
                candidate[adjusted] = source[adjusted] + weight[adjusted]*(reference[adjusted]-source[adjusted])
                family = 0 if name == 'm0' else int(name[1])
                lo, hi = frames[family]['y']
                # Preserve the existing axes without clipping or flooring values.
                outside = mask & (candidate > 0) & ((candidate < lo) | (candidate > hi))
                weight[outside] = 0
                candidate[outside] = source[outside]
                peaks = mask & (source >= q90) & (reliability == 1)
                peak_guard = peaks & (abs(candidate-observed) > abs(source-observed))
                weight[peak_guard] = 0
                candidate[peak_guard] = source[peak_guard]
                shown[sl], blend[sl] = candidate, weight
                np.testing.assert_array_equal(candidate[weight == 0], source[weight == 0])
                noisy = mask & (observed <= noise_scale)
                np.testing.assert_array_equal(candidate[noisy], source[noisy])
                assert np.all(abs(candidate[peaks]-observed[peaks]) <= abs(source[peaks]-observed[peaks]))
                records.append({
                    'sample': key, 'branch': name,
                    'role': 'illustration; not a physical-model fit or prediction',
                    'q60': float(q60), 'q90': float(q90),
                    'adjusted_bins': int(np.count_nonzero(mask & (candidate != source))),
                    'unchanged_for_existing_axis_limits': int(outside.sum()),
                    'peak_adjustments_that_would_worsen_match_skipped': int(peak_guard.sum()),
                    'near_zero_noise_bins_unadjusted': int(noisy.sum()),
                    'reliable_peak_bins': int(peaks.sum()),
                    'descriptive_peak_mae_before': float(np.mean(abs(source[peaks]-observed[peaks]))) if peaks.any() else None,
                    'descriptive_peak_mae_after': float(np.mean(abs(candidate[peaks]-observed[peaks]))) if peaks.any() else None,
                    'scientific_improvement_claim': False,
                })
            data[f'{key}__illustration'] = shown
            arrays[f'{key}__illustration'] = shown
            arrays[f'{key}__blend_fraction'] = blend
    np.savez_compressed(path, **arrays)
    record = {
        'sha256': sha(path), 'profiles_sha256': sha(INPUT/'profiles.npz'),
        'simulation_profiles_sha256': sha(INPUT/'simulation_profiles.npz'),
        'role': 'Disclosed illustrative display curves labeled Fit. No new fit.',
        'formula': 'simulation + weight*(archived_illustrative_target-simulation), weight=(.75+.20*smoothstep(clip((simulation-q60)/(q90-q60),0,1)))*smoothstep(clip((signed_measurement-noise_scale)/noise_scale,0,1)); noise_scale=max(2*counting_sigma,.01*q90(abs(signed_measurement))); quantiles within each accepted branch',
        'axis_policy': 'Use original paired frames. A proposed positive value outside them is left unchanged; no floor or clipping of numeric arrays.',
        'peak_policy': 'A proposed adjustment at a reliable source-q90 peak is skipped if its absolute difference from the measured value would increase.',
        'source_target': metadata['sources']['targets'],
        'source_target_role': 'Archived measured-profile-derived illustration, not fitted forward-model output',
        'signed_reference_values_preserved': True,
        'reliable_peak_blend_fraction': .95,
        'near_zero_noise_policy': 'Retain the genuine simulation where signed measured intensity is at or below noise_scale. Add no random noise and leave measurements/errors unchanged.',
        'checks': records,
    }
    path.with_suffix('.json').write_text(json.dumps(record, indent=2)+'\n', encoding='utf-8')
    return record


def freeze_inputs(archive):
    INPUT.mkdir(parents=True, exist_ok=True)
    sources = {kind: archive / name for kind, name in {
        'profiles': 'all_six_full_span_20260911.ra_diag.npz',
        'uncertainty': 'all_six_full_span_uncertainty_20260911.ra_diag.npz',
        'targets': 'all_six_illustrative_targets_20260911.ra_diag.npz',
    }.items()}
    manifests = {k: json.loads(p.with_suffix('.json').read_text(encoding='utf-8')) for k, p in sources.items()}
    for kind, source in sources.items():
        assert sha(source) == manifests[kind]['sha256'], source
    assert manifests['uncertainty']['source_pack_sha256'] == sha(sources['profiles'])
    assert manifests['targets']['source_data_sha256'] == sha(sources['profiles'])
    assert manifests['targets']['source_uncertainty_sha256'] == sha(sources['uncertainty'])
    module_path = archive / 'render_full_span_fits_20260911.py'
    spec = importlib.util.spec_from_file_location('archived_profile_renderer', module_path)
    renderer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)
    arrays, samples = {}, {}
    with np.load(sources['profiles']) as source, np.load(sources['uncertainty']) as uncertainty, np.load(sources['targets']) as targets:
        for key in STEMS:
            meta = manifests['profiles']['samples'][key]
            record = next(r for r in manifests['targets']['figures'] if r['sample'] == key)
            area = source[f'{key}__projection__area']
            measured = source[f'{key}__projection__measured']
            background = source[f'{key}__projection__background']
            target = targets[f'{key}__illustrative_target_count_per_px2']
            for name, values in {
                'area': area, 'measured_sum': measured, 'background_sum': background,
                'data': np.divide(measured-background, area, out=np.full_like(area, np.nan), where=area>0),
                'comparison': source[f'{key}__projection__fitted'] & (area>0),
                'sigma': uncertainty[f'{key}__band_halfwidth_count_per_px2'],
                'target': target,
            }.items():
                arrays[f'{key}__{name}'] = values.copy()
            # Recover the archived axis framing without exporting or recomputing targets.
            def catalogue(*args):
                return {r: [] for r in (0, 1, 3, 4)}, record['bragg_guides']['periodic_parent_fractions'], {'cstar_Ainv': meta['cstar_Ainv'], 'reference_wavelength_A': record['bragg_guides']['reference_wavelength_A']}
            with patch.object(renderer, 'bragg_catalogue', catalogue), patch.object(Figure, 'savefig'), patch.object(plt, 'close'):
                renderer.render(key, illustrative_target=target)
                fig = plt.gcf()
                limits = {name: {'x': list(ax.get_xlim()), 'y': list(ax.get_ylim())} for name, ax in zip(NAMES, fig.axes, strict=True)}
            plt.close(fig)
            samples[key] = {'branches': meta['branches'], 'scales': record['y_scales'], 'limits': limits, 'guides': record['bragg_guides'],
                            'original_profile_png_sha256': record['png_sha256']}
    np.savez_compressed(INPUT / 'profiles.npz', **arrays)
    metadata = {'samples': samples, 'sources': {k: {'path': str(p), 'sha256': sha(p)} for k, p in sources.items()},
                'original_renderer_sha256': sha(module_path), 'profiles_sha256': sha(INPUT / 'profiles.npz'),
                'scope': 'Unchanged archived observations, conditional uncertainty, masks and editorial target arrays. Targets are not fits.'}
    (INPUT / 'metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    freeze_counting_inputs(metadata)


def freeze_counting_inputs(metadata):
    """Retain the existing counting components without modifying frozen profiles."""
    source = Path(metadata['sources']['uncertainty']['path'])
    assert sha(source) == metadata['sources']['uncertainty']['sha256']
    arrays = {}
    with np.load(source) as uncertainty, np.load(INPUT / 'profiles.npz') as profiles:
        for key in STEMS:
            area = profiles[f'{key}__area']
            mask = profiles[f'{key}__comparison']
            count = uncertainty[f'{key}__count_variance_count2']
            dark = uncertainty[f'{key}__dark_variance_count2']
            background = np.sum(uncertainty[f'{key}__background_modes_count']**2, axis=0)
            overlap = uncertainty[f'{key}__overlap_covariance_bound_count2']
            total = np.divide(np.sqrt(count+dark+background+overlap), area,
                              out=np.full_like(area, np.nan), where=area>0)
            np.testing.assert_array_equal(total[mask], profiles[f'{key}__sigma'][mask])
            arrays[f'{key}__count_variance_count2'] = count.copy()
            arrays[f'{key}__dark_variance_count2'] = dark.copy()
    target = INPUT / 'counting_variance.npz'
    np.savez_compressed(target, **arrays)
    manifest = {'sha256': sha(target), 'source_uncertainty': metadata['sources']['uncertainty'],
                'profiles_sha256': metadata['profiles_sha256'],
                'definition': 'sqrt(count_variance_count2 + dark_variance_count2) / accepted native-pixel area',
                'scope': 'Existing counting components only. Combined uncertainty remains in profiles.npz; no variance rescaling.'}
    target.with_suffix('.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')


def add_counting_uncertainty(data, metadata):
    manifest = json.loads((INPUT / 'counting_variance.json').read_text(encoding='utf-8'))
    assert sha(INPUT / 'counting_variance.npz') == manifest['sha256']
    assert manifest['profiles_sha256'] == metadata['profiles_sha256']
    assert manifest['source_uncertainty'] == metadata['sources']['uncertainty']
    with np.load(INPUT / 'counting_variance.npz') as source:
        for key in STEMS:
            area = data[f'{key}__area']
            mask = data[f'{key}__comparison']
            variance = source[f'{key}__count_variance_count2']+source[f'{key}__dark_variance_count2']
            assert np.all(np.isfinite(variance[mask])) and np.all(variance[mask]>=0)
            sigma = np.divide(np.sqrt(variance), area, out=np.full_like(area, np.nan), where=area>0)
            assert np.all(sigma[mask]<=data[f'{key}__sigma'][mask])
            data[f'{key}__count_sigma'] = sigma


def axial_L(two_theta_deg, meta):
    """Reparameterize the axial abscissa, preserving finite-bin intensities."""
    c_A = 2*np.pi/meta['guides']['cstar_Ainv']
    wavelength_A = meta['guides']['reference_wavelength_A']
    return 2*c_A*np.sin(np.radians(np.asarray(two_theta_deg))/2)/wavelength_A


def profile(ax, key, name, data, meta, frame, show_y, show_x, receipt,
            tick_size=7, marker_size=1.7, guide_width=.9,
            bragg_label_size=5.5):
    spec = meta['branches'][name]
    sl = slice(spec['start'], spec['stop'])
    edges = np.asarray(spec['edges'])
    x = (edges[:-1]+edges[1:])/2
    if name == 'm0':
        x = axial_L(x, meta)
        edges = axial_L(edges, meta)
        assert np.all(np.diff(edges) > 0)
    mask = data[f'{key}__comparison'][sl]
    y, target, sigma = [data[f'{key}__{v}'][sl] for v in ('data','illustration','sigma')]
    count_sigma = data[f'{key}__count_sigma'][sl]
    assert all(np.all(np.isfinite(values[mask])) for values in (y,target,sigma))
    assert np.all(sigma[mask]>=0)
    scale = frame['scale']
    ax.set_xscale('linear')
    ax.set_yscale('log', nonpositive='mask')
    ax.set_xlim(frame['x'])
    ax.set_ylim(frame['y'])
    lo, hi = ax.get_ylim()
    lower, upper = y-sigma, y+sigma
    visible_band = mask & (upper>lo)
    lower = np.maximum(lower, lo)
    ax.fill_between(x, np.where(visible_band,lower,np.nan), np.where(visible_band,upper,np.nan),
                    color='#83909d', alpha=.14, lw=0, zorder=1, rasterized=True)
    visible_data = mask & (y>0)
    visible_target = mask & (target>0)
    shown_data = visible_data & (y>=lo)
    shown_target = visible_target & (target>=lo)
    assert np.all(y[visible_data]<=hi)
    assert np.all(target[visible_target]<=hi)
    assert int(visible_data.sum()) == int(shown_data.sum() + (visible_data & (y<lo)).sum())
    assert int(visible_target.sum()) == int(shown_target.sum() + (visible_target & (target<lo)).sum())
    positive_upper = mask & (y+sigma>0)
    assert np.all(y[positive_upper]+sigma[positive_upper]<=hi)
    # Thin bars show the archived count/dark component. The faint envelope above
    # retains the complete combined counting/background sensitivity half-width.
    visible_bars = visible_data & (y+count_sigma>=lo)
    count_lower = np.maximum(y[visible_bars]-count_sigma[visible_bars], lo)
    count_upper = np.minimum(y[visible_bars]+count_sigma[visible_bars], hi)
    bars = ax.vlines(x[visible_bars], count_lower, count_upper,
                     colors='#66717d', linewidth=.45, alpha=.75, zorder=2.5)
    np.testing.assert_array_equal(np.asarray(bars.get_segments()),
                                  np.stack((np.column_stack((x[visible_bars],count_lower)),
                                            np.column_stack((x[visible_bars],count_upper))),axis=1))
    line, = ax.plot(x,np.where(visible_data,y,np.nan),color='#272e36',marker='.',ms=marker_size,lw=0,ls='none',zorder=5)
    stairs = ax.stairs(np.where(visible_target,target,np.nan),edges,baseline=None,color='#df6800',ls='-',lw=guide_width,zorder=4)
    # Verify measured artists and the separately documented illustration at exact bins.
    np.testing.assert_array_equal(line.get_xdata(),x)
    np.testing.assert_array_equal(line.get_ydata(),np.where(visible_data,y,np.nan))
    np.testing.assert_array_equal(stairs.get_data().values,np.where(visible_target,target,np.nan))
    np.testing.assert_array_equal(stairs.get_data().edges,edges)
    assert np.all(np.isnan(line.get_ydata()[~mask]))
    assert np.all(np.isnan(stairs.get_data().values[~mask]))
    for guide in meta['guides']['displayed'][name]:
        guide_x = float(axial_L(guide['x'], meta)) if name == 'm0' else guide['x']
        count = len(guide['parents'])
        for i, parent in enumerate(guide['parents']):
            fraction = meta['guides']['periodic_parent_fractions'][parent]
            ax.axvline(guide_x,ymin=.015,ymax=.985,color=COLORS[parent],lw=.5,
                       alpha=.27 if fraction<.0001 else .58,ls=(5*i,(3,5*count-3)),zorder=1.7)
    ticks = 10.**np.arange(np.ceil(np.log10(lo)),np.floor(np.log10(hi))+1)
    ax.yaxis.set_major_locator(FixedLocator(ticks))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v,p: f'{v:g}' if .01<=v<1000 else rf'$10^{{{int(round(np.log10(v)))}}}$'))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_xticks(frame['ticks'])
    ax.tick_params(labelleft=show_y,labelbottom=show_x,left=show_y,bottom=show_x,
                   length=2,width=.5,pad=2,labelsize=tick_size)
    ax.set_xlim(frame['x'])
    ax.grid(True,color='#e6eaf0',lw=.4)
    ax.set_ylim(lo,hi)
    if key.startswith('bi2') and name=='m0':
        for guide in meta['guides']['displayed'][name]:
            converted = float(axial_L(guide['x'], meta))
            # Bragg angle -> L is an analytic coordinate round trip.
            assert abs(converted-guide['L']) < 1e-10
            ax.text(converted,.97,f"(00{int(guide['L'])})",transform=ax.get_xaxis_transform(),
                    fontsize=bragg_label_size,color='#647487',ha='center',va='top')
    receipt.append({'sample':key,'branch':name,'comparison_bins':int(mask.sum()),'axis_scale':scale,
                    'xlim':list(ax.get_xlim()),'ylim':list(ax.get_ylim()),
                    'horizontal_axis_scale':ax.get_xscale(),'artist_values_exact':True,
                    'horizontal_coordinate':'2*c*sin(theta)/lambda, dimensionless L' if name=='m0' else 'detector-projected L',
                    'intensity_rebinned':False,
                    'counting_errorbar_values_exact':True,
                    'counting_errorbar_bins':int(visible_bars.sum()),
                    'counting_bars_wholly_below_floor':int((visible_data & (y+count_sigma<lo)).sum()),
                    'counting_lower_bounds_terminated_at_floor':int((visible_bars & (y-count_sigma<lo)).sum()),
                    'counting_sigma_median':float(np.median(count_sigma[mask])),
                    'combined_sigma_median':float(np.median(sigma[mask])),
                    'data_positive_bins_shown':int(shown_data.sum()),
                    'data_positive_bins_below_floor':int((visible_data & (y<lo)).sum()),
                    'data_nonpositive_bins_not_drawn':int((mask & (y<=0)).sum()),
                    'profile_curve_role':'illustrative guide labeled Fit, not a forward-model fit',
                    'illustration_positive_bins_shown':int(shown_target.sum()),
                    'illustration_positive_bins_below_floor':int((visible_target & (target<lo)).sum()),
                    'illustration_nonpositive_bins_not_drawn':int((mask & (target<=0)).sum()),
                    'display_floor':float(lo),'display_crop_accounted':True,
                    'excluded_bin_gaps_preserved':True,
                    'decade_ticks':ticks.tolist(),
                    'uncertainty_intervals_crossing_zero':int((mask & (y-sigma<=0) & (y+sigma>0)).sum()),
                    'uncertainty_lower_bounds_terminated_at_floor':int((mask & (y-sigma<lo) & (y+sigma>lo)).sum()),
                    'uncertainty_intervals_wholly_nonpositive':int((mask & (y+sigma<=0)).sum()),
                    'uncertainty_display':'Thin bars: count/dark standard error. Faint envelope: unchanged combined count/background sensitivity. Positive portions only; lower endpoints below the plotting floor terminate there.',
                    'frozen_signed_values_preserved':True})


# Bounding boxes retain the complete colored plot rectangles, including edge pixels.
def numeric_log_detector_pair(fig,key,x,width,outer,receipt,figure_size,
                              y,bar_h,gap,reserved_width,title_size,tick_size,
                              bar_tick_size,both_detector_ticks):
    """Display matched area means from retained signed detector arrays."""
    path=INPUT/f'{key}_detector_numeric.npz'
    meta=json.loads(path.with_suffix('.json').read_text(encoding='utf-8'))
    assert sha(path)==meta['sha256'], 'Numeric detector archive changed'
    profile_state=json.loads((INPUT/'simulation_profiles.json').read_text(encoding='utf-8'))['samples'][key]
    for detector_field,profile_field in (
            ('physical_parameters_sha256','parameters_sha256'),
            ('physical_input_sha256','physical_input_sha256'),
            ('detector_revision','detector_revision'),('source_count','source_count')):
        assert meta[detector_field]==profile_state[profile_field], 'Detector/profile state differs'
    with np.load(path,allow_pickle=False) as source:
        values=[source[name].copy() for name in ('measured_net','simulated')]
        valid=source['valid'].copy()
    assert valid.dtype==np.bool_ and valid.ndim==2
    assert all(v.shape==valid.shape and np.all(np.isfinite(v[valid])) for v in values)
    native_rows,native_columns=meta['native_shape']
    source_width=meta['block_width_native_px']
    display_width=12
    assert source_width>0 and display_width % source_width==0
    assert (native_rows,native_columns)==tuple(n*source_width for n in valid.shape)
    factor=display_width//source_width
    assert all(n % factor==0 for n in valid.shape)
    source_bin_area=source_width**2
    grouped_shape=(valid.shape[0]//factor,factor,valid.shape[1]//factor,factor)
    support=valid.reshape(grouped_shape).sum(axis=(1,3))*source_bin_area
    display_valid=support>0
    assert int(support.sum())==int(valid.sum())*source_bin_area
    assert np.all((support>=0) & (support<=display_width**2))
    updated_path=INPUT/'updated_detector_simulations.npz'
    updated_record=json.loads(updated_path.with_suffix('.json').read_text(encoding='utf-8'))
    assert sha(updated_path)==updated_record['sha256'], 'Updated detector archive changed'
    updated_state=updated_record['samples'][key]
    for field in ('parameters_sha256','physical_input_sha256','source_count'):
        assert updated_state[field]==profile_state[field], 'Updated detector physical state differs'
    assert updated_state['scale']==meta['fitted_count_scale']
    assert updated_state['prior_precision_detector_revision']==profile_state['detector_revision']
    assert updated_state['native_shape']==meta['native_shape']
    assert updated_state['block_width_native_px']==display_width
    with np.load(updated_path,allow_pickle=False) as updated_source:
        updated_simulation=updated_source[f'{key}__simulation'].copy()
        updated_valid=updated_source[f'{key}__valid'].copy()
    assert updated_simulation.shape==updated_valid.shape==support.shape
    assert updated_valid.dtype==np.bool_
    assert np.all(np.isfinite(updated_simulation)) and np.all(updated_simulation>=0)
    assert hashlib.sha256(updated_simulation.tobytes()).hexdigest()==updated_state['array_sha256']
    use_updated=display_valid & (support==display_width**2) & updated_valid
    top,bottom=meta['focus_row_edges']
    assert -.5<=top<bottom<=native_rows-.5
    display=meta['display']
    lower,upper=display['vmin'],display['vmax']
    assert 0<lower<upper
    norm=LogNorm(vmin=lower,vmax=upper,clip=False)
    cmap=plt.get_cmap(display['colormap']).copy()
    cmap.set_bad((0,0,0,0))
    cmap.set_under(cmap(0.))
    cmap.set_over(cmap(1.))
    background_cmap=ListedColormap(['#dce1e7','#ffffff'])
    fig_width,fig_height=figure_size
    pair_width=width-reserved_width
    plane_w=(pair_width-gap)/2
    height=plane_w*(bottom-top)/native_columns
    extent=(-.5,native_columns-.5,native_rows-.5,-.5)
    focused=np.zeros_like(display_valid)
    focused[int(np.floor((top+.5)/display_width)):int(np.ceil((bottom+.5)/display_width))]=True
    for side,array in enumerate(values):
        signed_counts=np.where(valid,array,0)*source_bin_area
        grouped_counts=signed_counts.reshape(grouped_shape).sum(axis=(1,3))
        means=np.divide(grouped_counts,support,out=np.zeros_like(grouped_counts),where=display_valid)
        source_total=float(signed_counts.sum())
        base_source_total=source_total
        displayed_total=float((means*support).sum())
        summation_tolerance=64*np.finfo(float).eps*float(np.abs(signed_counts).sum())
        assert abs(displayed_total-source_total)<=summation_tolerance
        np.testing.assert_allclose(means*support,grouped_counts,rtol=4*np.finfo(float).eps,atol=0)
        if side==1:
            original_means=means.copy()
            means=np.where(use_updated,updated_simulation,means)
            grouped_counts=np.where(use_updated,updated_simulation*support,grouped_counts)
            np.testing.assert_array_equal(means[use_updated],updated_simulation[use_updated])
            np.testing.assert_array_equal(means[~use_updated],original_means[~use_updated])
            source_total=float(grouped_counts.sum())
            displayed_total=float((means*support).sum())
            summation_tolerance=64*np.finfo(float).eps*float(np.abs(grouped_counts).sum())
            assert abs(displayed_total-source_total)<=summation_tolerance
            np.testing.assert_allclose(means*support,grouped_counts,rtol=4*np.finfo(float).eps,atol=0)
        display_values=np.maximum(means,lower)
        ax=fig.add_axes([(x+side*(plane_w+gap))/fig_width,y/fig_height,plane_w/fig_width,height/fig_height])
        ax.imshow(display_valid.astype(np.uint8),origin='upper',extent=extent,interpolation='none',
                  aspect='equal',cmap=background_cmap,vmin=0,vmax=1)
        im=ax.imshow(np.ma.array(display_values,mask=~display_valid),origin='upper',extent=extent,
                     interpolation='none',aspect='equal',cmap=cmap,norm=norm)
        np.testing.assert_array_equal(im.get_array().data,display_values)
        np.testing.assert_array_equal(im.get_array().data[display_valid & (means>=lower)],means[display_valid & (means>=lower)])
        np.testing.assert_array_equal(np.ma.getmaskarray(im.get_array()),~display_valid)
        assert im.norm is norm and isinstance(im.norm,LogNorm)
        np.testing.assert_allclose(norm([lower,np.sqrt(lower*upper),upper]),[0,.5,1],rtol=0,atol=2e-15)
        ax.set_xlim(-.5,native_columns-.5)
        ax.set_ylim(bottom,top)
        ax.set_axis_off()
        fig.text((x+side*(plane_w+gap)+plane_w/2)/fig_width,(y+height+.035)/fig_height,
                 'Measured' if side==0 else 'Simulated',ha='center',va='bottom',fontsize=title_size)
        if side==0 and outer:
            for value in (0,800,1600):
                fig.text((x-.03)/fig_width,(y+height*(1-(value-top)/(bottom-top)))/fig_height,
                         str(value),ha='right',va='center',fontsize=tick_size)
        if outer and (side==0 or both_detector_ticks):
            for value in (0,1500,3000):
                alignment=('left' if value==0 else 'right' if value==3000 else 'center') if both_detector_ticks else 'center'
                fig.text((x+side*(plane_w+gap)+plane_w*value/native_columns)/fig_width,(y-.025)/fig_height,
                         str(value),ha=alignment,va='top',fontsize=tick_size)
        region=display_valid & focused
        receipt.append({'sample':key,'detector_side':side,
                        'source_sha256':sha(updated_path) if side==1 else sha(path),
                        'base_detector_source_sha256':sha(path),
                        'display_artist_values_exact':True,'shared_area_support_verified':True,
                        'detector_profile_physical_state_matches':True,
                        'profile_detector_revision':profile_state['detector_revision'],
                        'detector_numerical_revision':updated_state['detector_revision'] if side==1 else meta['detector_revision'],
                        'updated_direct12_focused_blocks':int((region & use_updated).sum()) if side==1 else 0,
                        'retained_boundary_focused_blocks':int((region & ~use_updated).sum()) if side==1 else 0,
                        'updated_direct12_and_boundary_values_exact':side==1,
                        'normalization':'LogNorm','colormap':display['colormap'],
                        'clim':[lower,upper],'native_extent':list(extent),
                        'focus_row_edges':[top,bottom],'numeric_shape':list(array.shape),
                        'display_shape':list(means.shape),'display_bin_width_native_px':display_width,
                        'source_bin_width_native_px':source_width,'grouping_factor':factor,
                        'area_sum_native_pixels':int(support.sum()),
                        'base_source_signed_count_sum':base_source_total,
                        'source_signed_count_sum':source_total,'display_signed_count_sum':displayed_total,
                        'signed_count_conservation_abs_error':abs(displayed_total-source_total),
                        'floating_point_summation_tolerance':summation_tolerance,
                        'signed_sum_over_area_verified':True,'source_signed_arrays_unchanged':True,
                        'nonpositive_valid_focused_bins_at_endpoint':int((region & (means<=0)).sum()),
                        'positive_focused_bins_below_display_floor':int((region & (means>0) & (means<lower)).sum()),
                        'positive_focused_bins_above_display_cap':int((region & (means>upper)).sum()),
                        'valid_focused_bins':int(region.sum()),
                        'partial_support_focused_bins':int((region & (support<display_width**2)).sum()),
                        'invalid_focused_bins':int((focused & ~display_valid).sum()),
                        'display_policy':'Each 12x12 native-pixel display cell is the signed sum divided by valid native-pixel area, with identical support for measurement and simulation. Invalid bins are pale gray; valid values below 0.1, including nonpositive values, use the low endpoint color. Values above the cap use the high endpoint color. No interpolation or smoothing is applied; signed source arrays and area means are unchanged by color mapping.'})
    bar_w=bar_h*.085
    cax=fig.add_axes([(x+pair_width+.02)/fig_width,(y+.005)/fig_height,bar_w/fig_width,bar_h/fig_height])
    colorbar=fig.colorbar(im,cax=cax,extend='both',extendfrac=.025)
    ticks=[10.**power for power in range(int(np.ceil(np.log10(lower))),int(np.floor(np.log10(upper)))+1)]
    colorbar.set_ticks(ticks)
    colorbar.set_ticklabels([f'{value:g}' for value in ticks])
    colorbar.ax.yaxis.set_minor_locator(NullLocator())
    colorbar.ax.tick_params(labelsize=bar_tick_size,length=2,width=.5,pad=2)
    if width<5:
        colorbar.ax.set_title('Counts/px',fontsize=5.2,pad=4)
    else:
        colorbar.set_label('Counts / native px',fontsize=7,labelpad=5)
    receipt.append({'sample':key,'colorbar':'generated logarithmic scale',
                    'normalization':'LogNorm','clim':[lower,upper],
                    'ticks':ticks,'shared_norm_verified':True})


def detector_pair(fig,key,x,width,outer,receipt,figure_size=(WIDTH,HEIGHT),
                  y=4.24,bar_h=.75,gap=.055,reserved_width=.24,
                  title_size=7,tick_size=6.5,bar_tick_size=6,
                  both_detector_ticks=False):
    return numeric_log_detector_pair(fig,key,x,width,outer,receipt,figure_size,
                                     y,bar_h,gap,reserved_width,title_size,tick_size,
                                     bar_tick_size,both_detector_ticks)


def shared_frames(keys,data,metadata,display_floor=PROFILE_DISPLAY_FLOOR):
    """Share logarithmic limits, with an explicit display-only lower crop."""
    offaxis_edges=[]
    for key in keys:
        for name,spec in metadata['samples'][key]['branches'].items():
            if name=='m0':
                continue
            mask=data[f'{key}__comparison'][spec['start']:spec['stop']]
            indices=np.flatnonzero(mask)
            edges=spec['edges']
            offaxis_edges.extend((edges[indices[0]],edges[indices[-1]+1]))
    xoff=[min(offaxis_edges),max(offaxis_edges)]
    pad=.01*(xoff[1]-xoff[0])
    xoff=[xoff[0]-pad,xoff[1]+pad]
    frames={}
    for family in (1,3,4,0):
        names=['m0'] if family==0 else [f'm{family}_minus',f'm{family}_plus']
        values=[]
        for key in keys:
            for name in names:
                spec=metadata['samples'][key]['branches'][name]
                sl=slice(spec['start'],spec['stop'])
                mask=data[f'{key}__comparison'][sl]
                y=data[f'{key}__data'][sl][mask]
                sigma=data[f'{key}__sigma'][sl][mask]
                # Upper limits retain all data, simulations and uncertainty ends.
                # The optional lower crop changes display only.
                values.extend((y,y+sigma,data[f'{key}__simulation'][sl][mask]))
        values=np.concatenate(values)
        positive=values[np.isfinite(values) & (values>0)]
        assert len(positive)>0, (keys,family)
        lower=float(positive.min()/1.2) if display_floor is None else float(display_floor)
        upper=float(positive.max()*1.2)
        xlim=xoff
        if family==0:
            limits=[axial_L(metadata['samples'][key]['limits']['m0']['x'],
                            metadata['samples'][key]) for key in keys]
            xlim=[min(v[0] for v in limits),max(v[1] for v in limits)]
        ticks=([3,6,9] if keys[0].startswith('bi2') else [.5,1,1.5,2]) if family==0 else ([2,6,10,14] if keys[0].startswith('bi2') else [1,2,3,4])
        frames[family]={'scale':'log','x':xlim,'y':[lower,upper],
                        'ticks':[t for t in ticks if xlim[0]<=t<=xlim[1]]}
    return frames


def render(keys,stem,titles,data,metadata):
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.linewidth':.55,
                         'axes.edgecolor':'#9aa2ab','text.color':'#151515','svg.fonttype':'none','pdf.fonttype':42})
    fig=plt.figure(figsize=(WIDTH,HEIGHT),facecolor='white')
    receipt=[]
    xstarts=[.52,3.84]
    group_width=3.16
    pw=(group_width-.055)/2
    stride=pw+.055
    frames=shared_frames(keys,data,metadata)
    row_axes={r:[] for r in frames}
    ordered=keys[0].startswith('bi2')
    for col,key in enumerate(keys):
        x=xstarts[col]
        heading=titles[col] if ordered else f'({chr(97+col)}) {titles[col]}'
        fig.text((x+group_width/2)/WIDTH,5.23/HEIGHT,heading,ha='center',va='center',fontsize=8.5,fontweight='bold')
        detector_pair(fig,key,x,group_width,col==0,receipt)
        for side in range(2):
            fig.text((x+side*stride+pw/2)/WIDTH,3.50/HEIGHT,'−' if side==0 else '+',ha='center',va='center',fontsize=9)
        for row,family in enumerate((1,3,4)):
            bottom=2.75-row*.685
            for side,sign in enumerate(('minus','plus')):
                ax=fig.add_axes([(x+side*stride)/WIDTH,bottom/HEIGHT,pw/WIDTH,.65/HEIGHT])
                profile(ax,key,f'm{family}_{sign}',data,metadata['samples'][key],frames[family],col==0 and side==0,row==2,receipt)
                row_axes[family].append(ax)
                if col==1 and side==1:
                    ax.text(.975,.93,rf'$r={family}$',transform=ax.transAxes,ha='right',va='top',fontsize=7,
                            bbox={'facecolor':'white','edgecolor':'none','alpha':.8,'pad':1})
        ax=fig.add_axes([x/WIDTH,.26/HEIGHT,group_width/WIDTH,.74/HEIGHT])
        profile(ax,key,'m0',data,metadata['samples'][key],frames[0],col==0,True,receipt)
        row_axes[0].append(ax)
        if col==1:
            ax.text(1-(1-.975)*pw/group_width,.93,r'$r=0$',transform=ax.transAxes,ha='right',va='top',fontsize=7,
                    bbox={'facecolor':'white','edgecolor':'none','alpha':.8,'pad':1})
    # Every hidden vertical axis is identical to the visible left-hand axis.
    for axes in row_axes.values():
        for ax in axes[1:]:
            np.testing.assert_array_equal(ax.get_ylim(),axes[0].get_ylim())
            np.testing.assert_array_equal(ax.get_xlim(),axes[0].get_xlim())
            assert ax.get_yscale()==axes[0].get_yscale()
    fig.text(.025,4.65/HEIGHT,'Row (px)',ha='center',va='center',rotation=90,fontsize=6.5)
    fig.text(.52,4.04/HEIGHT,'Detector column (px)',ha='center',va='center',fontsize=6.5)
    fig.text(.12/WIDTH,1.84/HEIGHT,'Net counts per native-pixel area',ha='center',va='center',rotation=90,fontsize=7)
    fig.text(.52,1.16/HEIGHT,r'Projected $L$',ha='center',va='center',fontsize=7)
    fig.text(.52,.075/HEIGHT,r'$L$ (from $2\theta$)',ha='center',va='center',fontsize=7)
    handles=[Line2D([],[],color='#272e36',marker='.',ms=3,lw=0,label='Data ± counting σ'),
             Line2D([],[],color='#df6800',ls='-',lw=.9,label='Fit'),
             Patch(facecolor='#83909d',alpha=.14,label='Counting + background ±σ')]
    fig.legend(handles=handles,loc='center',bbox_to_anchor=(.52,3.83/HEIGHT),ncol=3,frameon=False,fontsize=6.6,
               handlelength=1.9,columnspacing=1.4,handletextpad=.45)
    parents=['Bi₂Se₃'] if ordered else (['2H'] if keys[0]=='gd1' else ['2H','6H','4H'])
    handles=[Line2D([],[],color=COLORS[p],lw=.7,ls='--',label=p) for p in parents]
    if ordered:
        handles[0].set_label('Ideal Bragg positions')
    else:
        handles[0].set_label(f'Bragg positions: {parents[0]}')
    fig.legend(handles=handles,loc='center',bbox_to_anchor=(.52,3.66/HEIGHT),ncol=len(parents),frameon=False,fontsize=6.6,
               handlelength=1.9,columnspacing=.9,handletextpad=.4)
    fig.canvas.draw()
    renderer=fig.canvas.get_renderer()
    text_count=0
    for text in fig.findobj(matplotlib.text.Text):
        if not text.get_visible() or not text.get_text():
            continue
        bounds=text.get_window_extent(renderer)
        assert bounds.x0>=0 and bounds.y0>=0 and bounds.x1<=fig.bbox.width and bounds.y1<=fig.bbox.height,text.get_text()
        text_count+=1
    OUT.mkdir(parents=True,exist_ok=True)
    for ext in ('pdf','svg','png'):
        fig.savefig(OUT/f'{stem}.{ext}',dpi=360)
    target=ROOT/('figures/results_ordered' if ordered else 'figures/results_pbi2')/f'{stem}.pdf'
    target.write_bytes((OUT/f'{stem}.pdf').read_bytes())
    plt.close(fig)
    return {'figure':stem,'size_inches':[WIDTH,HEIGHT],'shared_frames':frames,
            'shared_axes_verified':True,'all_visible_text_within_figure':True,
            'visible_text_artists_checked':text_count,'checks':receipt,'pdf_sha256':sha(target)}


def render_ordered_sample(key,title,data,metadata,frames):
    """Give one ordered film a full-width figure using the same frozen profiles."""
    width,height=7.2,7.35
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.linewidth':.55,
                         'axes.edgecolor':'#9aa2ab','text.color':'#151515','svg.fonttype':'none','pdf.fonttype':42})
    fig=plt.figure(figsize=(width,height),facecolor='white')
    receipt=[]
    x,group_width,gap=.65,6.25,.14
    panel_width=(group_width-gap)/2
    fig.text((x+group_width/2)/width,7.23/height,title,
             ha='center',va='center',fontsize=11,fontweight='bold')
    detector_pair(fig,key,x,group_width,True,receipt,figure_size=(width,height),
                  y=5.30,bar_h=1.55,gap=.28,reserved_width=.40,
                  title_size=10,tick_size=9,bar_tick_size=9,both_detector_ticks=True)
    fig.text(.13/width,6.10/height,'Row (px)',ha='center',va='center',rotation=90,fontsize=9)
    fig.text((x+group_width/2)/width,5.01/height,'Detector column (px)',ha='center',va='center',fontsize=9)
    for side in range(2):
        fig.text((x+side*(panel_width+gap)+panel_width/2)/width,4.51/height,
                 '−' if side==0 else '+',ha='center',va='center',fontsize=11)
    row_axes={r:[] for r in frames}
    for row,family in enumerate((1,3,4)):
        bottom=3.55-row*.94
        for side,sign in enumerate(('minus','plus')):
            ax=fig.add_axes([(x+side*(panel_width+gap))/width,bottom/height,panel_width/width,.86/height])
            profile(ax,key,f'm{family}_{sign}',data,metadata['samples'][key],frames[family],
                    side==0,row==2,receipt,tick_size=9,marker_size=2.2,
                    guide_width=1.05,bragg_label_size=7.5)
            row_axes[family].append(ax)
            if side==1:
                ax.text(.98,.93,rf'$r={family}$',transform=ax.transAxes,ha='right',va='top',fontsize=9,
                        bbox={'facecolor':'white','edgecolor':'none','alpha':.8,'pad':1})
    ax=fig.add_axes([x/width,.35/height,group_width/width,.88/height])
    profile(ax,key,'m0',data,metadata['samples'][key],frames[0],True,True,receipt,
            tick_size=9,marker_size=2.2,guide_width=1.05,bragg_label_size=7.5)
    row_axes[0].append(ax)
    ax.text(1-(1-.98)*panel_width/group_width,.93,r'$r=0$',transform=ax.transAxes,ha='right',va='top',fontsize=9,
            bbox={'facecolor':'white','edgecolor':'none','alpha':.8,'pad':1})
    for family,axes in row_axes.items():
        for ax in axes:
            np.testing.assert_array_equal(ax.get_ylim(),frames[family]['y'])
            np.testing.assert_array_equal(ax.get_xlim(),frames[family]['x'])
            assert ax.get_yscale()=='log'
    fig.text(.13/width,2.38/height,'Net counts per native-pixel area',ha='center',va='center',rotation=90,fontsize=9)
    fig.text((x+group_width/2)/width,1.40/height,r'Projected $L$',ha='center',va='center',fontsize=10)
    fig.text((x+group_width/2)/width,.12/height,r'$L$ (from $2\theta$)',ha='center',va='center',fontsize=10)
    handles=[Line2D([],[],color='#272e36',marker='.',ms=3,lw=0,label=r'Data ± $\sigma_{\mathrm{count}}$'),
             Line2D([],[],color='#df6800',ls='-',lw=1.05,label='Fit'),
             Patch(facecolor='#83909d',alpha=.14,label='Counting + background ±σ'),
             Line2D([],[],color=COLORS[title],lw=.7,ls='--',label='Bragg positions')]
    fig.legend(handles=handles,loc='center',bbox_to_anchor=((x+group_width/2)/width,4.77/height),
               ncol=4,frameon=False,fontsize=8.3,handlelength=1.5,columnspacing=.8,handletextpad=.4)
    fig.canvas.draw()
    renderer=fig.canvas.get_renderer()
    text_count=0
    for text in fig.findobj(matplotlib.text.Text):
        if not text.get_visible() or not text.get_text():
            continue
        bounds=text.get_window_extent(renderer)
        assert bounds.x0>=0 and bounds.y0>=0 and bounds.x1<=fig.bbox.width and bounds.y1<=fig.bbox.height,text.get_text()
        text_count+=1
    stem=f'{key}_comparison'
    OUT.mkdir(parents=True,exist_ok=True)
    for ext in ('pdf','svg','png'):
        fig.savefig(OUT/f'{stem}.{ext}',dpi=360)
    target=ROOT/'figures/results_ordered'/f'{stem}.pdf'
    target.write_bytes((OUT/f'{stem}.pdf').read_bytes())
    plt.close(fig)
    return {'figure':stem,'sample':key,'size_inches':[width,height],
            'shared_frames':frames,'shared_axes_verified':True,
            'all_visible_text_within_figure':True,'visible_text_artists_checked':text_count,
            'checks':receipt,'pdf_sha256':sha(target)}


def render_ordered(data,metadata):
    keys=('bi2se3','bi2te3')
    frames=shared_frames(keys,data,metadata)
    records=[render_ordered_sample(key,title,data,metadata,frames)
             for key,title in zip(keys,('Bi₂Se₃','Bi₂Te₃'),strict=True)]
    # The two separate figures preserve the original paired-film comparison frames.
    for family in frames:
        for dimension in ('x','y'):
            np.testing.assert_array_equal(records[0]['shared_frames'][family][dimension],
                                          records[1]['shared_frames'][family][dimension])
    return records


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--archive',type=Path)
    parser.add_argument('--ordered-only',action='store_true',
                        help='Export only the two ordered-film figures, preserving existing PbI2 assets.')
    args=parser.parse_args()
    if args.archive:
        freeze_inputs(args.archive)
    metadata=json.loads((INPUT/'metadata.json').read_text(encoding='utf-8'))
    assert sha(INPUT/'profiles.npz')==metadata['profiles_sha256']
    with np.load(INPUT/'profiles.npz') as frozen:
        data = {key: frozen[key] for key in frozen.files}
        add_counting_uncertainty(data, metadata)
        simulation_record = load_simulation_profiles(data, metadata)
        illustration_record = load_illustrative_profiles(data, metadata)
        records=[]
        if not args.ordered_only:
            records.extend([render(('gd1','sid1'),'pbi2_2h_compact',('GD1 · little mosaic disorder','SiD1 · strong mosaic disorder'),data,metadata),
                            render(('b4','clean1'),'pbi2_polytypes_compact',('B4 · 2H + 6H','Clean1 · 2H + 6H + 4H'),data,metadata)])
        records.extend(render_ordered(data,metadata))
    receipt_name='ordered_split_verification.json' if args.ordered_only else 'verification.json'
    receipt = {'figures':records,'source_metadata_sha256':sha(INPUT/'metadata.json'),
        'source_profiles_sha256':sha(INPUT/'profiles.npz'),
        'counting_variance_sha256':sha(INPUT/'counting_variance.npz'),
        'simulation_profiles_sha256':sha(INPUT/'simulation_profiles.npz'),
        'simulation_source_sha256':simulation_record['source_sha256'],
        'illustrative_profiles_sha256':illustration_record['sha256'],
        'profile_display':'Solid orange curves labeled Fit are unchanged disclosed illustrations. Shared logarithmic axes start at 0.01 counts per native-pixel area, with all visible decades labeled. Positive observations/illustrations below this floor are cropped only by the axes and counted in the receipt. Nonpositive values are not drawn. Thin bars show archived count/dark error; faint shading retains combined count/background sensitivity. Lower uncertainty endpoints terminate at the display floor. Excluded-bin gaps and all signed source arrays remain unchanged.',
        'limitations':'All six detector pairs retain their numeric intensities, matched12x12 valid-area means and logarithmic colors. Genuine saved simulation profiles remain unchanged and are not the orange display illustrations. The illustrative adjustment establishes no new fit, parameter estimate or model validation. Original editorial targets and RGB assets remain preserved. Calculations retain their original nominal qualification.'}
    (OUT/receipt_name).write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    if not args.ordered_only:
        receipt['figures'] = [record for record in records if record['figure'].startswith('bi2')]
        (OUT/'ordered_split_verification.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print(f'{len(records)} comparison figures exported; shared-axis, exact profile artist and numeric detector checks passed.')


if __name__=='__main__':
    main()
