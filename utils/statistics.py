"""Statistical helpers shared by dashboard, report, notebook and chatbot."""
import numpy as np
import pandas as pd
from scipy import stats

NUMERIC = ["release_year","movie_minutes","tv_seasons","added_year","addition_gap_years","country_count","genre_count"]

def summarize(series):
    s=pd.to_numeric(series,errors="coerce").dropna().astype(float)
    if s.empty: return pd.Series(dtype=float)
    mode=s.mode()
    return pd.Series({"Count":len(s),"Mean":s.mean(),"Median":s.median(),"Mode":mode.iloc[0],
        "Mode frequency":int((s==mode.iloc[0]).sum()),"Std. dev.":s.std(),"Variance":s.var(),
        "Min":s.min(),"Q1":s.quantile(.25),"Q3":s.quantile(.75),"Max":s.max(),
        "Range":s.max()-s.min(),"IQR":s.quantile(.75)-s.quantile(.25),"Skewness":s.skew()})

def iqr_outliers(d,col):
    s=d[col].dropna().astype(float)
    if s.empty: return d.iloc[0:0],float("nan"),float("nan")
    q1,q3=s.quantile([.25,.75]); iqr=q3-q1
    low,high=q1-1.5*iqr,q3+1.5*iqr
    return d.loc[(d[col]<low)|(d[col]>high)].copy(),low,high

def z_outliers(d,col,threshold=3):
    s=d[col].dropna().astype(float)
    if len(s)<2 or s.std(ddof=0)==0: return d.iloc[0:0].copy()
    return d.loc[s.index[np.abs(stats.zscore(s))>threshold]].copy()

def count_table(series,label="category",limit=None):
    out=series.value_counts(dropna=False).rename_axis(label).reset_index(name="titles")
    return out.head(limit) if limit else out
