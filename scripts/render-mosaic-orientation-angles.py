"""One transparent 3D direction sphere with all three orientation angles."""
from pathlib import Path
import hashlib
import json
import shutil
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / 'output/arc_azimuth_notation_20261006/angles'
HERE.mkdir(parents=True, exist_ok=True)
OUT = ROOT / '2D_Supplemental/figures/mosaic_orientation_angles.pdf'
INK, TEAL, PURPLE, GOLD = '#223247', '#127A7B', '#7954A1', '#B67D16'
MUTED, WIRE, PALE_GOLD = '#81909E', '#C8D4DD', '#D9BE88'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11,
                     'pdf.fonttype': 3, 'mathtext.fontset': 'dejavusans'})

alpha, phi, beta = np.deg2rad([30., 100., 60.])
n0 = np.array([0., 0., 1.])
base = np.array([np.cos(phi), np.sin(phi), 0.])
n = np.sin(alpha)*base + np.cos(alpha)*n0
u = np.cos(alpha)*base - np.sin(alpha)*n0
v = np.cross(n, u)
# A fixed illustrative basal zero. In the Ewald-bound derivation its zero is
# chosen using the projected sphere center instead. A constant zero shift
# does not change rotation about n or its uniform probability measure.
zero = np.deg2rad(-25.)
t1 = np.cos(zero)*u + np.sin(zero)*v
t2 = np.cross(n, t1)
parallel = np.cos(np.deg2rad(45.))
radius = np.sin(np.deg2rad(45.))
center = parallel*n

def basal(theta):
    theta = np.asarray(theta)
    return center + radius*(np.cos(theta)[...,None]*t1 + np.sin(theta)[...,None]*t2)

P0, P = basal(0.), basal(beta)
azimuth, elevation = np.deg2rad([30., 20.])
right = np.array([-np.sin(azimuth), np.cos(azimuth), 0.])
up = np.array([-np.cos(azimuth)*np.sin(elevation),
               -np.sin(azimuth)*np.sin(elevation), np.cos(elevation)])
eye = np.cross(right, up)
projection = np.stack([right, up])
def xy(points): return np.asarray(points) @ projection.T

fig, ax = plt.subplots(figsize=(7.2, 4.8))
fig.subplots_adjust(left=.015, right=.985, top=.985, bottom=.015)
ax.set_aspect('equal')
ax.set_xlim(-1.43, 1.47)
ax.set_ylim(-1.05, 1.20)
ax.axis('off')
ax.add_patch(Circle((0,0),1, facecolor='#F8FAFC', edgecolor=WIRE, lw=1.0, zorder=0))

def curve(points, color, lw=1.0, dashed=False, z=2):
    p=xy(points)
    ax.plot(p[:,0],p[:,1],color=color,lw=lw,ls='--' if dashed else '-',zorder=z)

def front_back(points, color, lw=1.0, z=1):
    p=xy(points); front=np.asarray(points)@eye >= 0
    for mask,style in [(front,'-'),(~front,'--')]:
        q=p.copy(); q[~mask]=np.nan
        ax.plot(q[:,0],q[:,1],color=color,lw=lw,ls=style,zorder=z)

def arrow(start, end, color, lw=2, dashed=False, z=5, size=13):
    ax.annotate('',xy=xy(end),xytext=xy(start),zorder=z,
                arrowprops={'arrowstyle':'-|>','lw':lw,'color':color,
                            'linestyle':'--' if dashed else '-',
                            'mutation_scale':size,'shrinkA':0,'shrinkB':0})

def angle_arc(points, color):
    curve(points,color,2.5,z=6)
    arrow(points[-7],points[-1],color,2.5,z=7,size=13)

theta=np.linspace(0,2*np.pi,361)
equator=np.column_stack([np.cos(theta),np.sin(theta),np.zeros_like(theta)])
meridian=np.sin(theta)[:,None]*base+np.cos(theta)[:,None]*n0
front_back(equator,WIRE)
front_back(meridian,WIRE)
front_back(basal(theta),PALE_GOLD,1.2,z=3)

O=np.zeros(3)
arrow(O,n0,MUTED,1.8,dashed=True)
arrow(O,base,MUTED,1.0,dashed=True)
arrow(O,np.array([1.,0.,0.]),MUTED,1.0,dashed=True)
arrow(O,n,TEAL,2.6)
arrow(O,P0,MUTED,1.2,dashed=True,size=10)
arrow(center,P0,PALE_GOLD,1.1,dashed=True,size=9)
arrow(center,P,GOLD,1.8,size=11)
arrow(O,P,INK,2.8,size=15)

a=np.linspace(0,alpha,80)
alpha_path=np.sin(a)[:,None]*base+np.cos(a)[:,None]*n0
b=np.linspace(0,phi,100)
phi_path=np.column_stack([np.cos(b),np.sin(b),np.zeros_like(b)])
beta_path=basal(np.linspace(0,beta,80))
angle_arc(alpha_path,TEAL)
angle_arc(phi_path,PURPLE)
angle_arc(beta_path,GOLD)
ax.plot(*xy(O),'o',ms=4,color=INK,zorder=8)
ax.plot(*xy(center),'o',ms=3,color=TEAL,zorder=8)
ax.plot(*xy(P0),'o',ms=3,color=MUTED,zorder=8)
ax.plot(*xy(P),'o',ms=4,color=INK,zorder=8)

ax.text(-.10,-.075,'O',ha='right',va='top',color=INK,fontsize=12)
ax.text(-.075,1.005,r'$\hat{\mathbf{n}}$',ha='right',color=MUTED,fontsize=14)
ax.text(-.14,1.105,'mean normal',ha='right',color=MUTED,fontsize=10)
ax.text(.54,.80,r'$\hat{\mathbf{n}}_c$',color=TEAL,fontsize=15)
ax.text(.57,.94,'tilted axis',color=TEAL,fontsize=10)
ax.text(1.03,.40,r"$\mathbf{G}'$",color=INK,fontsize=16)
ax.text(1.03,.31,'vector',color=INK,fontsize=10)
ax.text(.52,.56,r"$\mathbf{G}'_{\perp}$",color=GOLD,fontsize=12)
ax.text(.235,1.035,r'$\alpha_{\mathrm{n}}$',color=TEAL,fontsize=18)
ax.text(.14,-.46,r'$\phi_{\mathrm{n}}$',color=PURPLE,fontsize=18)
ax.text(1.08,.13,r'$\psi_{\mathrm{c}}$',color=GOLD,fontsize=18)
ax.annotate('',xy=xy(basal(beta*.55)),xytext=(1.075,.18),
            arrowprops={'arrowstyle':'-','lw':.8,'color':GOLD})
ax.text(.57,-.035,r'$\psi_{\mathrm{c}}=0$',color=MUTED,fontsize=10)
ax.text(-.75,-.36,'fixed reference',color=MUTED,fontsize=9)
ax.text(.89,-.27,'tilt direction',color=TEAL,fontsize=9)
ax.text(-1.34,.51,'Gold circle:\npath of the tip\nas '+r'$\psi_{\mathrm{c}}$'+' changes',color=GOLD,fontsize=10,
        linespacing=1.35,ha='left')
ax.annotate('',xy=xy(basal(np.deg2rad(225.))),xytext=(-.68,.47),
            arrowprops={'arrowstyle':'-','lw':.8,'color':PALE_GOLD})
ax.text(-1.34,-.88,'One transparent sphere\nshowing directions',color=MUTED,fontsize=9,linespacing=1.35)

fig.canvas.draw()
renderer = fig.canvas.get_renderer()
for label in fig.findobj(matplotlib.text.Text):
    if label.get_visible() and label.get_text():
        bounds = label.get_window_extent(renderer)
        assert bounds.x0 >= 0 and bounds.y0 >= 0 and bounds.x1 <= fig.bbox.width and bounds.y1 <= fig.bbox.height, label.get_text()
fig.savefig(OUT,metadata={'Title':'Complete crystallite orientation: normal tilt, tilt azimuth and basal rotation',
                         'Subject':'Schematic directions; not the Ewald sphere or simulation data'})
fig.savefig(HERE/'orientation_angles.svg')
fig.savefig(HERE/'orientation_angles.png',dpi=180)
shutil.copyfile(OUT, ROOT/'output/pdf/Mosaic_Orientation_Angles.pdf')
np.savez_compressed(HERE/'drawn_arrays.npz', normal_mean=n0, normal_local=n, basal_zero=t1, basal_transverse=t2, circle_center=center, zero_vector=P0, selected_vector=P, projection=projection, alpha_path=alpha_path, phi_path=phi_path, beta_path=beta_path, circle=basal(theta))
plt.close(fig)
circle=basal(theta)
assert abs(np.arccos(n0@n)-alpha)<1e-14
assert abs(np.arctan2(n[1],n[0])-phi)<1e-14
assert np.max(np.abs(np.linalg.norm(circle,axis=1)-1))<1e-14
assert np.max(np.abs(circle@n-parallel))<1e-14
assert np.max(np.abs((circle-center)@n))<1e-14
assert abs(np.arccos(np.dot(P0-center,P-center)/radius**2)-beta)<1e-14
receipt={'figure_sha256':hashlib.sha256(OUT.read_bytes()).hexdigest(),
         'figure_bytes':OUT.stat().st_size,'schematic_only':True,
         'alpha_n_degrees':30.,'phi_n_degrees':100.,'psi_c_degrees':60.,
         'camera_azimuth_degrees':30.,'camera_elevation_degrees':20.,
         'sphere':'unit direction sphere, not Ewald sphere',
         'all_text_inside_canvas':True,
         'source_geometry_preserved':True,
         'max_sphere_error':float(np.max(np.abs(np.linalg.norm(circle,axis=1)-1))),
         'max_offset_dot_normal':float(np.max(np.abs((circle-center)@n))),
         'max_parallel_component_error':float(np.max(np.abs(circle@n-parallel))),
         'beta_angle_error':float(abs(np.arccos(np.dot(P0-center,P-center)/radius**2)-beta))}
(HERE/'three_angles_sphere_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print(json.dumps(receipt,indent=2))
