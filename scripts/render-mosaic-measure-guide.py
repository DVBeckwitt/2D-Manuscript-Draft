"""Render the spherical mosaic law and its radial marginal, with mass checks."""
from pathlib import Path
import json
import hashlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.integrate import quad

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'output/arc_azimuth_notation_20261006/si_guide'


def render_mosaic_guide(destination=EVIDENCE, evidence=EVIDENCE):
    destination, evidence = Path(destination), Path(evidence)
    destination.mkdir(parents=True, exist_ok=True)
    evidence.mkdir(parents=True, exist_ok=True)
    plt.style.use(ROOT / 'scripts/si-figures.mplstyle')
    sigma, gamma, tail = np.deg2rad(1), np.deg2rad(2), .2
    degree = np.pi / 180

    def kernels(a):
        a = np.asarray(a)
        g = sum(np.exp(-.5*((a+2*np.pi*q)/sigma)**2)/(np.sqrt(2*np.pi)*sigma) for q in range(-3,4))
        l = np.sinh(gamma)/(2*np.pi*(np.cosh(gamma)-np.cos(a)))
        return g, l

    z = [2*np.pi*quad(lambda a: float(kernels(a)[i])*np.sin(a), 0, np.pi, epsabs=1e-12)[0] for i in (0,1)]

    def density(a):
        g, l = kernels(a)
        return (1-tail)*g/z[0], tail*l/z[1]

    x = np.linspace(0,12,2401)
    a = x*degree
    g, l = density(a)
    f = np.array([g,l,g+l])
    p_degree = f*(2*np.pi*np.sin(a)*degree)
    fig, axes = plt.subplots(1,3,figsize=(6.3,2.7))
    fig.subplots_adjust(left=.09,right=.975,bottom=.23,top=.77,wspace=.66)
    for i, (ax, curves) in enumerate(zip(axes, [f,p_degree,p_degree])):
        for y,col,style,label in zip(curves,['#79529D','#C17A24','#202020'],['--','-.','-'],
                                    ['Weighted Gaussian','Weighted Lorentzian','Sum']):
            ax.plot(x,y,color=col,lw=1.1,ls=style,label=label)
        ax.set_title(f'({chr(97+i)})',loc='left',pad=7,fontweight='bold')
        ax.set_xlabel(r'$\alpha_{\mathrm{n}}$ (deg)')
        ax.set_xlim(0,12); ax.set_xticks([0,4,8,12])
        ax.spines[['top','right']].set_visible(False)
        if i < 2: ax.set_ylim(bottom=0)
        else:
            ax.set_yscale('log'); ax.set_ylim(1e-5,1)
    axes[0].set_ylabel(r'$f_m$ (sr$^{-1}$)')
    axes[1].set_ylabel(r'Magnitude density (deg$^{-1}$)')
    fig.legend(*axes[0].get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.5,1),ncol=3)
    fig.canvas.draw(); renderer=fig.canvas.get_renderer()
    outside=[]
    for text in fig.findobj(matplotlib.text.Text):
        if text.get_visible() and text.get_text():
            bb=text.get_window_extent(renderer)
            if bb.width>0 and (bb.x0<-.5 or bb.y0<-.5 or bb.x1>fig.bbox.width+.5 or bb.y1>fig.bbox.height+.5):
                outside.append(text.get_text())
    assert not outside,outside
    masses=[2*np.pi*quad(lambda a:float(density(a)[i])*np.sin(a),0,np.pi,epsabs=1e-12)[0] for i in (0,1)]
    degree_mass=quad(lambda x:float(sum(density(x*degree)))*2*np.pi*np.sin(x*degree)*degree,
                     0,180,epsabs=1e-12)[0]
    assert np.allclose(masses,[1-tail,tail],atol=1e-11,rtol=0)
    assert abs(degree_mass-1)<1e-11
    for ext in ['pdf','png','svg']:
        fig.savefig(destination/f'mosaic_measure_guide.{ext}',dpi=400,facecolor='white')
    plt.close(fig)
    report={'scope':'Illustrative spherical law, no experimental or fit evidence',
            'parameters':{'sigma_deg':1,'Gamma_deg':2,'broad_probability':tail},
            'weighted_component_masses':masses,'degree_density_mass':degree_mass,
            'normalizations':z,'out_of_canvas_text':outside,
            'renderer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    np.savez_compressed(evidence/'curves.npz',angle_deg=x,density_sr_inv=f,magnitude_density_deg_inv=p_degree)
    (evidence/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    return report


if __name__ == '__main__':
    print(json.dumps(render_mosaic_guide(),indent=2))
