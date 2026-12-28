# EDA Project viva preparation
## Opening (about 45 seconds)
My project analyzes the historical Netflix Movies and TV Shows catalogue using Python and Streamlit. The dashboard covers data quality, univariate, bivariate and multivariate analysis, country/region, genres, maturity classifications and trends. A right-side assistant answers dataset questions using validated SQL and statistical tools; it displays text, tables and charts. The original 8,807 records came from the CC0 Kaggle dataset. I use this analysis to describe catalogue composition and identify issues without claiming popularity or commercial results.

## Questions and answers
1. **What is EDA?** Exploring data through cleaning, statistics and visualization to understand patterns, relationships and anomalies before modelling.
2. **Why EDA before ML?** It reveals quality problems, distributions, invalid units, missingness, potential leakage and assumptions.
3. **What are the variables?** Type and maturity classification are categorical. Release year is discrete numeric, date added temporal, country and genre multi-label, description text. Runtime and seasons are separate numeric units.
4. **How do you handle missing data?** Retain uncertainties: missing categorical fields use Unknown; dates remain null. The code repairs three minute strings stored in rating.
5. **What is univariate analysis?** Study one variable; for example histogram of movie runtime and frequency of ratings.
6. **Mean/median/mode?** Mean is arithmetic average, median is the middle value, mode is an observed most-frequent value. Report tied modes consistently.
7. **What is variance?** Average squared deviation; sample variance divides by n−1. Standard deviation is its square root in the original units.
8. **Histogram vs bar chart?** Histograms bin continuous observations; bars compare categories.
9. **Box plot and IQR?** Box shows Q1, median and Q3. IQR = Q3 − Q1. Fences are Q1 − 1.5 IQR and Q3 + 1.5 IQR. Flagged points are not necessarily errors.
10. **Z-score?** Distance from mean measured in standard deviations. |Z| > 3 can flag unusually distant observations.
11. **Bivariate vs multivariate?** Two variables versus multiple variables jointly. A scatterplot helps examine two numeric variables.
12. **Correlation and covariance?** Both describe association. Pearson correlation is standardized (−1 to +1); covariance depends on measurement units. Neither establishes causation.
13. **Why separate minutes and seasons?** They are different measurement units and should not be compared as though equivalent.
14. **Why can country counts exceed total titles?** A title may have several country associations. Count each show_id once per country and once per region.
15. **What is a pair plot?** A matrix of relationships among numeric features with diagonal distributions.
16. **How does AI work?** Gemini or local Ollama optionally interprets a question and proposes read-only SQL. The validation layer checks syntax and allowed tables/functions, then DuckDB executes over filtered data frames. Python creates the chart. Gemini failures fall back to Ollama, then deterministic offline templates. Ollama requires no cloud API key when running locally.
17. **Did you train an AI model?** No. This is a tool-grounded application using an existing LLM when configured, not a newly trained model.
18. **How do you prevent fake results?** Use dataset-derived calculations and show executed SQL and tables. Restrict generated queries; explain missing fields. The LLM can still make interpretation mistakes, so inspect the computed results.
19. **What are the key findings?** 8,807 titles, 6,131 movies, 2,676 TV shows. 122 known country labels, 42 genre labels. Average movie runtime 99.56 minutes. US is the largest country association.
20. **Limitations?** Historical 2021 snapshot, missing metadata, multi-label categories, no viewership, revenue, audience ratings or current availability.
21. **What is EDA for decision support?** Provide evidence on catalogue composition, data quality and anomalies, then collect additional market data before business decisions.
22. **Why Streamlit?** Fast Python-first development of interactive dashboards, charts, controls and chat.

## Demonstration sequence (5–7 minutes)
1. Overview: discuss KPIs and content mix.
2. Data quality: show missingness and repaired fields.
3. Univariate: histogram, boxplot, KDE.
4. Bivariate: runtime vs release year and correlation.
5. Multivariate: matrix and pair plot.
6. Genre, ratings, geography and trends.
7. Ask the side assistant “Compare Movies and TV Shows”, display SQL/table/PNG, then filter Movie + India and ask “How many titles?”
8. Finish with outliers, recommendations and limitations.
