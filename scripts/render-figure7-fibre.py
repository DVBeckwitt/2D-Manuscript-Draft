"""Full fibre mosaic construction and spherical orientation average.

Schematic geometry only. Preserves the established camera and reciprocal scale.
Both tilt directions precede one independent uniform azimuthal average.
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
OUT=ROOT/'output/mosaic_fibre_revision_20260930/figure7'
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
AUDIT={'scope':'Full fibre ensemble, illustrative and not fitted evidence',
    'law':'R=Rz(beta)Ry(alpha)Rz(psi_c); dP=pm(alpha)dalpha dbeta dpsi_c/(2pi)^2',
    'parameters':{'Q':Q,'K':K,'incidence_deg':3,'sigma_deg':5,'Gamma_deg':12,
                  'broad_probability':FRACTION,'non_specular_theta0_deg':50,
                  'display_tilt_deg':[0,34],'normalization_tilt_deg':[0,180],
                  'camera_yaw_deg':145,'camera_elevation_deg':20},'checks':{}}
ARRAYS={}

def kernels(alpha):
    a=np.asarray(alpha)
    shifts=np.arange(-3,4)*2*np.pi
    g=np.exp(-.5*((a[...,None]+shifts)/SIGMA)**2).sum(axis=-1)/(np.sqrt(2*np.pi)*SIGMA)
    l=np.sinh(GAMMA)/(2*np.pi*(np.cosh(GAMMA)-np.cos(a)))
    return g,l

ZG,ZL=[2*np.pi*quad(lambda a:float(kernels(a)[i])*np.sin(a),0,np.pi,
                    epsabs=1e-12,epsrel=1e-12)[0] for i in (0,1)]

def probability(alpha):
    g,l=kernels(alpha)
    return (1-FRACTION)*g/ZG,FRACTION*l/ZL

NODE,WEIGHT=np.polynomial.legendre.leggauss(192)
XI=(NODE+1)*np.pi/2
CW=WEIGHT/2

def cone_probability(theta,theta0):
    theta=np.asarray(theta)
    u=np.cos(theta)[...,None]*np.cos(theta0)+np.sin(theta)[...,None]*np.sin(theta0)*np.cos(XI)
    g,l=probability(np.arccos(np.clip(u,-1,1)))
    return g@CW,l@CW

REFERENCE=float(sum(probability(0.)))

def color_weights(g,l,base):
    g,l=np.broadcast_arrays(g,l)
    total=g+l
    mix=(g[...,None]*np.array(to_rgb(PURPLE))+l[...,None]*np.array(to_rgb(AMBER)))/total[...,None]
    strength=.10+.80*np.sqrt(total/REFERENCE)
    return strength[...,None]*mix+(1-strength[...,None])*np.asarray(base)

def shading(alpha,base):
    return color_weights(*probability(alpha),base)

def tilted(theta0,alpha,chi):
    a,c=np.broadcast_arrays(alpha,chi)
    g=Q*np.array([np.sin(theta0),0.,np.cos(theta0)])
    axis=np.stack([-np.sin(c),np.cos(c),np.zeros_like(c)],axis=-1)
    return (np.cos(a)[...,None]*g+np.sin(a)[...,None]*np.cross(axis,g)
            +(1-np.cos(a))[...,None]*np.sum(axis*g,axis=-1)[...,None]*axis)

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
    ax.set(xlim=(-1.99,1.99),ylim=(-1.90,2.10),aspect='equal');ax.axis('off')
    ax.add_patch(Circle((0,0),Q,fc='#f3f5f6',ec='#b8c0c5',lw=.7,zorder=0))
    aa=np.linspace(0,AMAX,73);cc=np.linspace(0,2*np.pi,145)
    grid=tilted(theta0,aa[:,None],cc[None,:])
    faces=[]; colors=[]; depths=[]
    for i in range(len(aa)-1):
        for j in range(len(cc)-1):
            q=grid[[i,i+1,i+1,i],[j,j,j+1,j+1]]
            center=q.mean(axis=0)
            if center@EYE<0:continue
            faces.append(project(q));colors.append(shading((aa[i]+aa[i+1])/2,[.95,.96,.97]));depths.append(center@EYE)
    order=np.argsort(depths)
    ax.add_collection(PolyCollection([faces[i] for i in order],facecolors=np.array(colors)[order],
        edgecolors='face',lw=.03,antialiased=False,rasterized=True,zorder=3))
    t=np.linspace(-AMAX,AMAX,121)
    for chi in [0,np.pi/2]:
        line3(ax,tilted(theta0,t,chi),color=GRAY,lw=.9,zorder=5)
    gp=project(tilted(theta0,0.,0.))
    arrow(ax,(0,0),gp,INK,lw=1.1)
    ax.plot(*gp,'o',color=INK,ms=4.2,zorder=8)
    gx,gy=(.36,-.06) if theta0==0 else (.12,.10)
    ax.text(gp[0]+gx,gp[1]+gy,r'$\mathbf{G}$',fontsize=11,zorder=9)
    arrow(ax,(0,0),project([0,0,1.97]),GRAY,lw=.7)
    tip=project([0,0,1.97]);ax.text(tip[0]+.08,tip[1]+.03,r'$Q_z$',fontsize=9)
    ax.plot(0,0,'o',ms=2,color=INK);ax.text(.08,-.12,'O',fontsize=8)
    ARRAYS[f'{letter}_tilt_patch']=grid
    ARRAYS[f'{letter}_tilt']=aa
    ARRAYS[f'{letter}_tilt_direction']=cc

def surface(ax,theta0,with_ewald=False):
    basegray=np.array(to_rgb('#edf0f2'))
    ax.add_patch(Circle((0,0),Q,fc=basegray,ec='#b8c0c5',lw=.7,zorder=0))
    if with_ewald:
        ax.add_patch(Circle(project(EC),K,fc='#afcddd',ec='#76a2b9',alpha=.55,lw=.8,zorder=1))
    theta=np.linspace(max(0.,theta0-AMAX),min(np.pi,theta0+AMAX),141)
    azimuth=np.linspace(-np.pi,np.pi,169)
    grid=mapped(0.,theta[:,None],azimuth[None,:])
    gg,ll=cone_probability((theta[:-1]+theta[1:])/2,theta0)
    faces=[];colors=[];depths=[]
    for i in range(len(theta)-1):
        for j in range(len(azimuth)-1):
            q=grid[[i,i+1,i+1,i],[j,j,j+1,j+1]]
            center=q.mean(axis=0)
            if center@EYE<0:continue
            base=basegray.copy()
            if with_ewald and np.linalg.norm(project(center)-project(EC))<=K:
                base=.55*np.array(to_rgb('#afcddd'))+.45*base
            faces.append(project(q));colors.append(color_weights(gg[i],ll[i],base));depths.append(center@EYE)
    order=np.argsort(depths)
    ax.add_collection(PolyCollection([faces[i] for i in order],facecolors=np.array(colors)[order],
        edgecolors='face',lw=.05,antialiased=False,rasterized=True,zorder=3))
    q=mapped(theta0,0,azimuth)
    if theta0:
        front=.5*(q[:-1]+q[1:])@EYE>=0
        segmented(ax,q,np.where(front,1,-1),{1:{'color':INK,'lw':.9,'zorder':5},
            -1:{'color':INK,'lw':.7,'ls':(0,(3,3)),'alpha':.55,'zorder':5}})
    else:ax.plot(*project([0,0,Q]),'o',color=INK,ms=4,zorder=6)
    return grid,theta,azimuth

def sweep(ax,theta0,letter):
    ax.set(xlim=(-2.12,2.12),ylim=(-1.84,2.13),aspect='equal');ax.axis('off')
    grid,theta,azimuth=surface(ax,theta0)
    # An arrow shows the final global azimuth, not a second use of a powder ring.
    turn=np.linspace(0,72*DEG,80)
    qa=mapped(theta0,17*DEG,turn)
    pp=project(qa)
    ax.plot(pp[:,0],pp[:,1],color=INK,lw=1.,zorder=8)
    arrow(ax,pp[-4],pp[-1],INK,lw=1.,size=7)
    arrow(ax,(0,0),project([0,0,1.95]),GRAY,lw=.8)
    tip=project([0,0,1.95]);ax.text(tip[0]+.07,tip[1]+.03,r'$Q_z$',fontsize=9)
    ax.plot(0,0,'o',ms=2,color=INK,zorder=10);ax.text(.10,-.10,'O',fontsize=9,zorder=10)
    ARRAYS[f'{letter}_surface']=grid
    ARRAYS[f'{letter}_polar']=theta
    ARRAYS[f'{letter}_azimuth']=azimuth
    ARRAYS[f'{letter}_directional_components']=np.array(cone_probability(theta,theta0))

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
    masses=[2*np.pi*quad(lambda a:float(probability(a)[i])*np.sin(a),0,np.pi,epsabs=1e-11)[0] for i in (0,1)]
    assert np.allclose(masses,[1-FRACTION,FRACTION],atol=1e-12,rtol=0)
    errors=[]
    for theta0 in [0.,50*DEG]:
        G=Q*np.array([np.sin(theta0),0.,np.cos(theta0)])
        for a in np.linspace(0,AMAX,9):
            for c in np.linspace(0,2*np.pi,11):
                for phi in [0.,.73,2.4]:
                    direct=rz(phi)@tilted(theta0,a,c)
                    full=rz(phi+c)@ry(a)@rz(-c)@G
                    errors.append(np.max(abs(direct-full)))
    cone_errors=[]
    for theta0 in [0.,50*DEG]:
        for theta in [0.,.1,.6,theta0,1.3,2.4,np.pi]:
            direct=[quad(lambda x:float(probability(np.arccos(np.clip(
                np.cos(theta)*np.cos(theta0)+np.sin(theta)*np.sin(theta0)*np.cos(x),-1,1)))[i]),
                0,np.pi,epsabs=1e-12,epsrel=1e-12)[0]/np.pi for i in (0,1)]
            cone_errors.extend(abs(np.array(cone_probability(theta,theta0))-direct))
    cone_masses=[2*np.pi*quad(lambda t:float(sum(cone_probability(t,t0)))*np.sin(t),0,np.pi,
                   epsabs=1e-10,epsrel=1e-10)[0] for t0 in [0.,50*DEG]]
    normerr=max(np.max(abs(np.linalg.norm(v,axis=-1)-Q)) for k,v in ARRAYS.items() if k.endswith(('surface','patch')))
    ewerr=float(np.max(abs(np.linalg.norm(TRACE-EC,axis=1)-K)))
    assert max(errors)<1e-12 and max(cone_errors)<1e-10 and normerr<1e-12 and ewerr<1e-12
    assert np.allclose(cone_masses,1,atol=1e-10,rtol=0)
    AUDIT['checks'].update({'weighted_spherical_component_masses':masses,
        'full_rotation_equivalence_max_error':float(max(errors)),
        'cone_average_vs_independent_quadrature_max_error':float(max(cone_errors)),
        'directional_density_integrals':cone_masses,'constant_Q_max_error':float(normerr),
        'ewald_residual':ewerr,'intersection_Bragg_residual':float(np.max(abs(np.linalg.norm(TRACE,axis=1)-Q))),
        'crossrow_surface_identity':all(np.array_equal(ARRAYS[x+'_surface'],ARRAYS[y+'_surface']) for x,y in [('c','e'),('d','f')])})
    fig.canvas.draw();renderer=fig.canvas.get_renderer();bad=[]
    for text in fig.findobj(matplotlib.text.Text):
        if text.get_visible() and text.get_text():
            bb=text.get_window_extent(renderer)
            if bb.width>0 and (bb.x0<-.5 or bb.y0<-.5 or bb.x1>fig.bbox.width+.5 or bb.y1>fig.bbox.height+.5):
                bad.append(text.get_text())
    assert not bad,bad
    AUDIT['checks']['out_of_canvas_text']=bad
    AUDIT['render']={'inches':list(fig.get_size_inches()),'reciprocal_scale_inches_per_unit':.53,
        'shading':'Top orientation weights f_m; lower rows full cone average A_m. Weighted component RGB blend, common brightness 0.10+0.80 sqrt(value/f_m(0)). Qualitative, not measured counts.',
        'visibility':'Intersection near/far uses Ewald center. Only near Bragg hemisphere is surface shaded.',
        'display_window':'Top tilts <=34 degrees, lower polar angle within34 degrees of reference. Probability and lower-row cone integral use complete tilt domain.'}

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    # A common reciprocal-space scale links every stage and both columns.
    width,height,scale=7.2,7.8,.53
    fig=plt.figure(figsize=(width,height),facecolor='white')
    centers=[1.85,5.35]
    fig.text(centers[0]/width,.975,'Non-specular',ha='center',va='top',fontsize=10)
    fig.text(centers[1]/width,.975,r'$(00\ell)$',ha='center',va='top',fontsize=10)
    for yy,label in [(.949,'Tilts in both directions'),(.662,'Uniform azimuthal average'),(.375,'Ewald selection')]:
        fig.text(.5,yy,label,ha='center',va='center',fontsize=9,color=GRAY)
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
    a=np.linspace(0,np.pi,3601);g,l=probability(a)
    ARRAYS.update(tilt_full=a,weighted_gaussian=g,weighted_lorentzian=l,probability_sum=g+l,
        intersection_Q=TRACE,incident_ki=KI,ewald_center=EC,camera=CAMERA,eye=EYE)
    verify(fig)
    for ext in ['pdf','svg','png']:
        fig.savefig(OUT/f'Figure_7_Full_Mosaic.{ext}',dpi=600 if ext in ['pdf','svg'] else 300,facecolor='white')
    np.savez_compressed(OUT/'drawn_arrays.npz',**ARRAYS)
    AUDIT['renderer_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (OUT/'verification.json').write_text(json.dumps(AUDIT,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(AUDIT['checks'],indent=2))

if __name__=='__main__':main()
