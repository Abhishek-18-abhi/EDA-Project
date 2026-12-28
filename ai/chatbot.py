"""Tool-grounded assistant: Gemini AI and offline analytical fallback."""
import re
import pandas as pd
from ai.query_engine import execute_query
from ai.chart_generator import chart_png
from ai.response_formatter import summarize_result, number
from ai import llm_provider
from utils.data_loader import make_tables, apply_filters
from utils.statistics import iqr_outliers, z_outliers, summarize


def insights(d, tables):
    n = len(d)
    m = int((d.type == "Movie").sum())
    topg = tables["genres"].genre.value_counts()
    topc = tables["countries"].country.value_counts()
    rated = d.rating.value_counts()
    lines = [f"Selection: {n:,} catalogue titles.", f"Movies: {m:,} ({100*m/max(n,1):.1f}%)."]
    if not topg.empty:
        lines.append(f"Most common genre association: {topg.index[0]} ({topg.iloc[0]:,} titles).")
    if not topc.empty:
        lines.append(f"Most common country association: {topc.index[0]} ({topc.iloc[0]:,} titles).")
    if not rated.empty:
        lines.append(f"Most common maturity rating: {rated.index[0]} ({rated.iloc[0]:,} titles).")
    return lines

def quote(s):return "'"+str(s).replace("'","''")+"'"

def result(text,table=None,sql="",image=None,title="",provider="Offline analytics"):
    return {"text":text,"table":table,"sql":sql,"image":image,"title":title,"provider":provider}

def execute(plan,d,question,*,explain_fn=None,provider="Offline analytics"):
    if not isinstance(plan,dict) or not isinstance(plan.get("sql",""),str):
        raise ValueError("Invalid analysis plan.")
    sql=plan.get("sql","").strip()
    if not sql:
        return result(str(plan.get("explanation") or "Tell me which catalogue field or EDA concept you want to analyze."),provider=provider)
    table,checked=execute_query(sql,d)
    title=str(plan.get("title") or "Analysis result")[:100]
    kind,x,y=plan.get("chart","none"),plan.get("x",""),plan.get("y","")
    requested=next((k for k in ["pie","scatter","line","bar"] if re.search(r"\b"+k+r"\s*(chart|graph|plot)\b",question.lower())),None)
    if requested and len(table.columns)>=2:
        kind=requested
        if x not in table.columns or y not in table.columns:
            x,y=table.columns[:2]
    # Multi-label groups or too many slices use a bar instead.
    if kind=="pie" and (str(x).lower() in {"country","region","genre"} or len(table)>10):kind="bar"
    png=chart_png(table,kind,x,y,title)
    # Model plan explanations are not numerical evidence. The displayed findings are computed locally.
    method=str(plan.get("explanation") or "").strip() if provider=="Offline analytics" else "A validated read-only SQL query calculates this result using the selected catalogue."
    message=summarize_result(table,question=question,sql=checked,title=title,explanation=method,selected_count=len(d),chart_kind=kind if png else "none")
    if explain_fn and not table.empty:
        try:
            detail=explain_fn(question,checked,table)
            # Keep model commentary separate and avoid duplicating/inventing numeric metrics.
            if isinstance(detail,str) and detail.strip() and not re.search(r"\d|https?://|[<>]|\b(?:viewership|subscriber growth|revenue growth|customer demand|most popular)\b",detail,re.I):
                message+="\n\n**AI interpretation (qualitative)**\n\n"+detail.strip()[:1200]
        except Exception:
            pass  # Computed facts, table and chart are still valid.
    response=result(message,table,checked,png,title,provider)
    response.update({"chart_kind":kind,"chart_x":x,"chart_y":y})
    return response

def offline_plan(question,d,history=()):
    q=question.lower().strip()
    q=re.sub(r"\b(?:usa|u\.s\.a\.|u\.s\.)(?=\s|$|[?,.])","united states",q)
    q=re.sub(r"\buk\b","united kingdom",q)
    # Basic follow-up preserves preceding subject while replacing country when one is specified.
    if q.startswith(("what about","and for","how about")) and history:
        previous=history[-1].lower()
        q=previous+" "+q
    if any(w in q for w in ["imdb","revenue","profit","subscribers","viewership","watch hours","most watched","audience rating","popular","popularity","current availability"]):
        return {"explanation":"The historical catalogue has maturity classifications and title metadata, not audience scores, viewership, revenue or live regional availability. I can compare title counts, which are not a measure of popularity."}
    concepts={
      "covariance":"Covariance measures signed joint variation in the original units. Unlike correlation, it is not standardized; use matching numeric observations.",
      "correlation":"Pearson correlation measures linear association from −1 to +1. A correlation does not prove causation; movie minutes and TV seasons must not be combined.",
      "standard deviation":"Standard deviation measures spread around the mean. It is the square root of variance and has the same units as the original values.",
      "variance":"Variance measures squared deviations around the mean. Sample variance divides by n−1; standard deviation is its square root.",
      "histogram":"A histogram groups numeric observations into bins to show distribution shape, skewness and possible unusual values.",
      "box plot":"A box plot summarizes median, Q1, Q3 and whiskers; observations outside 1.5×IQR fences are potential outliers.",
      "univariate":"Univariate analysis studies one variable at a time, for example movie duration distribution.",
      "bivariate":"Bivariate analysis studies two variables, for example runtime versus release year.",
      "multivariate":"Multivariate analysis studies several variables jointly, for example release year, runtime and addition gap.",
      "eda":"Exploratory data analysis is a workflow of inspecting, cleaning, summarizing and visualizing data to discover patterns, anomalies and relationships before modeling.",
      "kde":"A kernel density estimate smooths a numeric distribution. The area under the density is approximately one."}
    if re.match(r"(what is|what are|define|explain|difference between|how does)\b",q):
        for term,desc in concepts.items():
            if term in q:
                examples={"eda":"Inspect missing director names, analyze movie runtimes, compare content types and communicate catalogue patterns.",
                    "correlation":"Use release_year and movie_minutes on valid paired movie rows; never mix seasons and minutes.",
                    "covariance":"Compare release year and movie runtime on the same records. Units differ, so use correlation for standardized comparisons.",
                    "univariate":"Analyze movie_minutes alone with a histogram and box plot; use median and IQR to describe its center and spread.",
                    "bivariate":"Compare movie_minutes with release_year using scatter plots and correlation, or compare rating distributions by content type.",
                    "multivariate":"Choose movies and examine release_year, movie_minutes, addition_gap_years, country_count and genre_count together.",
                    "standard deviation":"Use the runtime summary to understand whether movie lengths cluster tightly around their mean.",
                    "variance":"Square deviations from the sample mean, sum and divide by n-1; the result is in squared units.",
                    "histogram":"Place movie runtimes into intervals and count observations. Unequal bin sizes affect the shape.",
                    "box plot":"Compare runtime quartiles. Points beyond whiskers are flags, not necessarily errors.",
                    "kde":"Smooth valid movie runtimes; bandwidth controls how smooth the curve appears."}
                return {"explanation":"**Definition**\n\n"+desc+"\n\n**In this project**\n\n"+examples[term]+"\n\n**Why it matters**\n\nUse the relevant dashboard page to inspect the actual pattern. Interpret with valid observations and the dataset's limits; catalogue data does not establish viewer preferences."}
    tables=make_tables(d)
    # Geographic and genre membership filtering: longest labels first; last literal match supports follow-up.
    def match(values):
        hits=[]
        for v in values:
            m=list(re.finditer(r"(?<!\w)"+re.escape(str(v).lower())+r"(?!\w)",q))
            if m:hits.append((m[-1].end(),len(str(v)),str(v)))
        return max(hits)[2] if hits else None
    country=match(tables["countries"].country.unique())
    genre=match([v for v in tables["genres"].genre.unique() if v not in {"Movies","TV Shows"}])
    region=match(tables["regions"].region.unique())
    rated=match([r for r in d.rating.unique() if len(str(r))>=2 and str(r)!="Unknown"])
    specific=re.search(r"\brating\s+(R|G)\b",question,re.I)
    if specific:rated=specific.group(1).upper()
    conditions=[]; joins=[]
    if country:joins.append("JOIN countries c ON n.show_id=c.show_id");conditions.append("c.country="+quote(country))
    elif region:joins.append("JOIN regions r ON n.show_id=r.show_id");conditions.append("r.region="+quote(region))
    if genre and len(joins)<2:joins.append("JOIN genres g ON n.show_id=g.show_id");conditions.append("g.genre="+quote(genre))
    if rated:conditions.append("n.rating="+quote(rated))
    ismovie=bool(re.search(r"\bmovies?\b|\bfilms?\b",q))
    istv=bool(re.search(r"\btv shows?\b|\bseries\b|\bseasons?\b",q))
    if ismovie and not istv:conditions.append("n.type='Movie'")
    if istv and not ismovie:conditions.append("n.type='TV Show'")
    for m in re.finditer(r"\b(after|before|since|in|from)\s+(\d{4})\b",q):
        op={"after":">","before":"<","since":">=","in":"=","from":">="}[m.group(1)]
        col="added_year" if "added" in q else "release_year"
        conditions.append(f"n.{col}{op}{int(m.group(2))}")
    between=re.search(r"between\s+(\d{4})\s+and\s+(\d{4})",q)
    if between:
        col="added_year" if "added" in q else "release_year";conditions.append(f"n.{col} BETWEEN {int(between[1])} AND {int(between[2])}")
    def base(extra=""):
        return " FROM netflix n "+" ".join(joins)+(" WHERE "+" AND ".join(conditions+([extra] if extra else [])) if conditions or extra else "")
    def plan(sql,x="",y="",chart="none",title="Catalogue result",explanation=""):
        return dict(sql=sql,x=x,y=y,chart=chart,title=title,explanation=explanation)
    top=re.search(r"top\s+(\d+)",q); n=min(int(top[1]),30) if top else 10;n=max(n,1)
    # Explicit unique-label and ranking questions, rather than accidentally counting titles.
    if re.search(r"\b(how many|number of|total|count of)\s+(?:unique |distinct |different )?(countries|genres|regions|ratings)\b",q) and not country and not genre and not region:
        if "countries" in q:return plan("SELECT COUNT(DISTINCT c.country) AS distinct_countries"+base().replace(" FROM netflix n ", " FROM netflix n JOIN countries c ON n.show_id=c.show_id "),explanation="Only known country labels are counted.")
        if "genres" in q:return plan("SELECT COUNT(DISTINCT g.genre) AS distinct_genres"+base().replace(" FROM netflix n ", " FROM netflix n JOIN genres g ON n.show_id=g.show_id "),explanation="Only known genre labels are counted.")
        if "regions" in q:return plan("SELECT COUNT(DISTINCT r.region) AS distinct_regions"+base("r.region!='Unknown'").replace(" FROM netflix n ", " FROM netflix n JOIN regions r ON n.show_id=r.show_id "),explanation="Uses the project's documented regional mapping; unknown regions excluded.")
        return plan("SELECT COUNT(DISTINCT n.rating) AS distinct_ratings"+base("n.rating!='Unknown'"),explanation="Counts maturity classifications, not review scores.")
    # Compare specifically named countries, with no double-count in each group.
    if "compare" in q or " versus " in q or " vs " in q:
        named=[str(v) for v in tables["countries"].country.unique() if re.search(r"(?<!\w)"+re.escape(str(v).lower())+r"(?!\w)",q)]
        named=[v for v in named if not any(v!=w and v.lower() in w.lower() for w in named)]
        if len(named)>=2 and len(named)<=8:
            cond=[c for c in conditions if not c.startswith("c.country=")]
            qsql="SELECT c.country AS country,COUNT(DISTINCT n.show_id) AS titles FROM netflix n "+" ".join(joins)+" WHERE "+" AND ".join(cond+["c.country IN ("+",".join(quote(v) for v in named)+")"])+" GROUP BY c.country ORDER BY titles DESC"
            return plan(qsql,"country","titles","bar","Compare selected countries","Each title is counted once per associated country.")
    # Statistical questions
    if any(k in q for k in ["mean","average","median","variance","standard deviation","minimum","maximum","longest","shortest","runtime","duration","correlation","covariance"]):
        field="tv_seasons" if istv and not ismovie else "movie_minutes"
        if "release year" in q and not any(k in q for k in ["runtime","duration","correlation","covariance"]):field="release_year"
        if "addition gap" in q:field="addition_gap_years"
        if "correlation" in q or "covariance" in q:
            fun="CORR" if "correlation" in q else "COVAR_SAMP"
            return plan(f"SELECT {fun}(n.release_year,n.{field}) AS statistic, COUNT(n.{field}) AS valid_values"+base(f"n.{field} IS NOT NULL"),explanation=f"{fun} of release year and {field.replace('_',' ')}. Association does not imply causation.")
        if "longest" in q or "shortest" in q:
            direction="DESC" if "longest" in q else "ASC"
            return plan(f"SELECT DISTINCT n.title,n.{field}"+base(f"n.{field} IS NOT NULL")+f" ORDER BY n.{field} {direction} LIMIT {n}","title",field,"bar","Title duration ranking")
        if "duration" in q and not ismovie and not istv:
            return plan("SELECT type, COUNT(*) AS titles, AVG(movie_minutes) AS avg_movie_minutes, AVG(tv_seasons) AS avg_tv_seasons FROM netflix GROUP BY type",explanation="Separate units: movie minutes and TV seasons.")
        return plan(f"SELECT COUNT(n.{field}) AS observations,ROUND(AVG(n.{field}),2) AS mean,MEDIAN(n.{field}) AS median,ROUND(STDDEV_SAMP(n.{field}),2) AS std_dev,ROUND(VAR_SAMP(n.{field}),2) AS variance,MIN(n.{field}) AS minimum,MAX(n.{field}) AS maximum"+base(f"n.{field} IS NOT NULL"),explanation=f"Statistics for {field.replace('_',' ')}; nulls excluded.")
    if any(k in q for k in ["top","most common","distribution","by ","compare","breakdown","trend","over time","graph","chart","plot","highest","lowest","which country","which genre","which region","which rating","most titles","most movies","most tv shows"]):
        if "country" in q or "countries" in q:
            if not any("countries c" in j for j in joins):joins.append("JOIN countries c ON n.show_id=c.show_id")
            group="c.country";label="country"
        elif "region" in q:
            if not any("regions r" in j for j in joins):joins.append("JOIN regions r ON n.show_id=r.show_id")
            group="r.region";label="region"
        elif "genre" in q:
            if not any("genres g" in j for j in joins):joins.append("JOIN genres g ON n.show_id=g.show_id")
            group="g.genre";label="genre"
        elif "rating" in q:group="n.rating";label="rating"
        elif any(k in q for k in ["year","trend","over time","added","released"]):
            group="n.added_year" if "added" in q else "n.release_year";label=group.split(".")[1]
            return plan(f"SELECT {group} AS {label},COUNT(DISTINCT n.show_id) AS titles"+base(f"{group} IS NOT NULL")+f" GROUP BY {group} ORDER BY {group}",label,"titles","line","Titles by year","Release and addition years have different meanings; this is a snapshot.")
        elif ismovie or istv or any(k in q for k in ["content","type","catalogue","catalog","titles","netflix"]):group="n.type";label="type"
        else:return {"explanation":"Which variable should I analyze: content type, genre, maturity rating, country, region, release year, or date added?"}
        k="pie" if "pie" in q else "bar"
        return plan(f"SELECT {group} AS {label},COUNT(DISTINCT n.show_id) AS titles"+base()+f" GROUP BY {group} ORDER BY titles DESC LIMIT {n}",label,"titles",k,"Title counts by "+label,"Counts are distinct titles within each group.")
    if any(k in q for k in ["missing","null","quality","clean","duplicate"]):
        return {"explanation":"Ask about missing values or data cleaning for a computed quality summary."}
    if any(k in q for k in ["how many","count","total","number of","titles"]) or country or genre or region or rated:
        return plan("SELECT COUNT(DISTINCT n.show_id) AS titles"+base(),explanation="Uses the current dashboard filters and the question's identified categories.")
    if any(k in q for k in ["missing","null","quality","clean","duplicate"]):
        return {"explanation":"See Data quality for the full raw-file audit. Missing country, director and rating values are preserved as Unknown; unparseable dates remain null. Three misplaced duration strings were repaired in the bundled snapshot."}
    return {"explanation":"Offline mode supports common analytical questions: compare movies and TV shows, top 5 countries, top genres, ratings by type, titles added by year, average movie duration, outliers, counts by country/year and EDA definitions. Choose Gemini for more flexible questions."}

def _question_subset(question,d):
    """Recognize explicit category/year conditions for full-data descriptive tools."""
    q=question.lower()
    q=re.sub(r"\b(?:usa|us)\b","united states",q)
    q=re.sub(r"\buk\b","united kingdom",q)
    tables=make_tables(d)
    def matches(values):
        found=[str(v) for v in values if str(v)!="Unknown" and re.search(r"(?<!\w)"+re.escape(str(v).lower())+r"(?!\w)",q)]
        return [v for v in found if not any(v!=w and v.lower() in w.lower() for w in found)]
    countries=matches(tables["countries"].country.unique())
    genres=matches([g for g in tables["genres"].genre.unique() if g not in {"Movies","TV Shows"}])
    ratings=matches([v for v in d.rating.unique() if len(str(v))>1])
    sub=apply_filters(d,countries=countries,genres=genres,ratings=ratings)
    for m in re.finditer(r"\b(after|before|since|in|from)\s+(\d{4})\b",q):
        op=m[1];year=int(m[2]);v=sub.added_year if "added" in q else sub.release_year
        mask={"after":v>year,"before":v<year,"since":v>=year,"in":v==year,"from":v>=year}[op]
        sub=sub.loc[mask.fillna(False)]
    span=re.search(r"between\s+(\d{4})\s+and\s+(\d{4})",q)
    if span:
        v=sub.added_year if "added" in q else sub.release_year
        sub=sub.loc[v.between(int(span[1]),int(span[2])).fillna(False)]
    return sub

def _special_analysis(question,d,raw=None,previous_result=None):
    """High-confidence analytical operations that should not require an LLM."""
    q=question.lower().strip()
    if re.search(r"\b(imdb|revenue|profits?|subscribers?|viewership|watch hours|most watched|audience ratings?|popularity|most popular|current availability)\b",q):
        return result("**The dataset does not contain that metric.**\n\nIt records historical title metadata and maturity classifications, not audience review scores, viewing hours, subscribers, revenue or present-day regional availability.\n\n**What I can measure instead:** compare title counts by genre, country, rating or year. This describes catalogue composition, not viewer demand.",provider="Dataset tools")
    if re.fullmatch(r"(?:give (?:me )?(?:an? )?|show (?:me )?(?:an? )?|tell me about (?:the )?|describe (?:the )?|summari[sz]e (?:the )?)?(?:netflix )?(?:dataset|catalogue|catalog|overview|data overview|summary)[?.!]*",q):
        tabs=make_tables(d); m=int(d.type.eq("Movie").sum());tv=int(d.type.eq("TV Show").sum())
        t=d.type.value_counts().rename_axis("type").reset_index(name="titles")
        return result(f"**Dataset overview**\n\nThe current selection contains **{len(d):,} catalogue titles**: **{m:,} movies ({m/max(len(d),1):.1%})** and **{tv:,} TV shows ({tv/max(len(d),1):.1%})**.\n\n**Coverage**\n\n- {tabs['countries'].country.nunique():,} known country labels.\n- {tabs['genres'].genre.nunique():,} distinct genres.\n- {d.rating.replace('Unknown',pd.NA).nunique():,} known maturity classifications.\n\n**What to explore**\n\nCompare content mix across countries and years, investigate runtime distributions, or review missing fields. It is a historical catalogue dataset, not current Netflix viewing activity.",t,image=chart_png(t,"bar","type","titles","Content mix"),title="Dataset overview",provider="Dataset tools")
    # Reuse the exact previous table only when the caller confirms unchanged filters.
    if previous_result and previous_result.get("table") is not None:
        kind=next((k for k in ("pie","bar","line","scatter") if re.search(r"\b"+k+r"\s*(chart|graph|plot)\b",q)),None)
        if kind and re.search(r"\b(this|that|same|previous|instead|convert|change|show it)\b",q):
            t=previous_result["table"]
            x=previous_result.get("chart_x",t.columns[0]);y=previous_result.get("chart_y",t.columns[1] if len(t.columns)>1 else "")
            if kind=="pie" and str(x) in {"country","region","genre"}: kind="bar"
            img=chart_png(t,kind,x,y,previous_result.get("title") or "Previous analysis")
            return result("**Chart updated.** I reused the preceding computed table without changing the data or filters." if img else "**A different chart is not suitable for this result.** The preceding table is retained; try a comparison with two variables.",t,previous_result.get("sql",""),img,previous_result.get("title","Previous analysis"),"Dataset tools")
    if re.search(r"\b(missing values?|null values?|data quality|data cleaning)\b",q):
        d=_question_subset(question,d)
        if raw is not None:
            selected=raw[raw.show_id.astype(str).isin(d.show_id.astype(str))]
            blanks=selected.replace(r"^\s*$",pd.NA,regex=True).isna().sum()
            t=pd.DataFrame({"column":blanks.index,"missing":blanks.values})
            t["percent_missing"]=t.missing.mul(100).div(max(len(selected),1)).round(2)
            t=t.sort_values("missing",ascending=False)
            lead=t.iloc[0]
            return result(f"**Answer**\n\nThe largest raw missing field is **{lead['column']}** with **{int(lead['missing']):,} missing values ({lead['percent_missing']:.1f}%)** among {len(selected):,} matching raw records.\n\n**Cleaning method**\n\nWhitespace and duplicate records are checked. Missing categorical metadata stays Unknown; invalid dates remain null. Minutes and seasons are parsed separately. Missingness is not zero, and replacing values blindly can bias analysis.\n\n**What to do next**\n\nReview Data quality to inspect full-file missingness and individual cleaning decisions.",t,image=chart_png(t,"bar","column","missing","Missing raw values"),title="Raw data quality",provider="Dataset tools")
        return result("**Data cleaning**\n\nThe project removes duplicate records and duplicate IDs, trims text, repairs misplaced duration strings, converts dates and separates movie runtime from TV seasons. Unknown metadata remains Unknown. Open Data quality for the raw-file audit.",provider="Dataset tools")
    if re.search(r"\b(histogram|box\s*plot|boxplot)\b",q) and not re.match(r"(what is|define|explain)\b",q):
        field="tv_seasons" if re.search(r"season|tv show",q) else "movie_minutes" if re.search(r"runtime|duration|movie|minute",q) else "release_year" if "release" in q else "added_year" if "added" in q else None
        if field:
            from ai.chart_generator import distribution_png
            selected=_question_subset(question,d)
            values=selected[field].dropna().astype(float)
            if values.empty:return result("No valid observations for the selected variable.",provider="Dataset tools")
            stats=summarize(values); t=stats.rename_axis("Statistic").reset_index(name="Value")
            typ="box" if re.search(r"box\s*plot|boxplot",q) else "histogram"
            unit="minutes" if field=="movie_minutes" else "seasons" if field=="tv_seasons" else "years"
            title=f"{field.replace('_',' ').capitalize()} distribution"
            message=f"**Answer**\n\nThere are **{len(values):,} valid observations**. The median is **{number(stats['Median'])} {unit}**, and the middle half lies between **{number(stats['Q1'])} and {number(stats['Q3'])} {unit}**.\n\n**Interpretation**\n\nThe mean is {number(stats['Mean'])}; the sample standard deviation is {number(stats['Std. dev.'])}. The chart uses all valid observations matching the selection and recognized question filters, not a 200-row SQL sample. A box plot flags possible outliers; it does not establish errors.\n\n**Method**\n\nNulls excluded. Units are kept separate."
            return result(message,t,image=distribution_png(values,typ,title,unit),title=title,provider="Dataset tools")
    return None

def _validate_model_plan(plan,question,d,history):
    if not isinstance(plan,dict) or not isinstance(plan.get("sql",""),str):raise ValueError("Invalid plan")
    if not plan.get("sql","").strip() and any(k in question.lower() for k in ("how many","compare","top ","average","count","distribution","trend")):
        if offline_plan(question,d,history).get("sql"):raise ValueError("No query supplied for a measurable analysis.")
    return plan

def _gemini_failure(exc):
    code=getattr(exc,"code",None) or getattr(exc,"status_code",None)
    if str(code)=="429":return "Gemini quota or rate limit was reached."
    if str(code) in {"401","403"}:return "Gemini authentication or model access failed."
    if str(code)=="404":return "The configured Gemini model was not available."
    return "Gemini could not complete a validated analysis."

def answer(question,d,history=(),key="",model="",online=False,*,mode=None,raw=None,previous_result=None):
    """Gemini → offline."""
    q=question.lower()
    if len(question)>1200:return result("Please keep questions under 1,200 characters.")
    if d.empty:return result("The current dashboard filters contain no titles.")
    special=_special_analysis(question,d,raw,previous_result)
    if special is not None:return special
    mode=mode or ("gemini" if online else "offline")
    failures=[]
    if mode=="gemini":
        if key:
            try:
                return execute(_validate_model_plan(llm_provider.plan(question,list(history),key,model or llm_provider.configured_model()),question,d,history),
                    d,question,provider="Gemini AI",
                    explain_fn=lambda q,s,t:llm_provider.explain(q,s,t,key,model or llm_provider.configured_model()))
            except Exception as exc:
                failures.append(_gemini_failure(exc))
        else:
            failures.append("No Gemini API key was configured.")
    if failures:
        fallback=answer(question,d,history,mode="offline",raw=raw,previous_result=previous_result)
        fallback["text"]+="\n\n**Provider note:** "+" ".join(failures)+" Offline result follows (computed using dataset tools)."
        return fallback
    if any(k in q for k in ["recommendation","insights","recommend ","business decision"]):
        return result("**Catalogue findings**\n\n"+"\n\n".join("- "+v for v in insights(d,make_tables(d)))+"\n\n**Recommended next steps**\n\n- Compare genre mix by country and content type.\n- Review missing metadata before drawing conclusions.\n- Investigate underrepresented catalogue groups and evaluate them against actual viewing and revenue data; catalogue counts alone cannot establish demand.")
    if "outlier" in q and not re.match(r"(what is|define|explain)",q):
        col="tv_seasons" if "season" in q or "tv show" in q else "movie_minutes"
        selected=_question_subset(question,d)
        out,lo,hi=iqr_outliers(selected,col);z=z_outliers(selected,col)
        t=out[["title",col]].sort_values(col,ascending=False).head(20)
        img=chart_png(t,"bar","title",col,"IQR flagged observations")
        return result(f"**Answer**\n\n**{len(out):,} potential IQR outliers** were identified for {col.replace(chr(95),chr(32))}.\n\n**Method**\n\nThe IQR fences are {lo:.1f} to {hi:.1f}. Separately, {len(z):,} observations meet |Z| > 3; these sets need not be identical.\n\n**Interpretation**\n\nReview the flagged titles below. Outliers can be legitimate long or short titles and should not be deleted automatically. The table displays up to 20 flagged observations.",t,image=img,title="IQR outliers")
    try:return execute(offline_plan(question,d,history),d,question)
    except Exception:return result("I could not safely compute this question with the offline templates. Try a simpler question or configure Gemini.")
