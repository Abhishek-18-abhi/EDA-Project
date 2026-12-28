"""Regenerate the five educational EDA notebooks from project modules."""
from pathlib import Path
import nbformat as nbf
ROOT=Path(__file__).resolve().parents[1]
intro="""from pathlib import Path
import sys
root = Path.cwd()
if not (root / 'data/raw/netflix_titles.csv').exists():
    root = root.parent
sys.path.insert(0, str(root))
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from utils.data_loader import load_data, clean_data, make_tables
from utils.statistics import NUMERIC, summarize, iqr_outliers, z_outliers
sns.set_theme(style='whitegrid', palette='muted')
raw = load_data(root/'data/raw/netflix_titles.csv')
df, audit = clean_data(raw)
tables = make_tables(df)
"""
def md(t):return nbf.v4.new_markdown_cell(t)
def code(t):return nbf.v4.new_code_cell(t)
def save(name,title,cells):
    nb=nbf.v4.new_notebook(cells=[md("# "+title+"\nHistorical CC0 dataset from [Kaggle](https://www.kaggle.com/datasets/shivamb/netflix-shows). Run cells in order. Counts reflect the 2021 snapshot, not live streaming availability."),code(intro)]+cells,
        metadata={"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"language_info":{"name":"python"}})
    nbf.write(nb,ROOT/"notebooks"/name)
save("01_data_understanding.ipynb","Unit I: Data understanding",[
 md("## Shape, records and schema"),code("print('Shape:', raw.shape)\nraw.head()"),code("raw.info()"),
 md("## Categorical and numeric variables\nType and rating are categorical; country and genre are multi-label. Release year is discrete; date added is temporal. Duration contains mixed units."),
 code("raw.describe(include='all').T"),code("raw.nunique().sort_values(ascending=False)"),
 md("## Missingness and duplicates"),code("quality = pd.DataFrame({'missing':raw.isna().sum(), 'percentage':raw.isna().mean()*100})\ndisplay(quality.round(2))\nprint('Duplicate records:',raw.duplicated().sum())"),
 code("quality.percentage.sort_values().plot.barh(figsize=(8,4),color='#c63648'); plt.xlabel('Missing %'); plt.title('Raw value missingness'); plt.show()"),
 code("plt.figure(figsize=(12,5)); sns.heatmap(raw.head(300).isna().T,cbar=False,cmap=['#e0e4ea','#c63648']); plt.title('Missing value matrix, first 300 rows'); plt.show()"),
 md("Missing metadata does not imply that the content has no director or country. Preserve uncertainty rather than guessing.")
])
save("02_data_cleaning.ipynb","Unit I: Cleaning and feature engineering",[
 md("## Repair anomalies in the original file"),code("raw.loc[raw.duration.isna(), ['title','rating','duration']]"),
 md("Move numeric minute strings to duration only where duration is missing. Keep repaired maturity ratings Unknown. Parse dates, retain missing dates, and use separate units for TV seasons and movie minutes."),
 code("pd.Series(audit,name='audit')"),code("df[['title','type','rating','duration','movie_minutes','tv_seasons','added_year','addition_gap_years']].head(10)"),
 code("assert df.show_id.is_unique\nassert df.loc[df.type.eq('Movie'),'tv_seasons'].isna().all()\nassert df.loc[df.type.eq('TV Show'),'movie_minutes'].isna().all()\nprint('Validation passed')"),
 md("## Multi-label normalization\nA title can have multiple countries or genres. Deduplicate title-label pairs. Regions use a fixed documented convention."),
 code("display(tables['countries'].head()); display(tables['genres'].head()); display(tables['regions'].head())"),
 code("df.to_csv(root/'data/processed/netflix_cleaned.csv',index=False)\nprint('Cleaned data exported')"),
 md("Missing dates and negative addition gaps remain in the cleaned file for transparent anomaly investigation.")
])
save("03_univariate_analysis.ipynb","Unit II: Univariate statistics",[
 code("pd.DataFrame({c:summarize(df[c]) for c in NUMERIC}).T.round(2)"),
 md("## Frequency and dispersion\nFrequency counts describe categorical variables; average and variance describe numeric variables. Sample variance uses n−1."),
 code("df.type.value_counts().plot.bar(color=['#c63648','#5688b4']); plt.title('Title count by type'); plt.ylabel('Titles'); plt.xticks(rotation=0); plt.show()"),
 code("df.rating.value_counts().plot.bar(figsize=(10,4),color='#c63648'); plt.title('Maturity rating counts'); plt.ylabel('Titles'); plt.show()"),
 code("m=df.movie_minutes.dropna().astype(float)\nfig,ax=plt.subplots(1,2,figsize=(11,4)); sns.histplot(m,bins=30,ax=ax[0],color='#c63648'); ax[0].set_title('Movie runtime histogram'); sns.boxplot(x=m,ax=ax[1],color='#c63648'); ax[1].set_title('Runtime box plot'); plt.tight_layout(); plt.show()"),
 code("sns.kdeplot(m,fill=True,color='#c63648'); plt.xlabel('Minutes'); plt.title('Kernel density estimate'); plt.show()"),
 code("df.tv_seasons.value_counts().sort_index().plot.bar(figsize=(9,4),color='#5688b4'); plt.title('TV season count'); plt.xlabel('Seasons'); plt.ylabel('Titles'); plt.show()"),
 md("Runtime distributions use only movies. The season distribution uses only TV shows. Never merge these measurement units.")
])
save("04_bivariate_analysis.ipynb","Unit II: Bivariate analysis",[
 code("movie=df[df.type.eq('Movie')].dropna(subset=['movie_minutes','release_year']).copy()\nmovie['movie_minutes']=movie.movie_minutes.astype(float)\nmovie['release_year']=movie.release_year.astype(float)\nprint('Pearson:', movie.release_year.corr(movie.movie_minutes))\nprint('Sample covariance:', movie.release_year.cov(movie.movie_minutes))"),
 code("plt.figure(figsize=(9,5)); sns.regplot(data=movie,x='release_year',y='movie_minutes',scatter_kws={'alpha':.25,'s':10},line_kws={'color':'#c63648'},ci=None); plt.title('Release year vs movie runtime'); plt.show()"),
 code("pd.crosstab(df.rating,df.type).plot.bar(stacked=True,figsize=(11,4)); plt.title('Rating by content type'); plt.ylabel('Titles'); plt.tight_layout(); plt.show()"),
 code("plt.figure(figsize=(12,5)); sns.boxplot(data=movie,x='rating',y='movie_minutes'); plt.xticks(rotation=45); plt.title('Runtime by maturity rating'); plt.tight_layout(); plt.show()"),
 code("added=df.dropna(subset=['added_year']).groupby(['added_year','type']).size().unstack(fill_value=0)\nadded.plot(figsize=(10,4),marker='o'); plt.ylabel('Titles'); plt.title('Recorded additions by year'); plt.show()"),
 md("Correlation describes linear association. It does not establish causation. The partial 2021 snapshot cannot support a full-year growth conclusion.")
])
save("05_multivariate_and_decision_support.ipynb","Units III & IV: Multivariate exploration and decision support",[
 code("movie=df[df.type.eq('Movie')][['release_year','movie_minutes','addition_gap_years','genre_count','country_count']].astype(float)\ncorr=movie.corr(); cov=movie.cov(); display(corr.round(3)); display(cov.round(2))"),
 code("plt.figure(figsize=(8,6)); sns.heatmap(corr,annot=True,vmin=-1,vmax=1,cmap='coolwarm'); plt.title('Pearson correlation matrix'); plt.show()"),
 code("sample=movie.dropna().sample(n=min(250,len(movie.dropna())),random_state=42)\nsns.pairplot(sample,corner=True,diag_kind='hist',plot_kws={'alpha':.4,'s':12}); plt.show()"),
 code("genres=tables['genres'].genre.value_counts().head(10)\ngenres.sort_values().plot.barh(figsize=(8,5),color='#c63648'); plt.xlabel('Associated titles'); plt.title('Top 10 genres'); plt.show()"),
 code("countries=tables['countries'].country.value_counts().head(10)\ncountries.sort_values().plot.barh(figsize=(8,5),color='#5688b4'); plt.xlabel('Associated titles'); plt.title('Top 10 countries'); plt.show()"),
 code("tables['regions'].region.value_counts().plot.bar(figsize=(9,4)); plt.ylabel('Associated titles'); plt.title('Regional title associations'); plt.show()"),
 code("out,lo,hi=iqr_outliers(df,'movie_minutes'); z=z_outliers(df,'movie_minutes')\nprint(f'IQR fences: {lo:.1f}, {hi:.1f}; IQR outliers: {len(out)}; Z-score outliers: {len(z)}')\nout[['title','movie_minutes']].sort_values('movie_minutes').head(10)"),
 code("m=df[df.movie_minutes.notna()].copy(); m['row']=range(len(m)); m['flag']=m.show_id.isin(out.show_id)\nsns.scatterplot(data=m,x='row',y='movie_minutes',hue='flag',s=12,alpha=.6); plt.title('IQR-flagged movie runtimes'); plt.show()"),
 md("## Conclusions\nUse the actual computed distributions to identify catalogue composition, investigate missing metadata and unusual runtimes, and explore differences across genre and country associations. Views, revenue, subscriber counts and streaming availability are absent. Title counts alone cannot establish demand or profitability.")
])
print("Created five notebooks")
