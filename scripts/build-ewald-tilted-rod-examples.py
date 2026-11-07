"""Create a short, self-contained illustrated note on tilted rods and Ewald roots."""
from pathlib import Path
import json
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output' / 'ewald_tilted_rod_examples'
SQ3 = np.sqrt(3.)
ALPHA = np.pi / 6
R = np.array([[np.cos(ALPHA), 0, np.sin(ALPHA)], [0, 1, 0],
              [-np.sin(ALPHA), 0, np.cos(ALPHA)]])
Q0 = np.array([SQ3, 0., 0.])
D0 = np.array([0., 0., 1.])
Q = R @ Q0
D = R @ D0
KI = np.array([-1., 0., -SQ3])


class Drawing:
    def __init__(self, width, height):
        self.parts = [r'\begin{tikzpicture}[x=1cm,y=1cm,line cap=round,line join=round,font=\small]',
                      fr'\path[use as bounding box] (0,0) rectangle ({width},{height});']

    @staticmethod
    def xy(point):
        return f'({point[0]:.5f},{point[1]:.5f})'

    def line(self, points, options='draw=ink,line width=.7pt', closed=False):
        self.parts.append(r'\path[' + options + '] ' + ' -- '.join(self.xy(p) for p in points)
                          + (' -- cycle' if closed else '') + ';')

    def arrow(self, p, q, color='ink', width=1):
        self.line([p, q], f'draw={color},line width={width}pt,-{{Stealth[length=1.8mm]}}')

    def text(self, p, value, options=''):
        self.parts.append(r'\node[anchor=west,text=ink,' + options + '] at ' + self.xy(p) + ' {' + value + '};')

    def dot(self, p, color='orange', size=.055):
        self.parts.append(fr'\filldraw[fill={color},draw=white,line width=.4pt] {self.xy(p)} circle ({size}cm);')

    def circle(self, p, radius, options):
        self.parts.append(fr'\path[{options}] {self.xy(p)} circle ({radius:.5f}cm);')

    def done(self):
        return '\n'.join(self.parts + [r'\end{tikzpicture}'])


def xz(v, origin, scale):
    v = np.asarray(v)
    return np.asarray(origin) + scale * v[..., [0, 2]]


def untilted_figure():
    fig = Drawing(16.2, 5.3)
    o = np.array([4.1, .9])
    scale = 1.18
    q = np.array([1., 0., 0.])
    d = D0
    p = q + 2 * d
    corners = np.array([[-1., 0., -.25], [1., 0., -.25], [1., 0., 3.25], [-1., 0., 3.25]])
    fig.line(xz(corners, o, scale), 'draw=gray,fill=paleGray,line width=.6pt', True)
    fig.line(xz([[0, 0, -.25], [0, 0, 3.5]], o, scale), 'draw=teal,dashed,line width=.6pt')
    fig.line(xz([[1, 0, -.25], [1, 0, 3.25]], o, scale), 'draw=green,line width=1.3pt')
    fig.arrow(o, xz(q, o, scale), 'purple', 1.15)
    fig.arrow(xz(q, o, scale), xz(p, o, scale), 'teal', 1.15)
    fig.arrow(o, xz(p, o, scale), 'orange', 1.3)
    fig.arrow(o, xz(d, o, scale), 'teal', 1.15)
    fig.dot(o, 'ink', .035)
    fig.dot(xz(q, o, scale), 'purple')
    fig.dot(xz(p, o, scale), 'orange', .065)
    fig.text(o + [-.18, -.18], 'O', 'anchor=east')
    fig.text(xz(q / 2, o, scale) + [0, -.23], r'$\mathbf q$', 'anchor=center,text=purple')
    fig.text(xz(d, o, scale) + [-.16, .10], r'$\mathbf d$', 'anchor=east,text=teal')
    fig.text(xz(q + d, o, scale) + [.15, 0], r'$2\mathbf d$', 'text=teal')
    fig.text(xz(p / 2, o, scale) + [-.16, .10], r'$\mathbf Q$', 'anchor=east,text=orange')
    fig.text(xz(q, o, scale) + [.15, -.13], r'$L=0$', 'text=purple')
    fig.text(xz(p, o, scale) + [.15, .05], r'$L=2$', 'text=orange')
    fig.text([8.4, 4.3], r'\textbf{Position of the rod:}')
    fig.text([8.4, 3.75], r'$\mathbf q=(1,0,0)$', 'text=purple')
    fig.text([8.4, 2.85], r'\textbf{Direction along the rod:}')
    fig.text([8.4, 2.3], r'$\mathbf d=(0,0,1)$', 'text=teal')
    fig.text([8.4, 1.4], r'\textbf{Position of the selected point:}')
    fig.text([8.4, .85], r'$\mathbf Q=(1,0,2)$', 'text=orange')
    return fig.done()


def tilted_figure():
    fig = Drawing(16.2, 6.3)
    scale = .85
    for origin, rot, title in [(np.array([2.4, 1.7]), np.eye(3), r'(a) Before tilt: $\alpha=0$'),
                               (np.array([10.4, 1.7]), R, r'(b) After tilt: $\alpha=30^\circ$')]:
        fig.text(origin + [-1.7, 4.22], r'\textbf{' + title + '}')
        q = rot @ Q0
        d = rot @ D0
        p = q + 3 * d
        corners = np.array([-q - .15*d, q - .15*d, q + 3.7*d, -q + 3.7*d])
        fig.line(xz(corners, origin, scale), 'draw=gray,fill=paleGray,line width=.6pt', True)
        fig.line(xz([-q - .15*d, -q + 3.7*d], origin, scale), 'draw=gray,line width=.7pt')
        fig.line(xz([q - .15*d, q + 3.7*d], origin, scale), 'draw=green,line width=1.3pt')
        fig.line(xz([-.15*d, 4*d], origin, scale), 'draw=teal,dashed,line width=.6pt')
        fig.arrow(origin, xz(q, origin, scale), 'purple', 1.1)
        fig.arrow(xz(q, origin, scale), xz(p, origin, scale), 'teal', 1.15)
        fig.arrow(origin, xz(p, origin, scale), 'orange', 1.3)
        fig.arrow(origin, xz(d, origin, scale), 'teal', 1.1)
        fig.dot(origin, 'ink', .035)
        fig.dot(xz(q, origin, scale), 'purple')
        fig.dot(xz(p, origin, scale), 'orange', .065)
        fig.text(origin + [-.15, -.16], 'O', 'anchor=east')
        fig.text(xz(q, origin, scale) + [.13, -.14], r'$L=0$', 'text=purple')
        fig.text(xz(p, origin, scale) + [.13, .11], r'$L=3$', 'text=orange')
        fig.text(xz(q / 2, origin, scale) + [.04, -.25], r'$\mathbf q$', 'text=purple')
        fig.text(xz(d, origin, scale) + [-.10, .12], r'$\mathbf d$', 'anchor=east,text=teal')
        fig.text(xz(q + 1.9*d, origin, scale) + [.13, 0], r'$3\mathbf d$', 'text=teal')
        fig.text(xz(p / 2, origin, scale) + [-.13, .13], r'$\mathbf Q$', 'anchor=east,text=orange')
        if not np.allclose(rot, np.eye(3)):
            fig.line([origin, origin + [0, 2.25]], 'draw=gray,dashed,line width=.5pt')
            theta = np.linspace(0, ALPHA, 51)
            arc = origin + 1.75 * np.stack([np.sin(theta), np.cos(theta)], axis=-1)
            fig.line(arc, 'draw=teal,line width=.9pt,-{Stealth[length=1.5mm]}')
            fig.text(arc[25] + [.05, .24], r'$30^\circ$', 'text=teal')
    return fig.done()


def ewald_figure():
    fig = Drawing(16.2, 5.8)
    origin = np.array([2.15, 1.48])
    scale = .96
    center = -KI
    qp = Q + 3 * D
    qm = Q + D
    fig.circle(xz(center, origin, scale), 2 * scale, 'draw=blue,fill=paleBlue,line width=.8pt')
    fig.line(xz([Q + .1*D, Q + 3.7*D], origin, scale), 'draw=green,line width=1.5pt')
    fig.arrow(xz(center, origin, scale), origin, 'blue', 1)
    fig.arrow(xz(center, origin, scale), xz(qp, origin, scale), 'blue', 1)
    fig.arrow(origin, xz(qp, origin, scale), 'orange', 1.2)
    fig.dot(origin, 'ink', .035)
    fig.dot(xz(center, origin, scale), 'blue', .04)
    fig.dot(xz(Q, origin, scale), 'purple')
    fig.dot(xz(qm, origin, scale), 'gray', .065)
    fig.dot(xz(qp, origin, scale), 'orange', .065)
    fig.text(origin + [-.12, -.13], 'O', 'anchor=east')
    fig.text(xz(center, origin, scale) + [-.16, .14], r'$-\mathbf k_i$', 'anchor=east,text=blue')
    fig.text(xz(qm, origin, scale) + [.14, -.12], r'$L=1$', 'text=gray')
    fig.text(xz(qp, origin, scale) + [.14, .12], r'$L=3$', 'text=orange')
    fig.text(xz(Q, origin, scale) + [.14, -.10], r'$L=0$', 'text=purple')
    fig.text(xz((center + qp)/2, origin, scale) + [0, .20], r'$\mathbf k_f$', 'anchor=center,text=blue')
    fig.text(xz(center/2, origin, scale) + [-.18, .05], r'$\mathbf k_i$', 'anchor=east,text=blue')
    fig.text(xz(qp/2, origin, scale) + [.10, -.23], r'$\mathbf Q$', 'text=orange')
    fig.text([8.7, 4.35], r'\textbf{Sphere center and radius:}')
    fig.text([8.7, 3.75], r'$-\mathbf k_i=(1,0,\sqrt3),\quad K=2$', 'text=blue')
    fig.text([8.7, 2.7], r'\textbf{The green rod already has its tilt.}')
    fig.text([8.7, 2.1], r'Changing $L$ moves along this rod.')
    fig.text([8.7, 1.1], r'\textbf{The sphere selects two positions.}')
    fig.text([8.7, .5], r'$L=1\quad\text{and}\quad L=3$', 'text=orange')
    return fig.done()


def workflow_figure():
    fig = Drawing(16.2, 1.85)
    centers = [1.65, 5.9, 10.15, 14.4]
    labels = [r'Choose $\alpha,\beta$', r'Calculate $\mathbf q,\mathbf d$', r'Solve for $L_\pm$', r'Calculate $\mathbf Q^E_\pm$']
    for x, label in zip(centers, labels):
        fig.line([[x-1.5, .4], [x+1.5, .4], [x+1.5, 1.4], [x-1.5, 1.4]],
                 'draw=teal,fill=paleGreen,line width=.65pt', True)
        fig.text([x, .9], label, 'anchor=center')
    for left, right in zip(centers[:-1], centers[1:]):
        fig.arrow([left+1.6, .9], [right-1.6, .9], 'teal', .85)
    return fig.done()


def cylinder_state(alpha, beta, sign=1, ki=KI, radius=SQ3, cstar=1.):
    """Continuous cylinder chart Ry(alpha) Rz(beta), in radians."""
    a, b = np.broadcast_arrays(np.asarray(alpha), np.asarray(beta))
    sa, ca, sb, cb = np.sin(a), np.cos(a), np.sin(b), np.cos(b)
    p = ki[0]*sa + ki[2]*ca
    u = ki[0]*ca - ki[2]*sa
    delta = p*p - radius*radius - 2*radius*(u*cb + ki[1]*sb)
    assert np.all(delta > 0)
    root = np.sqrt(delta)
    h = -p + sign*root
    q = radius*np.stack([ca*cb, sb, -sa*cb], axis=-1)
    n = np.stack([sa, np.zeros_like(a), ca], axis=-1)
    e1 = np.stack([ca, np.zeros_like(a), -sa], axis=-1)
    e2 = np.array([0., 1., 0.])
    point = q + h[..., None]*n
    ha = -u + sign*p*(u + radius*cb)/root
    hb = sign*radius*(u*sb - ki[1]*cb)/root
    qa = h[..., None]*e1 + (ha-radius*cb)[..., None]*n
    qb = radius*(-sb[..., None]*e1+cb[..., None]*e2) + hb[..., None]*n
    jac = np.linalg.norm(ki)*radius*np.abs(h*cb)/root
    return dict(q=q, d=cstar*n, Q=point, L=h/cstar, h=h, delta=delta,
                Qa=qa, Qb=qb, J=jac, p=p, u=u)


def integration_verification():
    """Verify the chart, range tests, and area by a separate sphere-coordinate integral."""
    aa, bb = np.meshgrid(np.deg2rad(np.linspace(10, 20, 31)),
                         np.deg2rad(np.linspace(-40, 40, 51)), indexing='ij')
    state = cylinder_state(aa, bb)
    cross = np.linalg.norm(np.cross(state['Qa'], state['Qb']), axis=-1)
    sphere_error = float(np.max(abs(np.linalg.norm(state['Q']+KI, axis=-1)-2)))
    cross_error = float(np.max(abs(cross-state['J'])/np.maximum(1, state['J'])))
    # Independent rotation and polynomial roots, including nonunit d and nonzero ky.
    beam = np.array([-1., .3, -SQ3])
    root_errors, fd_errors, point_errors = [], [], []
    for a in np.deg2rad([5, 14, 24, 35]):
        for b in np.deg2rad([-35, -12, 17, 36]):
            for scale in [.3, 1., 2.7]:
                rotation = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0],
                                     [-np.sin(a), 0, np.cos(a)]])
                q = rotation @ np.array([SQ3*np.cos(b), SQ3*np.sin(b), 0.])
                d = rotation @ np.array([0., 0., scale])
                vv = beam + q
                discriminant = (d@vv)**2-(d@d)*(vv@vv-beam@beam)
                if discriminant <= 1e-5:
                    continue  # This derivative check requires a regular real branch.
                roots = np.sort(np.roots([d@d, 2*d@vv, vv@vv-beam@beam]))
                for index, sign in enumerate([-1, 1]):
                    s = cylinder_state(a, b, sign, beam, cstar=scale)
                    root_errors.append(abs(float(s['L'])-roots[index]))
                    point_errors.append(np.linalg.norm(s['Q']-(q+roots[index]*d)))
                    eps = 1e-6
                    da = (cylinder_state(a+eps,b,sign,beam)['Q']-cylinder_state(a-eps,b,sign,beam)['Q'])/(2*eps)
                    db = (cylinder_state(a,b+eps,sign,beam)['Q']-cylinder_state(a,b-eps,sign,beam)['Q'])/(2*eps)
                    fd_errors.append(abs(np.linalg.norm(np.cross(da,db))-s['J'])/max(1.,s['J']))
    # Bounds are checked independently against projection distances.
    max_bound_error = 0.
    classified = 0
    for radius in [.8, SQ3, 2.4, 4.1]:
        for a in np.deg2rad(np.linspace(0, 180, 97)):
            n = np.array([np.sin(a), 0., np.cos(a)])
            e1 = np.array([np.cos(a), 0., -np.sin(a)])
            p, u = KI@n, KI@e1
            s = np.hypot(u, KI[1])
            if s < 1e-12:
                assert (radius <= 2) == (4-radius*radius >= 0)
                continue
            delta0 = np.arctan2(KI[1], u)
            t = (4-radius*radius-s*s)/(2*radius*s)
            for beta in np.linspace(-np.pi, np.pi, 113):
                q = radius*(np.cos(beta)*e1+np.sin(beta)*np.array([0.,1.,0.]))
                v = KI+q
                b2 = v@v-(v@n)**2
                b2_formula = radius*radius+s*s+2*radius*s*np.cos(beta-delta0)
                max_bound_error = max(max_bound_error, abs(b2-b2_formula))
                if abs(b2-4) > 1e-10:
                    assert (b2 < 4) == (np.cos(beta-delta0) < t)
                    classified += 1
            nearest_q = radius*(np.cos(delta0+np.pi)*e1+np.sin(delta0+np.pi)*np.array([0.,1.,0.]))
            vv = KI+nearest_q
            assert abs(np.linalg.norm(vv-(vv@n)*n)-abs(radius-s)) < 1e-12

    def gauss_interval(n, lo, hi):
        x, w = np.polynomial.legendre.leggauss(n)
        return (hi+lo)/2+(hi-lo)*x/2, (hi-lo)*w/2

    area_estimates = []
    independent_estimates = []
    for order in [12, 24, 48]:
        a, wa = gauss_interval(order, np.deg2rad(10), np.deg2rad(20))
        b, wb = gauss_interval(order, np.deg2rad(-40), np.deg2rad(40))
        s = cylinder_state(a[:, None], b[None, :])
        area_estimates.append(float(np.sum(s['J']*wa[:, None]*wb[None, :])))
        # Sphere coordinates about y: kf=(sqrt(K^2-y^2)cos(gamma),y,...sin(gamma)).
        # dA=K dy dgamma; y=r sin(beta), monotone over the declared patch.
        lower = cylinder_state(np.deg2rad(10), b)['Q']+KI
        upper = cylinder_state(np.deg2rad(20), b)['Q']+KI
        gamma_delta = np.arctan2(upper[:,2],upper[:,0])-np.arctan2(lower[:,2],lower[:,0])
        assert np.all(gamma_delta < 0)
        independent_estimates.append(float(np.sum(2*SQ3*np.cos(b)*abs(gamma_delta)*wb)))
    assert sphere_error < 1e-12 and cross_error < 1e-12
    assert max(root_errors) < 1e-12 and max(point_errors) < 1e-12
    assert max(fd_errors) < 2e-8 and max_bound_error < 1e-12
    assert abs(area_estimates[-1]-area_estimates[-2]) < 1e-12
    assert abs(area_estimates[-1]-independent_estimates[-1]) < 1e-12
    np.savez_compressed(OUT/'integration_geometry.npz', alpha=aa, beta=bb, **state)
    return dict(angle_convention='Ry(alpha)Rz(beta): beta labels cylinder circumference; tilt azimuth fixed',
                patch_alpha_degrees=[10,20], patch_beta_degrees=[-40,40], branch='plus',
                sphere_residual=sphere_error, area_identity_scaled_error=cross_error,
                independent_root_error=float(max(root_errors)), independent_point_error=float(max(point_errors)),
                independent_branches_checked=len(root_errors),
                finite_difference_area_scaled_error=float(max(fd_errors)),
                range_projection_error=float(max_bound_error),
                range_classifications=classified, minimum_delta=float(np.min(state['delta'])),
                minimum_area_factor=float(np.min(state['J'])),
                quadrature_orders=[12,24,48], area_estimates=area_estimates,
                independent_sphere_area_estimates=independent_estimates)


def domain_figure():
    fig = Drawing(16.2, 5.1)
    left, bottom, width, height = 1.05, .85, 8.15, 3.55
    def xy(a, b):
        return [left+width*a/90, bottom+height*(b+180)/360]
    fig.line([xy(0,-180),xy(90,-180),xy(90,180),xy(0,180)],
             'draw=gray,fill=paleGray,line width=.5pt', True)
    turning = np.rad2deg(np.arcsin((2-SQ3)/2))
    a1, a2 = 30-turning, 30+turning
    alow = np.linspace(0,a1,121)
    bounds = []
    for a in alow:
        s = 2*abs(np.sin(np.deg2rad(a-30)))
        t = (4-3-s*s)/(2*SQ3*s)
        bounds.append(np.rad2deg(np.arccos(np.clip(-t,-1,1))))
    polygon = [xy(a,-b) for a,b in zip(alow,bounds)] + [xy(a,b) for a,b in zip(alow[::-1],bounds[::-1])]
    fig.line(polygon, 'draw=none,fill=paleGreen', True)
    fig.line([xy(a1,-180),xy(a2,-180),xy(a2,180),xy(a1,180)], 'draw=none,fill=paleGreen', True)
    ahigh = np.linspace(a2,90,151)
    highbounds=[]
    for a in ahigh:
        s=2*abs(np.sin(np.deg2rad(a-30)))
        t=(4-3-s*s)/(2*SQ3*s)
        highbounds.append(np.rad2deg(np.arccos(np.clip(t,-1,1))))
    for sign in [-1,1]:
        fig.line([xy(a,sign*b) for a,b in zip(ahigh,highbounds)]+[xy(90,sign*180),xy(a2,sign*180)],
                 'draw=none,fill=paleGreen', True)
        fig.line([xy(a,sign*b) for a,b in zip(alow,bounds)], 'draw=teal,line width=.9pt')
        fig.line([xy(a,sign*b) for a,b in zip(ahigh,highbounds)], 'draw=teal,line width=.9pt')
    fig.line([xy(10,-40),xy(20,-40),xy(20,40),xy(10,40)], 'draw=orange,fill=orange,fill opacity=.22,line width=1pt', True)
    for a in [0,30,60,90]:
        fig.line([xy(a,-180),xy(a,-186)], 'draw=gray,line width=.5pt')
        fig.text(np.array(xy(a,-180))+[0,-.28], fr'${a}^\circ$', r'anchor=center,font=\footnotesize')
    for b in [-180,-90,0,90,180]:
        fig.text(np.array(xy(0,b))+[-.15,0], fr'${b}^\circ$', r'anchor=east,font=\footnotesize')
    fig.text([left+width/2,.12], r'Tilt $\alpha$', 'anchor=center')
    fig.text([left-.2,4.79], r'Circumference angle $\beta$', r'font=\small')
    fig.text([10.,4.35], r'\textbf{Fixed beam, all cylinder lines}', r'font=\small')
    fig.text([10.,3.73], r'Green: $\Delta\geq0$; a crossing exists.', r'font=\small')
    fig.text([10.,3.16], r'Gray: $\Delta<0$; the line misses.', r'font=\small')
    fig.text([10.,2.59], r'Teal boundaries: tangency.', r'font=\small')
    fig.text([10.,1.92], r'\textbf{Orange: worked integration patch}', r'font=\small,text=orange')
    fig.text([10.,1.36], r'$10^\circ\leq\alpha\leq20^\circ$', r'font=\small')
    fig.text([10.,.80], r'$-40^\circ\leq\beta\leq40^\circ$', r'font=\small')
    return fig.done()


TEX = r'''\documentclass[11pt,letterpaper]{article}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage[margin=.73in,headheight=14pt]{geometry}
\usepackage{amsmath,amssymb,booktabs,array,xcolor,tikz,caption,fancyhdr}
\usetikzlibrary{arrows.meta}
\usepackage[colorlinks=true,linkcolor=blue]{hyperref}
\definecolor{ink}{HTML}{253746}
\definecolor{gray}{HTML}{72808A}
\definecolor{purple}{HTML}{8151A1}
\definecolor{teal}{HTML}{087F83}
\definecolor{green}{HTML}{418760}
\definecolor{orange}{HTML}{D46925}
\definecolor{blue}{HTML}{457FA8}
\definecolor{paleGray}{HTML}{F1F3F5}
\definecolor{paleBlue}{HTML}{E8F2F8}
\definecolor{paleGreen}{HTML}{E7F3EF}
\color{ink}
\newcommand{\vct}[1]{\mathbf{#1}}
\newcommand{\heading}[1]{{\Large\bfseries #1}\par\vspace{5pt}}
\setlength{\parindent}{0pt}
\setlength{\parskip}{6pt}
\setlength{\abovedisplayskip}{7pt}
\setlength{\belowdisplayskip}{7pt}
\captionsetup{font=small,labelfont=bf,hypcap=false,skip=6pt}
\pagestyle{fancy}\fancyhf{}
\fancyhead[L]{\small Tilted reciprocal rods and Ewald selection}
\fancyhead[R]{\small Worked examples}
\fancyfoot[C]{\thepage}
\renewcommand{\headrulewidth}{.3pt}
\begin{document}
\thispagestyle{plain}
{\LARGE\bfseries How a tilted rod meets the Ewald sphere}\par
\vspace{5pt}
The angles $(\alpha,\beta)$ select an oriented rod. Solving the Ewald condition
for $L$ locates the point or points on that rod that can scatter elastically.
Those selected positions determine the outgoing rays and where to evaluate the
rod intensity. All numerical values below are schematic reciprocal units.
Here $\alpha$ tilts the cylinder in the $xz$ plane and $\beta$ runs around
its circumference. Thus $\vct T=R_y(\alpha)R_z(\beta)$; an independent
tilt azimuth is denoted $\phi$ and is held at zero unless stated.

\heading{1. The rod direction and the point position are different vectors}
For a fixed reflection family $(h,k)$, the reference reciprocal point is
\begin{equation}
 \vct G_{hk}(L)=\vct g_{hk}+L\vct c^*.
\end{equation}
Here $\vct g_{hk}=h\vct a^*+k\vct b^*$ is the basal offset and $L$ is the
dimensionless coordinate along $\vct c^*$. With the orientation rotation
$\vct T(\alpha,\beta)$, this becomes
\begin{equation}
 \vct Q=\underbrace{\vct T\vct g_{hk}}_{\vct q}
       +L\underbrace{\vct T\vct c^*}_{\vct d}
       =\boxed{\vct q+L\vct d}.
 \label{eq:rod}
\end{equation}
Lowercase $\vct q$ locates the rod at $L=0$. The vector
$\vct d=\partial\vct Q/\partial L$ gives the direction and scale of movement
along it. Capital $\vct Q$ points from the origin to the actual point.
$|\vct d|=|\vct c^*|$; dividing $\vct d$ by this magnitude gives the unit axis direction.

\textbf{Example with zero tilt.} Set $\vct q=(1,0,0)$ and $\vct d=(0,0,1)$.
Then $\vct Q(L)=(1,0,L)$. At $L=2$, the full point is $(1,0,2)$ while the
rod direction is vertical:
\begin{center}
@@UNTILTED@@
\captionof{figure}{An $xz$ section through the reference cylinder.
Gray shading marks the cylinder section and green marks the selected rod.
Purple is the offset $\vct q$, teal shows $\vct d$ and $2\vct d$, and orange
is the full point vector $\vct Q$. Moving along the rod preserves its basal offset.}
\end{center}
The point's distance from the origin is $|\vct Q|=\sqrt5$, whereas $L=2$.
For a $(00L)$ rod the offset vanishes: $\vct q=0$ and $\vct Q=L\vct d$.
That axial case makes the point vector collinear with the rod direction.

\newpage
\heading{2. A $30^\circ$ tilt rotates the offset and axis together}
Choose $\beta=0$, $\alpha=30^\circ$, and $|\vct c^*|=1$.
For this second example, use a cylinder radius $\sqrt3$:
\begin{equation}
 \vct q_0=(\sqrt3,0,0),\qquad \vct d_0=(0,0,1),\qquad
 \vct Q_0(L)=(\sqrt3,0,L).
\end{equation}
Rotate the cylinder and its selected rod about the $y$-axis with
\begin{equation}
 R_y(\alpha)=\begin{pmatrix}
 \cos\alpha&0&\sin\alpha\\0&1&0\\-\sin\alpha&0&\cos\alpha
 \end{pmatrix}.
\end{equation}
Applying the same matrix to both vectors gives
\begin{equation}
 \vct q=R_y(30^\circ)\vct q_0=\left(\frac32,0,-\frac{\sqrt3}{2}\right),\qquad
 \vct d=R_y(30^\circ)\vct d_0=\left(\frac12,0,\frac{\sqrt3}{2}\right).
 \label{eq:tilt}
\end{equation}
Therefore every point on the tilted rod is
\begin{equation}
 \boxed{\vct Q(L)=\left(\frac{3+L}{2},\ 0,\ \frac{\sqrt3(L-1)}{2}\right).}
 \label{eq:tiltedrod}
\end{equation}
The tilt changes the axis direction and the offset. It preserves
$\vct q\cdot\vct d=0$ because rigid rotations preserve angles.

\begin{center}
@@TILTED@@
\captionof{figure}{The same $L=3$ point before and after the rigid $30^\circ$ tilt,
shown in the $xz$ plane at the same drawing scale. Gray marks a finite cylinder
section, green the selected rod, and dashed teal its central axis. Purple is
$\vct q$, teal is the axial displacement $3\vct d$, and orange is $\vct Q$.
The dashed gray line in (b) preserves the original vertical direction.}
\end{center}
At $L=3$, substitution gives $\vct Q=(3,0,\sqrt3)$.
The cylinder axis $\vct d$ is $30^\circ$ from vertical; this point vector
$\vct Q$ is $60^\circ$ from vertical. Its length remains $\sqrt{12}$,
the same as the untilted point $(\sqrt3,0,3)$.

\newpage
\heading{3. The Ewald condition calculates the allowed $L$}
Keep the tilted rod in Eq.~\eqref{eq:tiltedrod}. Choose one fixed incident vector
\begin{equation}
 \vct k_i=(-1,0,-\sqrt3)=-2\vct d,\qquad K=|\vct k_i|=2.
\end{equation}
The Ewald sphere has center $-\vct k_i=(1,0,\sqrt3)$ and radius $2$.
Elastic scattering requires the exit vector $\vct k_f=\vct k_i+\vct Q$ to
have that same length. Insert the tilted rod:
\begin{align}
 |\vct k_i+\vct Q(L)|^2&=4,\nonumber\\
 |\vct q+(L-2)\vct d|^2&=4,\nonumber\\
 |\vct q|^2+(L-2)^2|\vct d|^2&=4,\nonumber\\
 3+(L-2)^2&=4.
\end{align}
The third line uses $\vct q\cdot\vct d=0$. The remaining equation gives
\begin{equation}
 L^2-4L+3=0\quad\Longrightarrow\quad \boxed{L_-=1,\quad L_+=3.}
\end{equation}
Substitute each value into $\vct Q(L)$ to obtain the two intersections.
\begin{center}
@@EWALD@@
\captionof{figure}{Exact $xz$ section of the Ewald sphere and the tilted rod.
The gray and orange dots are its $L=1$ and $L=3$ intersections. Purple marks
the rod's $L=0$ point. For the orange crossing, the blue arrows show the incident
and exit vectors, while orange shows $\vct Q$. All vectors and dots use the
same coordinates as the equations.}
\end{center}
\begin{center}
\begin{tabular}{@{}cccc@{}}\toprule
$L$ & $\vct Q(L)$ & $\vct k_f=\vct k_i+\vct Q$ & $|\vct k_f|$\\\midrule
$1$ & $(2,0,0)$ & $(1,0,-\sqrt3)$ & $2$\\
$3$ & $(3,0,\sqrt3)$ & $(2,0,0)$ & $2$\\\bottomrule
\end{tabular}
\end{center}
The orientation already fixed the rod. The sphere equation then fixed its
allowed positions along $L$. Both are geometric roots; the modeled $L$ range
and detector acceptance determine which contributes.

\newpage
\heading{4. A continuous map from angles to Ewald points}
For every selected pair $(\alpha,\beta)$, the specified rotation supplies
the known vectors $\vct q(\alpha,\beta)$ and $\vct d(\alpha,\beta)$.
Insert the rod into the elastic condition:
\begin{equation}
 |\vct k_i+\vct q+L\vct d|^2=|\vct k_i|^2.
\end{equation}
Expand the square and cancel $|\vct k_i|^2$ from both sides:
\begin{equation}
 |\vct d|^2L^2+2\vct d\cdot(\vct k_i+\vct q)L
 +|\vct q|^2+2\vct k_i\cdot\vct q=0.
\end{equation}
Define three coefficients calculated from the angles and the fixed beam:
\begin{equation}
 A=|\vct d|^2,\qquad B=\vct d\cdot(\vct k_i+\vct q),\qquad
 C=|\vct q|^2+2\vct k_i\cdot\vct q.
\end{equation}
The equation is $AL^2+2BL+C=0$, so its roots are
\begin{equation}
 \boxed{L_\pm(\alpha,\beta)=\frac{-B(\alpha,\beta)\pm
 \sqrt{B(\alpha,\beta)^2-A(\alpha,\beta)C(\alpha,\beta)}}{A(\alpha,\beta)}.}
\end{equation}
The actual substitution replaces $L$ in Eq.~\eqref{eq:rod} with this expression:
\begin{equation}
 \boxed{\vct Q^E_\pm(\alpha,\beta)=\vct q(\alpha,\beta)
 +\frac{-B\pm\sqrt{B^2-AC}}{A}\,\vct d(\alpha,\beta).}
 \label{eq:surface}
\end{equation}
Every factor on the right is computed from $(\alpha,\beta)$ and the fixed beam.
$L$ has become a calculated output. In the $30^\circ$ example, the coefficients
are $A=1$, $B=-2$, $C=3$, which recover $L_-=1$ and $L_+=3$.

\begin{center}
@@WORKFLOW@@
\end{center}
These expressions hold for continuous angles. Each real, accepted root gives
a point satisfying the Ewald equation. Each fixed-sign branch is smooth where
$B^2-AC>0$. A negative discriminant gives no intersection; zero gives tangency.
Allowed orientation and $L$ ranges can restrict the sampled part of the sphere.

\textbf{Why this works geometrically.}
The three original coordinates $(\alpha,\beta,L)$ describe the continuous rod
ensemble. Elastic scattering supplies one scalar constraint. Solving that
constraint for $L$ leaves the two angles as independent chart coordinates.
For each pair, the offset and axis rotate together, and the sphere selects
the distance along their rod. A fixed-$L$ point instead generally contributes
an orientation curve on the sphere.

\textbf{Scope.}
The examples use one fixed real incident wavevector. Sections 6--10 define
the cylinder chart, its allowed domain and surface integration. A numerical
quadrature evaluates this continuous map as needed; a precomputed intersection
table is optional. The physical intensity density remains a model input.

\newpage
\heading{5. Why calculate $L$ if a rod can intersect the sphere?}
\textbf{A crossing must have a definite position.}
Even within an angular range where every rod crosses the sphere, each
orientation selects particular values of $L$. The angles fix the offset
$\vct q$ and direction $\vct d$. The Ewald condition then fixes the positions
along that rod. Equation~\eqref{eq:surface} makes those positions explicit.

In the $30^\circ$ example, $L=1$ and $L=3$ give elastic outgoing rays.
The point halfway between them, $L=2$, gives
\begin{equation}
 \vct k_f=\vct k_i+\vct Q(2)=\vct q,
 \qquad |\vct k_f|=\sqrt3<2=K.
\end{equation}
That point lies inside the sphere and fails the elastic condition.
Knowing that the rod intersects therefore still leaves the task of finding
its allowed $L$ values.

\textbf{The selected $L$ also identifies the structural intensity.}
Let $S_{hk}(L)$ denote the structural intensity density along the rod at the
fixed wavelength. Each accepted crossing samples $S_{hk}(L_\pm)$ and gives
the outgoing vector $\vct k_i+\vct Q^E_\pm$. As orientation changes, the
selected $L$ generally changes. It can move through a peak, a minimum, or
a weak part of the rod profile. A geometric crossing alone therefore supplies
neither its structural weight nor its detector position. Orientation weights,
the required density conversions, and detector acceptance enter afterward.

\textbf{A general rod can also miss the sphere.}
Define $\vct v=\vct k_i+\vct q$, the vector from the sphere center to the
rod's $L=0$ point. The shortest distance $b$ from that center to the infinite
rod is
\begin{equation}
 \begin{aligned}
 b^2&=|\vct v|^2-\frac{(\vct v\cdot\vct d)^2}{|\vct d|^2},\\
 B^2-AC&=A(K^2-b^2).
 \end{aligned}
\end{equation}
Thus $b<K$ gives two crossings, $b=K$ gives tangency, and $b>K$ gives a miss.
For a concrete miss in the same angle convention, use the opposite line of
the untilted cylinder: $\alpha=0$, $\beta=180^\circ$. The beam stays fixed:
\begin{equation}
 \vct q=(-\sqrt3,0,0),\qquad \vct d=(0,0,1).
\end{equation}
Now $A=1$, $B=-\sqrt3$, $C=3+2\sqrt3$, and $B^2-AC=-2\sqrt3$.
Every point on this rod lies outside the sphere. Varying $L$ cannot produce
a crossing for this orientation.

\textbf{The $(00L)$ rod is a special case.}
Here $\vct q=0$, so the roots are $L=0$ and
$L=-2\vct k_i\cdot\vct d/|\vct d|^2$. The first is $\vct Q=0$, the
undeflected beam. The second coincides with it when $\vct k_i\cdot\vct d=0$.
A distinct root contributes only if it lies within the modeled range and
passes the physical and detector acceptance conditions.

\textbf{What the parameterization provides.}
Writing $L_\pm(\alpha,\beta)$ solves the elastic constraint once in analytic
form. It lets us sample the two angles and calculate the corresponding
Ewald points directly, with each real branch treated separately. Numerical
rod--sphere intersection or an inverse detector construction can enforce the
same constraint. The explicit formula is a convenient way to obtain the
required positions and structural coordinates.

\newpage
\heading{6. From one line to the entire cylinder}
For a non-axial family, let $r=|\vct g_{hk}|>0$ and $c^*=|\vct c^*|>0$.
Choose the reference basal direction as $x$, so $\vct g_{hk}=(r,0,0)$ in
this frame. The cylinder axis passes through the reciprocal origin. The convention used
throughout this revised note is $\alpha$ for tilt in the $xz$ plane and
$\beta$ for the position around the cylinder. The offset and axis are
\begin{equation}
 \vct q=r\begin{pmatrix}\cos\alpha\cos\beta\\\sin\beta\\-\sin\alpha\cos\beta\end{pmatrix},
 \qquad \vct d=c^*\begin{pmatrix}\sin\alpha\\0\\\cos\alpha\end{pmatrix}.
 \label{eq:cylinder_vectors}
\end{equation}
They obey $|\vct q|=r$, $|\vct d|=c^*$ and $\vct q\cdot\vct d=0$. Thus
\begin{equation}
 \boxed{\vct Q(\alpha,\beta,L)=
 \begin{pmatrix}
 r\cos\alpha\cos\beta+c^*L\sin\alpha\\
 r\sin\beta\\
 -r\sin\alpha\cos\beta+c^*L\cos\alpha
 \end{pmatrix}.}
 \label{eq:cylinder_components}
\end{equation}
At fixed $\alpha$, varying $\beta$ chooses a line and varying $L$ moves along
it. Holding both angles fixes one line. This is an infinite circular cylinder;
a finite modeled $L$ window is imposed after finding the roots.

\textbf{The shortest-distance construction applies to each line.}
Set $\vct v=\vct k_i+\vct q$. The coordinate $L_0$ of the point closest to
the sphere center satisfies $(\vct v+L_0\vct d)\cdot\vct d=0$, hence
\begin{equation}
 L_0=-\frac{\vct v\cdot\vct d}{|\vct d|^2},\qquad
 \vct v_\perp=\vct v+L_0\vct d,\qquad b=|\vct v_\perp|.
 \label{eq:closest}
\end{equation}
The vector $\vct v_\perp$ is perpendicular to the line. Pythagoras gives
\begin{equation}
 |\vct v+L\vct d|^2=b^2+(c^*)^2(L-L_0)^2.
\end{equation}
Setting this equal to $K^2$ selects the two coordinates
\begin{equation}
 \boxed{L_\sigma=L_0+\sigma\frac{\sqrt{K^2-b^2}}{c^*},\qquad \sigma=\pm1.}
 \label{eq:closest_roots}
\end{equation}
The offset $r$ measures distance from the reciprocal origin; $b$ measures
distance from the sphere center. Each line around a cylinder has the same
$r$, while its $b$ generally changes with $\beta$.

\textbf{An arbitrary tilt direction.}
For a fixed azimuth $\phi$, rotate both vectors by $R_z(\phi)$. Equivalently,
use $R_z(-\phi)\vct k_i$ in this chart and rotate the final $\vct Q^E$ back.
All following formulas hold conditionally on that $\phi$. A full orientation
ensemble also averages over $\phi$ with its specified probability law.
Here $\phi$ corresponds to the manuscript's tilt azimuth; this note's $\beta$
corresponds to crystal spin about the cylinder axis, up to the reference
azimuth of the chosen reflection. This distinction preserves the two separate rotations.

\newpage
\heading{7. Determine the allowed angular ranges}
Write $\vct k_i=(k_x,k_y,k_z)$ and $K=|\vct k_i|$. Its axial and transverse
components in the tilted basis are
\begin{equation}
 p=k_x\sin\alpha+k_z\cos\alpha,\qquad
 u=k_x\cos\alpha-k_z\sin\alpha,\qquad s=\sqrt{u^2+k_y^2}.
 \label{eq:beam_components}
\end{equation}
Here $p$ is signed, $s\geq0$, and $p^2+s^2=K^2$. Direct projection gives
\begin{align}
 b^2(\alpha,\beta)&=r^2+s^2+2r(u\cos\beta+k_y\sin\beta),\label{eq:b_explicit}\\
 \Delta(\alpha,\beta)&\equiv K^2-b^2
 =p^2-r^2-2r(u\cos\beta+k_y\sin\beta).\label{eq:delta_explicit}
\end{align}
In the earlier quadratic notation, $B^2-AC=(c^*)^2\Delta$.
The cylinder line intersects exactly when $\Delta\geq0$.

\textbf{Which $\beta$ values are allowed at a chosen $\alpha$?}
For $s>0$, define the transverse beam angle $\delta=\operatorname{atan2}(k_y,u)$
and the dimensionless threshold $T$:
\begin{equation}
 \cos(\beta-\delta)\leq T(\alpha),\qquad
 T(\alpha)=\frac{K^2-r^2-s(\alpha)^2}{2rs(\alpha)}.
 \label{eq:beta_test}
\end{equation}
\begin{center}\begin{tabular}{@{}ll@{}}\toprule
Condition & Allowed circumference angles, modulo $2\pi$\\\midrule
$T<-1$ & None\\
$T=-1$ & $\beta=\delta+\pi$ only; a tangent line\\
$-1<T<1$ & $\delta+\arccos T\leq\beta\leq\delta+2\pi-\arccos T$\\
$T\geq1$ & All $\beta\in[0,2\pi)$\\\bottomrule
\end{tabular}\end{center}
Wrapped intervals can split into two intervals in $[0,2\pi)$. At $s=0$,
$b=r$ for every line: all angles are allowed if $r\leq K$, and none if $r>K$.

\textbf{Which $\alpha$ values have any allowed line?}
Choose a modeled tilt interval $\mathcal A_0$ first. For directed normals,
$[0,\pi]$ is a geometric starting range; the orientation model can restrict it.
The smallest distance among all lines around one cylinder is $|r-s(\alpha)|$.
Consequently the exact geometric filter is
\begin{equation}
 \boxed{\mathcal A=\{\alpha\in\mathcal A_0:\ |r-s(\alpha)|\leq K\}.}
 \label{eq:alpha_range}
\end{equation}
Because $0\leq s\leq K$, a cylinder with $r\leq K$ has an intersection at
every axis orientation. Individual circumference lines can still miss.
For $K<r\leq2K$, the allowed axes satisfy $s\geq r-K$; for $r>2K$, no axis
orientation intersects. These statements concern the infinite cylinder.
An $L$ window or a detector patch can further restrict the allowed angles.

\newpage
\heading{8. The selected $L$ values and the integration domain}
The explicit branches are
\begin{equation}
 \boxed{L_\sigma(\alpha,\beta)=\frac{-p(\alpha)+\sigma\sqrt{\Delta(\alpha,\beta)}}{c^*},
 \qquad \vct Q^E_\sigma=\vct q+L_\sigma\vct d.}
 \label{eq:continuous_cylinder_roots}
\end{equation}
For each angle pair, the exact sphere selects these discrete $L$ values.
The sphere surface integral therefore uses $\alpha,\beta$ as coordinates;
$L$ is their dependent value. A finite modeled interval $[L_{\min},L_{\max}]$
keeps only roots inside that interval. Geometry also implies the necessary bound
\begin{equation}
 |\vct Q^E|\leq2K\quad\Longrightarrow\quad
 |L_\sigma|\leq\frac{\sqrt{4K^2-r^2}}{c^*}\quad (r\leq2K).
 \label{eq:L_envelope}
\end{equation}
This envelope alone is insufficient; each point must still satisfy the root equation.
For a desired sphere patch $\mathcal P$, define the allowed branch domain
\begin{equation}
 \boxed{\mathcal D_\sigma=\left\{(\alpha,\beta):
 \begin{array}{l}
 \alpha\in\mathcal A_0,\quad 0\leq\beta<2\pi,\quad \Delta\geq0,\\
 L_{\min}\leq L_\sigma\leq L_{\max},\quad \vct Q^E_\sigma\in\mathcal P
 \end{array}\right\}.}
 \label{eq:branch_domain}
\end{equation}
Apply any exit-propagation and detector-acceptance conditions to these same roots.
The two signs can have different accepted domains. For surface integration,
divide their regular interiors into patches that cover each sphere point once.

\begin{center}
@@DOMAIN@@
\captionof{figure}{Allowed angle pairs for the schematic beam
$\vct k_i=(-1,0,-\sqrt3)$, $K=2$, $r=\sqrt3$, $c^*=1$, and $\phi=0$.
Green is the geometric region $\Delta\geq0$, gray is a miss, and teal curves
are tangent boundaries. The drawing uses $-\pi\leq\beta\leq\pi$, equivalent
to a wrapped $[0,2\pi)$ interval. No $L$ or detector cuts are imposed.
The orange rectangle is the regular plus-branch patch integrated in Section 10.}
\end{center}
At $\alpha=0$, $\Delta=2\sqrt3\cos\beta$, so $-\pi/2\leq\beta\leq\pi/2$
and $L_\pm=\sqrt3\pm\sqrt{2\sqrt3\cos\beta}$.
At $\alpha=30^\circ$, $\Delta=1$ for every $\beta$ and $L_-=1$, $L_+=3$.
Every $\alpha$ shown has some allowed line, while its allowed $\beta$ range changes.

\newpage
\heading{9. Integrate a patch using the cross product}
Let $\rho_E(\vct Q)$ be intensity per unit area on the Ewald sphere.
Select a regular branch chart $D\subset\mathcal D_\sigma$ that covers the
desired patch $\mathcal P$ once. Angles in all integrals and derivatives are in radians.
The two derivatives of the sphere position are tangent vectors. Their
cross product converts angular area into sphere area:
\begin{equation}
 dA=J_A\,d\alpha\,d\beta,\qquad
 J_A=\left|\frac{\partial\vct Q^E_\sigma}{\partial\alpha}
 \mathbin{\times}\frac{\partial\vct Q^E_\sigma}{\partial\beta}\right|.
 \label{eq:area_element}
\end{equation}
Thus
\begin{equation}
 \boxed{I_{\mathcal P}=\int_{\mathcal P}\rho_E(\vct Q)\,dA
 =\iint_D\rho_E\!\left(\vct Q^E_\sigma(\alpha,\beta)\right)
 J_A(\alpha,\beta)\,d\alpha\,d\beta.}
 \label{eq:surface_integral}
\end{equation}
At fixed $\alpha$, the intersections trace a curve. Varying both angles can
cover an area. Setting $\rho_E=1$ in the last integral gives geometric area.
For a density per solid angle, use $d\Omega=dA/K^2$.

\textbf{Include the angular dependence of the solved $L$.}
For either $\mu=\alpha$ or $\beta$, the complete derivative is
\begin{equation}
 \partial_\mu\vct Q^E_\sigma
 =\partial_\mu\vct q+L_\sigma\partial_\mu\vct d
   +\vct d\,\partial_\mu L_\sigma.
 \label{eq:full_derivative}
\end{equation}
To make the derivatives explicit, put $h=c^*L_\sigma=-p+\sigma\sqrt\Delta$,
$\vct n=(\sin\alpha,0,\cos\alpha)$, $\vct e_1=(\cos\alpha,0,-\sin\alpha)$
and $\vct e_2=(0,1,0)$. Then
\begin{align}
 h_\alpha&=-u+\sigma\frac{p(u+r\cos\beta)}{\sqrt\Delta},&
 h_\beta&=\sigma\frac{r(u\sin\beta-k_y\cos\beta)}{\sqrt\Delta},\\
 \partial_\alpha\vct Q^E_\sigma&=h\vct e_1+(h_\alpha-r\cos\beta)\vct n,&
 \partial_\beta\vct Q^E_\sigma&=r(-\sin\beta\vct e_1+\cos\beta\vct e_2)+h_\beta\vct n.
 \label{eq:explicit_tangents}
\end{align}
Evaluating their cross product simplifies the area factor to
\begin{equation}
 \boxed{J_A=\frac{Kr\,|h\cos\beta|}{\sqrt\Delta}.}
 \label{eq:simplified_area}
\end{equation}
This expression applies on regular patches with $\Delta>0$ and $J_A>0$.
Tangencies and coordinate folds are patch boundaries or require another chart.
Cover a geometric patch once; sum contributions from distinct physical
orientations in the intensity density before applying this area integral.
The rod strength $S_{hk}(L)$ acquires orientation, optical and density-conversion
weights when constructing $\rho_E$; it is not by itself a density per sphere area.

\newpage
\heading{10. The fully expanded integral and a worked patch}
All geometric terms are explicit. For $\sigma=\pm1$, use
\begin{align}
 p(\alpha)&=k_x\sin\alpha+k_z\cos\alpha,\qquad
 u(\alpha)=k_x\cos\alpha-k_z\sin\alpha,\nonumber\\
 \Delta(\alpha,\beta)&=p(\alpha)^2-r^2
 -2r\big[u(\alpha)\cos\beta+k_y\sin\beta\big].
\end{align}
Substitution into Eq.~\eqref{eq:surface_integral} gives
\begin{equation}
\boxed{\begin{aligned}
 I_{\mathcal P}={}&\iint_D\rho_E\!\left(
 \begin{pmatrix}
 r\cos\alpha\cos\beta+[-p+\sigma\sqrt\Delta]\sin\alpha\\
 r\sin\beta\\
 -r\sin\alpha\cos\beta+[-p+\sigma\sqrt\Delta]\cos\alpha
 \end{pmatrix}\right)\\[-1pt]
 &\hspace{8mm}\times
 \frac{Kr\,|\cos\beta|\,|-p+\sigma\sqrt\Delta|}{\sqrt\Delta}
 \,d\alpha\,d\beta .
\end{aligned}}
\label{eq:expanded_integral}
\end{equation}
The multiplication sign here multiplies scalars. The vector cross product
has already been evaluated. The factor $c^*$ cancels because geometry depends
on the axial distance $h=c^*L$, while $L$ is the intrinsic coordinate.

\textbf{A concrete area integral.}
Use the same schematic beam, $r=\sqrt3$, $K=2$ and $c^*=1$. Take the plus
branch and the orange rectangle in Figure 4:
\begin{equation}
 D=\{\pi/18\leq\alpha\leq\pi/9,\quad-2\pi/9\leq\beta\leq2\pi/9\}.
\end{equation}
Throughout this rectangle, $\Delta>0$, $h_+>0$ and $\cos\beta>0$.
It covers its sphere patch once: $Q_y=r\sin\beta$ fixes $\beta$ uniquely,
and the outgoing direction in the $xz$ plane changes monotonically with $\alpha$.
Setting $\rho_E=1$ gives
\begin{equation}
 A_{\mathcal P}=\int_{\pi/18}^{\pi/9}\int_{-2\pi/9}^{2\pi/9}
 \frac{2\sqrt3\cos\beta\,[-p+\sqrt\Delta]}{\sqrt\Delta}
 \,d\beta\,d\alpha
 =\boxed{@@PATCH_AREA@@}\quad\text{(reciprocal units)$^2$}.
 \label{eq:worked_area}
\end{equation}
Orders 24 and 48 of tensor Gauss--Legendre quadrature agree within $10^{-12}$.
An independent sphere-coordinate integral, using $dA=K\,dQ_y\,d\gamma$ with
$\gamma$ the outgoing angle in the $xz$ plane, gives the same area within $10^{-12}$.
This validates a geometric area, not a measured intensity or fitted structure.

\textbf{How to evaluate an intensity integral.}
Specify the orientation support, any $L$ window, the desired sphere patch and
the physical surface density. Use Eq.~\eqref{eq:branch_domain} to find its
accepted branch domains. Split at boundaries and chart folds, and apply
Eq.~\eqref{eq:expanded_integral} on patches that cover the sphere region once.
At each quadrature evaluation, calculate $p,\Delta,L_\sigma,\vct Q^E_\sigma$
and $J_A$ directly. The analytic map is continuous; numerical integration
approximates its integral to a checked tolerance. No precomputed root table is
required. On the exact Ewald surface, $L$ has already been selected, so this
two-dimensional surface integral has no additional independent $dL$ integral.
\end{document}
'''


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    A = D @ D
    B = D @ (KI + Q)
    C = Q @ Q + 2 * KI @ Q
    roots = np.array([(-B-np.sqrt(B*B-A*C))/A, (-B+np.sqrt(B*B-A*C))/A])
    intersections = Q + roots[:, None] * D
    residual = float(np.max(abs(np.linalg.norm(intersections + KI, axis=1) - np.linalg.norm(KI))))
    p0 = Q0 + 3 * D0
    p = Q + 3 * D
    assert np.max(abs(roots - [1, 3])) < 1e-12
    assert residual < 1e-12
    assert abs(Q @ D) < 1e-12
    assert np.max(abs(R @ p0 - p)) < 1e-12
    assert abs(np.linalg.norm(p0) - np.linalg.norm(p)) < 1e-12
    # Check the new explanatory examples using the same fixed beam and rod.
    midpoint_exit_norm = float(np.linalg.norm(KI + Q + 2 * D))
    miss_q = -Q0
    miss_d = D0.copy()
    miss_v = KI + miss_q
    miss_A = float(miss_d @ miss_d)
    miss_B = float(miss_d @ miss_v)
    miss_C = float(miss_q @ miss_q + 2 * KI @ miss_q)
    miss_delta = miss_B**2 - miss_A * miss_C
    miss_distance_sq = float(miss_v @ miss_v - miss_B**2 / miss_A)
    assert abs(midpoint_exit_norm - SQ3) < 1e-12
    assert np.allclose([miss_A, miss_B, miss_C, miss_delta, miss_distance_sq],
                       [1, -SQ3, 3+2*SQ3, -2*SQ3, 4+2*SQ3], atol=1e-12, rtol=0)
    assert abs(miss_delta - miss_A * (KI @ KI - miss_distance_sq)) < 1e-12
    integration = integration_verification()
    values = {'UNTILTED': untilted_figure(), 'TILTED': tilted_figure(),
              'EWALD': ewald_figure(), 'WORKFLOW': workflow_figure(),
              'DOMAIN': domain_figure(), 'PATCH_AREA': f"{integration['area_estimates'][-1]:.10f}"}
    text = TEX
    for name, value in values.items():
        text = text.replace('@@' + name + '@@', value)
    assert '@@' not in text
    (OUT / 'Ewald_Tilted_Rod_Examples.tex').write_text(text, encoding='utf-8')
    np.savez_compressed(OUT / 'geometry.npz', R=R, q0=Q0, d0=D0, q=Q, d=D, ki=KI,
                        roots=roots, intersections=intersections,
                        miss_q=miss_q, miss_d=miss_d, miss_coefficients=[miss_A, miss_B, miss_C])
    receipt = {'scope': 'Schematic tilted-rod geometry, continuous domains and surface integration',
               'angle_convention': 'alpha tilt about y; beta circumference before tilt; phi independent tilt azimuth',
               'alpha_deg': 30, 'beta_deg': 0,
               'q': Q.tolist(), 'd': D.tolist(), 'ki': KI.tolist(),
               'A': float(A), 'B': float(B), 'C': float(C),
               'roots': roots.tolist(), 'intersections': intersections.tolist(),
               'sphere_residual_max': residual, 'q_dot_d': float(Q @ D),
               'rotation_point_error': float(np.max(abs(R @ p0-p))),
               'rotation_norm_error': float(abs(np.linalg.norm(p0)-np.linalg.norm(p))),
               'L_motivation': {'midpoint_L': 2, 'midpoint_exit_norm': midpoint_exit_norm,
                   'miss_alpha_deg': 0, 'miss_beta_deg': 180,
                   'miss_q': miss_q.tolist(), 'miss_d': miss_d.tolist(),
                   'miss_coefficients': [miss_A, miss_B, miss_C],
                   'miss_discriminant': miss_delta, 'miss_center_distance_squared': miss_distance_sq},
               'integration': integration,
               'visual_review': 'Pending PDF render and page review'}
    (OUT / 'verification.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
