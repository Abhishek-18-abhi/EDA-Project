"""Generate a PDF report from the bundled historical catalogue, with computed charts."""
from pathlib import Path
import sys, io, json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image,Table,TableStyle,PageBreak
from reportlab.lib.pagesizes import A4
from utils.data_loader import load_data,clean_data,make_tables
from utils.statistics import summarize,iqr_outliers,z_outliers

ROOT=Path(__file__).resolve().parents[1]
raw=load_data();d,a=clean_data(raw);t=make_tables(d)
movies=d[d.type.eq("Movie")];tv=d[d.type.eq("TV Show")]
out,lo,hi=iqr_outliers(d,"movie_minutes")
zs=z_outliers(d,"movie_minutes")
genres=t["genres"].genre.value_counts();countries=t["countries"].country.value_counts();regions=t["regions"].region.value_counts()
added=d.added_year.value_counts().sort_index()
ratings=d.rating.value_counts()
stats=summarize(movies.movie_minutes)
metrics={"rows":len(d),"movies":len(movies),"tv":len(tv),"countries":int(t["countries"].country.nunique()),"genres":int(t["genres"].genre.nunique()),"runtime_mean":round(float(stats["Mean"]),2),"runtime_median":float(stats["Median"]),"runtime_std":round(float(stats["Std. dev."]),2),"iqr_outliers":len(out),"iqr_low":float(lo),"iqr_high":float(hi),"z_outliers":len(zs),"top_genres":genres.head(5).to_dict(),"top_countries":countries.head(5).to_dict(),"regions":regions.to_dict(),"ratings":ratings.head(5).to_dict(),"year_counts":{str(k):int(v) for k,v in added.items()},"missing":raw.isna().sum().to_dict(),"audit":a}
(ROOT/"reports/analysis_summary.json").write_text(json.dumps(metrics,indent=2))
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name="Hero",fontName="Helvetica-Bold",fontSize=31,leading=36,textColor=colors.HexColor("#101827"),spaceAfter=18))
styles.add(ParagraphStyle(name="Kicker",fontName="Helvetica-Bold",fontSize=11,leading=15,textColor=colors.HexColor("#b52a3d"),spaceAfter=10))
styles.add(ParagraphStyle(name="Section",fontName="Helvetica-Bold",fontSize=22,leading=26,textColor=colors.HexColor("#172537"),spaceAfter=14))
styles.add(ParagraphStyle(name="Body2",fontName="Helvetica",fontSize=10.5,leading=15,spaceAfter=9,textColor=colors.HexColor("#27364d")))
styles.add(ParagraphStyle(name="Small2",fontName="Helvetica",fontSize=9,leading=12,spaceAfter=8,textColor=colors.HexColor("#4a586b")))
story=[]
def para(x,style="Body2"):story.append(Paragraph(x,styles[style]))
def section(no,title):para(f"UNIT / SECTION {no}","Kicker");para(title,"Section")
def page():story.append(PageBreak())
def table(rows,widths=None):
    obj=Table(rows,colWidths=widths,repeatRows=1,hAlign="LEFT")
    obj.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#25344c")),("TEXTCOLOR",(0,0),(-1,0),colors.white),("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTNAME",(0,1),(-1,-1),"Helvetica"),("FONTSIZE",(0,0),(-1,-1),9.5),("BOTTOMPADDING",(0,0),(-1,-1),8),("TOPPADDING",(0,0),(-1,-1),8),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.HexColor("#f2f5f8"),colors.white]),("LINEBELOW",(0,0),(-1,-1),.4,colors.HexColor("#d9e0e7"))]))
    story.append(obj);story.append(Spacer(1,10))
def plot(fn,w=480,h=230):
    fig,ax=plt.subplots(figsize=(8,3.7),layout="constrained")
    fn(ax)
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(axis="y",alpha=.2)
    b=io.BytesIO();fig.savefig(b,format="png",dpi=150,bbox_inches="tight");plt.close(fig);b.seek(0)
    story.append(Image(b,width=w,height=h));story.append(Spacer(1,5))
def bars(s,title,ax):
    s.sort_values().plot.barh(ax=ax,color="#b52a3d");ax.set_xlabel("Missing records" if "null" in title else "Associated titles");ax.set_title(title,loc="left",fontweight="bold")
def footer(canvas,doc):
    canvas.setStrokeColor(colors.HexColor("#d9e0e7"));canvas.line(44,42,551,42)
    canvas.setFont("Helvetica",8);canvas.setFillColor(colors.HexColor("#647084"))
    canvas.drawString(44,29,"NETFLIX CATALOGUE ANALYSIS  |  EDA PROJECT")
    canvas.drawRightString(551,29,str(doc.page))
para("BCA DATA SCIENCE · SEMESTER VI","Kicker")
para("Netflix Movies &amp; TV Shows Analysis","Hero")
para("AI-powered interactive analytics dashboard","Section")
para("Exploratory Data Analysis (26UBCA605) · College project report")
story.append(Spacer(1,35))
table([["Catalogue snapshot","Movies","TV shows","Countries*"],[f"{len(d):,}",f"{len(movies):,}",f"{len(tv):,}",str(t["countries"].country.nunique())]],[125,125,125,125])
para("*Distinct country labels after splitting multi-country records. The dataset is a 2021 snapshot, not a live catalogue.","Small2")
story.append(Spacer(1,20))
para("Abstract","Section")
para("This project uses a publicly available catalogue to explore content type, genre, maturity classifications, geography, time trends and unusual observations. A Streamlit dashboard presents interactive visualizations and a side-by-side assistant that converts questions into bounded read-only analyses. The optional Gemini mode plans queries; DuckDB and Python calculate results from the selected records.")
para("Source: Shivam Bansal, Netflix Movies and TV Shows, Kaggle (CC0). https://www.kaggle.com/datasets/shivamb/netflix-shows","Small2")
page()
section("01","Data understanding and quality")
para("Objective: identify meaningful patterns and limitations before drawing conclusions. The original CSV contains 12 columns, including identifiers, text, categorical labels, release year, date added and mixed-unit duration.")
table([["Field","Original missing values","Decision"]]+[[c,str(int(raw[c].isna().sum())),"Unknown" if c in ["director","cast","country","rating"] else "Null retained" if c=="date_added" else "Repair from rating" if c=="duration" else "No missing values"] for c in ["director","cast","country","date_added","rating","duration","release_year"]],[130,130,240])
plot(lambda ax:bars(raw.isna().sum().sort_values(ascending=False).head(7),"Original null counts",ax),h=210)
para(f"The cleaning pipeline retained {a['clean_rows']:,} titles, removed {a['exact_duplicates']} exact duplicates and repaired {a['misplaced_durations_repaired']} misplaced duration strings. Missing dates remain null; {a['negative_addition_gaps']} negative addition gaps are flagged for review.","Small2")
page()
section("02","Univariate analysis")
para(f"Movies represent {100*len(movies)/len(d):.1f}% of records and TV shows {100*len(tv)/len(d):.1f}%. The average movie runtime is {stats['Mean']:.2f} minutes and the median is {stats['Median']:.0f} minutes.")
table([["Movie minutes statistic","Value"],["Count",str(int(stats["Count"]))],["Mean",f"{stats['Mean']:.2f}"],["Median",f"{stats['Median']:.0f}"],["Standard deviation",f"{stats['Std. dev.']:.2f}"],["Q1 / Q3",f"{stats['Q1']:.0f} / {stats['Q3']:.0f}"],["Min / Max",f"{stats['Min']:.0f} / {stats['Max']:.0f}"]],[250,250])
plot(lambda ax:(ax.hist(movies.movie_minutes.dropna().astype(float),bins=30,color="#b52a3d"),ax.set_title("Movie duration distribution",loc="left"),ax.set_xlabel("Runtime (minutes)"),ax.set_ylabel("Titles")),h=220)
para("Movie runtime and TV season count are analyzed separately. Frequency charts and kernel density estimates complement mean, median, variance and IQR measures.","Small2")
page()
section("03","Genres and maturity classifications")
plot(lambda ax:bars(genres.head(8),"Leading genre associations",ax),h=220)
para(f"{genres.index[0]} appears in {genres.iloc[0]:,} titles, the largest genre association in this snapshot. A single title may belong to multiple genres.")
plot(lambda ax:bars(ratings.head(8),"Most frequent maturity ratings",ax),h=220)
para("Ratings such as TV-MA, TV-14 and PG represent maturity classifications. They cannot be interpreted as viewer ratings or ratings of quality.","Small2")
page()
section("04","Countries and regions")
plot(lambda ax:bars(countries.head(8),"Leading listed countries",ax),h=225)
para(f"{countries.index[0]} has {countries.iloc[0]:,} title associations, followed by {countries.index[1]} with {countries.iloc[1]:,}. Count each distinct title once per country.")
plot(lambda ax:bars(regions,"Listed geographic regions",ax),h=215)
para("Country labels indicate reported content associations. Historical labels are retained, and transcontinental countries use a fixed convention documented in data_loader.py. Titles can count once in each of multiple regions. No regional streaming availability is recorded.","Small2")
page()
section("05","Bivariate and time analysis")
m=movies[["release_year","movie_minutes"]].astype(float).dropna()
r=m.release_year.corr(m.movie_minutes);cov=m.release_year.cov(m.movie_minutes)
plot(lambda ax:(ax.scatter(m.release_year,m.movie_minutes,s=7,alpha=.25,color="#b52a3d"),ax.set_xlabel("Release year"),ax.set_ylabel("Minutes"),ax.set_title("Movie release year versus runtime",loc="left")),h=220)
para(f"Pearson correlation = {r:.3f}; sample covariance = {cov:.2f}. The relationship is descriptive and does not establish causation.")
plot(lambda ax:(ax.plot(added.index.astype(int),added.values,color="#b52a3d",marker="o"),ax.set_xlabel("Year added"),ax.set_ylabel("Recorded titles"),ax.set_title("Catalogue additions by year",loc="left")),h=215)
para("The source covers additions through 2021, an incomplete year. Original release year and addition year are different variables.","Small2")
page()
section("06","Multivariate exploration and anomalies")
num=movies[["release_year","movie_minutes","addition_gap_years","country_count","genre_count"]].astype(float)
plot(lambda ax:sns.heatmap(num.corr(),annot=True,fmt=".2f",vmin=-1,vmax=1,cmap="coolwarm",ax=ax,annot_kws={"fontsize":8}),h=245)
para(f"Movie runtime IQR fences are {lo:.1f} to {hi:.1f} minutes. {len(out):,} potential IQR outliers and {len(zs):,} observations with |Z| &gt; 3 warrant investigation. These methods use different definitions and do not imply invalid data.")
plot(lambda ax:(ax.boxplot(m.movie_minutes,vert=False,patch_artist=True,boxprops={"facecolor":"#ef98a1"}),ax.set_title("Runtime box plot",loc="left"),ax.set_xlabel("Minutes"),ax.set_yticks([])),h=180)
para("Pair plots, group comparisons and the correlation/covariance matrices are also available in the application and notebooks.","Small2")
page()
section("07","AI assistant and decision support")
para("Architecture","Kicker")
table([["Stage","Implementation"],["Question","Chat panel with filter context"],["Interpretation","Offline templates or optional Gemini plan"],["Validation","Single SELECT; approved tables and functions"],["Calculation","DuckDB, Pandas, SciPy"],["Answer","Text, data table, PNG chart, SQL and exports"]],[130,370])
para("Example: Compare Movies and TV Shows. The assistant computes the two counts from the selected dataset rather than relying on a language model's memory. The online mode uses the user's own Gemini key, while the offline mode covers common analytical questions.")
para("Decision recommendations","Kicker")
para("Investigate underrepresented genres or geographic associations before making diversification decisions. Audit missing metadata and anomalous values. Combine catalogue metadata with authorized viewing, revenue and audience data before making commercial claims.")
para("Limitations","Kicker")
para("No viewership, subscriber metrics, revenue, IMDb scores or live availability. Multi-label counts may exceed total titles. Analysis is associative; unknown values and partial periods matter. The offline chatbot uses templates; Gemini requires a valid API key and internet access.")
para("Syllabus coverage","Kicker")
para("Unit I: data types, quality, anomalies and summaries. Unit II: frequency, dispersion, histograms, boxplots, density, scatter, trends, correlation and covariance. Unit III: pair plots, matrices, group-wise and anomaly analysis. Unit IV: workflow, interpretation, visual storytelling, reporting, and media case study.")
para("Reproduce with the project README, notebooks, app.py and tests. Dataset source: https://www.kaggle.com/datasets/shivamb/netflix-shows","Small2")
doc=SimpleDocTemplate(str(ROOT/"reports/EDA_Project_Report.pdf"),pagesize=A4,rightMargin=44,leftMargin=44,topMargin=40,bottomMargin=58,title="Netflix Movies & TV Shows Analysis",author="EDA Project")
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print("Generated report and analysis summary")
