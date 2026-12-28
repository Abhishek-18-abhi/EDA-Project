"""Generate PNG graphs in chat without executing arbitrary code or needing a browser."""
from io import BytesIO
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def chart_png(data,kind,x,y,title):
    if data is None or data.empty or x not in data or y not in data or x==y or kind not in {"bar","line","pie","scatter"}: return None
    t=data[[x,y]].copy().dropna()
    t[y]=pd.to_numeric(t[y],errors="coerce")
    t=t.dropna()
    if t.empty:return None
    if kind=="pie" and (len(t)>10 or (t[y]<0).any() or t[y].sum()<=0):kind="bar"
    if kind in ("bar","pie"):t=t.head(15)
    fig,ax=plt.subplots(figsize=(7,4.5),layout="constrained")
    fig.patch.set_facecolor("#1c2028");ax.set_facecolor("#1c2028")
    labels=t[x].astype(str).str.slice(0,35); values=t[y]
    ax.tick_params(colors="#e6eaf1",labelsize=9)
    for s in ax.spines.values():s.set_color("#515966")
    if kind=="pie":
        colors=["#ef6067","#80b9df","#e6bd67","#9bd0ae","#a899d7"]
        ax.pie(values,labels=labels,autopct="%1.1f%%",colors=colors,textprops={"color":"#f3f4f6","fontsize":9})
    elif kind=="bar":
        bars=ax.barh(labels[::-1],values.iloc[::-1],color="#ef6067")
        if (values>=0).all():
            ax.margins(x=.18)
            ax.bar_label(bars,labels=[f"{v:,.0f}" if float(v).is_integer() else f"{v:,.1f}" for v in values.iloc[::-1]],padding=4,color="#e6eaf1",fontsize=8)
        ax.set_xlabel(y.replace("_"," "),color="#e6eaf1");ax.xaxis.grid(alpha=.15)
    else:
        xx=pd.to_numeric(t[x],errors="coerce")
        if xx.isna().any():xx=labels
        if kind=="line":ax.plot(xx,values,color="#ef6067",marker="o",markersize=3)
        else:ax.scatter(xx,values,color="#80b9df",alpha=.65,s=20)
        ax.set_xlabel(x.replace("_"," "),color="#e6eaf1")
        ax.set_ylabel(y.replace("_"," "),color="#e6eaf1")
        ax.tick_params(axis="x",labelrotation=35)
        ax.grid(alpha=.15)
    ax.set_title(str(title)[:80],color="white",fontsize=12,weight="bold")
    b=BytesIO();fig.savefig(b,format="png",dpi=145,facecolor=fig.get_facecolor());plt.close(fig)
    return b.getvalue()


def distribution_png(values, kind, title, unit):
    """Histogram / box plot of complete non-null selected numeric observations."""
    fig,ax=plt.subplots(figsize=(7,4.3),layout="constrained")
    fig.patch.set_facecolor("#1c2028");ax.set_facecolor("#1c2028")
    ax.tick_params(colors="#e6eaf1",labelsize=9)
    for s in ax.spines.values():s.set_color("#515966")
    if kind=="histogram":
        ax.hist(values,bins=min(25,max(5,int(len(values)**0.5))),color="#ef6067",edgecolor="#1c2028")
        ax.set_ylabel("Observations",color="#e6eaf1")
    else:
        ax.boxplot(values,vert=False,patch_artist=True,boxprops={"facecolor":"#ef6067"},medianprops={"color":"white"},flierprops={"markeredgecolor":"#80b9df","markersize":3})
    ax.set_xlabel(unit.capitalize(),color="#e6eaf1")
    ax.set_title(title,color="white",fontsize=13,weight="bold")
    ax.grid(axis="x",alpha=.15)
    b=BytesIO();fig.savefig(b,format="png",dpi=145,facecolor=fig.get_facecolor());plt.close(fig)
    return b.getvalue()
