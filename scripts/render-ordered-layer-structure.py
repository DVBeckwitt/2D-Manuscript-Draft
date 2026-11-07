"""Draw the ordered-film structures from archived crystallographic inputs.

The views use the CIF fractional sites and R-3m operations. The
display origin is at a van der Waals gap center so one conventional c repeat
contains three complete quintuple layers. No fitted parameter is inferred.
"""
from collections import Counter
from fractions import Fraction
from pathlib import Path
import hashlib
import json
import re
import shlex

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from matplotlib.colors import to_rgb
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/ordered_extraction_20261105/structure'
ASSET = ROOT / 'figures/results_ordered/ordered_layer_structures.pdf'
SOURCE_ROOT = ROOT / 'presentation_asset_library/releases/2026-09-10_v9/source'
CIFS = {
    'Bi2Se3': SOURCE_ROOT / 'engines/SLATE-rMC/examples/bi2se3/structures/Bi2Se3_vesta.cif',
    'Bi2Te3': SOURCE_ROOT / 'external/Users/Kenpo/Nextcloud/Git Projects/SLATE-rMC-generic-active-physics/examples/bi2te3/structures/Bi2Te3_cod_9011962.cif',
}
INK, BI_COLOR, SE_COLOR = '#24333e', '#244b80', '#e8b14b'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8.5,
                     'mathtext.fontset': 'dejavusans', 'pdf.fonttype': 42,
                     'svg.fonttype': 'none', 'text.color': INK})


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_cif(path):
    """Read the scalar and single-line loop syntax used by these two CIFs."""
    rows = [shlex.split(line, comments=True) for line in path.read_text().splitlines()]
    rows = [row for row in rows if row]
    scalar, loops = {}, []
    i = 0
    while i < len(rows):
        row = rows[i]
        if row == ['loop_']:
            i += 1
            names = []
            while i < len(rows) and rows[i][0].startswith('_'):
                assert len(rows[i]) == 1
                names.extend(rows[i])
                i += 1
            values = []
            while i < len(rows) and not rows[i][0].startswith(('_', 'data_')) and rows[i] != ['loop_']:
                assert len(rows[i]) == len(names)
                values.append(dict(zip(names, rows[i], strict=True)))
                i += 1
            loops.append(values)
            continue
        if row[0].startswith('_'):
            assert len(row) == 2
            scalar[row[0]] = row[1]
        i += 1
    sites = next(loop for loop in loops if loop and '_atom_site_label' in loop[0])
    ops = next((loop for loop in loops if loop and '_space_group_symop_operation_xyz' in loop[0]), [])
    return scalar, sites, [row['_space_group_symop_operation_xyz'] for row in ops]


def operation(expression, xyz):
    """Evaluate affine CIF coordinate expressions without eval/exec."""
    values = []
    for component in expression.replace(' ', '').split(','):
        total = Fraction(0)
        for term in re.findall(r'[+-]?[^+-]+', component):
            sign = -1 if term.startswith('-') else 1
            token = term.lstrip('+-')
            total += sign * (xyz['xyz'.index(token)] if token in ('x', 'y', 'z') else Fraction(token))
        values.append(total % 1)
    assert len(values) == 3
    return tuple(values)


def expand(scalar, sites, operations):
    assert scalar['_space_group_IT_number'] == '166'
    assert scalar['_space_group_name_H-M_alt'].replace(' ', '') == 'R-3m'
    assert [float(scalar['_cell_angle_' + axis]) for axis in ('alpha', 'beta', 'gamma')] == [90, 90, 120]
    assert float(scalar['_cell_length_a']) == float(scalar['_cell_length_b'])
    atoms = []
    multiplicities = {}
    for site in sites:
        xyz = tuple(Fraction(site['_atom_site_fract_' + axis]) for axis in 'xyz')
        unique = sorted({operation(op, xyz) for op in operations})
        multiplicities[site['_atom_site_label']] = len(unique)
        for point in unique:
            atoms.append({'site': site['_atom_site_label'], 'element': site['_atom_site_type_symbol'],
                          'fractional': [float(value) for value in point]})
    assert len(atoms) == 15
    assert sorted(multiplicities.values()) == [3, 6, 6]
    return atoms, multiplicities


def verified_planes(key, scalar, atoms):
    # Shift only the drawing window, keeping original fractional sites in evidence.
    planes = sorted([{**atom, 'display_z': (atom['fractional'][2] - 1/6) % 1} for atom in atoms],
                    key=lambda atom: atom['display_z'])
    assert len({round(atom['display_z'], 10) for atom in planes}) == 15
    x = 'Se' if key == 'Bi2Se3' else 'Te'
    sequence = [atom['element'] for atom in planes]
    assert sequence == [x, 'Bi', x, 'Bi', x] * 3
    z = np.array([atom['display_z'] for atom in planes])
    spacing = np.diff(np.r_[z, z[0] + 1]) * float(scalar['_cell_length_c'])
    gaps = spacing[[4, 9, 14]]
    assert np.ptp(gaps) < 1e-12
    assert min(gaps) > max(np.delete(spacing, [4, 9, 14]))
    # The three QLs repeat at c/3 and include the periodic boundary gap exactly.
    np.testing.assert_allclose(z[5:] - z[:-5], 1/3, rtol=0, atol=2e-16)
    np.testing.assert_allclose(z[0] + 1 - z[-1], (z[5] - z[4]), rtol=0, atol=2e-16)
    counts = Counter(atom['element'] for atom in atoms)
    assert counts == {'Bi': 6, x: 9}
    return planes, {'expanded_cell_counts': dict(counts), 'sequence': sequence,
                    'successive_plane_spacings_A': spacing.tolist(),
                    'vdw_plane_gap_A': float(gaps[0]), 'complete_quintuple_layers': 3}


def lattice(scalar):
    a, c = (float(scalar['_cell_length_' + axis]) for axis in ('a', 'c'))
    return np.array([[a, 0, 0], [-a/2, np.sqrt(3)*a/2, 0], [0, 0, c]])


def neighbor_check(atoms, cell):
    """Verify six unlike nearest neighbors in the infinite periodic crystal."""
    shells = []
    for atom in atoms:
        if atom['element'] != 'Bi':
            continue
        distances = []
        for other in atoms:
            if other['element'] == 'Bi':
                continue
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    for k in (-1, 0, 1):
                        delta = np.array(other['fractional']) + (i, j, k) - atom['fractional']
                        distances.append(np.linalg.norm(delta @ cell))
        ordered = np.sort(distances)
        assert np.count_nonzero(ordered < 3.3) == 6
        np.testing.assert_allclose(ordered[:3], ordered[0], atol=1e-12)
        np.testing.assert_allclose(ordered[3:6], ordered[3], atol=1e-12)
        shells.append(ordered[:7])
    np.testing.assert_allclose(shells, np.tile(shells[0], (6, 1)), atol=1e-12)
    return {'cutoff_A': 3.3, 'neighbors_per_Bi': 6,
            'first_shell_A': shells[0][:6].tolist(), 'next_unlike_distance_A': float(shells[0][6])}


def display_cluster(planes, cell, groups):
    """A finite 2 by 2 basal patch, including periodic boundary replicas."""
    result = []
    for plane, atom in enumerate(planes):
        if plane // 5 not in groups:
            continue
        for i in range(-1, 3):
            for j in range(-1, 3):
                frac = np.array([atom['fractional'][0]+i, atom['fractional'][1]+j, atom['display_z']])
                if np.all(frac[:2] >= -1e-10) and np.all(frac[:2] <= 2+1e-10):
                    result.append({'xyz': frac @ cell, 'element': atom['element'], 'plane': plane,
                                   'source_fractional': atom['fractional'], 'translation': [i, j]})
    return result


def projection(azimuth_deg, elevation_deg):
    az, el = np.deg2rad([azimuth_deg, elevation_deg])
    matrix = np.array([[-np.sin(az), np.cos(az), 0],
                       [-np.sin(el)*np.cos(az), -np.sin(el)*np.sin(az), np.cos(el)],
                       [np.cos(el)*np.cos(az), np.cos(el)*np.sin(az), np.sin(el)]])
    np.testing.assert_allclose(matrix @ matrix.T, np.eye(3), atol=1e-15)
    return matrix


def sphere(ax, xy, radius, color, depth):
    """Small vector spheres with restrained shading, never physical radii."""
    rgb = np.array(to_rgb(color))
    ax.add_patch(Circle(xy, radius, facecolor=rgb*.67, edgecolor=rgb*.48,
                        linewidth=.25, zorder=depth))
    for j in range(1, 13):
        t = j/13
        center = np.array(xy) + np.array([-.21, .23])*radius*t
        shade = rgb*(.72+.28*t) + (1-rgb)*(.36*t*t)
        ax.add_patch(Circle(center, radius*(1-.71*t), facecolor=shade,
                            edgecolor='none', zorder=depth+j*1e-6))


def draw_atoms(ax, atoms, matrix, origin, scale, center):
    projected = (np.array([a['xyz'] for a in atoms]) - center) @ matrix.T
    xy = projected[:, :2]*scale + origin
    bonds = []
    for i, a in enumerate(atoms):
        for j in range(i+1, len(atoms)):
            b = atoms[j]
            if a['element'] == b['element']:
                continue
            distance = np.linalg.norm(a['xyz']-b['xyz'])
            if distance < 3.3:
                assert a['plane']//5 == b['plane']//5, 'Bond crosses a van der Waals gap'
                bonds.append((i, j, distance))
                # Short depth-sorted pieces keep sticks behind foreground spheres.
                for t0, t1 in zip(np.linspace(0, 1, 13)[:-1], np.linspace(0, 1, 13)[1:]):
                    piece = np.array([xy[i]*(1-t0)+xy[j]*t0, xy[i]*(1-t1)+xy[j]*t1])
                    depth = 100 + projected[i, 2]*(1-(t0+t1)/2) + projected[j, 2]*(t0+t1)/2
                    ax.plot(*piece.T, color='#a6b2b6', linewidth=.16*scale,
                            solid_capstyle='round', zorder=depth)
    for i, atom in enumerate(atoms):
        sphere(ax, xy[i], scale*(.54 if atom['element'] == 'Bi' else .47),
               BI_COLOR if atom['element'] == 'Bi' else SE_COLOR, 100+projected[i, 2]+.55)
    return xy, bonds


def bracket(ax, x, lo, hi, label=None, fontsize=8.3):
    ax.plot([x-3, x, x, x-3], [lo, lo, hi, hi], color=INK, lw=.7, zorder=300)
    if label:
        ax.text(x+5, (lo+hi)/2, label, ha='left', va='center', fontsize=fontsize, zorder=300)


def draw_structure(scalar, planes):
    cell = lattice(scalar); c = cell[2, 2]
    fig = plt.figure(figsize=(6.3, 2.72))
    ax = fig.add_axes([0, 0, 1, 1]); ax.set(xlim=(0, 453.6), ylim=(0, 195.84), aspect='equal'); ax.axis('off')
    # Full repeat: oblique orthographic view preserves the 3D crystal metric.
    matrix = projection(-105, 12); scale = 5.0
    origin = np.array([82., 20.]); center = cell[0]+cell[1]
    atoms = display_cluster(planes, cell, {0, 1, 2})
    xy, bonds = draw_atoms(ax, atoms, matrix, origin, scale, center)
    def project(points):
        return (np.asarray(points)-center) @ matrix[:2].T*scale + origin
    # One conventional a x b x c cell, within the repeated basal patch.
    corners = np.array([i*cell[0]+j*cell[1]+k*cell[2] for k in (0, 1) for j in (0, 1) for i in (0, 1)])
    edges = [(0,1),(0,2),(1,3),(2,3),(4,5),(4,6),(5,7),(6,7),(0,4),(1,5),(2,6),(3,7)]
    for i, j in edges:
        ax.plot(*project(corners[[i,j]]).T, color='#45515b', lw=.55, zorder=250, alpha=.8)
    ax.text(8, 184, '(a)', fontsize=10, weight='bold')
    ax.text(29, 184, 'Hexagonal cell', fontsize=9.5)
    z = np.array([a['display_z'] for a in planes])*c
    for group in range(3):
        # Plane bounds at the basal-patch centre for a clean layer bracket.
        low, high = project([center+[0,0,z[group*5]], center+[0,0,z[group*5+4]]])[:,1]
        bracket(ax, 132, low, high, 'QL')
    gap_y = project([center+[0,0,(z[4]+z[5])/2]])[0,1]
    ax.annotate('van der Waals\ngap', xy=(107, gap_y), xytext=(154, gap_y+1), ha='left', va='center',
                fontsize=8.2, linespacing=1.15, zorder=300,
                arrowprops={'arrowstyle':'-', 'color':INK, 'lw':.65, 'shrinkA':3, 'shrinkB':0})
    # Projected c length is measured at one fixed basal location.
    lower, upper = project([center, center+cell[2]])[:,1]
    ax.annotate('', xy=(23, upper), xytext=(23, lower),
                arrowprops={'arrowstyle':'<->', 'color':INK, 'lw':.7, 'shrinkA':0, 'shrinkB':0})
    ax.text(12, (lower+upper)/2, rf'$c={c:g}\ \mathrm{{\AA}}$', rotation=90, va='center', ha='center', fontsize=8.5)
    # Basal vectors on the lower face of the outlined conventional cell.
    base = project([np.zeros(3)])[0]
    for vec, label, offset in [(cell[0], '$a$', (3,-6)), (cell[1], '$b$', (-3,-6))]:
        end = project([vec])[0]
        ax.annotate('', xy=end, xytext=base, zorder=301,
                    arrowprops={'arrowstyle':'-|>', 'color':INK, 'lw':.8, 'shrinkA':0, 'shrinkB':0, 'mutation_scale':7})
        ax.text(*((base+end)/2+offset), label, fontsize=9, ha='center', va='top', zorder=301)
    # Enlarged exact side projection: no artificial separation of the five planes.
    ax.text(238, 184, '(b)', fontsize=10, weight='bold')
    ax.text(260, 184, 'Quintuple layer', fontsize=9.5)
    side = projection(0, 0); large_scale = 12.0
    side_atoms = display_cluster(planes, cell, {0})
    side_origin = np.array([251., 57.]); side_center = np.array([0.,0.,z[0]])
    side_xy, side_bonds = draw_atoms(ax, side_atoms, side, side_origin, large_scale, side_center)
    for plane in range(5):
        ids = [i for i,a in enumerate(side_atoms) if a['plane'] == plane]
        p = side_xy[max(ids, key=lambda i: side_xy[i,0])]
        ax.plot([p[0]+7, 353], [p[1],p[1]], color='#7d8a91', lw=.55, zorder=300)
        ax.text(358, p[1], planes[plane]['element'], fontsize=9.5, weight='bold', va='center', zorder=300)
    bracket(ax, 390, side_xy[:,1].min(), side_xy[:,1].max())
    ax.text(399, side_xy[:,1].mean(), '5 atomic\nplanes', fontsize=8.2, va='center', linespacing=1.2)
    ax.annotate('', xy=(233, 145), xytext=(233, 112),
                arrowprops={'arrowstyle':'-|>', 'color':INK, 'lw':.8, 'mutation_scale':8})
    ax.text(232, 151, '$c$', ha='center', fontsize=10)
    ax.text(293, 37, 'View along $a$', ha='center', fontsize=8.3)
    sphere(ax, (271, 17), 4.8, BI_COLOR, 300); ax.text(281, 17, 'Bi', va='center', fontsize=10, weight='bold')
    sphere(ax, (320, 17), 4.2, SE_COLOR, 300); ax.text(330, 17, 'Se', va='center', fontsize=10, weight='bold')
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer(); text_bounds = []
    for text in ax.texts:
        bbox = text.get_window_extent(renderer)
        assert bbox.x0 >= 0 and bbox.y0 >= 0 and bbox.x1 <= fig.bbox.x1 and bbox.y1 <= fig.bbox.y1, text.get_text()
        text_bounds.append({'text':text.get_text(), 'bounds_px':list(bbox.bounds)})
    arrays = {'oblique_xyz_A':np.array([a['xyz'] for a in atoms]), 'oblique_xy_pt':xy,
              'oblique_bonds':np.array(bonds), 'side_xyz_A':np.array([a['xyz'] for a in side_atoms]),
              'side_xy_pt':side_xy, 'side_bonds':np.array(side_bonds)}
    details = {'oblique_azimuth_deg':-105, 'oblique_elevation_deg':12, 'side_view':'along positive Cartesian x, parallel to hexagonal a',
               'scale_pt_per_A':{'oblique':scale,'side':large_scale}, 'display_atom_counts':[len(atoms),len(side_atoms)],
               'display_bond_counts':[len(bonds),len(side_bonds)], 'text_bounds':text_bounds}
    return fig, arrays, details


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    source = {key: read_cif(path) for key, path in CIFS.items()}
    operations = source['Bi2Se3'][2]
    assert len(operations) == len(set(operations)) == 36
    assert digest(CIFS['Bi2Se3']) == digest(ROOT/'2D_Supplemental/data/Bi2Se3_reference.cif')
    records, arrays = {}, {}
    for key, (scalar, sites, own_ops) in source.items():
        atoms, multiplicities = expand(scalar, sites, own_ops or operations)
        expected = sorted(set(round(float((sign*Fraction(site['_atom_site_fract_z']) + shift) % 1), 12)
                              for site in sites for sign in (-1, 1)
                              for shift in (Fraction(0), Fraction(1, 3), Fraction(2, 3))))
        assert sorted(round(atom['fractional'][2], 12) for atom in atoms) == expected
        planes, checks = verified_planes(key, scalar, atoms)
        checks['periodic_neighbors'] = neighbor_check(atoms, lattice(scalar))
        if key == 'Bi2Se3':
            fig, display_arrays, details = draw_structure(scalar, planes)
            arrays.update(display_arrays)
        arrays[key+'_fractional'] = np.array([atom['fractional'] for atom in atoms])
        records[key] = {'cif':str(CIFS[key].relative_to(ROOT)), 'cif_sha256':digest(CIFS[key]),
                        'space_group':scalar['_space_group_name_H-M_alt'], 'IT_number':166,
                        'a_A':float(scalar['_cell_length_a']), 'c_A':float(scalar['_cell_length_c']),
                        'multiplicities':multiplicities, 'atoms':atoms, 'checks':checks}
    fig.savefig(ASSET, metadata={'Title':'Bi2Se3 reference crystal structure',
                                'Subject':'CIF-derived oblique cell and enlarged quintuple-layer side view'})
    fig.savefig(OUT/'ordered_layer_structures.svg')
    fig.savefig(OUT/'ordered_layer_structures.png', dpi=220)
    np.savez_compressed(OUT/'structure_arrays.npz', **arrays)
    receipt = {'scope':'Original CIF-based illustration; fixed reference coordinates, no refinement or model validation',
               'generator':str(Path(__file__).relative_to(ROOT)), 'generator_sha256':digest(Path(__file__)),
               'materials':records, 'view_settings':details,
               'display_origin_shift_fractional_z':1/6,
               'boundary_convention':'Conventional c repeat at gap centers; 2x2 basal patch includes boundary replicas. Thin outline is one a x b x c cell.',
               'bond_convention':'Bi-X pairs below 3.3 A only. All six periodic nearest neighbors verified before display cropping; finite patch omits bonds with an endpoint outside the view. No bonds across gaps.',
               'radii_A':{'Bi':.54,'Se':.47}, 'radii_meaning':'Display sizes only',
               'element_colors':{'Bi':BI_COLOR, 'Se':SE_COLOR},
               'contrast_revision':'Dark-blue Bi and gold Se; stronger hue and lightness contrast, bold plane labels and enlarged legend. Atom positions, displayed radii and bonds are unchanged.',
               'Te_convention':'Sequence verified using archived Te cell/sites and the Se CIF obverse R-3m operations. Te is not drawn.',
               'style_references':[
                   {'url':'https://www.nature.com/articles/s41467-019-09815-5/figures/1','used':'Inspected figure 1a: upright oblique stack, cell outline, atomic-plane labels. No artwork copied.'},
                   {'url':'https://pmc.ncbi.nlm.nih.gov/articles/PMC8061775/figure/materials-14-01763-f001/','used':'Inspected figure 1a,b: atom spheres, nearest-neighbor sticks, cell outline and QL bracket. No artwork copied.'}],
               'asset':str(ASSET.relative_to(ROOT)), 'asset_sha256':digest(ASSET)}
    (OUT/'verification.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({'asset':str(ASSET), 'checks':{key:record['checks'] for key,record in records.items()}}))


if __name__ == '__main__':
    main()
