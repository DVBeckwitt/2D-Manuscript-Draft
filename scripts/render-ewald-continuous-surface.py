"""Exact one-beam rod intersections: point -> curve -> Ewald-surface patch.

All numerical values are schematic. C=I, Q=Rz(beta)Ry(alpha)(g0+L*cstar*z).
The same orthographic camera and sphere scale are used in all three panels.
The second intersection is retained in (a); (b,c) follow the plus root.
"""

from pathlib import Path
import json
import hashlib

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyArrowPatch, Polygon
from matplotlib.collections import PolyCollection
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "ewald_continuous_surface"
EXPORT = ROOT / "output" / "pdf"
K = 2.0
INCIDENCE = 25.0
KI = K * np.array([0., np.cos(np.deg2rad(INCIDENCE)), -np.sin(np.deg2rad(INCIDENCE))])
E = -KI
G0 = np.array([.9, -.45, 0.])
CSTAR = 1.0
ALIM, BLIM = (8., 48.), (-48., -10.)
A0, B0 = np.mean(ALIM), np.mean(BLIM)
VIEW = np.array([.55, 1., .55])
VIEW /= np.linalg.norm(VIEW)
RIGHT = np.cross([0., 0., 1.], VIEW)
RIGHT /= np.linalg.norm(RIGHT)
UP = np.cross(VIEW, RIGHT)
PROJ = np.stack([RIGHT, UP], axis=1)

INK = "#243746"
GRAY = "#6D7B84"
BLUE = "#568EAC"
SPHERE = "#F1F6FA"
TEAL = "#087F83"
PURPLE = "#8E68A5"
ORANGE = "#D76B25"
ROD = "#418760"
PALE = "#D7EBE8"


def project(v):
    return np.asarray(v) @ PROJ


def rod(alpha, beta):
    """Angles in degrees; return exact q and d with broadcast leading axes."""
    alpha, beta = np.broadcast_arrays(np.deg2rad(alpha), np.deg2rad(beta))
    sa, ca, sb, cb = np.sin(alpha), np.cos(alpha), np.sin(beta), np.cos(beta)
    u, v = G0[:2]
    q = np.stack([u*ca*cb-v*sb, u*ca*sb+v*cb, -u*sa], axis=-1)
    d = CSTAR*np.stack([sa*cb, sa*sb, ca], axis=-1)
    return q, d


def select(alpha, beta, sign=1):
    q, d = rod(alpha, beta)
    v = KI+q
    aa = np.sum(d*d, axis=-1)
    bb = 2*np.sum(d*v, axis=-1)
    cc = np.sum(v*v, axis=-1)-K*K
    disc = bb*bb-4*aa*cc
    if np.any(disc < 0):
        raise ValueError("Selected angular domain contains a missed intersection")
    ell = (-bb+sign*np.sqrt(disc))/(2*aa)
    return q+ell[..., None]*d, ell, disc


def arrow2(ax, start, end, color=INK, lw=1.15, size=8, z=8, **kwargs):
    artist = FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=size,
                             color=color, lw=lw, shrinkA=0, shrinkB=1.0,
                             zorder=z, **kwargs)
    ax.add_patch(artist)
    return artist


def arrow3(ax, start, end, **kwargs):
    return arrow2(ax, project(start), project(end), **kwargs)


def line3(ax, points, **kwargs):
    p = project(points)
    return ax.plot(p[..., 0], p[..., 1], **kwargs)


def dot3(ax, p, color, size=18, edge="white", z=12):
    p = project(p)
    ax.scatter(p[..., 0], p[..., 1], c=color, s=size, edgecolor=edge,
               linewidth=.75, zorder=z)


def label3(ax, p, label, dx=0, dy=0, color=INK, size=8.3, **kwargs):
    xy = project(p) + np.array([dx, dy])
    return ax.text(*xy, label, color=color, fontsize=size, zorder=15, **kwargs)


def visible_circle(ax, points):
    """Visibility relative to the Ewald center, not the reciprocal origin."""
    depth = (points-E) @ VIEW
    for front, style, opacity in [(False, (0, (2, 2)), .32), (True, "-", .47)]:
        use = depth >= 0 if front else depth < 0
        p = points.copy()
        p[~use] = np.nan
        line3(ax, p, color=BLUE, lw=.65, ls=style, alpha=opacity, zorder=1)


def sphere(ax, centers=True):
    cp = project(E)
    ax.add_patch(Circle(cp, K, facecolor=SPHERE, edgecolor=BLUE, linewidth=.85, zorder=0))
    t = np.linspace(0, 2*np.pi, 801)
    for basis in [(np.array([1.,0.,0.]), np.array([0.,1.,0.])),
                  (np.array([0.,1.,0.]), np.array([0.,0.,1.]))]:
        circle = E+K*(np.cos(t)[:,None]*basis[0]+np.sin(t)[:,None]*basis[1])
        visible_circle(ax, circle)
    if centers:
        dot3(ax, E, BLUE, 8, edge=BLUE)
        dot3(ax, np.zeros(3), INK, 10, edge=INK)
    ax.set_aspect("equal")
    ax.set_xlim(cp[0]-K-.25, cp[0]+K+.25)
    ax.set_ylim(cp[1]-K-.38, cp[1]+K+.40)
    ax.axis("off")


def rod_line(ax, alpha, beta, color=ROD, lw=1.6, opacity=1, z=5):
    q, d = rod(alpha,beta)
    qp, lp, _ = select(alpha,beta,1)
    qm, lm, _ = select(alpha,beta,-1)
    ends=q+np.array([lm-.26, lp+.26])[:,None]*d
    line3(ax, ends, color=color, lw=lw, alpha=opacity, zorder=z)
    return qp, qm


def curve_arrow(ax, pts, fraction, color, step=12):
    i = int((len(pts)-step-1)*fraction)
    arrow3(ax, pts[i], pts[i+step], color=color, lw=1.55, size=8, z=10)


def orientation_inset(fig, rect):
    ax = fig.add_axes(rect)
    ax.set_aspect("equal")
    ax.axis("off")
    # Same camera; this inset is a unit-normal construction, not an Ewald sphere.
    origin = np.zeros(3)
    n = rod(A0,B0)[1]/CSTAR
    plane = np.array([[-.45,-.75,0],[.80,-.75,0],[.80,.65,0],[-.45,.65,0]])
    ax.add_patch(Polygon(project(plane),facecolor="#F4F5F6",edgecolor="#D9DFE2",lw=.5))
    arrow3(ax,origin,[0,0,1.25],color=GRAY,lw=.9,size=6)
    arrow3(ax,origin,[.96,0,0],color=GRAY,lw=.9,size=6)
    arrow3(ax,origin,1.2*n,color=ROD,lw=1.4,size=7)
    az=np.deg2rad(B0)
    an=np.linspace(0,np.deg2rad(A0),100)
    arc=.82*np.stack([np.sin(an)*np.cos(az),np.sin(an)*np.sin(az),np.cos(an)],axis=-1)
    line3(ax,arc,color=TEAL,lw=1.2,zorder=4)
    bn=np.linspace(0,az,100)
    arc_b=.54*np.stack([np.cos(bn),np.sin(bn),np.zeros_like(bn)],axis=-1)
    line3(ax,arc_b,color=PURPLE,lw=1.2,zorder=4)
    ground=np.array([n[0],n[1],0.])*1.2
    line3(ax,np.array([1.2*n,ground]),color=ROD,lw=.6,ls=(0,(2,2)),zorder=2)
    line3(ax,np.array([origin,ground]),color=ROD,lw=.6,ls=(0,(2,2)),zorder=2)
    label3(ax,[0,0,1.25],r"$\hat{\mathbf{n}}$",dx=.04,dy=.04,color=GRAY,size=8)
    label3(ax,1.2*n,r"$\hat{\mathbf{n}}_c$",dx=-.08,dy=.04,color=ROD,size=8,ha="right")
    label3(ax,[.96,0,0],r"$\hat{\mathbf{e}}_1$",dy=-.12,color=GRAY,size=7.5,ha="center")
    label3(ax,arc[50],r"$\alpha$",dx=-.045,dy=.09,color=TEAL,size=9)
    label3(ax,arc_b[50],r"$\beta$",dx=-.04,dy=-.19,color=PURPLE,size=9)
    p = project(np.vstack([plane,[0,0,1.25],1.2*n]))
    ax.set_xlim(p[:,0].min()-.25,p[:,0].max()+.25)
    ax.set_ylim(p[:,1].min()-.28,p[:,1].max()+.17)
    return ax


def validate(alpha,beta,qplus,lplus,disc):
    qminus,lminus,_=select(alpha,beta,-1)
    q,d=rod(alpha,beta)
    all_q=np.concatenate([qplus.reshape(-1,3),qminus.reshape(-1,3)])
    sphere_error=float(np.max(np.abs(np.linalg.norm(KI+all_q,axis=-1)-K)))
    orthogonality=float(np.max(np.abs(np.sum(q*d,axis=-1))))
    # Independently apply right-handed matrices and solve with numpy.roots.
    root_error=0.; rotation_error=0.
    for a in [ALIM[0],A0,ALIM[1]]:
        for b in [BLIM[0],B0,BLIM[1]]:
            ar,br=np.deg2rad([a,b]); ca,sa,cb,sb=np.cos(ar),np.sin(ar),np.cos(br),np.sin(br)
            ry=np.array([[ca,0,sa],[0,1,0],[-sa,0,ca]])
            rz=np.array([[cb,-sb,0],[sb,cb,0],[0,0,1]])
            qr=rz@ry@G0; dr=rz@ry@np.array([0,0,CSTAR])
            qf,df=rod(a,b)
            rotation_error=max(rotation_error,float(np.linalg.norm(qr-qf)),float(np.linalg.norm(dr-df)))
            roots=np.sort(np.roots([dr@dr,2*dr@(KI+qr),(KI+qr)@(KI+qr)-K*K]))
            expected=np.array([select(a,b,-1)[1],select(a,b,1)[1]])
            root_error=max(root_error,float(np.max(abs(roots-expected))))
    # A regular local 2D patch requires a nonzero surface area element.
    dqa=np.gradient(qplus,np.deg2rad(alpha[0]),axis=1,edge_order=2)
    dqb=np.gradient(qplus,np.deg2rad(beta[:,0]),axis=0,edge_order=2)
    area=np.linalg.norm(np.cross(dqa,dqb),axis=-1)
    min_front=float(np.min((qplus-E)@VIEW))
    assert sphere_error < 1e-12 and orthogonality < 1e-12
    assert root_error < 1e-12 and rotation_error < 1e-12
    assert float(disc.min())>0 and float(area.min())>.1 and min_front>0
    receipt={
        "purpose":"Exact schematic point-to-curve-to-surface geometry; no intensity or detector-acceptance prediction",
        "frame":"C=I; right-handed Rz(beta)Ry(alpha); e3=z and tilt axis=e2=y",
        "units":"arbitrary reciprocal-space units; L dimensionless",
        "ki":KI.tolist(),"sphere_center":E.tolist(),"K":K,"g0":G0.tolist(),"cstar":CSTAR,
        "incidence_deg":INCIDENCE,"alpha_deg":list(ALIM),"beta_deg":list(BLIM),
        "selected_orientation_deg":[float(A0),float(B0)],"selected_branch":"plus",
        "sphere_residual_max":sphere_error,"q_dot_d_max":orthogonality,
        "independent_polynomial_root_difference_max":root_error,
        "independent_rotation_difference_max":rotation_error,
        "discriminant_min":float(disc.min()),"surface_area_element_min":float(area.min()),
        "selected_patch_depth_min":min_front,"grid_shape":list(alpha.shape),
        "both_branch_sample_count":int(all_q.shape[0]),
        "shared_camera":{"view":VIEW.tolist(),"right":RIGHT.tolist(),"up":UP.tolist()},
        "shared_equal_plot_limits":True,
        "continuity":"Fixed branch on a connected angular rectangle, positive discriminant and nonzero chart area",
        "visual_review":"Pending rendered PDF inspection",
    }
    return receipt


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    EXPORT.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":8.2,
        "mathtext.fontset":"dejavusans","pdf.fonttype":42,"svg.fonttype":"none",
        "axes.linewidth":.65,"xtick.labelsize":7,"ytick.labelsize":7})
    al=np.linspace(*ALIM,241); bl=np.linspace(*BLIM,221)
    aa,bb=np.meshgrid(al,bl)
    qp,lp,disc=select(aa,bb)
    receipt=validate(aa,bb,qp,lp,disc)
    np.savez_compressed(OUT/"geometry.npz",alpha_deg=aa,beta_deg=bb,Q_plus=qp,L_plus=lp,discriminant=disc,
                        Q_minus=select(aa,bb,-1)[0],ki=KI,camera=PROJ)
    p0,l0,_=select(A0,B0); m0,lm0,_=select(A0,B0,-1)
    q0,d0=rod(A0,B0)

    fig=plt.figure(figsize=(7.2,4.7),facecolor="white")
    panel_x=[.025,.354,.683]
    axes=[fig.add_axes([x,.355,.292,.525]) for x in panel_x]
    titles=["One orientation",r"Vary $\alpha$",r"Vary $\alpha$ and $\beta$"]
    subtitles=[r"$\alpha=\alpha_0,\;\beta=\beta_0$",r"$\beta=\beta_0$ held fixed","One continuous surface patch"]
    for i,(x,ax,title,sub) in enumerate(zip(panel_x,axes,titles,subtitles)):
        fig.text(x,.948,"abc"[i],fontsize=11,weight="bold",color=INK)
        fig.text(x+.029,.95,title,fontsize=10.2,weight="bold",color=INK)
        fig.text(x+.029,.91,sub,fontsize=7.8,color=GRAY)
        sphere(ax)

    a,b,c=axes
    # a: the rod, both roots, and the physical vector triangle.
    rod_line(a,A0,B0)
    arrow3(a,E,np.zeros(3),color=BLUE,lw=1.3,size=8)
    arrow3(a,E,p0,color=BLUE,lw=1.3,size=8)
    arrow3(a,np.zeros(3),p0,color=ORANGE,lw=1.7,size=9)
    dot3(a,q0,ROD,15)
    dot3(a,m0,"#C6CDD0",24,edge=GRAY)
    dot3(a,p0,ORANGE,40)
    label3(a,E,r"$-\mathbf{k}'_i$",dx=.13,dy=.04,color=BLUE)
    label3(a,np.zeros(3),"O",dx=.12,dy=-.06,size=9)
    label3(a,.49*E,r"$\mathbf{k}'_i$",dx=.12,dy=.03,color=BLUE)
    label3(a,.49*E+.51*p0,r"$\mathbf{k}'_f$",dx=-.05,dy=.14,color=BLUE,ha="center")
    label3(a,.61*p0,r"$\mathbf{Q}^E_+$",dx=.16,dy=-.10,color=ORANGE,size=8.3)
    label3(a,p0,r"$P:\ L_+$",dx=.22,dy=.43,color=ORANGE,ha="left",size=8.5)
    label3(a,m0,r"$L_-$",dx=-.10,dy=-.18,color=GRAY,ha="right")
    label3(a,q0,r"$\mathbf{q}\ (L=0)$",dx=-.05,dy=.03,color=ROD,ha="right")
    # A parallel external arrow makes the rod direction clear without hiding the chord.
    dp=project(d0); perp=np.array([-dp[1],dp[0]])/np.linalg.norm(dp)
    start=project(q0+.56*d0)+.20*perp
    end=project(q0+1.10*d0)+.20*perp
    arrow2(a,start,end,color=ROD,lw=1.3,size=7)
    a.text(*(end+.09*perp),r"$\mathbf{d}$",fontsize=9,color=ROD,ha="right")

    # b: three representative rods and the analytically sampled continuous curve.
    a_sample=[ALIM[0],A0,ALIM[1]]
    for angle in a_sample:
        rod_line(b,angle,B0,color=ROD,lw=1.05,opacity=.30,z=3)
        pi=select(angle,B0)[0]
        dot3(b,pi,TEAL,size=23)
    curve=select(al,B0)[0]
    line3(b,curve,color=TEAL,lw=2.6,zorder=8)
    curve_arrow(b,curve,.70,TEAL,step=18)
    dot3(b,p0,ORANGE,size=40)
    label3(b,p0,"P",dx=.11,dy=.03,color=ORANGE,size=9)
    label3(b,curve[0],r"$\alpha_{\min}$",dx=.16,dy=.10,color=TEAL)
    label3(b,curve[-1],r"$\alpha_{\max}$",dx=-.05,dy=-.22,color=TEAL,ha="center")
    label3(b,np.zeros(3),"O",dx=.12,dy=-.06,size=9)
    label3(b,E,r"$-\mathbf{k}'_i$",dx=.12,dy=.01,color=BLUE)

    # c: uniform patch fill with true projected coordinate curves. No intensity scale.
    faces=[]
    # Sparse filled cells suffice; the dense saved arrays are used for verification.
    am,bm=np.meshgrid(np.linspace(*ALIM,61),np.linspace(*BLIM,61))
    qm=project(select(am,bm)[0])
    for iy in range(len(qm)-1):
        for ix in range(len(qm[0])-1):
            faces.append(qm[iy:iy+2,ix:ix+2][[0,0,1,1],[0,1,1,0]])
    c.add_collection(PolyCollection(faces,facecolors=PALE,edgecolors="none",antialiased=False,zorder=3))
    agrid=np.linspace(*ALIM,7); bgrid=np.linspace(*BLIM,7)
    for bi in bgrid:
        line3(c,select(al,bi)[0],color=TEAL,lw=.75,alpha=.80,zorder=5)
    for ai in agrid:
        line3(c,select(ai,bl)[0],color=PURPLE,lw=.75,alpha=.85,zorder=5)
    line3(c,curve,color=TEAL,lw=2.3,zorder=7)
    curve_arrow(c,curve,.70,TEAL,step=18)
    beta_curve=select(A0,bl)[0]
    curve_arrow(c,beta_curve,.10,PURPLE,step=18)
    dot3(c,p0,ORANGE,40)
    label3(c,p0,"P",dx=.14,dy=.02,color=ORANGE,size=9)
    label3(c,np.zeros(3),"O",dx=.12,dy=-.06,size=9)
    label3(c,E,r"$-\mathbf{k}'_i$",dx=.13,dy=.03,color=BLUE)

    # The lower row explains the three degrees of freedom without covering geometry.
    fig.text(.043,.319,r"$\mathbf{Q}(L)=\mathbf{q}+L\mathbf{d}$",
             fontsize=10,color=INK)
    orientation_inset(fig,[.043,.065,.16,.215])
    fig.text(.211,.218,"Crystallite",color=ROD,fontsize=7.3)
    fig.text(.211,.190,"orientation",color=ROD,fontsize=7.3)
    fig.text(.211,.143,r"Tilt $\alpha$",color=TEAL,fontsize=7.6)
    fig.text(.211,.110,r"Azimuth $\beta$",color=PURPLE,fontsize=7.6)

    fig.text(.367,.319,r"$\mathbf{Q}^E_+(\alpha,\beta_0)$",fontsize=10.5,color=TEAL)
    fig.text(.367,.253,"Rotating the rod moves",fontsize=8.5,color=INK)
    fig.text(.367,.218,"its intersection continuously.",fontsize=8.5,color=INK)
    fig.text(.367,.160,r"$L=L_+(\alpha,\beta_0)$",fontsize=9.5,color=INK)
    fig.text(.367,.105,"Fixed Ewald sphere",fontsize=8.4,color=BLUE)

    # The rectangular parameter domain uses the same two families of grid lines.
    grid=fig.add_axes([.721,.085,.14,.19])
    grid.set_facecolor(PALE)
    grid.set_xlim(ALIM);grid.set_ylim(BLIM)
    for ai in agrid: grid.axvline(ai,color=PURPLE,lw=.7,alpha=.85)
    for bi in bgrid: grid.axhline(bi,color=TEAL,lw=.7,alpha=.8)
    grid.axhline(B0,color=TEAL,lw=2)
    grid.scatter([A0],[B0],c=ORANGE,s=29,edgecolor="white",linewidth=.7,zorder=5)
    grid.text(A0+2.2,B0+1.4,"P",fontsize=8.5,color=ORANGE)
    grid.set_xticks([ALIM[0],A0,ALIM[1]],labels=[r"$\alpha_{\min}$",r"$\alpha_0$",r"$\alpha_{\max}$"])
    grid.set_yticks([BLIM[0],B0,BLIM[1]],labels=[r"$\beta_{\min}$",r"$\beta_0$",r"$\beta_{\max}$"])
    grid.tick_params(length=2,pad=3)
    for spine in grid.spines.values():spine.set_color("#99ADB5")
    fig.text(.702,.319,r"$(\alpha,\beta)\ \longmapsto\ \mathbf{Q}^E_+(\alpha,\beta)$",fontsize=9.6,color=INK)
    fig.text(.884,.215,"Same grid",fontsize=7.3,color=INK)
    fig.text(.884,.182,"on sphere",fontsize=7.3,color=INK)
    # Thin correspondence arrow outside the sphere (not a reciprocal-space vector).
    fig.patches.append(FancyArrowPatch((.877,.242),(.907,.365),transform=fig.transFigure,
        connectionstyle="arc3,rad=.23",arrowstyle="->",mutation_scale=9,lw=.85,color=GRAY))
    fig.text(.03,.019,"Schematic geometry; one beam and one selected branch. Shading identifies geometric coverage.",
             fontsize=7.7,color=GRAY)

    # Light panel separators stay outside every sphere.
    for x in [.337,.666]:
        fig.lines.append(Line2D([x,x],[.075,.97],transform=fig.transFigure,color="#DDE4E7",lw=.7))
    fig.canvas.draw()
    renderer=fig.canvas.get_renderer()
    for t in fig.findobj(matplotlib.text.Text):
        if t.get_visible() and t.get_text():
            box=t.get_window_extent(renderer)
            assert box.x0>=0 and box.y0>=0 and box.x1<=fig.bbox.width and box.y1<=fig.bbox.height,t.get_text()
    stem=EXPORT/"ewald_continuous_surface"
    for suffix in [".pdf",".svg"]:fig.savefig(stem.with_suffix(suffix))
    fig.savefig(stem.with_suffix(".png"),dpi=240)
    plt.close(fig)
    receipt["selected_L_plus"]=float(l0);receipt["selected_L_minus"]=float(lm0)
    receipt["source_sha256"]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    receipt["figure_size_inches"]=[7.2,4.7]
    receipt["labels_inside_canvas"]=True
    (OUT/"verification.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    caption=r"""Continuous Ewald-surface construction from crystallite orientation. The same incident vector $\mathbf k'_i$, sphere radius $K=|\mathbf k'_i|$, and orthographic view are used in all panels. (a) At fixed $(\alpha_0,\beta_0)$, the green rod $\mathbf Q=\mathbf q+L\mathbf d$ meets the sphere at two roots, $L_+$ and $L_-$. The orange point $P$ marks the plus branch. The blue vectors and orange transfer satisfy $\mathbf k'_f=\mathbf k'_i+\mathbf Q^E_+$ and $|\mathbf k'_f|=K$. The origin is $O$ and the sphere center is $-\mathbf k'_i$. The inset defines crystallite tilt $\alpha$ and azimuth $\beta$ relative to the mean normal $\hat{\mathbf n}$ and basal reference direction $\hat{\mathbf e}_1$. (b) Varying $\alpha$ at fixed $\beta_0$ rotates the rod and traces the continuous teal curve $\mathbf Q^E_+(\alpha,\beta_0)$. Three faint green rods illustrate positions along that sweep. (c) Varying both angles fills a surface patch. Teal grid lines vary $\alpha$ at fixed $\beta$; purple grid lines vary $\beta$ at fixed $\alpha$. The lower rectangular grid uses the same coordinates, colors, highlighted $\beta_0$ curve and marked point $P$. Shading identifies geometric coverage. All selected points are calculated analytically from the same line--sphere quadratic. Pale blue solid and dashed construction arcs distinguish front and rear portions of the sphere. The schematic uses $\mathbf C=\mathbf I$, $\mathbf Q=R_z(\beta)R_y(\alpha)[(0.9,-0.45,0)+L(0,0,1)]$, $K=2$, incidence $25^\circ$, $8^\circ\leq\alpha\leq48^\circ$, and $-48^\circ\leq\beta\leq-10^\circ$, in arbitrary reciprocal units, with $(\alpha_0,\beta_0)=(28^\circ,-29^\circ)$. The displayed plus branch has a positive discriminant throughout this domain. The geometry illustrates Ewald selection before optical weights and detector acceptance."""
    (OUT/"caption.tex").write_text(caption+"\n",encoding="utf-8")
    print(json.dumps(receipt,indent=2))


if __name__=="__main__":
    main()
