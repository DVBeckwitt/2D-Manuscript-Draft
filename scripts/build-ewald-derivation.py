"""Build a self-contained, illustrated LaTeX derivation of Ewald selection.

The generated .tex embeds every figure as TikZ paths; it requires no companion
images or bibliography. All figure coordinates come from the equations below.
The numerical fixture is schematic and independent of any measured specimen.
"""
from pathlib import Path
import json
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output'/'ewald_derivation'
K=2.0
CSTAR=1.0
G0=np.array([.9,0.,0.])
KI=K*np.array([0.,np.cos(np.deg2rad(25)),-np.sin(np.deg2rad(25))])
E=-KI
A0,B0=25.,-60.
ARANGE,BRANGE=(8.,42.),(-80.,-40.)
VIEW=np.array([.8,.5,.7]);VIEW/=np.linalg.norm(VIEW)
RIGHT=np.cross([0.,0.,1.],VIEW);RIGHT/=np.linalg.norm(RIGHT)
UP=np.cross(VIEW,RIGHT)
P=np.stack([RIGHT,UP],axis=1)

def rotz(b):
    s,c=np.sin(b),np.cos(b)
    return np.array([[c,-s,0],[s,c,0],[0,0,1]])

def roty(a):
    s,c=np.sin(a),np.cos(a)
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])

def rod(a,b):
    a,b=np.broadcast_arrays(np.deg2rad(a),np.deg2rad(b))
    sa,ca,sb,cb=np.sin(a),np.cos(a),np.sin(b),np.cos(b)
    g1,g2=G0[:2]
    q=np.stack([g1*ca*cb-g2*sb,g1*ca*sb+g2*cb,-g1*sa],axis=-1)
    n=np.stack([sa*cb,sa*sb,ca],axis=-1)
    return q,n

def solve(a,b,sign=1):
    q,n=rod(a,b)
    u=np.sum(KI*n,axis=-1);v=np.sum(q*q,axis=-1)+2*np.sum(KI*q,axis=-1)
    D=u*u-v
    if np.any(D<0):raise ValueError('Missed sphere in selected diagram domain')
    t=-u+sign*np.sqrt(D)
    return q+t[...,None]*n,t/CSTAR,D

QSTAR,LSTAR,_=solve(A0,B0)
GSTAR=G0+np.array([0.,0.,CSTAR*LSTAR])
GMAG=float(np.linalg.norm(GSTAR))

class Drawing:
    def __init__(self,w,h):
        self.s=[r'\begin{tikzpicture}[x=1cm,y=1cm,line cap=round,line join=round,font=\footnotesize]',
                fr'\path[use as bounding box] (0,0) rectangle ({w},{h});']
    @staticmethod
    def xy(p):return f'({p[0]:.5f},{p[1]:.5f})'
    def line(self,pts,opt='draw=ink,line width=.65pt',closed=False):
        pts=np.asarray(pts)
        self.s.append('\\path['+opt+'] '+' -- '.join(self.xy(p) for p in pts)+(' -- cycle' if closed else '')+';')
    def arrow(self,p,q,color='ink',width=1):
        self.line([p,q],f'draw={color},line width={width}pt,-{{Stealth[length=1.7mm]}}')
    def dot(self,p,color='orange',radius=.045):
        self.s.append(fr'\filldraw[fill={color},draw=white,line width=.45pt] {self.xy(p)} circle ({radius}cm);')
    def circle(self,c,r,opt):
        self.s.append(fr'\path[{opt}] {self.xy(c)} circle ({r:.5f}cm);')
    def text(self,p,t,opt='anchor=west,text=ink'):
        self.s.append('\\node[anchor=west,'+opt+'] at '+self.xy(p)+' {'+t+'};')
    def done(self):return '\n'.join(self.s+[r'\end{tikzpicture}'])

def proj(v,origin,scale):return np.asarray(v)@P*scale+origin

def sphere(d,center,radius,origin,scale,color='blue',fill='paleBlue'):
    xy=proj(center,origin,scale)
    d.circle(xy,radius*scale,f'fill={fill},fill opacity=.35,draw={color},line width=.7pt')
    t=np.linspace(0,2*np.pi,151)
    for b1,b2 in [(np.array([1.,0.,0.]),np.array([0.,1.,0.])),
                  (np.array([0.,1.,0.]),np.array([0.,0.,1.]))]:
        pts=center+radius*(np.cos(t)[:,None]*b1+np.sin(t)[:,None]*b2)
        visibility=(pts-center)@VIEW>=0
        cuts=np.r_[0,np.flatnonzero(visibility[1:]!=visibility[:-1])+1,len(pts)]
        for i,j in zip(cuts[:-1],cuts[1:]):
            piece=pts[max(0,i-1):min(len(pts),j+1)]
            dash='' if visibility[i] else ',dash pattern=on 1pt off 1.5pt'
            d.line(proj(piece,origin,scale),f'draw={color},opacity=.38,line width=.45pt'+dash)

def fig_rotation():
    d=Drawing(16.4,5.0)
    d.text([.05,4.8],r'\textbf{(a) Azimuth $\beta$ about the mean normal}')
    d.text([8.2,4.8],r'\textbf{(b) Tilt $\alpha$ about the transported axis}')
    # Looking down the mean normal makes the azimuth angle directly visible.
    o=np.array([3.1,2.45]);radius=1.65
    gp=np.array([np.cos(np.deg2rad(B0)),np.sin(np.deg2rad(B0))])
    d.circle(o,radius,'draw=purple,opacity=.45,line width=.75pt')
    d.arrow(o,o+[radius,0],'gray',1.1)
    d.arrow(o,o+radius*gp,'purple',1.1)
    d.dot(o+[radius,0],'gray',.055);d.dot(o+radius*gp,'purple',.055)
    ba=np.linspace(0,np.deg2rad(B0),61)
    arc=o+np.stack([np.cos(ba),np.sin(ba)],axis=-1)
    d.line(arc,'draw=purple,line width=1pt,-{Stealth[length=1.6mm]}')
    d.text(o+[radius+.10,.10],r'$\mathbf G(L_0)$','text=gray')
    d.text(o+radius*gp+[.12,-.08],r'$\mathbf P=R_z(\beta)\mathbf G$','text=purple')
    d.text(o+[-.10,.18],r'$\odot\ \hat{\mathbf n}$','anchor=east')
    d.text(arc[30]+[.15,-.12],r'$\beta$','text=purple')
    d.dot(o,'ink',.035)
    d.text([.8,.30],r'View along the normal; $G_3=c^*L_0$ stays fixed.',r'text=gray,font=\scriptsize')

    # Meridional section after beta: screen horizontal is the local radial direction.
    o2=np.array([9.15,1.0]);sc=.85
    before=np.array([G0[0],GSTAR[2]])
    a=np.deg2rad(A0)
    after=np.array([G0[0]*np.cos(a)+GSTAR[2]*np.sin(a),GSTAR[2]*np.cos(a)-G0[0]*np.sin(a)])
    th0=np.arctan2(before[0],before[1]);th1=th0+a
    th=np.linspace(0,np.pi/2,101)
    quarter=GMAG*np.stack([np.sin(th),np.cos(th)],axis=-1)
    d.line(o2+sc*quarter,'draw=gray,opacity=.55,line width=.7pt')
    d.arrow(o2,o2+sc*np.array([0,4.0]),'gray',.7)
    d.arrow(o2,o2+sc*np.array([3.8,0]),'gray',.7)
    d.arrow(o2,o2+sc*before,'purple',1.1)
    d.arrow(o2,o2+sc*after,'orange',1.2)
    d.dot(o2+sc*before,'purple',.055);d.dot(o2+sc*after,'orange',.055)
    ath=np.linspace(th0,th1,61)
    ac=1.45*np.stack([np.sin(ath),np.cos(ath)],axis=-1)
    d.line(o2+sc*ac,'draw=teal,line width=1pt,-{Stealth[length=1.6mm]}')
    d.text(o2+sc*ac[28]+[.08,.20],r'$\alpha$','text=teal')
    d.text(o2+sc*before+[.14,.13],r'$\mathbf P$','text=purple')
    d.text(o2+sc*after+[.12,.12],r'$\mathbf Q$','text=orange')
    d.text(o2+[.10,3.40],r'$\hat{\mathbf n}$')
    d.text(o2+[3.60,-.12],r'$\hat{\mathbf e}_r(\beta)$','anchor=north,text=gray')
    d.text([13.35,2.72],r'$|\mathbf Q|=|\mathbf G|$','text=ink')
    d.text([13.35,2.25],r'$\otimes\ \hat{\mathbf b}_t(\beta)$','text=teal')
    d.text([13.35,1.85],r'axis into the page',r'text=gray,font=\scriptsize')
    return d.done()

def fixed_circle():
    si=KI/K
    w=np.cross(si,[1.,0.,0.]);w/=np.linalg.norm(w)
    z=np.cross(si,w)
    center=-GMAG*GMAG/(2*K)*si
    radius=GMAG*np.sqrt(1-GMAG*GMAG/(4*K*K))
    t=np.linspace(0,2*np.pi,181)
    return center+radius*(np.cos(t)[:,None]*w+np.sin(t)[:,None]*z)

def fig_fixed_and_rod():
    d=Drawing(16.4,6.0)
    d.text([.05,5.75],r'\textbf{(a) Fix $L$: two spheres select a curve}')
    d.text([8.2,5.75],r'\textbf{(b) Fix the angles: solve along the rod}')
    scale=.68
    for centerx in [4.0,12.2]:
        o=np.array([centerx,2.95])
        sphere(d,E,K,o,scale)
        d.dot(o,'ink',.035)
        d.dot(proj(E,o,scale),'blue',.035)
        d.text(o+[.08,-.07],'O')
    o=np.array([4.,2.95])
    sphere(d,np.zeros(3),GMAG,o,scale,'gray','paleGray')
    circle=fixed_circle()
    d.line(proj(circle,o,scale),'draw=teal,line width=1.35pt')
    d.dot(proj(QSTAR,o,scale),'orange',.06)
    d.text([.35,.50],r'Gray: $|\mathbf Q|=g(L_0)$','text=gray')
    d.text([.35,.10],r'Blue: $|\mathbf k\!+\!\mathbf Q|=K$','text=blue')
    d.text([4.6,.50],r'Teal: intersection','text=teal')
    o=np.array([12.2,2.95]);q,n=rod(A0,B0)
    qm,lm,_=solve(A0,B0,-1)
    ends=q+np.array([lm-.35,LSTAR+.38])[:,None]*n
    d.line(proj(ends,o,scale),'draw=green,line width=1.5pt')
    d.arrow(proj(E,o,scale),o,'blue',.8)
    d.arrow(proj(E,o,scale),proj(QSTAR,o,scale),'blue',.8)
    d.arrow(o,proj(QSTAR,o,scale),'orange',1)
    d.dot(proj(q,o,scale),'green',.045)
    d.dot(proj(qm,o,scale),'gray',.055)
    d.dot(proj(QSTAR,o,scale),'orange',.065)
    d.text(proj(QSTAR,o,scale)+[.12,.17],r'$L_+$','text=orange')
    d.text(proj(qm,o,scale)+[-.08,-.20],r'$L_-$','text=gray,anchor=east')
    d.text(proj(q,o,scale)+[.15,-.12],r'$L=0$','text=green')
    d.text(proj(E,o,scale)+[-.12,.01],r'$-\mathbf k$','text=blue,anchor=east')
    d.text([8.5,.72],r'$\mathbf Q(L)=\mathbf q+c^*L\hat{\mathbf n}_c$','text=green')
    d.text([8.5,.34],r'Elasticity determines the allowed $L$ values.',r'text=gray,font=\scriptsize')
    return d.done()

def fig_chart():
    d=Drawing(16.4,5.7)
    d.text([.05,5.45],r'\textbf{(a) Sample only the orientation angles}')
    d.text([8.2,5.45],r'\textbf{(b) Substitute the selected $L_+(\alpha,\beta)$}')
    low=np.array([.95,1.15]);wh=np.array([4.4,3.2])
    d.line([low,low+[wh[0],0],low+wh,low+[0,wh[1]]],'draw=gray,fill=paleGreen',True)
    for f in np.linspace(0,1,7):
        d.line([low+[f*wh[0],0],low+[f*wh[0],wh[1]]],'draw=purple,line width=.6pt')
        d.line([low+[0,f*wh[1]],low+[wh[0],f*wh[1]]],'draw=teal,line width=.6pt')
    d.line([low+[0,wh[1]/2],low+[wh[0],wh[1]/2]],'draw=teal,line width=1.7pt')
    d.dot(low+wh/2,'orange',.07)
    d.text(low+wh/2+[.12,.15],'P','text=orange')
    d.text(low+[-.15,wh[1]],r'$\beta_{\max}$','anchor=east')
    d.text(low+[-.15,0],r'$\beta_{\min}$','anchor=east')
    d.text(low+[0,-.28],r'$\alpha_{\min}$','anchor=north')
    d.text(low+[wh[0],-.28],r'$\alpha_{\max}$','anchor=north')
    d.text([1.,.35],r'Teal: vary $\alpha$ at fixed $\beta$.','text=teal')
    d.text([1.,.04],r'Purple: vary $\beta$ at fixed $\alpha$.','text=purple')
    d.arrow([5.8,2.75],[7.8,2.75],'ink',.9)
    d.text([6.8,3.25],r'$L_+(\alpha,\beta)$','anchor=center')
    d.text([6.8,2.25],r'solve, then substitute',r'anchor=center,font=\scriptsize')
    o=np.array([12.0,1.6]);scale=1.00
    sphere(d,E,K,o,scale)
    al=np.linspace(*ARANGE,101);bl=np.linspace(*BRANGE,101)
    boundary=np.concatenate([solve(al,BRANGE[0])[0],solve(ARANGE[1],bl)[0],
                             solve(al[::-1],BRANGE[1])[0],solve(ARANGE[0],bl[::-1])[0]])
    d.line(proj(boundary,o,scale),'draw=none,fill=paleGreen,fill opacity=.95',True)
    for b in np.linspace(*BRANGE,7):d.line(proj(solve(al,b)[0],o,scale),'draw=teal,line width=.65pt')
    for a in np.linspace(*ARANGE,7):d.line(proj(solve(a,bl)[0],o,scale),'draw=purple,line width=.65pt')
    d.line(proj(solve(al,B0)[0],o,scale),'draw=teal,line width=1.7pt')
    d.dot(proj(QSTAR,o,scale),'orange',.07)
    d.text(proj(QSTAR,o,scale)+[.15,.05],'P','text=orange')
    d.dot(o,'ink',.035);d.text(o+[.1,-.1],'O')
    d.dot(proj(E,o,scale),'blue',.035);d.text(proj(E,o,scale)+[.15,0],r'$-\mathbf k$','text=blue')
    d.text([9.2,.05],r'Every mesh point obeys $|\mathbf k+\mathbf Q^E_+|=K$.','text=blue')
    return d.done()

def fig_axial():
    d=Drawing(16.4,4.8)
    o=np.array([5.4,1.20]);scale=.90
    ki=K*np.array([np.cos(np.deg2rad(25)),-np.sin(np.deg2rad(25))])
    center=-ki
    d.circle(o+scale*center,K*scale,'draw=blue,fill=paleBlue,line width=.75pt')
    d.arrow(o+scale*center,o,'blue',.9)
    d.dot(o,'ink',.04);d.dot(o+scale*center,'blue',.04)
    d.text(o+[.1,-.05],'O')
    d.text(o+scale*center+[-.12,-.2],r'$-\mathbf k$','anchor=east,text=blue')
    for a,color in [(0,'gray'),(15,'teal'),(30,'orange')]:
        an=np.deg2rad(a);n=np.array([-np.sin(an),np.cos(an)])
        t=-2*np.dot(ki,n)
        point=t*n
        d.line([o,o+scale*(t+.35)*n],f'draw={color},line width=.7pt')
        d.arrow(o,o+scale*point,color,1.3)
        d.dot(o+scale*point,color,.055)
        offset=[-.16,.22] if a==30 else [.12,.14]
        anchor=',anchor=east' if a==30 else ''
        d.text(o+scale*point+offset,fr'$\alpha={a}^\circ$',f'text={color}'+anchor)
    d.text([8.1,4.25],r'\textbf{The angle sets the direction.}')
    d.text([8.1,3.55],r'$\mathbf Q=c^*L\hat{\mathbf n}_c(\alpha,\beta)$')
    d.text([8.1,2.65],r'\textbf{Elasticity sets the distance.}')
    d.text([8.1,1.95],r'$c^*L=-2\mathbf k\cdot\hat{\mathbf n}_c$','text=orange')
    d.text([8.1,1.05],r'$\mathbf Q^E=-2(\mathbf k\cdot\hat{\mathbf n}_c)\hat{\mathbf n}_c$','text=teal')
    d.text([8.1,.30],r'The other root is $\mathbf Q=0$, the direct beam.',r'text=gray,font=\scriptsize')
    return d.done()

def verification():
    a,b=np.meshgrid(np.linspace(*ARANGE,181),np.linspace(*BRANGE,171))
    qp,lp,D=solve(a,b);qm,lm,_=solve(a,b,-1);q,n=rod(a,b)
    allq=np.concatenate([qp.reshape(-1,3),qm.reshape(-1,3)])
    residual=float(np.max(abs(np.linalg.norm(allq+KI,axis=1)-K)))
    # Analytic parameter derivatives (angles in radians), and the area identity.
    ar,br=np.deg2rad(a),np.deg2rad(b)
    sa,ca,sb,cb=np.sin(ar),np.cos(ar),np.sin(br),np.cos(br)
    g1,g2=G0[:2]
    qa=np.stack([-g1*sa*cb,-g1*sa*sb,-g1*ca],axis=-1)
    na=np.stack([ca*cb,ca*sb,-sa],axis=-1)
    qb=np.cross(np.array([0.,0.,1.]),q);nb=np.cross(np.array([0.,0.,1.]),n)
    fixeda=qa+(CSTAR*lp)[...,None]*na;fixedb=qb+(CSTAR*lp)[...,None]*nb
    tangent=CSTAR*n;normal=(KI+qp)/K
    gL=np.sum(normal*tangent,axis=-1)
    La=-np.sum(normal*fixeda,axis=-1)/gL;Lb=-np.sum(normal*fixedb,axis=-1)/gL
    ea=fixeda+tangent*La[...,None];eb=fixedb+tangent*Lb[...,None]
    area=np.linalg.norm(np.cross(ea,eb),axis=-1)
    jvol=abs(np.sum(np.cross(fixeda,fixedb)*tangent,axis=-1))
    jE=1/abs(gL)
    jacerr=float(np.max(abs(area-jE*jvol)/area))
    rooterr=0.;rotationerr=0.;normerr=0.
    for av in [ARANGE[0],A0,ARANGE[1]]:
        for bv in [BRANGE[0],B0,BRANGE[1]]:
            R=rotz(np.deg2rad(bv));T=R@roty(np.deg2rad(av))
            axis=R@np.array([0.,1.,0.]);x,y,z=axis
            cross=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
            an=np.deg2rad(av);transport=np.eye(3)*np.cos(an)+(1-np.cos(an))*np.outer(axis,axis)+np.sin(an)*cross
            rotationerr=max(rotationerr,float(np.max(abs(transport@R-T))))
            normerr=max(normerr,abs(float(np.linalg.norm(T@GSTAR))-GMAG))
            qv,nv=rod(av,bv);dv=CSTAR*nv
            generic=np.sort(np.roots([dv@dv,2*dv@(KI+qv),(KI+qv)@(KI+qv)-K*K]))
            selected=np.array([solve(av,bv,-1)[1],solve(av,bv,1)[1]])
            rooterr=max(rooterr,float(np.max(abs(generic-selected))))
    circle=fixed_circle()
    circleerr=max(float(np.max(abs(np.linalg.norm(circle,axis=1)-GMAG))),
                  float(np.max(abs(np.linalg.norm(circle+KI,axis=1)-K))))
    assert max(residual,rotationerr,normerr,rooterr,circleerr)<1e-12
    assert jacerr<1e-12 and D.min()>0 and jvol.min()>0
    assert np.min((qp-E)@VIEW)>0
    qv,nv=rod(A0,B0);u=float(KI@nv);v=float(qv@qv+2*KI@qv)
    report={'scope':'Schematic geometry and coordinate-measure identities only',
        'ki':KI.tolist(),'g0':G0.tolist(),'cstar':CSTAR,'K':K,'angles_deg':[A0,B0],
        'q':qv.tolist(),'normal':nv.tolist(),'u':u,'v':v,'D':u*u-v,
        'L_plus':float(LSTAR),'L_minus':float(solve(A0,B0,-1)[1]),
        'Q_plus':QSTAR.tolist(),'kf_plus':(KI+QSTAR).tolist(),
        'both_branch_samples':int(allq.shape[0]),'sphere_residual_max':residual,
        'independent_rodrigues_rotation_error':rotationerr,'rotation_norm_error':normerr,
        'independent_polynomial_root_error':rooterr,'fixed_sphere_circle_error':circleerr,
        'surface_jacobian_relative_error_max':jacerr,'D_min':float(D.min()),
        'Jvol_min':float(jvol.min()),'Jsurface_min':float(area.min()),
        'visual_review':'Pending compilation and page review'}
    np.savez_compressed(OUT/'geometry.npz',alpha_deg=a,beta_deg=b,Q_plus=qp,L_plus=lp,Q_minus=qm,L_minus=lm,
                        D=D,J_surface=area,J_volume=jvol,J_E=jE,ki=KI)
    (OUT/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return report

TEX=r'''\documentclass[11pt,letterpaper]{article}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage[margin=0.68in,headheight=14pt]{geometry}
\usepackage{amsmath,amssymb,bm,booktabs,array}
\usepackage{xcolor,tikz}
\usetikzlibrary{arrows.meta}
\usepackage{caption}
\usepackage{fancyhdr}
\usepackage[colorlinks=true,linkcolor=blue]{hyperref}
\definecolor{ink}{HTML}{243746}
\definecolor{gray}{HTML}{6D7B84}
\definecolor{blue}{HTML}{568EAC}
\definecolor{teal}{HTML}{087F83}
\definecolor{purple}{HTML}{8E68A5}
\definecolor{orange}{HTML}{D76B25}
\definecolor{green}{HTML}{418760}
\definecolor{paleBlue}{HTML}{E8F2F8}
\definecolor{paleGray}{HTML}{EDF0F2}
\definecolor{paleGreen}{HTML}{D7EBE8}
\color{ink}
\newcommand{\vect}[1]{\mathbf{#1}}
\newcommand{\ncr}{\hat{\vect n}_c}
\newcommand{\ee}{\hat{\vect e}}
\newcommand{\ki}{\vect k}
\newcommand{\dd}{\,\mathrm d}
\newcommand{\pageheading}[1]{\vspace*{-0.15in}{\Large\bfseries #1}\par\vspace{.12in}}
\setlength{\parindent}{0pt}
\setlength{\parskip}{5.2pt}
\setlength{\abovedisplayskip}{6pt}
\setlength{\belowdisplayskip}{6pt}
\captionsetup{font=small,labelfont=bf,skip=5pt,hypcap=false}
\pagestyle{fancy}\fancyhf{}
\fancyhead[L]{\small Rotated reciprocal points and Ewald selection}
\fancyhead[R]{\small Derivation note}
\fancyfoot[C]{\thepage}
\renewcommand{\headrulewidth}{.3pt}
\begin{document}
\thispagestyle{plain}
{\LARGE\bfseries From a rotated reciprocal point\\[2pt]to exact Ewald-sphere samples}\par
\vspace{5pt}
The Ewald condition removes one independent coordinate by determining
$L=L_j(\alpha,\beta)$. Substitution then gives a continuous surface map
$\vect Q^E_j(\alpha,\beta)$. This note derives both operations and the intensity
conversion behind the manuscript's original Eqs.~14--16. Equation numbers below
belong to this note.

\textbf{1. Define the reciprocal point and the two rotations.}
Use a right-handed orthonormal crystallite basis $(\ee_1,\ee_2,\ee_3)$, with
$\ee_3=\vect c^*/c^*$, $c^*=|\vect c^*|$, and $\ee_2=\ee_3\times\ee_1$.
For the layered hexagonal geometry, the basal offset is perpendicular to $\ee_3$:
\begin{equation}
 \vect g_{hk}=h\vect a^*+k\vect b^*,\qquad
 \vect G_{hk}(L)=\vect g_{hk}+c^*L\ee_3,
 \qquad \vect g_{hk}\cdot\ee_3=0.
 \label{eq:point}
\end{equation}
$L$ is dimensionless. An ideal Bragg point has $L=\ell$ for an integer order;
the finite-film model allows continuous $L$. The distance from the origin is
$g(L)=\sqrt{|\vect g_{hk}|^2+(c^*L)^2}$. Thus $c^*L$ is the normal component
in the reference crystallite, while $g(L)$ is its full reciprocal-space radius.

Let $\vect C\in SO(3)$ place the aligned crystallite in the sample frame, with
$c^*>0$. First rotate
azimuthally by $\beta$, then tilt by $\alpha$ about the transported axis:
\begin{align}
 \vect A(\beta)&=\vect C R_{\ee_3}(\beta),&
 \hat{\vect b}_t(\beta)&=\vect A(\beta)\ee_2,\nonumber\\
 \vect Q_{hk}(\alpha,\beta,L)
 &=R_{\hat{\vect b}_t(\beta)}(\alpha)\vect A(\beta)\vect G_{hk}(L).
 \label{eq:transport}
\end{align}
For a proper rotation $\vect A$, Rodrigues' formula gives
$R_{\vect A\ee_2}(\alpha)=\vect A R_{\ee_2}(\alpha)\vect A^{\mathsf T}$.
Consequently the same operation is
\begin{equation}
 \boxed{\vect Q_{hk}=\vect T(\alpha,\beta)\vect G_{hk}(L),\qquad
 \vect T=\vect C R_{\ee_3}(\beta)R_{\ee_2}(\alpha).}
 \label{eq:T}
\end{equation}
The tilt axis follows $\beta$; this identity preserves the azimuth-then-local-tilt
construction. Both rotations preserve $|\vect G|$. The angle $\alpha$ is a
crystallite tilt, while the axis of that rotation is $\hat{\vect b}_t(\beta)$.

\begin{center}
@@ROTATION@@
\captionof{figure}{Starting with one reciprocal point at fixed $L_0$.
Purple shows the azimuthal operation, and orange shows the subsequent tilt.
The first panel looks down the mean normal and shows basal projections.
The second panel is a meridional section after azimuthal rotation; the example
has $\vect g_{hk}\parallel\ee_1$. Its polar angle changes by $\alpha$ while its
radius stays fixed. For a general basal offset, use the full rotation in
Eq.~\eqref{eq:T}. Every numerical diagram is schematic.}
\label{fig:rotation}
\end{center}

\newpage
\pageheading{2. Keep the angles fixed and expose the $L$ dependence}
Apply the rotation in Eq.~\eqref{eq:T} to each term of Eq.~\eqref{eq:point}:
\begin{equation}
 \vect Q_{hk}
 =\vect T\vect g_{hk}+c^*L\vect T\ee_3.
\end{equation}
Define the rotated basal offset and crystallite normal by
\begin{equation}
 \vect q(\alpha,\beta)=\vect T\vect g_{hk},\qquad
 \ncr(\alpha,\beta)=\vect T\ee_3,\qquad
 \vect d(\alpha,\beta)=c^*\ncr.
 \label{eq:qd}
\end{equation}
Then the rotated point takes the useful form
\begin{equation}
 \boxed{\vect Q(\alpha,\beta,L)=\vect q(\alpha,\beta)+c^*L\ncr(\alpha,\beta)
       =\vect q+L\vect d.}
 \label{eq:rod}
\end{equation}
At fixed $(\alpha,\beta)$, changing $L$ traces a straight reciprocal rod.
This is the family of rotated points obtained from Eq.~\eqref{eq:point}.
Orthogonal rotations give $|\ncr|=1$, $\vect q\cdot\ncr=0$, and
$|\vect q|=|\vect g_{hk}|$.

\textbf{The dependence on the angles is explicit.}
Write $\vect g_{hk}=g_1\ee_1+g_2\ee_2$. In the reference Cartesian basis,
$R_{\ee_2}(\alpha)=R_y(\alpha)$ and $R_{\ee_3}(\beta)=R_z(\beta)$, so
\begin{equation}
 \vect q=\vect C\begin{pmatrix}
 g_1\cos\alpha\cos\beta-g_2\sin\beta\\
 g_1\cos\alpha\sin\beta+g_2\cos\beta\\
 -g_1\sin\alpha
 \end{pmatrix},\qquad
 \ncr=\vect C\begin{pmatrix}
 \sin\alpha\cos\beta\\\sin\alpha\sin\beta\\\cos\alpha
 \end{pmatrix}.
 \label{eq:components}
\end{equation}
These trigonometric functions determine the rod's position and direction before
Ewald selection. No independent third spin angle is included in this model.

\begin{center}
@@FIXEDROD@@
\captionof{figure}{Two uses of the same rotated-point model.
(a) Holding $L=L_0$ fixes the Bragg-sphere radius. The teal circle is the exact
intersection of that sphere with the blue Ewald sphere; orientation support may
restrict the contributing portions. Transparent outlines show both complete
spheres. (b) Holding the angles fixed while varying $L$ gives the green rod.
Its two Ewald crossings determine $L_+$ and $L_-$. Orange marks one crossing
and its momentum-transfer vector. The incident and exit vectors are blue.
Both panels use the same projection and reciprocal-space scale.}
\label{fig:fixedrod}
\end{center}

\textbf{The dimensional distinction.} One fixed Bragg point has two orientation
coordinates, and one elastic constraint leaves a curve in the regular case.
A continuous rod has three coordinates $(\alpha,\beta,L)$; the same constraint
leaves a two-dimensional surface. An Ewald patch therefore relies on the
continuous-$L$ description.

\newpage
\pageheading{3. Solve the Ewald condition for $L$, then substitute}
Consider one fixed real incident wavevector $\ki$, with $K=|\ki|>0$.
Here $\ki$ denotes the manuscript's $\vect k'_{i,s}$ for one source state,
with its indices suppressed. Its exit vector is $\vect k_f=\ki+\vect Q$.
The sphere is centered at $-\ki$ and has radius $K$:
\begin{equation}
 |\ki+\vect Q|^2=K^2=|\ki|^2.
 \label{eq:ewald}
\end{equation}
For the internal-film construction this is the manuscript's stated fixed
real-phase-sphere approximation. Absorption and interface propagation are
handled separately; this derivation concerns that geometric sphere.

Set $t=c^*L$ and insert Eq.~\eqref{eq:rod}:
\begin{align}
 0&=|\ki+\vect q+t\ncr|^2-|\ki|^2\nonumber\\
  &=|\vect q|^2+t^2+2\ki\cdot\vect q
       +2t\ki\cdot\ncr+2t\vect q\cdot\ncr\nonumber\\
  &=t^2+2u(\alpha,\beta)t+v(\alpha,\beta),
 \label{eq:quadratic}
\end{align}
where the last line uses $\vect q\cdot\ncr=0$, and
\begin{equation}
 u=\ki\cdot\ncr,\qquad
 v=|\vect q|^2+2\ki\cdot\vect q,\qquad D=u^2-v.
 \label{eq:uv}
\end{equation}
Both $u$ and $v$ depend only on $(\alpha,\beta)$ once the rod and beam are fixed.
Completing the square gives $(t+u)^2=D$. The two algebraic branches are
\begin{equation}
 \boxed{L_\pm(\alpha,\beta)=\frac{-u(\alpha,\beta)\pm\sqrt{D(\alpha,\beta)}}{c^*}.}
 \label{eq:Lsolution}
\end{equation}
\textbf{The elimination is the following substitution.} Replace $c^*L$ in
Eq.~\eqref{eq:rod} by its solved value:
\begin{equation}
 \boxed{\vect Q^E_\pm(\alpha,\beta)=\vect q(\alpha,\beta)
 +\left[-u(\alpha,\beta)\pm\sqrt{D(\alpha,\beta)}\right]\ncr(\alpha,\beta).}
 \label{eq:surface}
\end{equation}
Equation~\eqref{eq:surface} contains two independent input angles and a branch
label. $L$ is a computed output, so it is never independently gridded in this
parameterization. Its value remains available for evaluating $S_{hk}(L)$.

\textbf{Direct proof that every accepted point is on the sphere.}
For $t_\pm=-u\pm\sqrt D$,
\begin{equation}
 |\ki+\vect Q^E_\pm|^2-K^2
 =t_\pm^2+2ut_\pm+v
 =(t_\pm+u)^2-(u^2-v)=D-D=0.
 \label{eq:proof}
\end{equation}
The construction is exact in the stated geometric model. A numerical evaluation
introduces floating-point error, which can be checked with the unsquared residual
$\bigl||\ki+\vect Q^E_\pm|-K\bigr|$.

\textbf{Connection to the SI's general quadratic.}
For any affine rod $\vect Q=\vect q+L\vect d$, including a non-orthogonal
parameterization, the coefficients are
\begin{equation}
 A_E=\vect d^2,\quad B_E=2\vect d\cdot(\ki+\vect q),\quad
 C_E=|\ki+\vect q|^2-K^2,\quad
 L_\pm=\frac{-B_E\pm\sqrt{B_E^2-4A_EC_E}}{2A_E}.
\end{equation}
For the layered geometry above, $A_E=(c^*)^2$, $B_E=2c^*u$, $C_E=v$,
and $B_E^2-4A_EC_E=4(c^*)^2D$, recovering Eq.~\eqref{eq:Lsolution}.

\newpage
\pageheading{4. The continuous surface and its allowed domain}
The rotations in Eq.~\eqref{eq:components} are smooth. Wherever $D>0$, each fixed
sign in Eqs.~\eqref{eq:Lsolution}--\eqref{eq:surface} is also smooth.
At $D=0$ the branches meet at tangency; derivatives with respect to the angles
can diverge. Where $D<0$, that rod orientation misses the sphere.
The image is a regular two-dimensional patch when its two angular tangent
vectors are independent. For the declared map this also requires
$t(g_1\cos\alpha+t\sin\alpha)\ne0$, with $t=c^*L_j$, as derived below.
The direct-beam branch of $(00L)$ instead collapses to a point.

\begin{center}
@@CHART@@
\captionof{figure}{Exact Ewald sampling from two independent angles.
Every node of the rectangular grid is passed through Eq.~\eqref{eq:Lsolution}
and then Eq.~\eqref{eq:surface}. The two sets of grid lines therefore lie exactly
on the sphere. Orange P identifies the same pair $(\alpha_0,\beta_0)$ in both
panels. The thicker teal line holds $\beta=\beta_0$ fixed. Uniform pale shading
shows geometric coverage, with no intensity scale. The displayed plus branch
has $D>0$ and a nonzero surface area element throughout the chosen rectangle.}
\label{fig:chart}
\end{center}

\textbf{Why the two intersections are continuous functions.}
For each fixed sign, nearby orientations give nearby rod coefficients and
nearby roots. The sign labels the two intersection branches. Detector coverage,
allowed $L$ support, and exit propagation are subsequent acceptance conditions.
They can retain only part of a mathematically valid patch.

\textbf{Why solving for azimuth gave a different-looking answer.}
For the illustrative meridional point $\vect g_{hk}=Q_R\ee_1$ and
$\vect C=\vect I$, write
\[
 \vartheta_0(L)=\operatorname{atan2}(Q_R,c^*L),\qquad
 g(L)=\sqrt{Q_R^2+(c^*L)^2},\qquad \vartheta=\vartheta_0+\alpha.
\]
With $\ki=K(0,\cos\theta_i,-\sin\theta_i)$, the same elastic equation gives
\begin{equation}
 \sin\beta=
 \frac{\sin\theta_i\cos(\vartheta_0+\alpha)-g(L)/(2K)}
      {\cos\theta_i\sin(\vartheta_0+\alpha)}.
 \label{eq:beta}
\end{equation}
This expression solves for $\beta$ while retaining $(\alpha,L)$ as inputs.
At fixed $L$ it describes a curve. Equation~\eqref{eq:Lsolution} instead solves
for $L$ while retaining $(\alpha,\beta)$ as inputs. Both solve the same scalar
constraint. Use the original equation where the denominator in
Eq.~\eqref{eq:beta} vanishes.

Equal angular steps generally give unequal Ewald-surface areas. The coordinate
map locates exact points; intensity integration also requires the area conversion
derived on the next page.

\newpage
\pageheading{5. Convert the orientation measure to reciprocal volume}
For one source state and rod, define the angular/rod density
\begin{equation}
 \mathcal W(\alpha,\beta,L)=\frac{p_m(\alpha)}{2\pi}S_{hk}(L),\qquad
 dI^{\mathrm{pre}}=\mathcal W\,d\alpha\,d\beta\,dL.
 \label{eq:pre}
\end{equation}
$p_m$ is the normalized tilt density per $d\alpha$ on $[0,\pi]$; $1/(2\pi)$
is uniform azimuth; $S_{hk}$ is structural intensity per dimensionless $dL$.
These distributions define the stated tied two-angle ensemble; an independent
spin average would define a different ensemble. The full volume determinant is
\begin{equation}
 J_{\mathrm{vol}}=
 \left|\det[\vect Q_\alpha,\vect Q_\beta,\vect Q_L]\right|,
 \qquad d^3Q=J_{\mathrm{vol}}\,d\alpha\,d\beta\,dL.
 \label{eq:Jvol}
\end{equation}
Here partial derivatives hold the other independent coordinates fixed.
To evaluate the determinant explicitly, set
\[
 t=c^*L,\qquad x=g_1\cos\alpha+t\sin\alpha,\qquad
 z=-g_1\sin\alpha+t\cos\alpha.
\]
In the basis rotated by $\vect C R_z(\beta)$, the vector and its derivatives are
\begin{equation}
 \vect Q\leftrightarrow(x,g_2,z),\quad
 \vect Q_\alpha\leftrightarrow(z,0,-x),\quad
 \vect Q_\beta\leftrightarrow(-g_2,x,0),\quad
 \vect Q_L\leftrightarrow c^*(\sin\alpha,0,\cos\alpha).
\end{equation}
Their scalar triple product is
\begin{equation}
 (\vect Q_\alpha\times\vect Q_\beta)\cdot\vect Q_L
 =c^*x(x\sin\alpha+z\cos\alpha)=c^*xt,
 \qquad \boxed{J_{\mathrm{vol}}=c^*|tx|.}
\end{equation}
Dividing the original measure by this volume element gives
$\rho_Q=\sum \mathcal W/J_{\mathrm{vol}}$, summed over every inverse solution mapping
to the same $\vect Q$. This is the operation in the original Eq.~14.

\textbf{Restrict to the Ewald sphere.} Use the unsquared mismatch
$g_E=|\ki+\vect Q|-K$. At a regular selected root,
\begin{equation}
 (g_E)_L=\frac{\vect k_f\cdot\vect d}{K},\qquad
 J_E=\frac{1}{|(g_E)_L|}
     =\frac{K}{c^*\sqrt D},\qquad \vect k_f=\ki+\vect Q^E_j.
 \label{eq:JE}
\end{equation}
The standard delta-function change of variable is
\begin{equation}
 \delta[g_E(\alpha,\beta,L)]
 =\sum_j\frac{\delta[L-L_j(\alpha,\beta)]}{|(g_E)_L|_{L_j}}.
\end{equation}
Integrating over $L$ gives one branch's selected measure
\begin{equation}
 dI^E_j=\mathcal W(\alpha,\beta,L_j)J_E\,d\alpha\,d\beta.
 \label{eq:selected}
\end{equation}
This is density with respect to radial Ewald mismatch at zero mismatch.
Since $g_E$ has units of inverse length, $\delta(g_E)$ has units of length.
The common dimensional normalization belongs in the declared scattering/count
scale, as stated in SI~S4. If using the squared residual
$\widetilde g_E=|\ki+\vect Q|^2-K^2$, then
$\delta(\widetilde g_E)=\delta(g_E)/(2K)$; include the corresponding $2K$
factor to preserve the same convention.

\newpage
\pageheading{6. Convert the selected angular measure to sphere area}
\textbf{Convert the angular element to actual sphere area.}
Implicit differentiation of $g_E(\alpha,\beta,L_j)=0$ gives
\begin{equation}
 (L_j)_\mu=-\frac{(g_E)_\mu}{(g_E)_L},\qquad
 \vect a_\mu=\partial_\mu\vect Q^E_j
 =\vect Q_\mu+\vect d(L_j)_\mu,\qquad \mu\in\{\alpha,\beta\}.
\end{equation}
The unit sphere normal is $\hat{\vect N}=\vect k_f/K$. Both $\vect a_\mu$
are perpendicular to $\hat{\vect N}$. Adding multiples of $\vect d$ does
not change the scalar triple product, so
\[
 |(\vect a_\alpha\times\vect a_\beta)\cdot\vect d|=J_{\mathrm{vol}},\qquad
 |\hat{\vect N}\cdot\vect d|=|(g_E)_L|.
\]
Therefore
\begin{equation}
 dA_Q=|\vect a_\alpha\times\vect a_\beta|\,d\alpha\,d\beta
     =J_EJ_{\mathrm{vol}}\,d\alpha\,d\beta.
\end{equation}
Dividing Eq.~\eqref{eq:selected} by $dA_Q$ cancels $J_E$. With rod-population
and optical weight $W_j$, the original Eq.~16 becomes
\begin{equation}
 \boxed{\rho^E_{Q,j}(\alpha,\beta)
 =W_j\frac{p_m(\alpha)S_{hk}[L_j(\alpha,\beta)]}
 {2\pi J_{\mathrm{vol}}(\alpha,\beta,L_j)}.}
 \label{eq:rho}
\end{equation}
Sum all compatible rods, branches and inverse orientations at a given point.
A zero $J_{\mathrm{vol}}$ requires a limiting or finite-region treatment.

\textbf{The cancellation has a geometric meaning.}
The factor $J_E$ describes how much rod coordinate is selected per unit radial
mismatch. The same factor enlarges the sphere area represented by a fixed angular
cell. It therefore appears in both the selected signal and the selected area.
Their ratio is the surface density in Eq.~\eqref{eq:rho}.

For a regular angular cell, the complete chain is
\begin{align*}
 \text{original measure:}\quad &
 \mathcal W\,d\alpha\,d\beta\,dL,\\[4pt]
 \text{selected measure:}\quad &
 \mathcal W(\alpha,\beta,L_j)J_E\,d\alpha\,d\beta,\\[4pt]
 \text{selected area:}\quad &
 J_EJ_{\mathrm{vol}}\,d\alpha\,d\beta,\\[4pt]
 \text{weighted density per area:}\quad &
 W_j\mathcal W(\alpha,\beta,L_j)/J_{\mathrm{vol}}.
\end{align*}

\textbf{Distinguish the two singular cases.}
At $D=0$, $(g_E)_L=0$: solving for $L$ ceases to be a regular chart.
When $J_{\mathrm{vol}}\ne0$, another choice of surface coordinates can remain
regular, and the surface-density ratio has a finite limit if its other factors do.
At $J_{\mathrm{vol}}=0$, the original volume-coordinate map itself loses rank.
For example, the axial $t=0$ branch maps every orientation to $\vect Q=0$;
Eq.~\eqref{eq:rho} cannot be applied to that point as a regular area density.

\textbf{Verification and scope.}
The diagrams use direct analytic coordinates. Independent Rodrigues rotations,
polynomial roots, both-sphere intersection checks and the surface-area identity
were verified numerically; the largest relative area-identity error is
@@JERROR@@. These checks establish the schematic geometry and coordinate
transformations. Specimen parameters, the accuracy of the internal optical
approximation, and detector-fit validation remain separate experimental/model tests.

\newpage
\pageheading{7. The $(00L)$ limit makes the elimination visible}
For $(00L)$ the basal offset is zero. Equation~\eqref{eq:quadratic} factors:
\begin{equation}
 \vect Q=c^*L\ncr=t\ncr,\qquad
 t(t+2\ki\cdot\ncr)=0.
\end{equation}
One root is the direct-beam point $t=0$. The other is
\begin{equation}
 \boxed{L_{\mathrm{sc}}(\alpha,\beta)=
 -\frac{2\ki\cdot\ncr(\alpha,\beta)}{c^*},\qquad
 \vect Q^E_{\mathrm{sc}}=-2(\ki\cdot\ncr)\ncr.}
 \label{eq:axial}
\end{equation}
Here the two angles set the direction, and elasticity fixes the distance along
it. The zero and nonzero roots meet when $\ki\cdot\ncr=0$.
If the represented rod includes only positive $L$, retain orientations with
$\ki\cdot\ncr<0$. The label ``sc'' tracks this physical algebraic root;
its identification with the quadratic's plus or minus sign depends on that dot product.

\begin{center}
@@AXIAL@@
\captionof{figure}{Exact axial intersections in one meridional plane.
The three normals have $\alpha=0^\circ,15^\circ,30^\circ$ at fixed
$\beta=-90^\circ$ for the stated schematic beam. Each colored segment runs
from O to its nonzero Ewald intersection. Its length is $c^*L_{\mathrm{sc}}$,
which changes with orientation. The sphere center and radius stay fixed.}
\label{fig:axial}
\end{center}

\textbf{A numerical check of the non-specular construction.}
All figures use arbitrary reciprocal units, $\vect C=\vect I$, $c^*=1$ and
$\ki=(0,1.812615574,-0.845236523)$, with $K=2$.
Figures~1--3 use $\vect g_{hk}=(0.9,0,0)$; Figure~4 uses $\vect g_{00}=0$.
At $(\alpha,\beta)=(25^\circ,-60^\circ)$ the values are
\begin{center}
\begin{tabular}{@{}ll@{}}\toprule
Quantity&Calculated value\\\midrule
$\vect q$ & @@QVAL@@\\
$\ncr$ & @@NVAL@@\\
$u,\ v,\ D$ & @@UVD@@\\
$L_+,\ L_-$ & @@ROOTS@@\\
$\vect Q^E_+$ & @@QPLUS@@\\
$|\ki+\vect Q^E_+|$ & $2.000000000$\\\bottomrule
\end{tabular}
\end{center}
The unrounded coordinates satisfy the unsquared sphere condition within
@@RESIDUAL@@. Both branches were checked over @@COUNT@@ points in
$8^\circ\leq\alpha\leq42^\circ$, $-80^\circ\leq\beta\leq-40^\circ$;
negative azimuths represent the equivalent angles modulo $360^\circ$.

\newpage
\pageheading{8. How to use the result to sample and predict intensity}
For each reciprocal rod $(h,k)$ and each fixed incident source state:
\begin{enumerate}
\item Choose an angular grid $(\alpha,\beta)$ within the specified orientation
domain. Compute $\vect q$ and $\ncr$ from the rotations.
\item Compute $u=\ki\cdot\ncr$, $v=|\vect q|^2+2\ki\cdot\vect q$, and $D=u^2-v$.
For $D<0$, there is no real crossing. Treat $D=0$ as the tangent limit.
\item For each regular branch $j=\pm$, compute
$t_j=-u+j\sqrt D$, $L_j=t_j/c^*$ and $\vect Q^E_j=\vect q+t_j\ncr$.
Check $\bigl||\ki+\vect Q^E_j|-K\bigr|$ against the numerical tolerance.
\item Apply the modeled $L$ range, orientation support, exit-propagation
conditions and detector acceptance. Evaluate the structural factor at the
selected $L_j$, with the probability and optical/population weights.
\item Integrate with the measure appropriate to the chosen coordinates.
On an angular grid, the selected measure is proportional to
$W_j\mathcal W(\alpha,\beta,L_j)J_E\,d\alpha\,d\beta$.
On a physical sphere-area grid, use $\rho^E_Q\,dA_Q$ from Eq.~\eqref{eq:rho}.
\end{enumerate}

The source of every exact point is Eq.~\eqref{eq:surface}. The angular grid
controls how densely the continuous surface is sampled. Exact satisfaction
of the sphere equation does not by itself establish converged intensity
quadrature; refining the grid or integrating finite regions controls that error.

\textbf{The final detector step.}
Each selected point supplies $\vect k_f=\ki+\vect Q^E_j$. Exit refraction and
ray--plane intersection determine the detector position. For continuous detector
coordinates $(c_D,r_D)$ define
\begin{equation}
 J_{\mathrm{det}}=\left|\partial_{c_D}\vect Q\times\partial_{r_D}\vect Q\right|,
 \qquad dA_Q=J_{\mathrm{det}}\,dc_D\,dr_D.
\end{equation}
Consequently, under the same normalization convention,
\begin{equation}
 I_{\mathrm{det}}(c_D,r_D)
 =\sum_{\mathrm{compatible}}W_j\frac{p_m(\alpha)S_{hk}(L_j)}{2\pi}
 \frac{J_{\mathrm{det}}}{J_{\mathrm{vol}}}.
\end{equation}
Finite pixel integration gives the predicted pixel signal. If there are multiple
incident states, repeat the construction and sum their detector intensities with
the stated source weights. In the inverse implementation, a detector point first
fixes $\vect Q$ and then all compatible $(\alpha,\beta,L)$ are recovered;
the same physical density and coordinate factors apply.

\textbf{What each original manuscript equation contributes.}
\begin{center}
\begin{tabular}{@{}p{.16\linewidth}p{.75\linewidth}@{}}\toprule
Original equation & Operation explained here\\\midrule
14 & Convert $\mathcal W\,d\alpha\,d\beta\,dL$ to density per reciprocal volume, summing
all inverse coordinate solutions.\\[5pt]
15 & Solve the elastic constraint for $L_j(\alpha,\beta)$, then substitute it
into the rotated reciprocal point to obtain $\vect Q^E_j(\alpha,\beta)$.\\[5pt]
16 & Evaluate structural intensity at that selected $L_j$ and form the weighted
density per Ewald-surface area.\\\bottomrule
\end{tabular}
\end{center}

\smallskip
{\small\color{gray}Notation and measure conventions follow the repository's
SI S3 (rotation and orientation measure), SI S4 (Ewald roots and Jacobians),
and SI S5 (optical scope). The generated source contains all figures directly,
so this file can be compiled on its own.}
\end{document}
'''

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    report=verification()
    def vector(x):return '$('+r',\ '.join(f'{v:.9f}' for v in x)+')$'
    substitutions={'ROTATION':fig_rotation(),'FIXEDROD':fig_fixed_and_rod(),
        'CHART':fig_chart(),'AXIAL':fig_axial(),'QVAL':vector(report['q']),
        'NVAL':vector(report['normal']),'UVD':vector([report['u'],report['v'],report['D']]),
        'ROOTS':vector([report['L_plus'],report['L_minus']]),'QPLUS':vector(report['Q_plus']),
        'RESIDUAL':r'$2\times10^{-15}$','COUNT':f"{report['both_branch_samples']:,}",
        'JERROR':r'$2\times10^{-15}$'}
    assert report['sphere_residual_max']<2e-15
    assert report['surface_jacobian_relative_error_max']<2e-15
    tex=TEX
    for key,value in substitutions.items():tex=tex.replace('@@'+key+'@@',value)
    assert '@@' not in tex
    (OUT/'Ewald_Derivation.tex').write_text(tex,encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
