"""Dashboard views aligned to the BCA Semester VI EDA syllabus."""
import io
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import matplotlib.pyplot as plt
import seaborn as sns
from scipy.stats import gaussian_kde
from utils.data_loader import make_tables, REGION_MAP
from utils.statistics import NUMERIC, summarize, iqr_outliers, z_outliers, count_table

PALETTE=["#ef6067","#80b9df","#e6bd67","#9bd0ae","#a899d7","#f39c73"]
PAGES=["Overview","Dataset explorer","Data quality","Descriptive statistics","Univariate analysis",
       "Bivariate analysis","Multivariate analysis","Genre analysis","Rating analysis",
       "Country & region analysis","Trend analysis","Outlier analysis","Reports & insights","EDA study guide"]

def themed(fig,height=330):
    fig.update_layout(template="plotly_dark",paper_bgcolor="#1c2028",plot_bgcolor="#1c2028",
                      height=height,margin=dict(l=12,r=12,t=45,b=15),font=dict(color="#eef2f7",size=12),
                      colorway=PALETTE,legend_title_text="",title_font_size=16)
    fig.update_xaxes(gridcolor="#353d49")
    fig.update_yaxes(gridcolor="#353d49")
    return fig

def show(fig,note="",height=330):
    st.plotly_chart(themed(fig,height),width="stretch",config={"displaylogo":False,"toImageButtonOptions":{"format":"png","scale":2}})
    if note: st.caption(note)

def bar(t,x,y,title,orientation="v",color=None,barmode="group"):
    return px.bar(t,x=x,y=y,title=title,orientation=orientation,color=color,barmode=barmode,color_discrete_sequence=PALETTE)

def count_plot(s,label,title,limit=12):
    t=count_table(s,label,limit)
    if t.empty:
        st.info("No records in this selection.");return
    t[label]=t[label].astype(str)
    show(bar(t,"titles",label,title,"h"),f"Most frequent: {t.iloc[0][label]} ({t.iloc[0].titles:,} titles).",365)

def groups(d,table,label,by=None):
    t=table.merge(d[["show_id"]+([by] if by else [])],on="show_id")
    g=[label]+([by] if by else [])
    return t.groupby(g,dropna=False).show_id.nunique().reset_index(name="titles").sort_values("titles",ascending=False)

def pair_columns(left_fn,right_fn):
    l,r=st.columns(2)
    with l: left_fn()
    with r: right_fn()

def overview(d,tables):
    st.subheader("Catalogue overview")
    n=len(d); movies=int((d.type=="Movie").sum()); tv=int((d.type=="TV Show").sum())
    for col,label,value in zip(st.columns(4),["Titles","Movies","TV shows","Countries"],[n,movies,tv,tables["countries"].country.nunique()]):
        col.metric(label,f"{value:,}")
    st.caption("All values use your active filters. Countries count distinct listed associations, not streaming availability.")
    if not n:return
    t=count_table(d.type,"type")
    trend=d.dropna(subset=["added_year"]).groupby("added_year").size().rename("titles").reset_index()
    pair_columns(lambda:show(px.pie(t,names="type",values="titles",hole=.58,title="Content mix",color_discrete_sequence=PALETTE),
                              f"Movies: {100*movies/n:.1f}% • TV shows: {100*tv/n:.1f}%."),
                 lambda:show(px.area(trend,x="added_year",y="titles",title="Titles added by year",color_discrete_sequence=PALETTE),
                              "Counts reflect this historical snapshot, not live Netflix additions."))
    pair_columns(lambda:count_plot(tables["genres"].genre,"genre","Top genres",10),
                 lambda:count_plot(tables["countries"].country,"country","Top listed countries",10))
    st.markdown("#### Insight")
    st.info(f"Of {n:,} selected titles, {movies:,} are movies and {tv:,} are TV shows. Genre and country counts can exceed the total because a title can belong to more than one group.")

def explorer(d,raw):
    st.subheader("Dataset explorer")
    mode=st.radio("View",["Cleaned & filtered","Original CSV (unfiltered)"],horizontal=True)
    data=d if mode.startswith("Clean") else raw
    q=st.text_input("Search title, director, description or cast")
    if q:
        mask=pd.Series(False,index=data.index)
        for c in ["title","director","description","cast"]:mask |= data[c].astype("string").str.contains(q,case=False,regex=False,na=False)
        data=data[mask]
    st.caption(f"{len(data):,} rows × {len(data.columns)} columns")
    st.dataframe(data,width="stretch",hide_index=True,height=550)
    st.download_button("Download displayed data (CSV)",data.to_csv(index=False).encode("utf-8"),"netflix_explorer.csv","text/csv")

def quality(raw,clean,audit):
    st.subheader("Data quality & preprocessing")
    st.caption("Audit uses the complete uploaded dataset, before dashboard filters.")
    for c,l,v in zip(st.columns(4),["Raw records","Clean records","Duplicate rows","Duration repairs"],[audit["raw_rows"],audit["clean_rows"],audit["exact_duplicates"],audit["misplaced_durations_repaired"]]):c.metric(l,f"{v:,}")
    missing=raw.isna().sum().rename("missing").rename_axis("column").reset_index()
    missing["percent"]=100*missing.missing/max(len(raw),1)
    show(bar(missing,"column","percent","Original missing values (%)"),"High missing director and country fields are preserved as Unknown; missing dates are not invented.")
    show(px.imshow(raw.isna().astype(int).iloc[:min(300,len(raw))].T,aspect="auto",title="Missing-value matrix (first 300 records)",color_continuous_scale=["#263344","#ef6067"],labels={"color":"Missing"}),"Red = missing; the sample reveals where fields are absent.",350)
    st.dataframe(missing.round(2),hide_index=True,width="stretch")
    st.markdown("#### Variable types")
    st.dataframe(pd.DataFrame({"field":raw.columns,"raw_dtype":raw.dtypes.astype(str).values,
                                "type":["Identifier","Nominal","Text","Text / nominal","Multi-label","Multi-label","Temporal","Discrete quantitative","Ordinal/nominal classification","Mixed units","Multi-label","Text"]}),hide_index=True,width="stretch")
    st.markdown("#### Cleaning decisions")
    st.write("Trim whitespace; remove exact duplicate rows and duplicate identifiers; repair duration strings misplaced in rating; parse dates and years; retain unknown categorical fields; derive movie minutes, TV seasons, added year/month and addition gap.")
    st.write(f"{audit['unparsed_dates']} dates remain missing; {audit['negative_addition_gaps']} negative gaps are flagged for review rather than deleted. Movie minutes and TV seasons never share a numeric column.")
    st.download_button("Download cleaned catalogue",clean.to_csv(index=False).encode("utf-8"),"netflix_cleaned.csv","text/csv")

def descriptive(d):
    st.subheader("Descriptive statistics")
    st.caption("Sample variance and standard deviation use ddof=1; missing values are excluded per variable. Mode is the first tied value.")
    summary=pd.DataFrame({c:summarize(d[c]) for c in NUMERIC}).T
    st.dataframe(summary.round(2),width="stretch")
    col=st.selectbox("Frequency distribution",["type","rating","primary_country","primary_region","release_year","tv_seasons"])
    count_plot(d[col],col,f"Frequency of {col.replace('_',' ')}",20)
    st.download_button("Download statistics",summary.to_csv().encode(),"descriptive_statistics.csv","text/csv")

def univariate(d):
    st.subheader("Univariate analysis")
    c=st.selectbox("Numeric variable",NUMERIC,index=1)
    s=d[c].dropna().astype(float)
    if s.empty:st.warning("No valid numeric observations for this variable.");return
    pair_columns(lambda:show(px.histogram(s,x=s,nbins=30,title="Histogram",color_discrete_sequence=PALETTE),f"Median = {s.median():.1f}; range = {s.min():.0f}–{s.max():.0f}."),
                 lambda:show(px.box(s,y=s,title="Box plot",color_discrete_sequence=PALETTE),"Box spans Q1 to Q3; points beyond whiskers are potential outliers."))
    if len(s)>2 and s.nunique()>1:
        x=np.linspace(s.min(),s.max(),200); y=gaussian_kde(s)(x)
        show(px.line(x=x,y=y,title="Kernel density estimate",labels={"x":c,"y":"Density"},color_discrete_sequence=PALETTE),"Density is smoothed; area under the curve approximates 1.")
    else: st.caption("KDE requires at least two distinct observations.")
    count_plot(d.type,"type","Content type frequency")
    count_plot(d.rating,"rating","Maturity rating frequency")

def bivariate(d):
    st.subheader("Bivariate analysis")
    x,y=st.columns(2)
    xcol=x.selectbox("X variable",NUMERIC,index=0)
    ycol=y.selectbox("Y variable",NUMERIC,index=1)
    if xcol!=ycol:
        pair=d[[xcol,ycol,"type","title"]].dropna()
        if len(pair)>1:
            corr=pair[xcol].corr(pair[ycol]); cov=pair[xcol].cov(pair[ycol])
            show(px.scatter(pair,x=xcol,y=ycol,color="type",hover_name="title",opacity=.55,title=f"{xcol} vs {ycol}",color_discrete_sequence=PALETTE),
                 f"Pearson r = {corr:.3f}; sample covariance = {cov:.2f}; n = {len(pair):,}. Correlation does not imply causation.")
            if pair[xcol].nunique()>1 and pair[ycol].nunique()>1:
                a,b=np.polyfit(pair[xcol].astype(float),pair[ycol].astype(float),1)
                xs=np.array([pair[xcol].min(),pair[xcol].max()],dtype=float)
                show(go.Figure([go.Scatter(x=pair[xcol],y=pair[ycol],mode="markers",marker=dict(opacity=.35),name="Observations"),go.Scatter(x=xs,y=a*xs+b,mode="lines",name="Linear fit")]).update_layout(title="Linear trend",xaxis_title=xcol,yaxis_title=ycol),f"OLS slope: {a:.3f}. A descriptive trend, not a prediction.")
        else:st.info("Not enough paired numeric values. Movie minutes and TV seasons never overlap.")
    else:st.info("Choose two different variables.")
    cross=d.groupby(["rating","type"]).size().reset_index(name="titles")
    show(bar(cross,"rating","titles","Rating by content type",color="type"),"Compare catalogue composition across maturity categories.")
    movie=d[d.type=="Movie"].dropna(subset=["movie_minutes"])
    if not movie.empty:
        show(px.box(movie,x="rating",y="movie_minutes",title="Movie duration by rating",color_discrete_sequence=PALETTE),"Maturity categories may have different runtime distributions.")

def multivariate(d,tables):
    st.subheader("Multivariate exploration")
    mode=st.radio("Content subset",["Movies","TV shows"],horizontal=True)
    subset=d[d.type==("Movie" if mode=="Movies" else "TV Show")]
    fields=["release_year","movie_minutes" if mode=="Movies" else "tv_seasons","addition_gap_years","country_count","genre_count"]
    nums=subset[fields].astype(float)
    if len(nums.dropna())<3:st.info("Not enough complete rows for this subset.");return
    corr=nums.corr(min_periods=3)
    cov=nums.cov(min_periods=3)
    show(px.imshow(corr,text_auto=".2f",zmin=-1,zmax=1,color_continuous_scale="RdBu_r",title="Pearson correlation matrix"),"Pairwise complete observations. Constant variables can have undefined correlations.",380)
    show(px.imshow(cov,text_auto=".1f",color_continuous_scale="RdBu_r",title="Sample covariance matrix"),"Covariance is in original units, so magnitudes are not directly comparable.",380)
    sample=nums.dropna().sample(n=min(350,len(nums.dropna())),random_state=42)
    pair=px.scatter_matrix(sample,dimensions=fields,title="Pair plot (up to 350 complete records)",color_discrete_sequence=PALETTE)
    pair.update_traces(diagonal_visible=True,showupperhalf=False,marker=dict(size=3,opacity=.5))
    show(pair,"Scatter panels compare multiple numeric variables; diagonals show distributions depending on renderer.",590)
    g=groups(d,tables["genres"],"genre","type")
    top=g.groupby("genre").titles.sum().nlargest(10).index
    show(bar(g[g.genre.isin(top)],"genre","titles","Genres by content type",color="type",barmode="stack"),"Multi-label genre membership means totals may exceed title counts.",400)

def genre(d,tables):
    st.subheader("Genre analysis")
    g=groups(d,tables["genres"],"genre")
    show(bar(g.head(15),"titles","genre","Top 15 genres","h"),"Each distinct title is counted once per genre.",435)
    if not g.empty:
        show(px.treemap(g.head(20),path=["genre"],values="titles",title="Genre membership share",color_discrete_sequence=PALETTE),"Treemap areas represent title-genre associations, not exclusive catalogue shares.")
    combos=groups(d.assign(genres_original=d.listed_in),d[["show_id","listed_in"]].rename(columns={"listed_in":"combination"}),"combination")
    show(bar(combos.head(12),"titles","combination","Most common recorded genre combinations","h"),"Combinations treat the recorded series of genres as one label.",420)
    top=g.head(8).genre
    t=tables["genres"].merge(d[["show_id","release_year"]],on="show_id")
    t=t[t.genre.isin(top)].groupby(["release_year","genre"]).show_id.nunique().reset_index(name="titles")
    show(px.line(t,x="release_year",y="titles",color="genre",title="Top genre release trends",color_discrete_sequence=PALETTE),"Historical release years, not when viewers watched these titles.")

def rating(d,tables):
    st.subheader("Maturity ratings")
    st.info("Ratings are age/content classifications (such as TV-MA and PG-13), not IMDb scores or viewer feedback.")
    count_plot(d.rating,"rating","Rating frequency",20)
    cross=d.groupby(["rating","type"]).size().reset_index(name="titles")
    show(bar(cross,"rating","titles","Ratings by type",color="type",barmode="stack"))
    g=tables["genres"].merge(d[["show_id","rating"]],on="show_id")
    top=g.genre.value_counts().head(8).index
    pivot=pd.crosstab(g[g.genre.isin(top)].genre,g[g.genre.isin(top)].rating)
    if not pivot.empty:show(px.imshow(pivot,text_auto=True,aspect="auto",title="Maturity classification by top genres",color_continuous_scale="Reds"),"Cell = title-genre membership count.",420)

def countries(d,tables):
    st.subheader("Country & region analysis")
    st.caption("Countries are production/label associations, not country-specific catalogue availability. Multi-country titles count in every listed country; region counts deduplicate within regions.")
    c=groups(d,tables["countries"],"country")
    r=groups(d,tables["regions"],"region")
    if c.empty:st.info("No known country associations.");return
    pair_columns(lambda:show(bar(c.head(15),"titles","country","Top countries","h"),f"{c.iloc[0].country} has {c.iloc[0].titles:,} associated titles.",440),
                 lambda:show(bar(r,"titles","region","Geographic regions","h"),"Regions use a documented fixed country mapping; transcontinental countries have one convention.",440))
    # Historical/unrecognized country labels are preserved in table but not renormalized into modern borders.
    modern=c[~c.country.isin(["East Germany","West Germany","Soviet Union"])]
    show(px.choropleth(modern,locations="country",locationmode="country names",color="titles",hover_name="country",color_continuous_scale="Reds",title="Worldwide title associations"),"Map renderer may omit unmapped labels; the table includes historical countries.",460)
    g=groups(d,tables["countries"],"country","type")
    show(bar(g[g.country.isin(c.head(10).country)],"country","titles","Movies and TV shows by country",color="type",barmode="stack"),"Country totals are multi-label title counts.",410)
    st.dataframe(c,hide_index=True,width="stretch",height=250)
    st.download_button("Download country counts",c.to_csv(index=False).encode(),"country_counts.csv","text/csv")

def trends(d):
    st.subheader("Time & trend analysis")
    release=d.dropna(subset=["release_year"]).groupby(["release_year","type"]).size().reset_index(name="titles")
    add=d.dropna(subset=["added_year"]).groupby(["added_year","type"]).size().reset_index(name="titles")
    show(px.line(release,x="release_year",y="titles",color="type",title="Original releases over time",color_discrete_sequence=PALETTE),"Release year is the work's original release year.")
    show(px.bar(add,x="added_year",y="titles",color="type",title="Additions by year",color_discrete_sequence=PALETTE),"2021 is an incomplete snapshot; lower counts need not indicate declining operations.")
    dated=d.dropna(subset=["date_added"]).copy()
    dated["month"]=dated.date_added.dt.to_period("M").dt.to_timestamp()
    monthly=dated.groupby("month").size().rename("titles").reset_index()
    if not monthly.empty:
        monthly=monthly.set_index("month").asfreq("MS",fill_value=0).reset_index()
        monthly["3-month moving average"]=monthly.titles.rolling(3,min_periods=3).mean()
        show(px.line(monthly,x="month",y=["titles","3-month moving average"],title="Monthly additions and moving average",color_discrete_sequence=PALETTE),"Missing months within the observed range are shown as zero recorded additions.")
        heat=pd.crosstab(dated.added_year,dated.added_month)
        show(px.imshow(heat,aspect="auto",title="Additions by month and year",labels={"x":"Month","y":"Year","color":"Titles"},color_continuous_scale="Reds"),"A blank/unobserved combination is not evidence of future or current catalogue activity.",390)

def outliers(d):
    st.subheader("Outlier & anomaly detection")
    c=st.selectbox("Variable to investigate",["movie_minutes","tv_seasons","addition_gap_years","release_year","country_count","genre_count"])
    s=d[c].dropna()
    if s.empty:st.info("No observations for this variable.");return
    out,lo,hi=iqr_outliers(d,c); z=z_outliers(d,c)
    for cl,l,v in zip(st.columns(3),["IQR outliers","|Z| > 3","Valid records"],[len(out),len(z),len(s)]):cl.metric(l,f"{v:,}")
    show(px.box(d,y=c,hover_name="title",title="IQR box plot",points="outliers",color_discrete_sequence=PALETTE),f"IQR fences: {lo:.1f} to {hi:.1f}. An outlier can be a legitimate observation.")
    t=d[["title",c]].dropna().reset_index(drop=True)
    t["row"]=t.index;t["flag"]=np.where((t[c]<lo)|(t[c]>hi),"Potential outlier","Typical")
    show(px.scatter(t,x="row",y=c,color="flag",hover_name="title",title="Potential anomalies by row",color_discrete_sequence=PALETTE),"Flags use the 1.5 × IQR rule; they are not automatically removed.")
    st.dataframe(out[["title","type",c,"rating","country"]],width="stretch",hide_index=True)
    st.download_button("Download outliers",out.to_csv(index=False).encode(),"iqr_outliers.csv","text/csv")

def insights(d,tables):
    n=len(d); m=int((d.type=="Movie").sum())
    topg=tables["genres"].genre.value_counts()
    topc=tables["countries"].country.value_counts()
    rated=d.rating.value_counts()
    lines=[f"Selection: {n:,} catalogue titles.",f"Movies: {m:,} ({100*m/max(n,1):.1f}%)."]
    if not topg.empty:lines.append(f"Most common genre association: {topg.index[0]} ({topg.iloc[0]:,} titles).")
    if not topc.empty:lines.append(f"Most common country association: {topc.index[0]} ({topc.iloc[0]:,} titles).")
    if not rated.empty:lines.append(f"Most common maturity rating: {rated.index[0]} ({rated.iloc[0]:,} titles).")
    return lines

def reports(d,tables):
    st.subheader("Reports & decision support")
    lines=insights(d,tables)
    for l in lines:st.write("• "+l)
    st.markdown("#### Recommendations")
    st.write("Compare underrepresented genres across regions before investigating catalogue diversification. Monitor title mix by year, and audit missing metadata and unusual duration/gap records. Combine this catalogue with licensed viewing or revenue data before judging popularity, demand or commercial success.")
    st.markdown("#### Limitations")
    st.write("Historical snapshot through 2021; multi-label countries and genres; incomplete metadata; no subscriber or viewing counts, revenue, user reviews, current availability or causal evidence.")
    report="# Netflix catalogue — filtered EDA report\n\n"+"\n".join("- "+x for x in lines)+"\n\n## Limitations\nHistorical catalogue snapshot. No audience ratings, views, revenue or live availability. Multi-label title associations.\n\n## Recommendation\nInvestigate catalogue composition with additional verified market data.\n"
    st.download_button("Download filtered report (Markdown)",report,"netflix_filtered_report.md","text/markdown")
    st.download_button("Download filtered records (CSV)",d.to_csv(index=False).encode(),"netflix_filtered.csv","text/csv")

def guide():
    st.subheader("EDA syllabus guide")
    for title,copy in [
      ("Unit I • Foundations of EDA","EDA explores distributions, quality, patterns and relationships before modelling. Identify categorical, quantitative, temporal and text features. Inspect nulls, duplicates, anomalous units and summary statistics."),
      ("Unit II • Univariate and bivariate","Use frequency counts, mean, median, mode, variance, standard deviation, histogram, KDE and boxplot. Scatterplots, regression trends, correlation and covariance quantify pairwise patterns."),
      ("Unit III • Multivariate","Use pair plots, correlations, group comparisons, IQR and Z-score outlier flags. Separate movie minutes from TV seasons; avoid comparing invalid units."),
      ("Unit IV • Decision support","Question → inspect → clean → explore → interpret → communicate. A catalogue composition case study can guide investigation, not prove commercial performance.")]:
        with st.expander(title,expanded=True):st.write(copy)

def render(page,d,raw,clean,audit):
    tables=make_tables(d)
    if page=="Dataset explorer":explorer(d,raw);return
    if page=="Data quality":quality(raw,clean,audit);return
    if page=="EDA study guide":guide();return
    if d.empty:st.warning("No titles match these filters. Adjust the filters on the left.");return
    views={"Overview":lambda:overview(d,tables),"Descriptive statistics":lambda:descriptive(d),
        "Univariate analysis":lambda:univariate(d),"Bivariate analysis":lambda:bivariate(d),
        "Multivariate analysis":lambda:multivariate(d,tables),"Genre analysis":lambda:genre(d,tables),
        "Rating analysis":lambda:rating(d,tables),"Country & region analysis":lambda:countries(d,tables),
        "Trend analysis":lambda:trends(d),"Outlier analysis":lambda:outliers(d),
        "Reports & insights":lambda:reports(d,tables)}
    views[page]()
