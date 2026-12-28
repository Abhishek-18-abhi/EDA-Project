"""Generate a paginated, illustrated explanation of the project."""
from pathlib import Path
import sys, json, io, html
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, Preformatted
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from utils.data_loader import load_data,clean_data,make_tables,apply_filters
from utils.statistics import summarize,iqr_outliers,z_outliers
from ai.chatbot import answer

OUT=ROOT/"reports/EDA_Project_Walkthrough.pdf"
raw=load_data();d,audit=clean_data(raw);ts=make_tables(d); stats=summarize(d.movie_minutes)
summary=json.loads((ROOT/"reports/analysis_summary.json").read_text())
fonts=Path("/usr/share/fonts/truetype/dejavu")
if (fonts/"DejaVuSans.ttf").exists():
    for alias,n in [("Body","DejaVuSans.ttf"),("BodyBold","DejaVuSans-Bold.ttf"),("Mono","DejaVuSansMono.ttf")]:
        pdfmetrics.registerFont(TTFont(alias,str(fonts/n)))
    pdfmetrics.registerFontFamily("Body",normal="Body",bold="BodyBold",italic="Body",boldItalic="BodyBold")
else:
    pdfmetrics.registerFontFamily("Helvetica",normal="Helvetica",bold="Helvetica-Bold",italic="Helvetica-Oblique")
    # Windows fallback
    Body="Helvetica"
    # map aliases below
B="Body" if (fonts/"DejaVuSans.ttf").exists() else "Helvetica"
BB="BodyBold" if B=="Body" else "Helvetica-Bold"
M="Mono" if B=="Body" else "Courier"
ink=colors.HexColor("#172333"); muted=colors.HexColor("#536376"); red=colors.HexColor("#ae3444"); pale=colors.HexColor("#f4f6f9"); teal=colors.HexColor("#147d79")
styles={
 "kicker":ParagraphStyle("kicker",fontName=BB,fontSize=10,leading=13,textColor=red,spaceAfter=7),
 "h1":ParagraphStyle("h1",fontName=BB,fontSize=24,leading=30,textColor=ink,spaceAfter=12),
 "h2":ParagraphStyle("h2",fontName=BB,fontSize=14,leading=19,textColor=ink,spaceBefore=12,spaceAfter=5),
 "body":ParagraphStyle("body",fontName=B,fontSize=10.2,leading=15.4,textColor=ink,spaceAfter=7),
 "small":ParagraphStyle("small",fontName=B,fontSize=8.8,leading=13,textColor=muted,spaceAfter=5),
 "cell":ParagraphStyle("cell",fontName=B,fontSize=9.0,leading=13,textColor=ink,spaceAfter=0),
 "head":ParagraphStyle("head",fontName=BB,fontSize=9,leading=13,textColor=colors.white),
 "code":ParagraphStyle("code",fontName=M,fontSize=8.2,leading=12,textColor=ink,spaceAfter=7,leftIndent=3),
 "big":ParagraphStyle("big",fontName=BB,fontSize=35,leading=40,textColor=ink,spaceAfter=10),
 "metric":ParagraphStyle("metric",fontName=BB,fontSize=23,leading=28,textColor=red,alignment=TA_CENTER),
 "metriclabel":ParagraphStyle("metriclabel",fontName=B,fontSize=9,leading=13,textColor=muted,alignment=TA_CENTER),
}
W,H=A4; CW=W-80
story=[]
def p(s,kind="body"):story.append(Paragraph(s,styles[kind]))
def h(s):p(s,"h2")
def small(s):p(s,"small")
def page(n,title,lead=None):
    if story:story.append(PageBreak())
    p(f"NETFLIX INSIGHT  /  WALKTHROUGH  /  {n:02}","kicker");p(title,"h1")
    if lead:p(lead)
def bullet(*lines):
    for v in lines:p("&#8226; "+v)
def code(s):
    t=Table([[Preformatted(s,styles["code"])]],colWidths=[CW])
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),pale),("BOX",(0,0),(-1,-1),.5,colors.HexColor("#d6dee7")),("TOPPADDING",(0,0),(-1,-1),10),("BOTTOMPADDING",(0,0),(-1,-1),7),("LEFTPADDING",(0,0),(-1,-1),9)]))
    story.append(t);story.append(Spacer(1,7))
def table(headers,rows,widths):
    data=[[Paragraph(str(v),styles["head"]) for v in headers]]+[[Paragraph(str(v),styles["cell"]) for v in row] for row in rows]
    t=Table(data,colWidths=[CW*x for x in widths],repeatRows=1,hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),ink),("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,pale]),("VALIGN",(0,0),(-1,-1),"TOP"),("LEFTPADDING",(0,0),(-1,-1),8),("RIGHTPADDING",(0,0),(-1,-1),8),("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6),("LINEBELOW",(0,0),(-1,0),1,teal)]))
    story.append(t);story.append(Spacer(1,8))
def callout(title,body):
    box=Table([[Paragraph("<b>"+title+"</b><br/>"+body,styles["body"])]],colWidths=[CW])
    box.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),colors.HexColor("#e9f4f3")),("LINEBEFORE",(0,0),(0,0),3,teal),("LEFTPADDING",(0,0),(-1,-1),10),("TOPPADDING",(0,0),(-1,-1),9),("BOTTOMPADDING",(0,0),(-1,-1),4)]))
    story.append(box);story.append(Spacer(1,9))
def image_for(q,width=400):
    r=answer(q,d,raw=raw)
    if r.get("image"):
        im=Image(io.BytesIO(r["image"]))
        ratio=im.imageHeight/im.imageWidth
        im.drawWidth=width; im.drawHeight=width*ratio
        story.append(im);story.append(Spacer(1,5))
    return r

page(1,"Netflix Insight: EDA + AI data analyst")
p("Complete working explanation","big")
p("A practical guide for Abhishek | BCA Data Science, Semester VI | EDA project. Learn the project from data ingestion and statistical methods to the right-side natural-language assistant and viva demonstration.")
metrics=Table([[Paragraph("8,807",styles["metric"]),Paragraph("6,131",styles["metric"]),Paragraph("2,676",styles["metric"])],[Paragraph("Catalogue titles",styles["metriclabel"]),Paragraph("Movies",styles["metriclabel"]),Paragraph("TV shows",styles["metriclabel"])]],colWidths=[CW/3]*3)
metrics.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,-1),pale),("VALIGN",(0,0),(-1,-1),"MIDDLE"),("TOPPADDING",(0,0),(-1,-1),11),("BOTTOMPADDING",(0,0),(-1,-1),10)]));story.append(metrics)
h("What you will learn")
table(["Pages","Topics"],[("2-3","Run the updated application and understand its folder / module architecture."),("4-6","Dataset fields, cleaning, derived variables and dashboard filtering."),("7-10","All 14 analysis screens, statistics, charts, outliers and decision support."),("11-13","Gemini / Ollama / offline fallbacks, SQL validation and improved answers with actual examples."),("14-16","Configuration, testing, troubleshooting, viva and demonstration script.")],[.18,.82])
callout("A crucial distinction","The dataset is a historical Kaggle catalogue snapshot through 2021. It contains title metadata, not live streaming availability, viewer scores, viewing hours or revenue. No claim about viewer demand is justified from these records alone.")
small("Source: Shivam Bansal, Netflix Movies and TV Shows (Kaggle), bundled CSV. https://www.kaggle.com/datasets/shivamb/netflix-shows")

page(2,"Run or upgrade the application", "Preserve your working Windows environment and private credentials. The updated archive adds chat improvements without replacing your data.")
h("If your project already works")
bullet("Stop the old Streamlit server with Ctrl+C and retain a backup copy.", "Extract the updated ZIP separately. Copy app.py, ai/, tests/, reports/, README.md and UPDATE_AND_RUN.md into the existing project folder. Do not replace the private .env, your working virtual environment, or local chat database.", "Use your known working Python 3.13 environment. The following example uses .venv313. Use .venv if that is the verified working environment.")
code(".\\.venv313\\Scripts\\python.exe -m streamlit run app.py")
h("If you need a fresh environment")
code("py -3.13 -m venv .venv313\n.\\.venv313\\Scripts\\python.exe -m pip install -r requirements.txt\n.\\.venv313\\Scripts\\python.exe -m streamlit run app.py")
p("Open the local URL printed in the terminal, typically http://localhost:8501. Use a regular Chrome or Edge tab. Do not interrupt the server while the browser is open.")
h("How to navigate")
table(["Area","Purpose"],[("Left sidebar","Choose a module, upload a compatible CSV, set type/year/country/genre/rating filters and select assistant mode."),("Main dashboard","Interactive Plotly charts, KPI values, tables, EDA interpretations, and downloads."),("Right-side AI data analyst","Ask a question. Read the answer, interpretation, provider and scope; inspect optional data, PNG and SQL.")],[.26,.74])
callout("Your laptop's local URL","The 192.168.x.x address is a private LAN URL. This guide is based on the project source and verified data, not a live view of your own machine. You must run the update locally.")

page(3,"Project folder and file responsibilities")
table(["File or folder","Role"],[
("app.py","Entry point; page layout, caching, filters, assistant settings, session state and exports."),
("utils/data_loader.py","load_data(), clean_data(), make_tables() and apply_filters(). Produces analysis-ready records."),
("utils/statistics.py","summarize(), iqr_outliers(), z_outliers(), count_table(); reusable statistics."),
("modules/dashboard.py","PAGES, render() and 14 view functions. Calls Plotly, Pandas, NumPy and SciPy."),
("ai/chatbot.py","answer(), offline_plan(), execute(), special analysis and provider routing."),
("ai/response_formatter.py","Generates computed answer, ranked findings, statistics, explanation and scope from actual query results."),
("ai/query_engine.py","SQLGlot validates one bounded SELECT; DuckDB executes against registered data frames."),
("ai/llm_provider.py","Gemini prompt and response handling; reads GEMINI_API_KEY and model setting."),
("ai/ollama_provider.py","Local-only HTTP API, installed-model check, JSON-schema planning."),
("ai/chart_generator.py","Matplotlib PNG charts and full-data distribution charts."),
("ai/chat_history.py","Optional SQLite history, loaded using random session token."),
("data/ + notebooks/","Raw/cleaned CSV and 5 reproducible EDA notebooks."),
("reports/ + scripts/ + tests/","Original project report and presentation, walkthrough, build utilities and regression tests.")],[.34,.66])
small("Streamlit is the web interface; the core calculations run in Python on your own machine. A database server is not required for the included catalogue.")

page(4,"The original 12 dataset columns")
table(["Field","Meaning and type"],[
("show_id","Unique title identifier; nominal string, e.g. s1."),
("type","Movie or TV Show; categorical."),
("title","Content title; text."),
("director","Recorded director name(s); text, sometimes missing."),
("cast","Comma-separated people; multi-label text."),
("country","Listed country associations; multi-label text, not a streaming location."),
("date_added","When a title was recorded as added; date, sometimes missing."),
("release_year","Original release year; discrete numeric."),
("rating","Age/content maturity label such as TV-MA; not numeric viewer ratings."),
("duration","Mixed unit string: e.g. 90 min or 2 Seasons."),
("listed_in","Comma-separated genre labels; multi-label categories."),
("description","Text summary of a title.")],[.27,.73])
h("Why types matter")
bullet("Do not average title IDs, maturity labels or countries. Use frequency counts for categories.","Numeric and temporal fields support distributions and trend analysis. Minutes and seasons have different units.","A single title may have multiple countries or genres. Split and deduplicate labels before grouping.")
small("The current bundle contains 122 known country labels and 42 genre labels. Actual values change when the user uploads another compatible dataset.")

page(5,"Data cleaning: what changes and why")
table(["Problem in raw file","Actual treatment"],[
("Whitespace / empty strings","Trim text; empty strings become missing values."),
("Duplicate rows / identifiers","Drop duplicates, then duplicate show_id values. Bundled raw file has 0 exact duplicates and 0 duplicate IDs."),
("Misplaced duration","3 duration strings were in rating; move them into missing duration and mark rating unknown."),
("Missing categorical fields","Retain a clear Unknown indicator for director, cast, country, rating, genre and description."),
("Missing/invalid dates","Parse date_added to datetime. 10 remain missing; do not invent dates."),
("Inconsistent duration units","Extract numeric movie_minutes or tv_seasons only for the correct type."),
("Negative addition gaps","14 negative gaps flagged for review, not automatically removed.")],[.36,.64])
h("Missing raw values (full snapshot)")
table(["Field","Missing","Share"],[(k,f"{v:,}",f"{100*v/len(raw):.1f}%") for k,v in raw.isna().sum().sort_values(ascending=False).head(6).items()],[.45,.25,.30])
callout("Why we keep records","Deleting all rows with an incomplete director or country could distort the content mix. Only known data is used for the specific analysis. The cleaned snapshot retains 8,807 titles.")

page(6,"Feature engineering and data flow")
table(["Derived columns","Calculation / use"],[
("movie_minutes / tv_seasons","Numeric extraction from duration using type and unit; kept in separate columns."),
("added_year / added_month","Year and month from date_added; trend and seasonal summaries."),
("addition_gap_years","added_year minus release_year; a gap measure, not proof of a licensing delay."),
("country_count / genre_count","Number of unique non-Unknown labels in each title."),
("primary_country / primary_region","First listed known country and mapping. Use all labels for country associations.")],[.38,.62])
h("Normalized analytical tables")
table(["Logical table","Row grain"],[("netflix","One record per show_id."),("countries","One show_id + country association; region mapped."),("genres","One show_id + genre association."),("regions","One show_id + region, duplicates removed.")],[.30,.70])
h("Execution pipeline")
code("load_data -> clean_data -> cache -> apply_filters\n       -> make_tables(filtered records)\n       -> dashboard charts OR chatbot query / statistics")
p("The app stores filtered records in a Pandas DataFrame. Type, year, country, genre and rating filters combine with AND; multiple choices within a category combine as OR. Since country and genre are multi-label, any selected label can match a title. SQL receives only these filtered records.")
callout("Example","Select Movie and India. A chat question such as How many titles? now counts only the selected titles. The raw quality page intentionally uses the complete file, whereas the chat missing-value tool uses matching raw records.")

page(7,"Dashboard modules 1-7: EDA foundations")
table(["Page","What to examine and explain"],[
("Overview","KPIs for selected total, movies, shows, countries; donut mix, additions trend, leading genres/countries. Explain the difference between type count and multi-label counts."),
("Dataset explorer","Search title, cast, director or description; switch original vs cleaned/filtered. Download visible CSV."),
("Data quality","Raw missing-value percentages, missingness matrix, duplicate and repair KPIs, types and cleaning audit. This uses the full uploaded dataset."),
("Descriptive statistics","Count, mean, median, mode, variance, standard deviation, quartiles, range, IQR and skewness for numeric columns. Frequency for categorical data."),
("Univariate analysis","One variable at a time: histogram, box plot, KDE, type and rating frequencies. Read center, spread, shape and potential outliers."),
("Bivariate analysis","Scatter plot, Pearson correlation, covariance, linear fit; grouped rating/type counts and runtime by maturity label. Association does not establish causation."),
("Multivariate analysis","Movie / TV subset, correlation and covariance heatmaps, pairplot sample (up to 350 complete rows), stacked genre-by-type distribution.")],[.31,.69])
h("Demonstration sequence")
p("Open Data quality first to justify cleaning, then Descriptive statistics to quantify the dataset. Change to Univariate and select movie_minutes. In Bivariate choose release_year and movie_minutes. Finish with the multivariate heatmap.")
small("The 14 pages align with the uploaded four-unit EDA syllabus; the separate original analysis report and presentation remain in the project.")

page(8,"Dashboard modules 8-14: applied analysis")
table(["Page","What to examine and explain"],[
("Genre analysis","Top distinct titles per genre, genre associations treemap, most common recorded genre combinations and release trends."),
("Rating analysis","Maturity frequency, rating by type, heatmap by top genres. Never describe TV-MA as an IMDb rating."),
("Country & region analysis","Distinct associated titles per country or mapped region; choropleth and content type comparison. Historical labels may be absent from the map."),
("Trend analysis","Original releases, date-added counts, monthly moving average and month/year heatmap; 2021 is partial."),
("Outlier analysis","IQR fences and Z-score flags, a box plot and flagged records; unusual values may be valid."),
("Reports & insights","Summarizes filtered findings. Export Markdown report and filtered CSV. Recommendations need additional business evidence."),
("EDA study guide","Four course units: foundations, univariate/bivariate methods, multivariate exploration and decision support.")],[.31,.69])
h("Use case: compare geography")
p("Ask which countries are most represented, then compare selected countries by content type or genre. Interpret as title associations rather than country-by-country streaming availability.")
callout("Export options","Interactive Plotly charts support image download; dashboard pages export relevant data. Chat displays computed tables, downloadable CSV/PNG, and executed SQL when applicable.")

page(9,"Descriptive statistics and charts")
table(["Statistic","Meaning / formula"],[("Mean","Sum of numeric values divided by valid count."),("Median","Middle ordered value; robust to extreme observations."),("Mode","Most frequent value; first tied mode reported."),("Sample variance / SD","Variance = sum of squared deviations from mean / (n-1); SD = square root of variance."),("Quartiles / IQR","Q1 = 25th percentile, Q3 = 75th percentile; IQR = Q3 - Q1."),("Skewness","Describes distribution asymmetry; inspect plots before interpreting.")],[.32,.68])
h("Example: movie runtime")
p(f"Actual full catalogue: <b>{int(stats['Count']):,}</b> valid movie runtime records. Mean = <b>{stats['Mean']:.2f} min</b>, median = <b>{stats['Median']:.0f} min</b>, sample SD = <b>{stats['Std. dev.']:.2f} min</b>. Middle half: {stats['Q1']:.0f}-{stats['Q3']:.0f} min.")
image_for("Show a histogram of movie durations",360)
small("Generated by the updated assistant using all valid movie runtimes, not the SQL row cap. Histogram bars count observations in runtime intervals.")

page(10,"Relationships, trends and anomalies")
h("Bivariate and multivariate methods")
bullet("Pearson correlation r ranges from -1 to +1 for valid paired numeric observations; direction and magnitude describe linear association. Correlation is undefined for constant variables.","Sample covariance has product units; contrast this with standardized correlation. Scatter plots help identify pattern and outliers.","The heatmap compares several numeric variables at once. Pair plots inspect relationships; any displayed fitted line is descriptive, not a causal or forecasting result.")
h("IQR and Z-score")
out,lo,hi=iqr_outliers(d,"movie_minutes");zz=z_outliers(d,"movie_minutes")
p(f"Runtime example: Q1 = {stats['Q1']:.0f}, Q3 = {stats['Q3']:.0f}, IQR = {stats['IQR']:.0f} minutes. Lower fence = Q1 - 1.5*IQR = {lo:.1f}; upper fence = Q3 + 1.5*IQR = {hi:.1f}. <b>{len(out):,}</b> runtime observations are flagged. Separately, {len(zz):,} satisfy |Z| &gt; 3. Investigate before removing.")
h("Trend analysis")
image_for("Show titles added by year",350)
small("2019 has 2,016 recorded additions, the peak observed year. The 2021 value (1,498) is partial and cannot support a conclusion about full-year performance.")

page(11,"How the assistant decides what to do")
p("A deterministic data tool handles clear overview, raw missingness, histogram/box plot and compatible chart follow-up requests before provider routing. Other questions use the selected mode.")
table(["Mode","Decision and fallback"],[
("Gemini AI","With a key, asks Gemini for a structured SQL plan. On missing key, invalid query or failed provider request, tries local Ollama, then offline tools."),
("Ollama (local)","Calls the installed local model through loopback HTTP; never calls Gemini in this mode. If unavailable, uses offline rules."),
("Offline analytics","Uses deterministic supported query templates and EDA concept definitions. No external AI request."),
("Dataset tools","High-confidence local special operations. Useful even in Gemini/Ollama mode; no cloud charge for these operations.")],[.31,.69])
h("Two stages in model-backed analysis")
bullet("Planning: the model interprets the question and proposes structured JSON containing one SELECT, chart type, x and y aliases, title and context.","Execution: the Python backend validates the SQL, registers only the filtered in-memory tables and calculates the actual results.","Presentation: the formatter computes important facts locally. An optional AI request supplies qualitative commentary; if it fails the table remains valid.")
code("question -> route / plan -> validate SELECT -> execute\n         -> computed findings -> chart + data + SQL")
callout("Why this is grounded AI","The language model is not trained on or memorizing the CSV. The project uses an existing model to translate and interpret requests; calculations use the current filtered data. Model plans can still misunderstand a question, so inspect executed SQL and scope.")

page(12,"One complete SQL example")
p("Question: <b>Compare Movies and TV Shows</b>. The offline planner and LLM planner can express this using a simple grouped query. Filtered catalogue data is registered as the netflix table.")
code("SELECT type, COUNT(DISTINCT show_id) AS titles\nFROM netflix\nGROUP BY type\nORDER BY titles DESC\nLIMIT 10;")
table(["Type","Calculated titles","Share of returned types"],[("Movie","6,131","69.6%"),("TV Show","2,676","30.4%")],[.36,.32,.32])
p("The formatter calculates 6,131 - 2,676 = <b>3,455 titles</b> difference. Shares use 8,807 returned movie/TV titles as denominator. This is a comparison of title counts, not viewership.")
image_for("Compare Movies and TV Shows",385)
small("PNG generated from the updated chat backend, not a hypothetical figure. In the app, expand Result data and View executed SQL; download the chart and CSV when needed.")

page(13,"What is better about the new chat?")
table(["Before","Updated behavior"],[("Generic result-row count","Direct answer with actual values, ranked findings, percentages when appropriate, interpretation and data scope."),("Short model-dependent prose","Core answer is computed from the data. Optional qualitative commentary is separate and omitted if unsuitable."),("Short lists only","Handles explicit category counts and country comparisons. Dataset overview summarizes known labels and title mix."),("No full-variable chart in chat","Histogram and box plot from all valid selected observations; raw missing-value chart from matching raw records."),("Repeated chart question","When the previous result is available with identical filters, reuse the computed table for a chart follow-up."),("Provider failure dominates answer","Useful computed findings first; fallback status appears separately, and provider label identifies the actual route.")],[.36,.64])
h("Example: country ranking")
image_for("Which country has the most titles?",350)
small("United States 3,690; India 1,046; United Kingdom 806. A co-production can contribute to multiple categories. The source is the bundled historical dataset.")
p("Try: Compare India and United States. How many distinct genres? Show missing values. Explain correlation. Show a histogram of movie durations. Change this to a pie chart (after a type comparison).")

page(14,"Configure Gemini and Ollama safely")
h("Gemini cloud (optional)")
bullet("Create your own eligible free-tier key at https://aistudio.google.com/apikey. Do not activate paid billing if you want to avoid API fees.","Save the key locally in .env (do not share or commit it). Model quotas and availability may change.","Select Gemini AI in Assistant settings. A failed query tries local Ollama and then deterministic tools.")
code("GEMINI_API_KEY=YOUR_OWN_KEY\nGEMINI_MODEL=gemini-3.5-flash-lite")
h("Local Ollama (no cloud API key)")
bullet("Install Ollama from https://ollama.com/download/windows, then open the app. Download the default model once; weights are not bundled in this ZIP.","In PowerShell pull and list the local model. After initial installation, local inference can work without internet.")
code("ollama pull qwen2.5:3b\nollama list\n# Project .env:\nOLLAMA_BASE_URL=http://127.0.0.1:11434\nOLLAMA_MODEL=qwen2.5:3b\nOLLAMA_TIMEOUT_SECONDS=120")
p("Choose Ollama (local) and use Check Ollama connection. The adapter only accepts loopback addresses and rejects cloud-style model names. Enable Ollama local-only settings per its official FAQ if desired. Runtime speed depends on RAM/CPU/GPU.")
callout("Privacy","Gemini mode can send questions, recent question context, schema, and limited computed rows to Google, so never enter private data or credentials. Offline tools work without an external call.")

page(15,"Security, tests and troubleshooting")
h("How SQL is restricted")
bullet("SQLGlot parses the plan and accepts one SELECT, approved table identifiers and a function allowlist. Side-effect statements, external sources, subqueries/CTEs, self/cross joins and invalid joins are rejected.","Only the filtered in-memory DuckDB tables are registered. External access is disabled, memory and thread settings are bounded, and query output is capped at 200 rows.","The application never executes arbitrary generated Python. This is educational guardrail logic, not a hardened multi-tenant sandbox.")
h("Troubleshooting")
table(["Symptom","Action"],[
("Server immediately exits","Use the verified Python 3.13 environment. Run python -m streamlit hello to isolate environment behavior; keep it running."),
("Browser connection failure","Keep terminal open. Check the printed URL in ordinary Chrome. Health check: Invoke-RestMethod http://localhost:8501/_stcore/health."),
("Gemini error / quota","Check model and key in .env; inspect provider note. Do not enable paid billing just to fix quotas."),
("Ollama unavailable","Open Ollama, ollama list, select installed model and check the connection."),
("Wrong filter / no match","Reset filters, check the requested column and execute SQL. Check whether country and genre are multi-label."),
("Chat not answering every query","Offline templates cover defined intents; local/cloud model planning is optional and may misunderstand. Ask measurable questions based on real fields.")],[.36,.64])
p("Run tests with the project's working Python executable: <b>python -m pytest -q</b>. The automated suite validates the dataset, charts, query restrictions, provider fallbacks, response metrics and dashboard pages. Actual external model calls require your own environment.")

page(16,"Viva preparation and demonstration")
h("Five-minute demonstration")
bullet("Introduce the objective: exploratory analysis of a historical Netflix catalogue with an AI-assisted dashboard.","Show Overview (8,807 titles), then Data quality and explain the three duration repairs and why Unknown is retained.","Show Univariate, Bivariate and Multivariate analysis with movie_minutes, release_year and correlation heatmap; explain the units.","Filter the data by Movie and India; ask How many titles? Show the computed answer and SQL. Reset filters and compare Movies and TV Shows.","Demonstrate an actual chart follow-up and one local fallback. Explain that AI interprets questions, SQL/Pandas calculates, and Python generates charts.")
h("Viva questions and model answers")
table(["Question","Short answer"],[
("What is EDA?","A systematic process of inspecting, cleaning, visualizing and interpreting data before modelling or decisions."),
("Did you train an LLM?","No. I integrate Gemini or a local Ollama model for planning; deterministic tools execute calculations."),
("Why DuckDB and SQLGlot?","DuckDB queries data frames without a database server; SQLGlot checks query structure before execution."),
("What does IQR flag?","Values outside Q1 - 1.5*IQR or Q3 + 1.5*IQR; these may be legitimate."),
("Why use fallback?","Local AI helps if cloud access is unavailable, and offline templates support common questions with no model."),
("Biggest limitations?","Historic snapshot, missing metadata, multi-label groups, no viewership/revenue/live availability, possible LLM query misunderstanding.")],[.37,.63])
small("Next: open reports/Viva_Preparation.md for extra questions, and run the five notebooks in order to rehearse the underlying EDA code.")
def footer(c,doc):
    c.saveState();c.setStrokeColor(colors.HexColor("#d7dfe8"));c.line(40,33,W-40,33);c.setFillColor(muted);c.setFont(B,8);c.drawString(40,20,"Netflix Insight  |  Project learning guide");c.drawRightString(W-40,20,str(doc.page));c.restoreState()
doc=SimpleDocTemplate(str(OUT),pagesize=A4,leftMargin=40,rightMargin=40,topMargin=38,bottomMargin=46,title="Netflix Insight - EDA Project Walkthrough",author="EDA Project")
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(OUT)
