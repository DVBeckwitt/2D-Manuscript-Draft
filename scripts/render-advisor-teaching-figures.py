"""Two teaching figures for the September 29 advisor revision.

The mosaic geometry implements Rz(beta) Ry(alpha) G exactly. Shading is a
qualitative guide to a probability per d(alpha), never a density per solid angle.
The radial control panels use immutable direct arrays, with no interpolation,
rescaling, model fitting, or added background. All physical conclusions concern
the archived model state, not an independently validated experimental cause.
"""
from pathlib import Path
import hashlib
import json

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.collections import LineCollection, PolyCollection
from matplotlib.patches import Arc, Polygon
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/advisor_teaching_figures_20260929'
DEST = ROOT / 'figures/mosaic'
EVIDENCE = ROOT / 'output/axial_star_cause_v1'
INK, TEAL, BLUE, GRAY, LIGHT = '#202a30', '#087d88', '#167db0', '#76838b', '#d9e0e4'
DEG = np.pi / 180
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9,
    'mathtext.fontset': 'dejavusans', 'pdf.fonttype': 42, 'svg.fonttype': 'none',
    'axes.spines.top': False, 'axes.spines.right': False, 'text.color': INK,
    'axes.labelcolor': INK, 'xtick.color': INK, 'ytick.color': INK})
CHECKS = {}
ARRAYS = {}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def arrow(ax, start, end, color=INK, lw=1.2, size=9, **kw):
    ax.annotate('', xy=end, xytext=start,
        arrowprops={'arrowstyle': '-|>', 'color': color, 'lw': lw,
                    'mutation_scale': size, 'shrinkA': 0, 'shrinkB': 0, **kw})

def panel(ax, title, xlim, ylim):
    ax.set_xlim(*xlim); ax.set_ylim(*ylim); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(title, loc='left', fontsize=10, fontweight='bold', pad=5)

def save(fig, stem):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    bounds = fig.bbox
    bad = []
    texts=list(fig.texts)
    for ax in fig.axes:
        texts.extend(ax.texts)
        texts.extend([ax.title,ax._left_title,ax._right_title])
        if ax.axison:
            texts.extend([ax.xaxis.label,ax.yaxis.label])
            texts.extend(ax.get_xticklabels()+ax.get_yticklabels())
    for text in texts:
        if not text.get_visible() or not text.get_text():
            continue
        b = text.get_window_extent(renderer)
        if b.width and b.height and (b.x0 < bounds.x0 - 1 or b.y0 < bounds.y0 - 1
                                     or b.x1 > bounds.x1 + 1 or b.y1 > bounds.y1 + 1):
            bad.append(text.get_text())
    CHECKS[stem + '_out_of_canvas_text'] = bad
    assert not bad, bad
    for ext in ('pdf', 'svg', 'png'):
        fig.savefig(OUT / (stem + '.' + ext), dpi=260, facecolor='white')
    (DEST / (stem + '.pdf')).write_bytes((OUT / (stem + '.pdf')).read_bytes())
    plt.close(fig)

def rz(a):
    c,s=np.cos(a),np.sin(a)
    return np.array([[c,-s,0],[s,c,0],[0,0,1.]])

def ry(a):
    c,s=np.cos(a),np.sin(a)
    return np.array([[c,0,s],[0,1.,0],[-s,0,c]])

def mosaic():
    fig=plt.figure(figsize=(7.2,4.1))
    ax=fig.add_axes([.04,.55,.43,.36])
    panel(ax,'(a) Crystallite normals',(-1.7,1.7),(-.25,1.7))
    ax.plot([-1.6,1.6],[0,0],color=GRAY,lw=1)
    ax.text(1.6,-.10,'mean film plane',ha='right',va='top',fontsize=8)
    for center,tilt in [(-1.08,-17*DEG),(0,0),(1.08,20*DEG)]:
        n=np.array([np.sin(tilt),np.cos(tilt)])
        tangent=np.array([np.cos(tilt),-np.sin(tilt)])
        origin=np.array([center,.30])
        for dz in [-.09,0,.09]:
            p=origin+dz*n
            ax.plot([p[0]-.35*tangent[0],p[0]+.35*tangent[0]],
                    [p[1]-.35*tangent[1],p[1]+.35*tangent[1]],color=GRAY,lw=3)
        ax.plot([origin[0],origin[0]],[origin[1],1.43],ls=(0,(3,2)),color=LIGHT,lw=1)
        arrow(ax,origin,origin+.97*n,TEAL)
    ax.text(.05,1.46,r'$\widehat{\mathbf{n}}$',ha='left',fontsize=11)
    ax.text(1.42,1.25,r'$\widehat{\mathbf{n}}_c$',ha='left',fontsize=10)
    ax.add_patch(Arc((1.08,.30),.94,.94,theta1=70,theta2=90,color=INK,lw=1))
    ax.text(1.18,.86,r'$\alpha$',fontsize=11)
    ax.text(-1.6,1.58,'mean normal',fontsize=8,color=GRAY)
    ax.plot([-.72,-.12],[1.55,1.43],color=GRAY,lw=.7)

    # Choose one off-axis reciprocal point. This illustrative reference frame is C=I.
    theta0=38*DEG
    G=np.array([np.sin(theta0),0,np.cos(theta0)])
    ax=fig.add_axes([.55,.55,.40,.36])
    panel(ax,'(b) One reciprocal point',(-.25,1.4),(-.12,1.18))
    arrow(ax,(0,0),(0,1.08),GRAY,lw=.8)
    arrow(ax,(0,0),(1.20,0),GRAY,lw=.8)
    ax.text(.04,1.02,r'$Q_z\parallel\widehat{\mathbf{n}}$',fontsize=9)
    ax.text(1.22,-.02,r'$Q_x$',va='top',fontsize=9)
    arrow(ax,(0,0),(G[0],G[2]),TEAL,lw=1.5)
    ax.scatter([G[0]],[G[2]],s=34,color=TEAL,zorder=5)
    ax.text(G[0]+.07,G[2]+.03,r'$\mathbf{G}$',fontsize=11)
    ax.text(-.09,-.02,'O',ha='right',va='top',fontsize=9)
    ax.text(.75,.38,r'$\widehat{\mathbf{b}}^{\,0}_t=\widehat{\mathbf{y}}$',fontsize=9)
    ax.text(.75,.15,'tilt axis\ninto the page',fontsize=8,color=GRAY)

    ax=fig.add_axes([.04,.08,.43,.36])
    panel(ax,'(c) Apply the tilt distribution',(-.24,1.42),(-.17,1.14))
    arrow(ax,(0,0),(0,1.06),GRAY,lw=.8)
    ax.text(.03,1.04,r'$Q_z$',fontsize=9)
    aa=np.linspace(0,30*DEG,121)
    pts=np.array([ry(a)@G for a in aa])
    # A drawn local angular window, not a truncated probability law.
    xy=pts[:,[0,2]]
    seg=np.stack([xy[:-1],xy[1:]],axis=1)
    rgba=np.tile(matplotlib.colors.to_rgba(TEAL),(len(seg),1))
    rgba[:,3]=.18+.82*np.exp(-aa[:-1]/(.18))
    ax.add_collection(LineCollection(seg,colors=rgba,linewidths=7))
    for a in [0,12*DEG,24*DEG]:
        v=ry(a)@G
        arrow(ax,(0,0),(v[0],v[2]),TEAL,lw=1.1)
    ax.scatter([G[0]],[G[2]],s=23,facecolor='white',edgecolor=TEAL,lw=1,zorder=5)
    ax.add_patch(Arc((0,0),.84,.84,theta1=90-38-24,theta2=90-38,
                     color=INK,lw=1))
    ax.text(.31,.30,r'$\alpha$',fontsize=11)
    ax.text(-.08,-.02,'O',ha='right',va='top',fontsize=9)
    ax.text(.57,1.01,r'$\mathbf{R}_{\widehat{\mathbf{y}}}(\alpha)\mathbf{G}$',fontsize=10)
    ax.text(.38,-.09,r'weight in $d\alpha$: $p_m(\alpha)\,d\alpha$',fontsize=9)

    # Orthographic camera. All rings are generated by the declared rotation map.
    yaw,elev=-25*DEG,22*DEG
    right=np.array([np.cos(yaw),np.sin(yaw),0])
    up=np.array([-np.sin(yaw)*np.sin(elev),np.cos(yaw)*np.sin(elev),np.cos(elev)])
    eye=np.cross(right,up); camera=np.array([right,up])
    project=lambda x:np.asarray(x)@camera.T
    ax=fig.add_axes([.55,.08,.40,.36])
    panel(ax,'(d) Average once over azimuth',(-1.25,1.28),(-.35,1.27))
    beta=np.linspace(0,2*np.pi,161)
    grid=np.array([[rz(b)@ry(a)@G for b in beta] for a in aa[::4]])
    cells=[]; colors=[]; depths=[]
    for i in range(len(grid)-1):
        for j in range(len(beta)-1):
            q=np.array([grid[i,j],grid[i,j+1],grid[i+1,j+1],grid[i+1,j]])
            cells.append(project(q)); depths.append(q.mean(axis=0)@eye)
            colors.append((*matplotlib.colors.to_rgb(TEAL),.08+.48*np.exp(-aa[::4][i]/.18)))
    order=np.argsort(depths)
    ax.add_collection(PolyCollection([cells[i] for i in order],facecolors=[colors[i] for i in order],edgecolors='none'))
    for a,style,width in [(0,'--',1),(15*DEG,'-',1.2),(30*DEG,'-',.5)]:
        xyz=np.array([rz(b)@ry(a)@G for b in beta]); p=project(xyz)
        ax.plot(p[:,0],p[:,1],color=TEAL,lw=width,ls=style,alpha=.85)
    end=project([0,0,1.19]); arrow(ax,(0,0),end,GRAY,lw=.8)
    ax.text(end[0]+.05,end[1],r'$Q_z$',fontsize=9)
    ax.plot(0,0,'o',color=INK,ms=2); ax.text(-.05,-.04,'O',ha='right',va='top',fontsize=9)
    # A beta arc at one fixed alpha illustrates the only azimuthal integration.
    b=np.linspace(-.10,1.35,50); p=project(np.array([rz(t)@ry(15*DEG)@G for t in b]))
    ax.plot(p[:,0],p[:,1],color=INK,lw=1)
    arrow(ax,p[-3],p[-1],INK,lw=1,size=7)
    ax.text(.32,.21,r'$\beta$',fontsize=11)
    ax.text(-1.17,-.28,r'$dP=p_m(\alpha)\,d\alpha\,d\beta/(2\pi)$',fontsize=9)
    fig.text(.04,.017,'Shading indicates angular weight schematically. Only a local tilt window is drawn.',fontsize=8,color=GRAY)

    CHECKS['mosaic_constant_vector_norm_max_error']=float(np.max(abs(np.linalg.norm(grid,axis=2)-np.linalg.norm(G))))
    CHECKS['mosaic_rotation_map']='Q(alpha,beta) = Rz(beta) Ry(alpha) G, C=I, b_t^0=y; alpha>=0'
    CHECKS['mosaic_probability_measure']='p_m(alpha) d_alpha and p_m(alpha)/(2*pi) d_alpha d_beta; p_m is tilt-only; shading qualitative, not density per solid angle'
    CHECKS['mosaic_geometry_parameters']={'reference_polar_angle_deg':38,'displayed_alpha_window_deg':[0,30],'camera_yaw_deg':-25,'camera_elevation_deg':22}
    ARRAYS.update(mosaic_G=G,mosaic_alphas=aa[::4],mosaic_betas=beta,mosaic_rotated_points=grid)
    save(fig,'mosaic_construction_20260929')

def radial():
    fig=plt.figure(figsize=(7.2,5.1))
    ax=fig.add_axes([.055,.57,.48,.35])
    panel(ax,r'(a) $(00L)$ rods meet one Ewald circle',(-1.10,.49),(-.16,1.24))
    theta=24*DEG
    ki=np.array([np.cos(theta),-np.sin(theta)])
    center=-ki
    t=np.linspace(-np.pi,np.pi,600)
    circle=center+np.column_stack([np.cos(t),np.sin(t)])
    ax.plot(circle[:,0],circle[:,1],color=BLUE,lw=1.5)
    ax.text(-1.04,.91,'Ewald circle',color=BLUE,fontsize=8)
    ax.plot(0,0,'o',ms=3,color=INK); ax.text(.03,-.07,'O',fontsize=9)
    ax.plot(center[0],center[1],'o',ms=3,color=BLUE)
    ax.text(center[0]-.04,center[1]+.05,r'$-\mathbf{k}_i$',ha='right',fontsize=9)
    arrow(ax,center,[0,0],GRAY,lw=1)
    ax.text(-.60,.14,r'$\mathbf{k}_i$',fontsize=10)
    alphas=np.array([-9,0,9])*DEG
    points=[]; kfs=[]
    for a,col in zip(alphas,['#74b3b9',TEAL,'#b0d3d6']):
        normal=np.array([np.sin(a),np.cos(a)])
        q=-2*np.dot(ki,normal)*normal
        points.append(q); kfs.append(ki+q)
        rod=1.18*normal
        ax.plot([0,rod[0]],[0,rod[1]],color=col,lw=6,alpha=.42,solid_capstyle='round')
        ax.plot([0,q[0]],[0,q[1]],color=col,lw=1.3)
        ax.scatter(*q,s=25,color=TEAL,edgecolor='white',linewidth=.5,zorder=5)
        ax.plot([center[0],q[0]],[center[1],q[1]],color=GRAY,lw=.8,ls=(0,(2,2)))
    ax.text(.11,.91,'rod intensity\nvaries with $L$',fontsize=8)
    ax.annotate('',xy=points[0],xytext=(-.57,1.0),arrowprops={'arrowstyle':'-','lw':.8,'color':GRAY})
    ax.text(-.98,1.01,'selected points',fontsize=8)

    ax=fig.add_axes([.615,.57,.34,.35])
    panel(ax,'(b) Outgoing-ray angles',(-.25,1.4),(-.64,1.18))
    sample=np.array([0,0]); radius=1.22
    arrow(ax,-.45*ki,sample,GRAY,lw=1)
    ax.text(-.24,-.34,r'$\mathbf{k}_i$',fontsize=9)
    outgoing=np.array(kfs)
    for v,col in zip(outgoing,['#74b3b9',TEAL,'#b0d3d6']):
        arrow(ax,sample,radius*v,col,lw=1.6)
        ax.plot(*(radius*v),'o',color=TEAL,ms=4)
    a=np.linspace(-theta,75*DEG,140)
    ax.plot(radius*np.cos(a),radius*np.sin(a),color=GRAY,lw=1)
    ax.plot([0,radius*ki[0]],[0,radius*ki[1]],color=GRAY,lw=.7,ls=(0,(3,2)))
    ax.add_patch(Arc((0,0),.77,.77,theta1=-24,theta2=24,color=INK,lw=.8))
    ax.text(.44,-.07,r'$2\theta$',fontsize=10)
    ax.text(.40,1.04,'radial direction',fontsize=8)
    arc=np.linspace(19*DEG,51*DEG,50)
    pts=1.34*np.column_stack([np.cos(arc),np.sin(arc)])
    ax.plot(pts[:,0],pts[:,1],color=INK,lw=.8)
    arrow(ax,pts[-4],pts[-1],INK,lw=.8,size=7)
    ax.text(-.18,-.59,r'$|\mathbf{k}_f|=|\mathbf{k}_i|$',fontsize=9)
    ax.text(-.18,-.45,'one wavelength',fontsize=8,color=GRAY)

    path=EVIDENCE/'data/bi2se3_sources.npz'
    manifest=json.loads((EVIDENCE/'MANIFEST.sha256.json').read_text())
    expected=next(r['sha256'] for r in manifest['entries'] if r['path']=='data/bi2se3_sources.npz')
    CHECKS['radial_source_matches_immutable_manifest']=sha(path)==expected
    assert CHECKS['radial_source_matches_immutable_manifest']
    z=np.load(path)
    row=z['row_px'][:,0]; col=z['column_px'][0]
    # Select exact native 2x2 blocks. Use actual block edges and a common offset.
    keep=(row>=1378)&(row<1530)
    indices=np.flatnonzero(keep)
    row_edges=z['row_edges_px'][indices[0]:indices[-1]+2]
    col_edges=z['column_edges_px']
    radial_edges=1477-row_edges[::-1]
    transverse_edges=col_edges-1453.1732558197666
    cmap=plt.get_cmap('magma').copy(); cmap.set_under('#080714')
    for j,(key,title) in enumerate([('full','(c) Full source: 4,096 states'),('point_mono','(d) One monochromatic point ray')]):
        ax=fig.add_axes([.09+j*.435,.15,.355,.30])
        values=z[key][keep,:][::-1].T
        im=ax.pcolormesh(radial_edges,transverse_edges,values,
                        norm=LogNorm(1,1e4),cmap=cmap,rasterized=True)
        ax.set_xlim(radial_edges[0],radial_edges[-1]); ax.set_ylim(-44,47)
        ax.set_aspect('equal',adjustable='box')
        ax.set_title(title,fontsize=9.1,pad=7,loc='left',fontweight='bold')
        ax.set_xlabel('Radial pixel offset',fontsize=8)
        if j==0: ax.set_ylabel('Transverse pixel offset',fontsize=8)
        else: ax.set_yticklabels([])
        ax.tick_params(labelsize=8,length=2)
        ax.text(.03,.92,r'Bi$_2$Se$_3$',transform=ax.transAxes,color='white',fontsize=9,va='top')
        ARRAYS['radial_display_'+key]=values
        CHECKS['radial_'+key+'_exact_array_values']=bool(np.array_equal(values,z[key][indices[::-1],:].T))
    cax=fig.add_axes([.93,.184,.014,.233]); cb=fig.colorbar(im,cax=cax,ticks=[1,1e2,1e4])
    cb.ax.tick_params(labelsize=8,length=2)
    fig.text(.09,.048,'Calculated counts per native pixel area; common logarithmic scale.',fontsize=8,color=GRAY)
    fig.text(.09,.020,'Structure, mosaic distribution, detector and count scale held fixed.',fontsize=8,color=GRAY)

    points=np.array(points); kfs=np.array(kfs)
    CHECKS['radial_ewald_max_residual']=float(np.max(abs(np.linalg.norm(ki+points,axis=1)-np.linalg.norm(ki))))
    CHECKS['radial_selected_Q_is_kf_minus_ki_max_residual']=float(np.max(abs(points-(kfs-ki))))
    CHECKS['radial_geometry_parameters']={'illustrative_incidence_deg':24,'illustrative_tilts_deg':[-9,0,9], 'wavevector_magnitude':1,'units':'arbitrary; independent of material controls'}
    CHECKS['radial_data']={'path':str(path.relative_to(ROOT)),'sha256':sha(path),
        'row_block_centers_selected':[float(row[keep][0]),float(row[keep][-1])],
        'radial_offset_definition':'1477-native row coordinate',
        'transverse_offset_definition':'native column coordinate-1453.1732558197666',
        'color_limits':[1,10000],'transverse_display_limits':[-44,47],
        'operations':'native block extraction, axis reversal and transpose only; no smoothing or interpolation; no added background; same count scale'}
    summary=json.loads((EVIDENCE/'provenance/final_source_comparison.json').read_text())
    CHECKS['far_tail_ratio_point_to_full']=summary['bi2se3']['windows']['shared_12_16']['point_mono']['ratio_to_full']
    CHECKS['scope']='Archived retained model controls, not independent experimental attribution or a new fit'
    ARRAYS.update(radial_ki=ki,radial_selected_Q=points,radial_kf=kfs,
                  radial_pixel_edges=radial_edges,transverse_pixel_edges=transverse_edges)
    save(fig,'radial_selection_20260929')

if __name__=='__main__':
    OUT.mkdir(parents=True,exist_ok=True); DEST.mkdir(parents=True,exist_ok=True)
    mosaic(); radial()
    assert CHECKS['mosaic_constant_vector_norm_max_error']<1e-12
    assert CHECKS['radial_ewald_max_residual']<1e-12
    assert CHECKS['radial_selected_Q_is_kf_minus_ki_max_residual']<1e-12
    np.savez_compressed(OUT/'drawn_geometry_and_control_arrays.npz',**ARRAYS)
    CHECKS['source_sha256']=sha(Path(__file__))
    (OUT/'verification.json').write_text(json.dumps(CHECKS,indent=2),encoding='utf-8')
    print(json.dumps(CHECKS,indent=2))
