# Academic Figure Skill Asset Confirmation (verified against assets/figures/)
# (a) Annotated workflow → cross-type inherit: no matching workflow script → param inherit
# Source: TingxiYu/academic-figure-skill, revision 1df9940dd01ac939f072b12fe28d6353b79b90f9
# assets/figures/other/ contains only _README.md; custom geometry retains the user reference.
"""Draw the implemented pilot using compact modules and evidence callouts."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle, Circle, Polygon

# Academic Figure Skill Typography Baseline — COPY VERBATIM, place at TOP of script
import matplotlib as mpl
mpl.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "Liberation Sans"],
    "font.size": 8,
    "axes.titlesize": 8,
    "axes.labelsize": 8,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 8,
    "figure.titlesize": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.6,
    "xtick.direction": "out",
    "ytick.direction": "out",
    "xtick.major.width": 0.6,
    "ytick.major.width": 0.6,
    "legend.frameon": False,
})

# Academic Figure Skill Nature/Cell/Science Color Palette -- COPY VERBATIM
CATEGORICAL = ["#2166AC", "#B2182B", "#1B7837", "#F1A340", "#762A83", "#666666"]
CATEGORICAL_EXTENDED = [
    "#2166AC", "#B2182B", "#1B7837", "#F1A340", "#762A83", "#666666",
    "#4393C3", "#D6604D", "#5AAE61", "#B35806", "#9970AB", "#999999",
]
DIVERGING   = ["#2166AC", "#F7F7F7", "#B2182B"]
SEQUENTIAL  = ["#F7FBFF", "#6BAED6", "#08306B"]
ACCENT_RED  = "#B2182B"
GREY        = "#999999"
BLACK       = "#222222"

# Academic Figure Skill Export Baseline — COPY VERBATIM
mpl.rcParams.update({
    "pdf.fonttype": 42,         # TrueType font embedding
    "svg.fonttype": "none",     # editable text in SVG
    "savefig.bbox": "tight",    # trim whitespace
    "savefig.dpi": 300,
})

def save_cns_figure(fig, filename):
    """Standard Academic Figure Skill export: vector PDF + 300dpi PNG preview."""
    fig.savefig(f"{filename}.pdf", bbox_inches="tight", dpi=300)
    fig.savefig(f"{filename}.png", bbox_inches="tight", dpi=300)

ROOT = Path(__file__).resolve().parents[1]
INK=BLACK


def main():
    plt.rcParams.update({'font.size':7.5,'ps.fonttype':42})
    fig=plt.figure(figsize=(7.05,3.32))
    ax=fig.add_axes([.005,.012,.99,.975]);ax.set(xlim=(0,7.05),ylim=(0,3.32));ax.axis('off')

    def arrow(a,b,label=None,dashed=False,rad=0):
        ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=8,linewidth=.8,color=INK,
                                   linestyle='--' if dashed else '-',connectionstyle=f'arc3,rad={rad}'))
        if label:
            ax.text((a[0]+b[0])/2,(a[1]+b[1])/2+.055,label,ha='center',va='bottom',fontsize=6.7,
                    bbox=dict(facecolor='white',edgecolor='none',pad=.3))

    def module(x,y,w,h,text,fill='#d6e6f5'):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.025,rounding_size=.045',
                                   facecolor=fill,edgecolor='none'))
        ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=7.8,linespacing=1.15,color=INK)

    def codebox(x,y,w,h,title,lines):
        ax.add_patch(Rectangle((x,y),w,h,facecolor='white',edgecolor='#969696',linewidth=.6))
        ax.text(x+.055,y+h-.055,title,fontsize=7.1,weight='bold',va='top',color=INK)
        yy=y+h-.24
        for text,color,highlight in lines:
            if highlight:
                ax.add_patch(Rectangle((x+.04,yy-.045),w-.08,.115,facecolor=highlight,edgecolor='none'))
            ax.text(x+.065,yy,text,family='DejaVu Sans Mono',fontsize=6.4,va='center',color=color)
            yy-=.135

    def doc(x,y,label,check=False):
        ax.add_patch(Polygon([(x,y),(x+.23,y),(x+.23,y+.28),(x+.16,y+.35),(x,y+.35)],
                             closed=True,facecolor='white',edgecolor=INK,linewidth=1))
        for dy in [.09,.15,.21]:ax.plot([x+.04,x+.18],[y+dy,y+dy],color=INK,linewidth=.7)
        if check:
            ax.add_patch(Circle((x+.23,y+.29),.065,facecolor='white',edgecolor=INK,linewidth=.7))
            ax.plot([x+.195,x+.222,x+.270],[y+.29,y+.265,y+.322],color=INK,linewidth=1.0)
        ax.text(x+.115,y-.10,label,ha='center',va='top',fontsize=7,linespacing=1.15)

    def badge(x,y,n):
        ax.add_patch(Circle((x,y),.10,facecolor='#deddf0',edgecolor='#abb3d4',linewidth=.5))
        ax.text(x,y,str(n),ha='center',va='center',fontsize=7)

    codebox(.04,2.55,2.25,.70,'Historical source: Table.empty()',[
        ('def empty(cls):',CATEGORICAL[0],None),
        ('    header = SlapdashHeader({})',INK,None),
        ('    table = cls(header)',INK,None)])
    codebox(2.73,2.55,2.55,.70,'Initial feedback: natural condition',[
        ('test_edit       PASS',INK,None),
        ('test_contains   FAIL',ACCENT_RED,None),
        ('assertion fails after shared-data edit',INK,None)])
    badge(5.25,3.19,1)

    # The outer boundary is the runner, not the agent's filesystem boundary.
    ax.add_patch(FancyBboxPatch((1.35,.76),4.03,1.58,boxstyle='round,pad=.02,rounding_size=.045',
                               facecolor='white',edgecolor='#555555',linewidth=1.1,linestyle=(0,(4,3))))
    ax.text(1.38,.64,'Random Red pilot runner',fontsize=7.6,weight='bold')
    doc(.50,1.84,'Issue + repository\nNatural or\nstabilized tests')
    doc(.50,.99,'Graded\nproduction patch',check=True)
    arrow((.76,2.00),(1.49,2.00))
    module(1.52,1.82,.78,.36,'Initial test')
    module(2.87,1.82,.92,.36,'Prompt +\nhistory')
    arrow((2.32,2.00),(2.84,2.00),'Feedback')
    arrow((3.81,2.00),(4.17,2.00),'Prompt')
    ax.add_patch(Rectangle((4.19,1.08),1.02,1.17,facecolor='#d9e6ef',edgecolor='#8b8b8b',linewidth=.7))
    ax.text(4.70,2.29,'Coding agent',fontsize=7.4,ha='center')
    module(4.29,1.80,.82,.31,'LLM','#dcd7eb')
    module(4.29,1.20,.82,.34,'Inspect / edit\nPython / pytest','#dcd7eb')
    arrow((4.48,1.78),(4.48,1.56))
    arrow((4.92,1.56),(4.92,1.78))
    ax.text(4.96,1.68,'Result',fontsize=6.1,ha='left',va='center')
    module(1.52,.96,1.12,.40,'Independent\ngrader')
    arrow((4.16,1.20),(2.67,1.20),'Production files only')
    arrow((1.49,1.16),(.76,1.16))
    ax.text(2.85,.89,'Record actions, test output, tokens and cost',fontsize=6.7,ha='left')
    arrow((1.15,2.52),(.68,2.22),dashed=True)
    arrow((3.70,2.53),(2.16,2.21),dashed=True)

    codebox(5.62,1.84,1.38,1.41,'Candidate patch',[
        ('from .generic import',INK,None),
        ('    SlapdashHeader,', CATEGORICAL[2],'#e5efdf'),
        ('    ...',INK,None),
        ('def empty(cls):',CATEGORICAL[0],None),
        ('    ...',INK,None),
        ('- cls(header)',ACCENT_RED,'#f5e2e2'),
        ('+ cls(header, [])',CATEGORICAL[2],'#e5efdf'),
        ('    ...',INK,None)])
    badge(6.96,3.19,2)
    arrow((5.23,1.53),(5.55,1.94),dashed=True)
    codebox(2.74,.04,2.52,.49,'Trusted evaluation (example trajectory)',[
        ('32 passed; 0 failed; 0 skipped', CATEGORICAL[2],None),
        ('Natural flake removed only for grading',INK,None)])
    arrow((2.13,.94),(2.85,.55),dashed=True)
    module(5.57,.68,1.40,.61,'Fresh checkout\nRestore trusted tests\nAdd hidden issue check','#e3eddb')
    arrow((5.55,.96),(2.67,1.02),dashed=True)
    ax.text(.06,.29,'Solid arrows: execution\nDashed arrows: callout / context',fontsize=6.8,va='center')
    ax.text(5.60,.34,'Example: empty-table task\nStabilized paid pilot\nRepetition 1',fontsize=6.5,va='center')
    folder=ROOT/'midpoint/figures'
    save_cns_figure(fig, folder/'workflow')
    fig.savefig(folder/'workflow.svg',bbox_inches='tight')
    plt.close(fig)


if __name__=='__main__':main()
