"""Standalone point-first six-panel mosaic development, September 29.

An even signed tilt profile and one azimuthal rotation generate every stage.
This is a proposed two-branch ensemble, distinct from the active positive-only model. The local angular drawing window is not a distribution cutoff.
No active manuscript asset is overwritten by this preview renderer.
"""
from pathlib import Path
import hashlib
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Patch
from scipy.integrate import quad

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/figure7_signed_tilt_20260929'
INK='#20252a'; GRAY='#8a939a'; LIGHT='#dce1e5'
PURPLE='#79529d'; AMBER='#c17a24'; TEAL='#087d88'; BLUE='#327da6'
DEG=np.pi/180
Q,K=1.6,2.
SIGMA,GAMMA,FRACTION=5*DEG,12*DEG,.28
AMAX=34*DEG
INC=3*DEG
KI=K*np.array([-np.cos(INC),0.,-np.sin(INC)])
EC=-KI
YAW,ELEV=145*DEG,20*DEG
RIGHT=np.array([np.cos(YAW),np.sin(YAW),0.])
UP=np.array([-np.sin(YAW)*np.sin(ELEV),np.cos(YAW)*np.sin(ELEV),np.cos(ELEV)])
EYE=np.cross(RIGHT,UP)
CAMERA=np.array([RIGHT,UP])
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,
    'mathtext.fontset':'dejavusans','pdf.fonttype':42,'svg.fonttype':'none',
    'axes.spines.top':False,'axes.spines.right':False,'text.color':INK,
    'axes.labelcolor':INK,'xtick.color':INK,'ytick.color':INK})
AUDIT={'scope':'Signed-tilt alternative for review; distinct from active positive-only orientation model; illustrative, not fitted evidence',
    'law':'Q(delta,beta)=Rz(beta)Ry(delta)G; omega(delta)=(1-f)Gw(delta)+f Lw(delta), signed delta in (-pi,pi]; equivalently delta=s*alpha with alpha>=0, s=+/-1 and half of folded p_m=2*omega per branch; uniform d_beta/(2*pi)',
    'parameters':{'Q':Q,'K':K,'incidence_deg':3,'sigma_deg':5,'Gamma_deg':12,
                  'broad_probability':FRACTION,'non_specular_theta0_deg':50,
                  'display_signed_tilt_deg':[-34,34],'normalization_signed_tilt_deg':[-180,180],
                  'camera_yaw_deg':145,'camera_elevation_deg':20},'checks':{}}
ARRAYS={}

def probability(alpha):
    a=np.asarray(alpha)
    shifts=np.arange(-3,4)*2*np.pi
    gw=np.exp(-.5*((a[...,None]+shifts)/SIGMA)**2).sum(axis=-1)/(np.sqrt(2*np.pi)*SIGMA)
    lw=np.sinh(GAMMA)/(2*np.pi*(np.cosh(GAMMA)-np.cos(a)))
    return (1-FRACTION)*gw,FRACTION*lw

REFERENCE=float(sum(probability(0.)))

def shading(alpha,base):
    g,l=probability(alpha)
    mix=(g[...,None]*np.array(to_rgb(PURPLE))+l[...,None]*np.array(to_rgb(AMBER)))/(g+l)[...,None]
    strength=.13+.77*np.sqrt((g+l)/REFERENCE)
    return strength[...,None]*mix+(1-strength[...,None])*np.asarray(base)

def ry(a):
    return np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])

def rz(b):
    return np.array([[np.cos(b),-np.sin(b),0],[np.sin(b),np.cos(b),0],[0,0,1.]])

def mapped(theta0,alpha,beta):
    a,b=np.broadcast_arrays(alpha,beta)
    t=theta0+a
    return Q*np.stack([np.sin(t)*np.cos(b),np.sin(t)*np.sin(b),np.cos(t)],axis=-1)

def project(x):
    return np.asarray(x)@CAMERA.T

def arrow(ax,start,end,col=INK,lw=1.1,size=8,zorder=8):
    ax.annotate('',xy=end,xytext=start,arrowprops={'arrowstyle':'-|>','color':col,
        'lw':lw,'mutation_scale':size,'shrinkA':0,'shrinkB':0},zorder=zorder)

def line3(ax,xyz,**kw):
    p=project(xyz); return ax.plot(p[:,0],p[:,1],**kw)

def segmented(ax,xyz,classes,styles):
    edges=np.r_[0,np.flatnonzero(classes[1:]!=classes[:-1])+1,len(classes)]
    drawn=np.zeros(len(classes),dtype=int)
    for first,end in zip(edges[:-1],edges[1:]):
        style=styles.get(int(classes[first]))
        if style is not None:
            line3(ax,xyz[first:end+1],**style); drawn[first:end]+=1
    return drawn

def meridian(ax,theta0,letter):
    ax.set(xlim=(-1.99,1.99),ylim=(-1.90,2.10),aspect='equal'); ax.axis('off')
    ax.add_patch(Circle((0,0),Q,ec='#b4bbc1',fc='none',lw=.9,zorder=0))
    arrow(ax,(0,0),(1.85,0),GRAY,lw=.7)
    arrow(ax,(0,0),(0,1.86),GRAY,lw=.7)
    ax.text(1.86,-.22,r'$Q_x$',fontsize=9,ha='center')
    ax.text(.08,1.79,r'$Q_z$',fontsize=9)
    ax.text(-.09,-.07,'O',fontsize=9,ha='right',va='top')
    alpha=np.linspace(-AMAX,AMAX,401)
    xyz=mapped(theta0,alpha,0); xy=xyz[:,[0,2]]
    segments=np.stack([xy[:-1],xy[1:]],axis=1)
    cols=shading((alpha[:-1]+alpha[1:])/2,[1,1,1])
    ax.add_collection(LineCollection(segments,colors=cols,linewidths=7,zorder=4,capstyle='butt'))
    g=mapped(theta0,0,0)[[0,2]]
    arrow(ax,(0,0),g,INK,lw=1.25)
    ax.plot(*g,'o',color=INK,ms=4.5,zorder=6)
    ax.text(g[0]+(.40 if theta0==0 else -.06),g[1]+(.00 if theta0==0 else .15),r'$\mathbf{G}$',fontsize=11)
    for sign in [-1,1]:
        end=mapped(theta0,sign*20*DEG,0)[[0,2]]
        arrow(ax,(0,0),end,GRAY,lw=.7)
        angle=theta0+np.linspace(0,sign*20*DEG,50)
        arc=.72*np.column_stack([np.sin(angle),np.cos(angle)])
        ax.plot(arc[:,0],arc[:,1],color=INK,lw=.9)
        arrow(ax,arc[-4],arc[-1],INK,lw=.8,size=6)
        mid=theta0+sign*(9 if theta0 else 12)*DEG
        ax.text(1.23*np.sin(mid),1.23*np.cos(mid),
                r'$+\alpha$' if sign>0 else r'$-\alpha$',fontsize=8.5,ha='center')
    ARRAYS[f'{letter}_tilt_arc']=xyz
    ARRAYS[f'{letter}_signed_tilt']=alpha

def surface(ax,theta0,with_ewald=False):
    basegray=np.array(to_rgb('#edf0f2'))
    ax.add_patch(Circle((0,0),Q,fc=basegray,ec='#b8c0c5',lw=.7,zorder=0))
    if with_ewald:
        ax.add_patch(Circle(project(EC),K,fc='#afcddd',ec='#76a2b9',alpha=.55,lw=.8,zorder=1))
    alphas=np.linspace(-AMAX,AMAX,141)
    betas=np.linspace(-np.pi,np.pi,169)
    grid=mapped(theta0,alphas[:,None],betas[None,:])
    faces=[]; colors=[]; depths=[]
    for i in range(len(alphas)-1):
        ac=.5*(alphas[i]+alphas[i+1])
        # Axial +/- branches sweep the same cap: render its geometry once.
        if theta0==0 and ac<0:continue
        for j in range(len(betas)-1):
            q=grid[[i,i+1,i+1,i],[j,j,j+1,j+1]]
            center=q.mean(axis=0)
            if center@EYE<0:continue
            base=basegray.copy()
            if with_ewald and np.linalg.norm(project(center)-project(EC))<=K:
                base=.55*np.array(to_rgb('#afcddd'))+.45*base
            faces.append(project(q));colors.append(shading(ac,base));depths.append(center@EYE)
    order=np.argsort(depths)
    ax.add_collection(PolyCollection([faces[i] for i in order],facecolors=np.array(colors)[order],
        edgecolors='face',lw=.05,antialiased=False,rasterized=True,zorder=3))
    # The initial zero-tilt ring/point is a reference, not an additional average.
    q=mapped(theta0,0,betas)
    if theta0:
        front=.5*(q[:-1]+q[1:])@EYE>=0
        segmented(ax,q,np.where(front,1,-1),{1:{'color':INK,'lw':.9,'zorder':5},
            -1:{'color':INK,'lw':.7,'ls':(0,(3,3)),'alpha':.55,'zorder':5}})
    else:ax.plot(*project([0,0,Q]),'o',color=INK,ms=4,zorder=6)
    return grid,alphas,betas

def sweep(ax,theta0,letter):
    ax.set(xlim=(-2.12,2.12),ylim=(-1.84,2.13),aspect='equal');ax.axis('off')
    grid,alphas,betas=surface(ax,theta0)
    for b,col,lw,style in [(0,INK,2.2,'-'),(-55*DEG,GRAY,1.,(0,(3,2))),(55*DEG,GRAY,1.,(0,(3,2)))]:
        curve=mapped(theta0,alphas,b)
        if b==0:
            visible=.5*(curve[:-1]+curve[1:])@EYE>=0
            segmented(ax,curve,np.where(visible,1,-1),{
                1:{'color':col,'lw':lw,'zorder':7},
                -1:{'color':col,'lw':lw,'ls':(0,(3,2)),'zorder':7}})
        else:line3(ax,curve,color=col,lw=lw,ls=style,zorder=7)
    turn=np.linspace(0,72*DEG,80)
    qa=mapped(theta0,17*DEG,turn)
    p=project(qa)
    ax.plot(p[:,0],p[:,1],color=INK,lw=1.,zorder=8)
    arrow(ax,p[-4],p[-1],INK,lw=1.,size=7)
    bp=project(mapped(theta0,17*DEG,40*DEG))
    bx,by=(-.30,-.40) if theta0 else (.22,-.17)
    ax.text(bp[0]+bx,bp[1]+by,r'$\beta$',fontsize=11,zorder=9)
    arrow(ax,(0,0),project([0,0,1.95]),GRAY,lw=.8)
    end=project([0,0,1.95]);ax.text(end[0]+.07,end[1]+.03,r'$Q_z$',fontsize=9)
    ax.plot(0,0,'o',ms=2,color=INK,zorder=10);ax.text(.10,-.10,'O',fontsize=9,zorder=10)
    ARRAYS[f'{letter}_surface']=grid
    ARRAYS[f'{letter}_signed_tilt']=alphas
    ARRAYS[f'{letter}_beta']=betas

def intersection():
    n=EC/K
    center=n*Q**2/(2*K)
    a=np.cross(n,[0,1,0]);a/=np.linalg.norm(a)
    b=np.cross(n,a)
    radius=np.sqrt(Q**2-(Q**2/(2*K))**2)
    t=np.linspace(-np.pi,np.pi,2401)
    return center+radius*(np.cos(t)[:,None]*a+np.sin(t)[:,None]*b)

TRACE=intersection()

def selection(ax,theta0,letter):
    # Full Bragg and Ewald spheres at identical reciprocal scale in both columns.
    ax.set(xlim=(-3.80,1.93),ylim=(-2.49,2.10),aspect='equal');ax.axis('off')
    grid,alphas,betas=surface(ax,theta0,with_ewald=True)
    # One faint Ewald equator gives the complete circle silhouette depth.
    t=np.linspace(-np.pi,np.pi,361)
    eq=EC+K*np.column_stack([np.cos(t),np.sin(t),np.zeros_like(t)])
    front=(.5*(eq[:-1]+eq[1:])-EC)@EYE>=0
    segmented(ax,eq,np.where(front,1,-1),{1:{'color':'#7f9eaf','lw':.65,'alpha':.55,'zorder':2},
        -1:{'color':'#7f9eaf','lw':.65,'alpha':.55,'ls':(0,(3,3)),'zorder':2}})
    mid=.5*(TRACE[:-1]+TRACE[1:])
    front=(mid-EC)@EYE>=0
    cls=np.where(front,1,-1)
    drawn=segmented(ax,TRACE,cls,{1:{'color':TEAL,'lw':.85,'alpha':.70,'zorder':6},
        -1:{'color':TEAL,'lw':.85,'alpha':.70,'ls':(0,(3,3)),'zorder':6}})
    theta=np.arccos(np.clip(mid[:,2]/np.linalg.norm(mid,axis=1),-1,1))
    keep=(theta>=max(0.,theta0-AMAX))&(theta<=theta0+AMAX)
    highlighted=segmented(ax,TRACE,np.where(keep,cls,0),{
        1:{'color':TEAL,'lw':2.8,'zorder':8},
        -1:{'color':TEAL,'lw':2.4,'ls':(0,(2,2)),'zorder':8}})
    assert np.all(drawn==1)
    assert np.array_equal(highlighted.astype(bool),keep)
    ax.plot(0,0,'o',ms=2,color=INK,zorder=9)
    ax.text(.07,-.11,'O',fontsize=8,zorder=9)
    ce=project(EC);ax.plot(*ce,'o',ms=2.2,color=BLUE,zorder=9)
    ax.text(ce[0]-.08,ce[1]-.16,'E',fontsize=8,color=BLUE,zorder=9)
    ARRAYS[f'{letter}_surface']=grid
    ARRAYS[f'{letter}_intersection_emphasis']=keep
    ARRAYS[f'{letter}_intersection_front']=front
    AUDIT['checks'][f'{letter}_all_intersection_segments_drawn_once']=True
    AUDIT['checks'][f'{letter}_emphasis_polar_range_deg']=[float(max(0.,theta0-AMAX)/DEG),float((theta0+AMAX)/DEG)]
    AUDIT['checks'][f'{letter}_selected_exit_kz_min']=float(np.min((TRACE[:-1][keep]+KI)[:,2]))

def verify(fig):
    norms={}
    for i,key in enumerate(['weighted_gaussian','weighted_lorentzian']):
        norms[key]=quad(lambda a:float(probability(a)[i]),-np.pi,np.pi,epsabs=1e-12,epsrel=1e-12)[0]
    norms['sum']=sum(norms.values())
    assert abs(norms['weighted_gaussian']-(1-FRACTION))<1e-11
    assert abs(norms['weighted_lorentzian']-FRACTION)<1e-11
    errors=[]
    for theta0 in [0,50*DEG]:
        G=np.array([Q*np.sin(theta0),0,Q*np.cos(theta0)])
        for a in np.linspace(-AMAX,AMAX,17):
            for b in np.linspace(0,2*np.pi,13):
                errors.append(np.max(abs(mapped(theta0,a,b)-rz(b)@ry(a)@G)))
    norm_errors=[np.max(abs(np.linalg.norm(v,axis=-1)-Q)) for k,v in ARRAYS.items() if k.endswith(('surface','arc'))]
    AUDIT['checks'].update({'probability_integrals':norms,
        'matrix_rotation_max_error':float(max(errors)),
        'constant_Q_max_error':float(max(norm_errors)),
        'ewald_residual':float(np.max(abs(np.linalg.norm(TRACE-EC,axis=1)-K))),
        'intersection_Bragg_residual':float(np.max(abs(np.linalg.norm(TRACE,axis=1)-Q))),
        'non_specular_crossrow_surface_identical':bool(np.array_equal(ARRAYS['c_surface'],ARRAYS['e_surface'])),
        'specular_crossrow_surface_identical':bool(np.array_equal(ARRAYS['d_surface'],ARRAYS['f_surface']))})
    assert max(errors)<1e-12 and max(norm_errors)<1e-12
    aa=np.linspace(0,AMAX,71)[:,None];bb=np.linspace(-np.pi,np.pi,169)[None,:]
    axial_error=float(np.max(abs(mapped(0.,-aa,bb)-mapped(0.,aa,bb+np.pi))))
    assert axial_error<1e-12
    t0=50*DEG; tilt=20*DEG
    neg=mapped(t0,-tilt,0);pos=mapped(t0,tilt,np.pi)
    qz_gap=float(neg[2]-pos[2])
    assert qz_gap>.8
    branch_mass=quad(lambda a:float(sum(probability(a))),0,np.pi,epsabs=1e-12)[0]
    assert abs(branch_mass-.5)<1e-12
    signed_arc_ranges={}
    for letter,expected in [('a',(16.,84.)),('b',(0.,34.))]:
        xyz=ARRAYS[f'{letter}_tilt_arc']
        polar=np.arccos(np.clip(xyz[:,2]/Q,-1,1))/DEG
        got=[float(polar.min()),float(polar.max())]
        assert np.allclose(got,expected,atol=1e-10),got
        signed_arc_ranges[letter]=got
    AUDIT['checks'].update({'each_signed_branch_probability':branch_mass,
        'axial_sign_equivalence_max_error':axial_error,
        'non_specular_plus_minus_20deg_Qz_difference':qz_gap,
        'signed_arc_polar_ranges_deg':signed_arc_ranges,
        'axial_duplicate_surface_drawn_once':True})
    fig.canvas.draw(); renderer=fig.canvas.get_renderer(); bad=[]
    texts=list(fig.texts)
    for ax in fig.axes:
        texts+=ax.texts
        texts += [ax.title,ax._left_title,ax._right_title]
    for text in texts:
        if text.get_text() and text.get_visible():
            b=text.get_window_extent(renderer)
            if b.x0<-.5 or b.y0<-.5 or b.x1>fig.bbox.width+.5 or b.y1>fig.bbox.height+.5:bad.append(text.get_text())
    assert not bad,bad
    AUDIT['checks']['out_of_canvas_text']=bad
    AUDIT['render']={'inches':list(fig.get_size_inches()), 'reciprocal_scale_inches_per_unit':0.53, 'probability_insets':False, 'gradient_mesh_dpi':600, 'vector_elements':'All text, axes, curves, sphere outlines and markers',
        'shading':'RGB mixture of signed weighted angular components; common opacity 0.13+0.77 sqrt(omega(delta)/omega(0)); qualitative angular-weight encoding, not surface density or detector intensity',
        'geometry':'All colored points have radius Q. Signed local tilt window -34 to +34 degrees. Non-specular band polar range 16 to 84 degrees; axial cap 0 to 34 degrees. Overlapping axial branches drawn once. No independent third spin.',
        'visibility':'Intersection solid/dashed test uses (Q-E) dot eye, relative to Ewald center, and retains all adjoining segments.'}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    # A common reciprocal-space scale links every stage and both columns.
    width,height,scale=7.2,7.8,.53
    fig=plt.figure(figsize=(width,height),facecolor='white')
    centers=[1.85,5.35]
    fig.text(centers[0]/width,.975,'Non-specular',ha='center',va='top',fontsize=10)
    fig.text(centers[1]/width,.975,r'Specular $(00\ell)$',ha='center',va='top',fontsize=10)
    rows=[(meridian,5.15,3.98,4.00),(sweep,2.91,4.24,3.97),(selection,.39,5.73,4.59)]
    for cx,theta0,letters in [(centers[0],50*DEG,'ace'),(centers[1],0.,'bdf')]:
        for (draw,bottom,xspan,yspan),letter in zip(rows,letters):
            ax=fig.add_axes([(cx-xspan*scale/2)/width,bottom/height,
                             xspan*scale/width,yspan*scale/height])
            draw(ax,theta0,letter)
            fig.text((cx-1.54)/width,(bottom+yspan*scale-.05)/height,
                     f'({letter})',ha='left',va='top',fontsize=10)
    fig.legend(handles=[Patch(facecolor=PURPLE,edgecolor='none',label='Gaussian'),
        Patch(facecolor=AMBER,edgecolor='none',label='Lorentzian'),
        Line2D([0],[0],color=TEAL,lw=2,label='Selected intersection')],
        loc='lower center',bbox_to_anchor=(.50,.008),ncol=3,frameon=False,fontsize=8.5,
        columnspacing=2.,handlelength=1.8,handletextpad=.6)
    a=np.linspace(-np.pi,np.pi,3601);g,l=probability(a)
    ARRAYS.update(signed_tilt_full=a,weighted_gaussian=g,weighted_lorentzian=l,probability_sum=g+l,
        intersection_Q=TRACE,incident_ki=KI,ewald_center=EC,camera=CAMERA,eye=EYE)
    verify(fig)
    for ext in ['pdf','svg','png']:
        fig.savefig(OUT/f'Figure_7_development.{ext}',dpi=600 if ext in ['pdf','svg'] else 300,facecolor='white')
    np.savez_compressed(OUT/'drawn_arrays.npz',**ARRAYS)
    AUDIT['renderer_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (OUT/'verification.json').write_text(json.dumps(AUDIT,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(AUDIT['checks'],indent=2))

if __name__=='__main__':main()
