"""Apply journal presentation to the author's restored Figure 1 geometry.

The archived drawing definitions supply the underlying geometry. Shared
reciprocal-panel fitting gives equal Ewald radii on the printed page. The
October 21 revision separates an off-Bragg lattice in (d) from the selected
reflection in (g). Omit printed origin labels and place basal arrows on the block
top faces. The single crystal carries the a/b labels; the 2D-powder crystallite retains the two basal arrows.
The accepted single-crystal lattice places one point on the Ewald sphere in (g).
The preceding reciprocal view (d) shows a rigidly rotated, off-condition lattice.
Other scientific geometry and detector pixels stay fixed.
The final export retains scientific symbols, material identifiers and panel
letters, with direct Ewald-sphere and Bragg-sphere callouts.
Displayed panel letters run down each column. Archived drawing keys stay fixed.
"""
from pathlib import Path
import hashlib
import copy
import json
import shutil
import numpy as np
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfdoc import PDFRadialShading, PDFExponentialFunction
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.graphics import renderPDF, renderSVG
from reportlab.graphics.shapes import String, Circle, Polygon, PolyLine, Rect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'output/advisor_oct21_revision_20261021/geometry/figure1'
OUT.mkdir(parents=True, exist_ok=True)
PDF = ROOT/'figures/intro/orientational_limits_reference_journal.pdf'
REFERENCE = ROOT/'output/figure1_redesign_v3/make_figure.py'
source = REFERENCE.read_text(encoding='utf-8')
definitions = source[:source.index('for letter,d in drawings.items():')]
reference = {'__file__': str(REFERENCE)}
exec(compile(definitions, str(REFERENCE), 'exec'), reference)
drawings = reference['drawings']

for name, filename in [('Sans', 'DejaVuSans.ttf'), ('Sans-Bold', 'DejaVuSans-Bold.ttf'),
                       ('Sans-Oblique', 'DejaVuSans-Oblique.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(ROOT/'output/figure1_journal/fonts'/filename)))

INK, TEAL, AMBER, BLUE = '#151515', '#087D88', '#C17A24', '#2467A5'
PALETTE = {'#183442': INK, '#15877e': TEAL, '#da942c': AMBER, '#428ec1': BLUE,
           '#62aa9e': TEAL, '#8b65a7': '#79529D', '#668897': INK}
W, H = 620, 502
PRINT_SCALE = 468/W  # Current manuscript: 6.5-inch text width.

clarity_checks = {}
selected_arrays = {}
sphere_surfaces = {}


def draw_sphere_surface(shape, canvas):
    """Shade the exact sphere silhouette without changing any scientific locus."""
    color = shape.strokeColor
    hue = np.array([color.red, color.green, color.blue])
    highlight = .92*np.ones(3)+.08*hue
    rim = .10*np.ones(3)+.65*hue
    canvas.saveState()
    clip = canvas.beginPath()
    clip.circle(shape.cx, shape.cy, shape.r)
    canvas.clipPath(clip, stroke=0, fill=0)
    canvas.setFillAlpha(.68 if hexcolor(color) == BLUE.lower() else .38)
    # A displaced light source and concentric outer rim create a round surface.
    # The highlight is a display cue, not scattering intensity.
    canvas.shade(PDFRadialShading(
        shape.cx-.30*shape.r, shape.cy+.34*shape.r, 0,
        shape.cx, shape.cy, shape.r,
        Function=PDFExponentialFunction(highlight.tolist(), rim.tolist(), 1.10),
        ColorSpace='DeviceRGB', Extend='[true true]'))
    canvas.restoreState()

def amend_annotated_geometry():
    """Apply only the lattice-example and crystallite-axis corrections."""
    # One regular reciprocal lattice is shared by the point-distribution and
    # outgoing-direction views. Scale all basis vectors together to place a
    # nonzero point exactly on the Ewald sphere, preserving every lattice angle.
    d = drawings['b']
    origin_xy = reference['proj'](np.zeros(3))
    d.contents[:] = [s for s in d.contents if not
                    (isinstance(s, Circle) and s.r < 10 and
                     not np.allclose([s.cx, s.cy], origin_xy))]
    # One periodic lattice, rotated as a whole, keeps every projected marker
    # clear of the sphere rim and incident arrow. No points are hand-shifted.
    basis_lengths = np.array([1.134847214541132, 1.4596576101915304,
                              2.444246823710921])
    lattice_basis = reference['rotz'](5.888530958710419) @ np.diag(basis_lengths)
    selected_index = np.array([-1, 1, 1])
    candidate = lattice_basis @ selected_index
    selection_scale = -2*np.dot(reference['ki'], candidate)/np.dot(candidate, candidate)
    assert selection_scale > 0
    lattice_basis *= selection_scale
    indices = np.array([[h, k, l] for l in range(2)
                        for h in [-1, 0, 1] for k in [-1, 0, 1]
                        if (h, k, l) != (0, 0, 0)])
    lattice = indices @ lattice_basis.T
    # This unlabelled vertical guide passes through axial lattice points.
    # Its removal leaves the reciprocal origin and incident beam as references.
    d.contents[:] = [shape for shape in d.contents if not (
        isinstance(shape, (PolyLine, Polygon))
        and hexcolor(shape.strokeColor) == '#668897')]
    separation = np.abs(np.linalg.norm(lattice-reference['C'], axis=1)-reference['K'])
    selected_mask = np.all(indices == selected_index, axis=1)
    assert selected_mask.sum() == 1
    assert separation[selected_mask].max() < 1e-12
    assert separation[~selected_mask].min() > .01
    for point in sorted(lattice, key=lambda q: q @ reference['DQ']):
        reference['dot'](d, reference['proj'](point), 2.25, '#62AA9E', '#FFFFFF', .55)
    selected_arrays['single_crystal_lattice'] = lattice
    selected_arrays['single_crystal_indices'] = indices
    selected_arrays['single_crystal_basis'] = lattice_basis
    selected_arrays['single_crystal_selected'] = lattice[selected_mask][0]
    clarity_checks['single_crystal_lattice'] = {
        'basis': lattice_basis.tolist(), 'point_count': len(lattice),
        'unlabelled_vertical_guide_removed': True,
        'uniform_basis_scale': float(selection_scale),
        'selected_index': selected_index.tolist(),
        'selected_ewald_error': float(separation[selected_mask].max()),
        'minimum_other_ewald_radial_separation': float(separation[~selected_mask].min()),
        'selected_nonzero_points': 1,
    }

    specimen_proj = lambda p: np.asarray(p) @ reference['PR'].T*40+np.array([114, 84])
    for letter in ['a', 'f']:
        d = drawings[letter]
        # Basal arrows share the normal origin on each crystallite.
        if letter == 'a':
            centers = [(np.array([0., 0., .34]), np.eye(3), 1.65, .72)]
        else:
            centers = [(np.array([x, y, .12]), reference['rotz'](az), .8, .2)
                       for (x, y), az in zip(
                           [(-1.28, -.76), (-.12, -.78), (1.12, -.7),
                            (-1.18, .52), (0., .5), (1.22, .54)],
                           [12, 72, 138, 44, 116, 163])]
        basal_lines = [s for s in d.contents if isinstance(s, PolyLine)
                       and hexcolor(s.strokeColor) == '#da942c']
        for line, (center, rotation, size, thick) in zip(basal_lines, centers):
            top = center+rotation @ np.array([0, 0, thick/2+.02])
            line.points[:2] = specimen_proj(top).tolist()
        selected_index = 0 if letter == 'a' else 2
        center, rotation, size, thick = centers[selected_index]
        top = center+rotation @ np.array([0, 0, thick/2+.02])
        old_lines = ([shape for shape in d.contents if isinstance(shape, PolyLine)
                      and hexcolor(shape.strokeColor) in ['#da942c', '#15877e']]
                     if letter == 'a' else [basal_lines[selected_index]])
        for old_line in old_lines:
            endpoint = np.asarray(old_line.points[-2:])
            old_head = next(shape for shape in d.contents
                            if isinstance(shape, Polygon)
                            and hexcolor(shape.fillColor) in ['#da942c', '#15877e']
                            and np.allclose(shape.points[:2], endpoint))
            d.contents.remove(old_line)
            d.contents.remove(old_head)
        # Both arrowheads terminate at the top-face edge in their own basal
        # direction. The 0.02 offset keeps the lines clear of the face fill.
        a_end = top+rotation[:, 0]*(size/2)
        b_end = top+rotation[:, 1]*(size/2)
        for endpoint in [a_end, b_end]:
            reference['arrow'](d, specimen_proj(top), specimen_proj(endpoint),
                               '#DA942C', 1.6, 4.3 if letter == 'a' else 3.5)
        if letter == 'a':
            for shape in d.contents:
                if isinstance(shape, String) and shape.text in ['a', 'b']:
                    local = ([.43, -.34, 0] if shape.text == 'a'
                             else [-.43, .22, 0])
                    shape.x, shape.y = specimen_proj(top+rotation @ local)
                    shape.fillColor = HexColor('#DA942C')
        else:
            selected_arrays['f_labeled_basal_axes'] = np.array([top, a_end, b_end])
        local_endpoints = (np.array([a_end, b_end])-top) @ rotation
        np.testing.assert_allclose(local_endpoints,
                                   [[size/2, 0, 0], [0, size/2, 0]], atol=1e-12)
        selected_arrays[f'{letter}_basal_axes_on_top_face'] = np.array([top, a_end, b_end])
        clarity_checks[f'{letter}_basal_axes'] = {
            'tails_share_crystallite_normal_origin': True,
            'arrowheads_at_top_face_edges': True,
            'basal_axes_share_color': True,
            'selected_crystallite_b_added': letter == 'f',
            'basal_axis_lengths': [size/2, size/2],
            'labeled_crystallite_index': 2 if letter == 'f' else 0,
        }

def clean_reciprocal_panel(drawing, letter, panel_scale):
    """Change graphic hierarchy while retaining the reference coordinates."""
    unit = panel_scale * PRINT_SCALE
    origin_xy = reference['proj'](np.zeros(3))
    center_xy = reference['proj'](reference['C'])
    axial_xy = [reference['proj']([0, 0, z]) for z in reference['levels']]
    markers = []
    replacements = []
    hidden_guides = 0
    surfaces = []
    origin_marker = None
    for shape in drawing.contents:
        if isinstance(shape, String):
            continue
        if getattr(shape, 'strokeDashArray', None):
            # Shading now conveys spherical depth without equatorial guides.
            shape.strokeOpacity = 0
            shape.strokeWidth = .4/unit
            hidden_guides += 1
        if isinstance(shape, Circle) and shape.r > 10:
            shape.fillOpacity = 0
            surfaces.append({'center': [shape.cx, shape.cy], 'radius': shape.r,
                             'color': hexcolor(shape.strokeColor)})
            if np.allclose([shape.cx, shape.cy], center_xy, atol=1e-12):
                shape.fillColor = HexColor(BLUE)
                shape.strokeWidth = .55/unit
                shape.strokeOpacity = .48
            else:
                shape.strokeWidth = .5/unit
                shape.strokeOpacity = .48
        if (letter == 'd' and isinstance(shape, PolyLine)
                and len(shape.points) == 4
                and hexcolor(shape.strokeColor) in [TEAL.lower(), AMBER.lower()]):
            # Re-render the same exact locus with near/far defined about E.
            shape.strokeOpacity = 0
        if isinstance(shape, Circle) and shape.r < 10:
            xy = np.array([shape.cx, shape.cy])
            if np.allclose(xy, center_xy, atol=1e-12):
                continue
            if np.allclose(xy, origin_xy, atol=1e-12):
                if letter == 'd':
                    origin_marker = shape
                    shape.r = 2.2/unit
                    shape.fillColor = HexColor('#FFFFFF')
                    shape.strokeColor = HexColor(INK)
                    shape.strokeWidth = .65/unit
                    shape.fillOpacity = shape.strokeOpacity = 1
                else:
                    shape.fillOpacity = 0
                    shape.strokeOpacity = 0
                continue
            selected = (hexcolor(shape.fillColor) == '#000000' or
                        (letter == 'b' and np.allclose(
                            xy, reference['proj'](selected_arrays['single_crystal_selected']),
                            atol=1e-12, rtol=0)))
            axial = letter == 'g' and any(np.allclose(xy, p, atol=1e-12) for p in axial_xy)
            if axial:
                radius = (2.6 if selected else 2.25)/unit
                vertices = np.array([[0, radius], [radius, 0], [0, -radius], [-radius, 0]]) + xy
                diamond = Polygon(vertices.reshape(-1).tolist(),
                                  fillColor=HexColor(INK if selected else '#FFFFFF'),
                                  strokeColor=HexColor('#FFFFFF' if selected else '#63717B'),
                                  strokeWidth=(.7 if selected else .65)/unit)
                replacements.append((shape, diamond))
                np.testing.assert_allclose(vertices.mean(axis=0), xy, atol=1e-12)
            elif selected:
                shape.r = 2.55/unit
                shape.fillColor = HexColor(INK)
                shape.strokeColor = HexColor('#FFFFFF')
                shape.strokeWidth = .75/unit
            else:
                shape.r = (1.7 if letter == 'b' else 1.0)/unit
                shape.fillColor = HexColor('#596A75' if letter == 'b' else '#91A0AA')
                shape.strokeColor = HexColor('#596A75' if letter == 'b' else '#FFFFFF')
                shape.strokeWidth = (0 if letter == 'b' else .3)/unit
            markers.append({'xy': xy.tolist(), 'selected': selected, 'axial': axial})
    for old, new in replacements:
        drawing.contents[drawing.contents.index(old)] = new

    if letter == 'd':
        for index, (z, hue) in enumerate(zip(reference['levels'], [TEAL, AMBER])):
            radius = np.hypot(reference['RING'], z)
            points = reference['selected_circle'](radius)
            selected_arrays[f'circle_{index}'] = points
            depth = (points-reference['C']) @ reference['DQ']
            error = np.max(np.abs(np.linalg.norm(points-reference['C'], axis=1)-reference['K']))
            assert error < 1e-12
            # Consecutive segments share endpoints. Dash the far half only.
            front = (depth[:-1]+depth[1:]) >= 0
            edges = np.r_[0, np.flatnonzero(front[1:] != front[:-1])+1, len(front)]
            for a, b in zip(edges[:-1], edges[1:]):
                curve = PolyLine(reference['proj'](points[a:b+1]).reshape(-1).tolist(),
                                 strokeColor=HexColor(hue),
                                 strokeWidth=(1.65 if front[a] else 1.1)/unit,
                                 strokeOpacity=1)
                if not front[a]:
                    curve.strokeDashArray = [3.0/unit, 2.0/unit]
                drawing.add(curve)
        # Foreground the coordinate origin at the incident-arrow tip and the
        # common Bragg-sphere center. Surface highlights are only shading.
        assert origin_marker is not None
        drawing.contents.remove(origin_marker)
        drawing.add(origin_marker)
        bragg_centers = np.array([s['center'] for s in surfaces
                                  if not np.allclose(s['center'], center_xy)])
        np.testing.assert_allclose(bragg_centers, np.tile(origin_xy, (2, 1)), atol=1e-12)
        np.testing.assert_allclose([origin_marker.cx, origin_marker.cy], origin_xy, atol=1e-12)

    labels = {shape.text: shape for shape in drawing.contents if isinstance(shape, String)}
    # The incident arrow and retained origin marker identify the origin.
    drawing.contents.remove(labels['O'])
    labels['Q'].x += 5/panel_scale
    labels['Q'].y += 3/panel_scale
    labels['Q'].fontSize = 10.5/panel_scale
    labels['k'].x, labels['k'].y = (origin_xy+center_xy)/2 + [-20, -12]
    if letter == 'd':
        labels['k'].x -= 17/panel_scale
    labels['k'].fontSize = 10.5/panel_scale
    for base, sub in [('Q', 'z'), ('k', 'i')]:
        labels[sub].fontSize = 7.7/panel_scale
        labels[sub].x = labels[base].x + pdfmetrics.stringWidth(base, labels[base].fontName, labels[base].fontSize)
        labels[sub].y = labels[base].y-labels[base].fontSize*.23
    expected_selected = {'b': 1, 'd': 0, 'g': 5}[letter]
    assert sum(m['selected'] for m in markers) == expected_selected
    if letter == 'b':
        point_styles = [(shape.r, hexcolor(shape.fillColor),
                         hexcolor(shape.strokeColor), shape.strokeWidth)
                        for shape in drawing.contents
                        if isinstance(shape, Circle) and shape.r < 10
                        and not np.allclose([shape.cx, shape.cy], origin_xy)
                        and not np.allclose([shape.cx, shape.cy], center_xy)
                        and hexcolor(shape.fillColor) != INK.lower()]
        assert len(point_styles) == 16 and len(set(point_styles)) == 1
        clarity_checks['panel_b_unselected_point_style'] = {
            'count': len(point_styles), 'fill': point_styles[0][1],
            'outline_width': point_styles[0][3],
        }
        emphasis['b']['selected_points'] = 1
    assert not any(isinstance(shape, String) and shape.text == 'O'
                   for shape in drawing.contents)
    if letter == 'g':
        assert sum(m['axial'] for m in markers) == 2
        assert sum(m['selected'] and not m['axial'] for m in markers) == 4
    clarity_checks[letter] = {'reference_markers': markers,
                              'hidden_spherical_guides': hidden_guides,
                              'origin_marker_removed': letter != 'd',
                              'visible_origin_marker': ({'xy': origin_xy.tolist(),
                                  'printed_radius_pt': origin_marker.r*unit,
                                  'printed_outline_pt': origin_marker.strokeWidth*unit,
                                  'fill': '#FFFFFF', 'outline': INK,
                                  'matches_both_bragg_centers': True} if letter == 'd' else None),
                              'physical_coordinates_preserved': letter != 'b'}
    sphere_surfaces[letter] = surfaces

def hexcolor(c):
    return '#'+''.join(f'{round(v*255):02x}' for v in (c.red, c.green, c.blue))

def geometry(drawing):
    result = []
    for shape in drawing.contents:
        if isinstance(shape, String):
            continue
        values = shape.getProperties()
        result.append({'type': type(shape).__name__, **{key: values[key] for key in
                       ['points', 'cx', 'cy', 'r', 'x', 'y', 'width', 'height', 'transform']
                       if key in values}})
    return json.dumps(result, sort_keys=True)

def remove_redundant_arrows():
    """Remove the two approved arrow groups without moving retained artwork."""
    d = drawings['d']
    vertical = [shape for shape in d.contents
                if isinstance(shape, (PolyLine, Polygon))
                and hexcolor(shape.strokeColor) == '#668897']
    assert len(vertical) == 2  # One shaft and its arrowhead.
    for shape in vertical:
        d.contents.remove(shape)

    d = drawings['f']
    basal_lines = [shape for shape in d.contents if isinstance(shape, PolyLine)
                   and hexcolor(shape.strokeColor) == '#da942c']
    assert len(basal_lines) == 7
    proj = lambda p: np.asarray(p) @ reference['PR'].T*40+np.array([114, 84])
    labeled_endpoints = proj(selected_arrays['f_labeled_basal_axes'][1:])
    removed_basal = []
    for line in basal_lines:
        endpoint = np.asarray(line.points[-2:])
        if any(np.allclose(endpoint, p, atol=1e-12) for p in labeled_endpoints):
            continue
        head = next(shape for shape in d.contents if isinstance(shape, Polygon)
                    and hexcolor(shape.fillColor) == '#da942c'
                    and np.allclose(shape.points[:2], endpoint, atol=1e-12))
        removed_basal.append({'shaft': line.points.copy(), 'head': head.points.copy()})
        d.contents.remove(line)
        d.contents.remove(head)
    assert len(removed_basal) == 5
    normals = [shape for shape in d.contents if isinstance(shape, PolyLine)
               and hexcolor(shape.strokeColor) == '#183442']
    assert len(normals) == 6
    return {'d_vertical_arrow_removed': True,
            'd_removed_shapes': [s.points.copy() for s in vertical],
            'f_unlabeled_basal_arrows_removed': removed_basal,
            'f_labeled_basal_arrows_retained': 2,
            'f_black_normal_arrows_retained': len(normals)}

archived_geometry = {letter: geometry(d) for letter, d in drawings.items()}
amend_annotated_geometry()
previous_geometry = {letter: geometry(d) for letter, d in drawings.items()}
bounds = {letter: d.getBounds() for letter, d in drawings.items()}
# The reference used the same K in all panels, but fitting each panel separately
# made the displayed radii unequal. One bounding box preserves the reference
# camera and every coordinate while fixing this presentation inconsistency.
# Fit from the unchanged powder panels, so the new single-crystal example
# cannot translate any existing panel. Its full marker extent fits this box.
reciprocal_bounds = np.asarray([bounds[letter] for letter in ['d', 'g']])
shared_reciprocal_bounds = (reciprocal_bounds[:, 0].min(), reciprocal_bounds[:, 1].min(),
                            reciprocal_bounds[:, 2].max(), reciprocal_bounds[:, 3].max())
# Capture bounds before removing arrows to preserve every panel's placement.
arrow_removals = remove_redundant_arrows()
baseline = {letter: geometry(d) for letter, d in drawings.items()}
placements = {}
emphasis = {}
for letter, d in drawings.items():
    x0, y0, x1, y1 = shared_reciprocal_bounds if letter in ['b', 'd', 'g'] else bounds[letter]
    box = [x0-3, y0-3, x1+3, y1+3]
    s = min(214/(box[2]-box[0]), 126/(box[3]-box[1]))
    placements[letter] = {'bounds': box, 'scale': s}
    emphasis[letter] = {'selected_points': 0, 'intersection_segments': 0, 'faded_guides': 0}
    labels = []
    for shape in d.contents:
        if isinstance(shape, String):
            labels.append(shape)
            shape.fontName = 'Sans'
            shape.fontSize = (8.8 if shape.text in ['z', 'i'] else 12)/s
            shape.fillColor = HexColor(PALETTE.get(hexcolor(shape.fillColor), INK))
            if shape.text in ['a', 'b', 'c', 'Q']:
                shape.fontName = 'Sans-Oblique'
            elif shape.text == 'k':
                shape.fontName = 'Sans-Bold'
            continue
        selected_point = (isinstance(shape, Circle) and 2.5 < shape.r < 10
                          and hexcolor(shape.fillColor) == '#183442')
        intersection_segment = (letter == 'd' and isinstance(shape, PolyLine)
                                and len(shape.points) == 4
                                and hexcolor(shape.strokeColor) in ['#15877e', '#da942c'])
        # Facet shading is cosmetic; all specimen vertices and arrow endpoints
        # remain the author's original values.
        if isinstance(shape, Polygon) and hexcolor(shape.strokeColor) == '#236457':
            tone = .46 + .38*shape.fillColor.green
            shape.fillColor = HexColor('#'+''.join(f'{round(v*255):02x}' for v in
                                                  [tone*.94, tone, tone*1.02]))
            shape.strokeColor = HexColor('#53636A')
        for attr in ['strokeColor', 'fillColor']:
            value = getattr(shape, attr, None)
            if value is not None and hexcolor(value) in PALETTE:
                setattr(shape, attr, HexColor(PALETTE[hexcolor(value)]))
        # Keep fine construction lines reproducible at the current print size.
        if hasattr(shape, 'strokeWidth') and (not isinstance(shape, Circle) or shape.r > 10):
            shape.strokeWidth = max(shape.strokeWidth, .5/(s*PRINT_SCALE))
        if selected_point:
            shape.fillColor = HexColor('#000000')
            shape.strokeWidth = .85
            emphasis[letter]['selected_points'] += 1
        if intersection_segment:
            shape.strokeWidth *= 1.3
            emphasis[letter]['intersection_segments'] += 1
        if getattr(shape, 'strokeDashArray', None):
            shape.strokeOpacity *= .60
            emphasis[letter]['faded_guides'] += 1
    # Re-space only typographic subscripts after changing font metrics.
    if letter == 'd':
        beam_label = next(x for x in labels if x.text == 'k')
        beam_label.x -= 23
        beam_label.y += 7
    for base, sub in [('Q', 'z'), ('k', 'i')]:
        main = next((x for x in labels if x.text == base), None)
        small = next((x for x in labels if x.text == sub), None)
        if main is not None and small is not None:
            small.x = main.x + pdfmetrics.stringWidth(base, main.fontName, main.fontSize)
            small.y = main.y-main.fontSize*.23
    for label in labels:
        if label.text == 'O':
            label.y -= 4
    assert geometry(d) == baseline[letter], f'Geometry changed in panel {letter}'
    if letter in ['b', 'd', 'g']:
        # Existing incident arrows still run from the Ewald center -ki to O.
        ex, ey = reference['proj'](reference['C'])
        d.add(Circle(ex, ey, 1.7, fillColor=HexColor(BLUE), strokeColor=HexColor(BLUE), strokeWidth=.5))
        if letter == 'b':
            # Keep the label on white space, with a short leader to the surface.
            # Dark ink stays legible independently of the blue sphere shading.
            label_x, label_y = ex+30/s, ey+50/s
            radius = reference['K']*reference['scale']
            d.add(PolyLine([label_x-3/s, label_y-3/s,
                            ex+.25*radius, ey+np.sqrt(1-.25**2)*radius],
                           strokeColor=HexColor('#63717B'), strokeWidth=.45/s))
            d.add(String(label_x, label_y, 'Ewald sphere', fontName='Sans',
                         fontSize=10/s, fillColor=HexColor(INK)))
        clean_reciprocal_panel(d, letter, s)
        for label in list(d.contents):
            if isinstance(label, String) and label.text == 'Q':
                label.text = 'G' if letter == 'g' else ''
                advance = pdfmetrics.stringWidth('G', label.fontName, label.fontSize)
                for sublabel in d.contents:
                    if isinstance(sublabel, String) and sublabel.text == 'z':
                        sublabel.text = 'z' if letter == 'g' else ''
                        sublabel.x = label.x + advance
        if letter == 'd':
            ox, oy = reference['proj'](np.zeros(3))
            d.add(String(ox+64/s, oy+78/s, 'Bragg spheres', fontName='Sans',
                         fontSize=10/s, fillColor=HexColor(INK), textAnchor='end'))
            bragg_radius = np.hypot(reference['RING'], reference['levels'][-1])*reference['scale']
            d.add(PolyLine([ox+40/s, oy+73/s,
                            ox+bragg_radius/np.sqrt(2), oy+bragg_radius/np.sqrt(2)],
                           strokeColor=HexColor('#63717B'), strokeWidth=.45/s))
    # SVGs retain the coordinate paths for inspection. The PDF-only shading
    # underlay is deliberately absent from these geometry previews.


# New top-right panel: exactly the same sphere, camera and lattice as b.
# The shared lattice and selected point remain beneath the vector triangle.
d = copy.deepcopy(drawings['b'])
s = placements['b']['scale']
unit = s*PRINT_SCALE
ex, ey = reference['proj'](reference['C'])
leader_start = np.array([ex+27/s, ey+47/s])
d.contents[:] = [shape for shape in d.contents if not (
    (isinstance(shape, String) and shape.text == 'Ewald sphere') or
    (isinstance(shape, PolyLine) and len(shape.points) == 4 and
     np.allclose(shape.points[:2], leader_start)))]
q = selected_arrays['single_crystal_selected']
ki = reference['ki']; kf = ki+q
origin_xy = reference['proj'](np.zeros(3))
center_xy = reference['proj'](reference['C'])
selected_xy = reference['proj'](q)
# Give both incident arrows the same contrast treatment and dark direct label.
for target in [drawings['b'], d]:
    target.contents[:] = [shape for shape in target.contents if not (
        (isinstance(shape, String) and shape.text in ['k', 'i']) or
        (isinstance(shape, PolyLine) and len(shape.points) == 4 and
         np.allclose(shape.points, np.r_[center_xy, origin_xy])) or
        (isinstance(shape, Polygon) and hexcolor(shape.fillColor) == BLUE.lower()
         and np.allclose(shape.points[:2], origin_xy)))]

# Line patterns identify each vector without color. Pattern lengths are in
# printed points; the arrowheads remain solid and all endpoints stay fixed.
def contrast_arrow(target, start, end, hue, pattern=()):
    for color, width, head in [('#FFFFFF', 2.4, 4.8), (hue, 1.4, 4.2)]:
        reference['arrow'](target, start, end, color, width/unit, head/unit)
        if pattern:
            target.contents[-2].strokeDashArray = [length/unit for length in pattern]

contrast_arrow(drawings['b'], center_xy, origin_xy, BLUE)
for start, end, hue, pattern in [(center_xy, origin_xy, BLUE, ()),
                                (center_xy, selected_xy, '#B74C38', (6, 3)),
                                (origin_xy, selected_xy, AMBER, (6, 2, 1, 2))]:
    contrast_arrow(d, start, end, hue, pattern)

# Dark, larger labels sit clear of the lattice markers, vector shafts and rim.
ki_label = (center_xy+origin_xy)/2 + np.array([-28/s, -6/s])
kf_label = (center_xy+selected_xy)/2 + np.array([-28/s, 9/s])
g_label = (origin_xy+selected_xy)/2 + np.array([-14/s, -8/s])
for target, position, subscript in [(drawings['b'], ki_label, 'i'),
                                    (d, ki_label, 'i'), (d, kf_label, 'f')]:
    target.add(String(*position, 'k', fontName='Sans-Bold', fontSize=12/s,
                      fillColor=HexColor(INK)))
    target.add(String(position[0]+pdfmetrics.stringWidth('k','Sans-Bold',12/s),
                      position[1]-2.6/s, subscript, fontName='Sans', fontSize=8.8/s,
                      fillColor=HexColor(INK)))
d.add(String(*g_label, 'G', fontName='Sans-Bold', fontSize=12/s,
             fillColor=HexColor(INK)))
d.add(Circle(*origin_xy, 2.2/unit, fillColor=HexColor('#FFFFFF'),
             strokeColor=HexColor(INK), strokeWidth=.65/unit))
d.add(Circle(*selected_xy, 2.55/unit, fillColor=HexColor(INK),
             strokeColor=HexColor('#FFFFFF'), strokeWidth=.75/unit))
drawings['selection'] = d
placements['selection'] = copy.deepcopy(placements['b'])
sphere_surfaces['selection'] = copy.deepcopy(sphere_surfaces['b'])
selected_arrays.update(selection_incident=ki, selection_outgoing=kf,
                      selection_reciprocal=q, selection_center=reference['C'],
                      selection_origin=np.zeros(3), selection_camera=reference['PQ'])
selection_errors = {
    'elastic_equal_magnitudes': float(abs(np.linalg.norm(kf)-np.linalg.norm(ki))),
    'sphere_hit': float(abs(np.linalg.norm(q-reference['C'])-reference['K'])),
    'vector_closure': float(np.linalg.norm(ki+q-kf)),
    'projected_vector_closure': float(np.linalg.norm(
        (origin_xy-center_xy)+(selected_xy-origin_xy)-(selected_xy-center_xy))),
    'regular_lattice': float(np.max(abs(selected_arrays['single_crystal_lattice']-
        selected_arrays['single_crystal_indices']@selected_arrays['single_crystal_basis'].T))),
    'matching_b_sphere_radius': float(abs(
        sphere_surfaces['selection'][0]['radius']-sphere_surfaces['b'][0]['radius']))}
assert max(selection_errors.values()) < 1e-12
assert (q-reference['C']) @ reference['DQ'] > 0
clarity_checks['selection'] = {'geometry_errors': selection_errors,
    'same_sphere_camera_lattice_as_b': True,
    'point_on_near_hemisphere': True,
    'projected_kf_length_pt': float(np.linalg.norm(selected_xy-center_xy)*unit),
    'label_positions': {'k_i': ki_label.tolist(), 'k_f': kf_label.tolist(),
                        'G': g_label.tolist()},
    'label_size_print_pt': 12*PRINT_SCALE, 'label_color': INK,
    'arrow_width_print_pt': 1.4, 'arrow_white_outline_print_pt': 2.4,
    'vector_line_styles': {'k_i': 'solid', 'k_f': 'long-dashed', 'G': 'dash-dot'},
    'dash_patterns_print_pt': {'k_i': [], 'k_f': [6, 3], 'G': [6, 2, 1, 2]},
    'solid_arrowheads': True, 'panel_b_matching_incident_style': True,
    'labels': ['k_i', 'k_f', 'G'], 'vector_definitions_in_caption': True, 'origin_marker': 'open', 'selected_marker': 'black with white edge'}
# The first single-crystal reciprocal view is deliberately off Bragg. Rotate
# its complete lattice rigidly after preserving the on-Bragg construction in g.
# The same basis lengths, interaxial angles, camera and Ewald sphere are used.
off_rotation = reference['rotz'](12.)
off_basis = off_rotation @ selected_arrays['single_crystal_basis']
off_points = selected_arrays['single_crystal_indices'] @ off_basis.T
target = drawings['b']
target.contents[:] = [shape for shape in target.contents if not (
    isinstance(shape, Circle) and shape.r < 10
    and not np.allclose([shape.cx, shape.cy], origin_xy)
    and not np.allclose([shape.cx, shape.cy], center_xy))]
for point in sorted(off_points, key=lambda value: value @ reference['DQ']):
    target.add(Circle(*reference['proj'](point), 1.7/unit,
                     fillColor=HexColor('#596A75'), strokeColor=HexColor('#596A75'),
                     strokeWidth=0))
# Every possible elastic Bragg hit has |G| <= 2k. The inverse-basis row norms
# therefore bound all integer indices needed for an exhaustive finite check.
index_bounds = np.ceil(2*reference['K']*np.linalg.norm(np.linalg.inv(off_basis), axis=1)).astype(int)
all_indices = np.array([[h, k, l]
    for h in range(-index_bounds[0], index_bounds[0]+1)
    for k in range(-index_bounds[1], index_bounds[1]+1)
    for l in range(-index_bounds[2], index_bounds[2]+1)
    if (h, k, l) != (0, 0, 0)])
all_points = all_indices @ off_basis.T
reachable = all_points[np.linalg.norm(all_points, axis=1) <= 2*reference['K']+1e-12]
off_miss = np.abs(np.linalg.norm(reachable-reference['C'], axis=1)-reference['K'])
assert off_miss.min() > 1e-3
metric_error = float(np.max(abs(off_basis.T@off_basis-selected_arrays['single_crystal_basis'].T@selected_arrays['single_crystal_basis'])))
assert metric_error < 1e-12
selected_arrays.update(off_bragg_rotation=off_rotation, off_bragg_basis=off_basis,
                       off_bragg_lattice=off_points, off_bragg_reachable_lattice=reachable)
clarity_checks['off_bragg_panel_d'] = {'rotation_deg_about_z': 12.,
    'basis_metric_error': metric_error, 'index_bounds': index_bounds.tolist(),
    'reachable_nonzero_point_count': len(reachable), 'sphere_hits': int(np.sum(off_miss < 1e-12)),
    'minimum_radial_miss': float(off_miss.min()), 'uniform_point_count': len(off_points),
    'uniform_marker_radius_print_pt': 1.7, 'uniform_marker_fill': '#596A75'}
clarity_checks['selection']['same_sphere_camera_lattice_as_b'] = False
clarity_checks['selection']['same_lattice_metric_different_orientation'] = True
clarity_checks['b']['reference_markers'] = [
    {'xy': reference['proj'](point).tolist(), 'selected': False, 'axial': False}
    for point in off_points]
clarity_checks['panel_b_unselected_point_style'].update(count=len(off_points))
emphasis['b']['selected_points'] = 0
# Restore the two direct sphere callouts requested in the October 21 notes.
text_removals = {}
retained_labels = {}
leader_removals = {}
for letter, drawing in drawings.items():
    removed_labels = [shape for shape in drawing.contents if isinstance(shape, String)
                      and shape.text == '']
    text_removals[letter] = [shape.text for shape in removed_labels]
    leader_removals[letter] = []
    drawing.contents[:] = [shape for shape in drawing.contents
                           if shape not in removed_labels]
    retained_labels[letter] = [shape.text for shape in drawing.contents if isinstance(shape, String)]
    renderSVG.drawToFile(drawing, str(OUT/f'panel_{letter}_geometry.svg'))


c = canvas.Canvas(str(PDF), pagesize=(W, H), pageCompression=1)
c.setTitle('Diffraction across three orientational limits')

def text(x, top, value, size=12, bold=False):
    c.setFillColor(HexColor(INK))
    c.setFont('Sans-Bold' if bold else 'Sans', size)
    c.drawString(x, H-top-size*.82, value)

def flow_arrow(x0, x1, top):
    """A reading-order annotation in the gutter, outside the scientific panels."""
    y = H-top
    c.setStrokeColor(HexColor('#53636A'))
    c.setLineWidth(.9)
    c.line(x0, y, x1, y)
    c.line(x1-3.8, y+2.5, x1, y)
    c.line(x1-3.8, y-2.5, x1, y)

detectors = {}
for row, (top, title, letters) in enumerate(zip([28, 176, 324],
        ['Single crystal', '3D powder', '2D powder'],
        [('a', 'b', 'selection'), ('c', 'd', 'e'), ('f', 'g', 'h')])):
    flow_arrow(236, 264, top+82)
    flow_arrow(420, 449, top+82)
    for col, letter in enumerate(letters):
        x, y = [12, 232, 438][col], top+18
        if letter is None:
            continue
        display_letter = {'a':'a', 'b':'d', 'selection':'g', 'c':'b', 'd':'e',
                          'e':'h', 'f':'c', 'g':'f', 'h':'i'}[letter]
        text(x, y, f'({display_letter})', 12, True)
        if letter in drawings:
            x0, y0, x1, y1 = placements[letter]['bounds']
            s = placements[letter]['scale']
            px = x+(214-s*(x1-x0))/2
            py = H-y-126+(126-s*(y1-y0))/2
            c.saveState()
            c.translate(px-s*x0, py-s*y0)
            c.scale(s, s)
            # Paint translucent surfaces from largest to smallest before any
            # arrows, markers or selected curves, preserving their contrast.
            spheres = [shape for shape in drawings[letter].contents
                       if isinstance(shape, Circle) and shape.r > 10]
            for sphere in sorted(spheres, key=lambda shape: -shape.r):
                draw_sphere_surface(sphere, c)
            renderPDF.draw(drawings[letter], c, 0, 0)
            c.restoreState()
        else:
            filename = 'detector_3d_powder_hbn.png' if letter == 'e' else 'detector_2d_powder_biggerB_4deg_2m.png'
            src = ROOT/'figures/intro'/filename
            original = Image.open(src).convert('RGBA')
            crop = (21, 21, 411, 419) if letter == 'e' else (0, 0, original.width, original.height)
            im = original.crop(crop)
            assert np.array_equal(np.asarray(im), np.asarray(original)[crop[1]:crop[3], crop[0]:crop[2]])
            s = min(125/im.width, 125/im.height)
            width, height = im.width*s, im.height*s
            image_x = x+23+(125-width)/2
            image_y = H-y-126+(125-height)/2
            c.drawImage(ImageReader(im), image_x, image_y, width, height, mask='auto')
            c.saveState()
            c.setFillColor(HexColor('#FFFFFF'))
            c.setFont('Sans', 11)
            c.drawRightString(image_x+width-6, image_y+8,
                              'h-BN' if letter == 'e' else 'PbI\u2082')
            c.restoreState()
            detectors[letter] = {'source_sha256': hashlib.sha256(src.read_bytes()).hexdigest(),
                                 'crop': crop, 'retained_pixels_unchanged': True}
c.showPage()
c.save()
reciprocal_scales = [placements[letter]['scale'] for letter in ['b', 'selection', 'd', 'g']]
assert np.ptp(reciprocal_scales) < 1e-14
ewald_radii = [reference['K']*reference['scale']*s for s in reciprocal_scales]
assert np.ptp(ewald_radii) < 1e-12
assert np.max(np.abs(reference['C']+reference['ki'])) < 1e-12
assert abs(np.linalg.norm(reference['C'])-reference['K']) < 1e-12
report = {
    'reference': str(REFERENCE.relative_to(ROOT)),
    'reference_source_sha256': hashlib.sha256(REFERENCE.read_bytes()).hexdigest(),
    'physical_geometry_unchanged': False,
    'annotated_geometry_changes': 'Panel d rigidly rotates the accepted lattice by 12 degrees about z and has no nonzero Ewald hit. Panel g preserves the accepted on-Bragg lattice and wavevector triangle. Lattice metrics, other panels and detector pixels are preserved.',
    'previous_render_geometry_unchanged': False,
    'presentation_changes': 'All panel-d Bragg markers share one style. Direct Ewald sphere and Bragg spheres callouts are restored. Column-order letters and other panel styling remain.',
    'removed_text': text_removals,
    'retained_scientific_labels': retained_labels,
    'removed_label_leaders': leader_removals,
    'arrow_removals': arrow_removals,
    'shaded_sphere_surfaces': sphere_surfaces,
    'shading_meaning': 'Cosmetic depth cue only, not scattering intensity.',
    'clarity_checks': clarity_checks,
    'intersection_visibility_reference': 'Ewald center -ki',
    'ewald_geometric_residual_max': max(a['ewald_error'] for a in reference['audits']),
    'ewald_radius_export_pt': dict(zip(['d', 'g', 'e', 'f'], ewald_radii)),
    'reciprocal_scale_shared': True,
    'communication': {'direct_labels': ['Ewald sphere', 'Bragg spheres'],
                      'inter_column_arrows': 6, 'emphasis': emphasis,
                      'detector_material_labels': {'h': 'h-BN', 'i': 'PbI2'},
                      'panel_letters': list('abcdefghi'),
                      'panel_letters_by_row': [['a', 'd', 'g'], ['b', 'e', 'h'], ['c', 'f', 'i']],
                      'material_names_in_caption': True,
                      'column_headings': []},
    'geometry_sha256': {k: hashlib.sha256(v.encode()).hexdigest() for k, v in baseline.items()},
    'previous_geometry_sha256': {k: hashlib.sha256(v.encode()).hexdigest() for k, v in previous_geometry.items()},
    'archived_geometry_sha256': {k: hashlib.sha256(v.encode()).hexdigest() for k, v in archived_geometry.items()},
    'detectors': detectors,
    'layout': {'width': W, 'height': H, 'previous_width': 620, 'previous_height': 476,
               'placements': placements, 'mathematical_label_pt_at_6_5in': 12*PRINT_SCALE},
    'scope': 'October 21 note 1: show off-condition and on-condition single-crystal examples distinctly, restore sphere labels, and preserve measured detector pixels. This is schematic verification, not experimental validation.',
}
np.savez(OUT/'selected_geometry.npz', **selected_arrays)
(OUT/'verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
shutil.copy2(PDF, OUT/'Figure_1_Clarity.pdf')
print(json.dumps({'pdf': str(PDF), 'annotated_changes_only': True, 'size': [W, H]}, indent=2))
