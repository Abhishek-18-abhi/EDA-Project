# EDA Project: Netflix Insight AI

**BCA Data Science, Semester VI | Exploratory Data Analysis (26UBCA605)**

An interactive Netflix catalogue analysis dashboard with a persistent right-side analytics assistant. The app uses actual data from the included historical Netflix dataset and provides visualizations, statistical calculations, SQL-backed chat, charts, exports, and decision-support insights.

This is an independent educational project, not an official Netflix product.

## Quick start (Windows 11 / VS Code)

1. Extract the ZIP. Open the extracted **EDA Project** folder in VS Code.
2. Open **Terminal → New Terminal** (PowerShell).
3. Run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the Local URL printed by Streamlit, usually http://localhost:8501. The direct Python executable means you do not need to change PowerShell's execution policy.

Alternatively, double-click `setup.bat` once, then `run.bat` each time you want to start the dashboard. Installation requires internet access. Python 3.12 or 3.13 is recommended; the project was tested here using Python 3.12.

On macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Upgrade an existing project

See `UPDATE_AND_RUN.md` before copying files. Preserve your personal .env and working Python 3.13 virtual environment. Read `reports/EDA_Project_Walkthrough.pdf` for the complete implementation and viva guide.

## Choose an assistant mode

The left sidebar includes two modes. Both use the current dashboard filters, the same read-only DuckDB query validator and Python chart generation.

| Mode | How it works | API key |
|---|---|---|
| Offline analytics | Built-in deterministic data queries and explanations, available immediately | None |
| Gemini AI | Gemini → offline tools on a failed plan or missing key | Personal Gemini key for cloud requests |

The app starts in Offline analytics so it does not send anything to a cloud provider without your choice. Each answer displays its actual provider. If the second LLM explanation call fails, the validated table and chart remain available. Only the executed query results should be treated as calculated figures.

### Option A: Gemini Free Tier

1. Visit [Google AI Studio](https://aistudio.google.com/apikey) and create a key in an eligible Free Tier project. Do not enable paid billing if you want to avoid API charges.
2. Copy `.env.example` to `.env` and fill in `GEMINI_API_KEY`. Or use the password field under Assistant settings in the app.
3. The default is `GEMINI_MODEL=gemini-3.5-flash-lite` (listed with free input/output tokens in the [pricing documentation](https://aistudio.google.com/docs/pricing#gemini-3.5-flash-lite) when this revision was prepared). Check your [project's current quota](https://aistudio.google.com/rate-limit); free access and model availability may change.
4. Select **Gemini AI** in Assistant settings. If Gemini fails, the assistant falls back to deterministic offline analysis.

Never publish your API key. The Gemini mode sends the current question, recent question context, schema and up to 30 result rows to Google. Do not send sensitive datasets without permission.

### Questions to try

- Compare Movies and TV Shows.
- Top 5 countries.
- Top 10 genres.
- Show ratings distribution.
- How many movies from India?
- Average movie duration.
- Show titles added by year.
- How many movies released after 2015?
- Detect duration outliers.
- Explain correlation.
- Give business recommendations.

Use the analysis filters to scope the questions; for example, select Movie and India to analyze only selected Indian-associated films. Old messages retain the scope of their original question. Recent questions are passed to the chosen language model as context; in local mode, they stay on the machine.

The enhanced chat presents computed answers, ranked findings, percentages for valid partitions, interpretation, method and scope. Model commentary is optional and qualitative. It supports explicit dataset overview, missing-value audit, full valid-observation histograms and box plots, multi-country comparisons, and chart follow-ups for an unchanged selection. The chat displays text, tables, PNG images, and executed SQL whenever applicable. Download a chart, download its result table, or export the conversation. The optional local SQLite history uses a random restore token. Keep it private. Chat history is stored on the machine where Streamlit runs; do not enable it on a shared machine without appropriate privacy safeguards.

## Project modules and syllabus

| Module | EDA coverage |
|---|---|
| Overview | KPI cards, content mix, genre and country counts, yearly additions |
| Dataset explorer | Raw and cleaned data, search, sortable table, CSV export |
| Data quality | Variable types, null percentages, missingness matrix, cleaning decisions |
| Descriptive statistics | Mean, median, mode, variance, standard deviation, IQR, skewness |
| Univariate | Histogram, KDE, box plot, frequency counts |
| Bivariate | Scatter plots, linear trends, correlation, covariance, group comparisons |
| Multivariate | Correlation/covariance heatmaps, pair plot, group trends |
| Genre | Top genres, combinations, treemap and release trends |
| Rating | Maturity classification distribution by type and genre |
| Country & region | Multi-label country/region counts, choropleth, comparative plots |
| Trend | Releases, additions, monthly trends, moving average, seasonal heatmap |
| Outliers | IQR, Z-score and flagged observations |
| Reports & insights | Live filtered report and decision support |
| EDA study guide | Explicit mapping to all four course units |

## Dataset

The original file `data/raw/netflix_titles.csv` is the CC0 historical snapshot [Netflix Movies and TV Shows](https://www.kaggle.com/datasets/shivamb/netflix-shows) by Shivam Bansal, downloaded from Kaggle. It contains 8,807 rows and 12 original columns. The cleaned CSV contains 8,807 titles and engineered columns. A new compatible CSV can be uploaded in the app.

The project does **not** claim to show the current Netflix catalogue, country-specific availability, commercial performance, audience ratings or popularity. Ratings in the CSV are maturity classifications, such as TV-MA and PG-13. The data includes original release year and historical date added, up to 2021. Genre and country are multi-label and a title can appear in more than one group. See `data/README.md` for definitions, provenance and geographic conventions.

### Verified snapshot results

| KPI | Value |
|---|---:|
| Total titles | 8,807 |
| Movies | 6,131 |
| TV Shows | 2,676 |
| Known country labels | 122 |
| Genre labels | 42 |
| Average movie duration | 99.56 minutes |
| Median movie duration | 98 minutes |
| Misplaced durations recovered | 3 |
| Potential movie runtime IQR outliers | 450 |

## Architecture

```text
                Streamlit application
        ┌─────────────┴─────────────┐
        │                           │
  Analytics dashboard        Right-side assistant
        │                           │
     filters            Gemini / offline
        │                           │
        └───── cleaned dataset ─────┤
                                    │
                              SQL validation
                                    │
                         DuckDB / statistical tools
                                    │
                           Text + table + chart
```

The application never executes arbitrary model-generated Python. It permits only a single bounded SELECT using registered data frames and an allowlist of tables/functions. The query engine disallows unapproved sources, mutations, table functions, subqueries, CTEs, cross joins and external access. This is a deliberately limited educational implementation, not a fully hardened multi-tenant service.

## Folder structure

```text
EDA Project/
├── app.py                     # Main web dashboard
├── requirements.txt
├── .env.example
├── .streamlit/config.toml
├── setup.bat / run.bat
├── assets/style.css
├── data/
│   ├── raw/netflix_titles.csv
│   ├── processed/netflix_cleaned.csv
│   └── README.md
├── utils/                     # Data loading, cleaning, statistical tools
├── modules/dashboard.py       # All analysis pages and chart definitions
├── ai/                        # Gemini, offline chat, SQL, chart and history tools
├── notebooks/                 # 5 annotated EDA notebooks, with outputs
├── reports/
│   ├── EDA_Project_Report.pdf
│   ├── EDA_Project_Presentation.pptx
│   ├── analysis_summary.json
│   ├── Viva_Preparation.md
│   └── AI_Integration_Update.md
├── scripts/                   # Reproduce data, notebooks and report
└── tests/                     # Data, SQL, chat and UI regression tests
```

## Jupyter notebooks

Use VS Code's Jupyter extension or start Jupyter from this folder:

```powershell
.\.venv\Scripts\python.exe -m jupyter notebook
```

Select the `.venv` Python interpreter. The five notebooks cover data understanding, cleaning, univariate analysis, bivariate analysis, and multivariate exploration/decision support. Run each notebook top to bottom. They use the real bundled CSV. Outputs are included.

## Reproduce the cleaned dataset and report

```powershell
.\.venv\Scripts\python.exe -m utils.data_loader
.\.venv\Scripts\python.exe scripts\build_report.py
.\.venv\Scripts\python.exe scripts\build_notebooks.py
.\.venv\Scripts\python.exe scripts\run_notebooks.py
```

`build_notebooks.py` overwrites the five notebook files with fresh code; run `run_notebooks.py` to add cell outputs (requires a working Jupyter kernel). The included outputs were also verified in-process in the build environment.

## Testing

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Tests validate dataset counts and repairs, separate duration units, filters, statistical results, query restrictions, computed chat images, Gemini/Ollama routing, local API structured response parsing, malformed/unsafe plans, model/endpoint restrictions, old chat-history compatibility, and all 14 dashboard views via Streamlit AppTest. Provider calls are simulated in regression tests; live Gemini credentials and actual Ollama model inference are not available in the build environment. The original analysis PDF and slides are retained; the new AI integration addendum describes the updated assistant architecture.

## GitHub and deployment

1. Create an empty GitHub repository (e.g., EDA-Project). In the project's VS Code terminal:

```powershell
git init
git add .
git commit -m "Build Netflix EDA analytics project"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/EDA-Project.git
git push -u origin main
```

2. To deploy, sign into Streamlit Community Cloud, select the repository and branch, and choose `app.py` as the app file. Configure your API key securely on the deployment host or use offline mode. Do not commit .env, virtual environments or SQLite chat history.
3. The project is prepared for local execution; no repository or public site has been created automatically.

## Troubleshooting

- Python not found: use `py --version` and ensure Python is installed.
- ModuleNotFoundError: reinstall requirements using the same .venv python executable.
- Port busy: add `--server.port 8502` to the Streamlit command.
- Gemini error: verify key, model access and quota; the app falls back to offline tools.
- Map unavailable: Plotly's world map rendering may require an internet connection for geographic assets. The country table and bar charts still work.
- Empty graphs: reset the filters or choose a variable with observations. Movie minutes and TV seasons cannot be correlated with one another.
- No chart for a scalar result: simple counts and conceptual questions return text/table. Ask for a comparison or distribution to generate a graph.
