"""Create readable, numerically grounded findings from the executed result.
No LLM is required for the main answer. Counts refer to catalogue records.
"""
import re
import math
import pandas as pd


def number(value):
    if pd.isna(value):
        return "not available"
    if isinstance(value, (int, float)) or pd.api.types.is_number(value):
        v = float(value)
        if not math.isfinite(v):
            return "not available"
        return f"{v:,.0f}" if v.is_integer() else f"{v:,.2f}"
    return str(value).replace("\n", " ").replace("*", "\\*")[:100]


def name(value):
    return str(value).replace("_", " ").strip()


def _numeric_col(table):
    for c in table.columns:
        if str(c).lower() in {"titles", "count", "title_count", "total", "total_titles", "observations", "frequency"}:
            if pd.api.types.is_numeric_dtype(table[c]):
                return c
    return next((c for c in table.columns[1:] if pd.api.types.is_numeric_dtype(table[c])), None)


def _count_metric(col,sql):
    return (str(col).lower() in {"titles","count","title_count","total_titles","total","frequency"}
            and "COUNT(" in sql.upper().replace("COUNT (","COUNT("))


def _append(parts, title, body):
    if body:
        parts.append(f"**{title}**\n\n{body}")


def summarize_result(table, *, question, sql, title, explanation="", selected_count=None, chart_kind="none"):
    """Never assume the returned table is the entire dataset."""
    if table.empty:
        return ("**No matching records.**\n\nYour current filters and question returned no rows. "
                "Try resetting a filter, changing the date range, or checking the exact category. "
                "A zero result does not prove a title is absent from today's Netflix service.")
    q=question.lower()
    parts=[]
    if len(table.columns)==1 and len(table)==1:
        col=table.columns[0]; val=table.iloc[0,0]
        label=name(col)
        count = "COUNT(" in sql.upper()
        # Only use a title denominator where the query counts titles, not distinct categories.
        if count and re.search(r"COUNT\s*\(\s*(?:DISTINCT\s+)?(?:\*|(?:\w+\.)?show_id)\s*\)",sql,re.I) and any(k in label.lower() for k in ("title","count","total","movie","show")):
            _append(parts,"Answer",f"**{number(val)} titles** match your question." )
            if selected_count and pd.notna(val) and 0<=float(val)<=selected_count:
                _append(parts,"What it means",f"That is **{float(val)/selected_count:.1%}** of the {selected_count:,} titles selected in the dashboard. This is a share of catalogue records, not viewers.")
        else:
            _append(parts,"Answer",f"**{label.capitalize()}: {number(val)}**.")
    elif len(table)==1:
        row=table.iloc[0]
        stats={str(c).lower():row[c] for c in table.columns}
        if "mean" in stats and "median" in stats:
            unit=" minutes" if "movie_minutes" in sql else (" seasons" if "tv_seasons" in sql else "")
            _append(parts,"Answer",f"The average is **{number(stats['mean'])}{unit}**; the median is **{number(stats['median'])}{unit}**.")
            findings=[]
            for key,label in [("observations","Valid observations"),("std_dev","Sample standard deviation"),("variance","Sample variance"),("minimum","Minimum"),("maximum","Maximum"),("q1","First quartile"),("q3","Third quartile"),("iqr","Interquartile range")]:
                if key in stats:findings.append(f"- {label}: **{number(stats[key])}**")
            if findings:_append(parts,"Key findings","\n".join(findings))
            if pd.notna(stats["mean"]) and pd.notna(stats["median"]):
                _append(parts,"Interpretation","The mean is "+("above" if stats["mean"]>stats["median"] else "below" if stats["mean"]<stats["median"] else "equal to")+" the median. Use the histogram and box plot to investigate distribution shape and possible unusual observations; the difference alone does not prove skewness.")
        elif "statistic" in stats and ("CORR(" in sql.upper() or "COVAR_SAMP(" in sql.upper()):
            correlation="CORR(" in sql.upper()
            v=stats["statistic"]
            _append(parts,"Answer",f"**{'Pearson correlation' if correlation else 'Sample covariance'} = {number(v)}**.")
            if pd.notna(v):
                sign="positive" if v>0 else "negative" if v<0 else "zero"
                if correlation:
                    strength="very weak" if abs(v)<.2 else "weak" if abs(v)<.4 else "moderate" if abs(v)<.6 else "strong" if abs(v)<.8 else "very strong"
                    _append(parts,"Interpretation",f"This is a {strength} {sign} linear association, using a descriptive rule of thumb. Correlation does not establish causation.")
                else:_append(parts,"Interpretation",f"The variables show {sign} joint variation. Covariance depends on the variables' measurement units and is not directly comparable to correlation.")
            if "valid_values" in stats:_append(parts,"Observations",number(stats["valid_values"]))
        else:
            _append(parts,"Answer","\n".join(f"- **{name(c).capitalize()}:** {number(row[c])}" for c in table.columns[:12]))
    else:
        x=table.columns[0]; y=_numeric_col(table)
        if y is not None:
            t=table[[x,y]].dropna()
            if not t.empty:
                counting=_count_metric(y,sql)
                label="titles" if counting else name(y)
                # Distinguish a time series from a ranking, and keep the observed years explicit.
                is_time=str(x).lower() in {"year","release_year","added_year","added_month","month"} or "year" in str(x).lower()
                is_group=str(x).lower() in {"type","content_type","country","region","genre","rating","category","primary_country","primary_region"}
                vmax=t.loc[t[y].idxmax()]
                vmin=t.loc[t[y].idxmin()]
                if is_time:
                    period=lambda v: str(int(v)) if pd.notna(v) and pd.api.types.is_number(v) and float(v).is_integer() else str(v)
                    ordered=t.sort_values(x)
                    first,last=ordered.iloc[0],ordered.iloc[-1]
                    _append(parts,"Answer",f"The highest observed value was **{number(vmax[y])} {label}** in **{period(vmax[x])}**.")
                    _append(parts,"Key findings",f"- First observed period ({period(first[x])}): **{number(first[y])}**.\n- Last observed period ({period(last[x])}): **{number(last[y])}**.\n- Lowest observed period ({period(vmin[x])}): **{number(vmin[y])}**.")
                    _append(parts,"Interpretation","These are counts or measures in the historical snapshot. Addition year reflects when content was added to the recorded catalogue; release year reflects original production release. Partial years and missing dates can distort comparisons.")
                elif is_group or counting or any(k in q for k in ["top","highest","lowest","most","ranking","compare","distribution"]):
                    descending=t.sort_values(y,ascending=False,kind="stable")
                    top=descending.iloc[0]
                    ascending="lowest" in q or "least" in q or "bottom" in q or "shortest" in q
                    chosen=descending.iloc[-1] if ascending else top
                    extra=" minutes" if str(y)=="movie_minutes" else " seasons" if str(y)=="tv_seasons" else ""
                    mix=str(x).lower() in {"type","content_type"} and counting and len(t)==2 and set(t[x].astype(str))=={"Movie","TV Show"}
                    if mix:
                        movies=t.loc[t[x]=="Movie",y].iloc[0]; shows=t.loc[t[x]=="TV Show",y].iloc[0]
                        _append(parts,"Answer",f"The returned content mix contains **{number(movies)} movies** and **{number(shows)} TV shows**.")
                    else:
                        _append(parts,"Answer",f"**{number(chosen[x])}** has the {'lowest' if ascending else 'highest'} returned value: **{number(chosen[y])}{extra}**"+(" titles." if counting else f" ({label})."))
                        # Display ranks calculated from returned rows, not a potentially incomplete table's total.
                        ordered=descending.iloc[::-1] if ascending else descending
                        _append(parts,"Key findings","\n".join(f"- {i+1}. {number(row[x])}: **{number(row[y])}**" for i,(_,row) in enumerate(ordered.head(5).iterrows())))
                    if mix:
                        total=float(t[y].sum())
                        if total>0:
                            diff=float(descending.iloc[0][y])-float(descending.iloc[1][y])
                            shares="; ".join(f"{number(row[x])}: **{float(row[y])/total:.1%}**" for _,row in descending.iterrows())
                            _append(parts,"Interpretation",f"{shares} of the returned movie/TV total ({number(total)} titles). The larger category leads by **{number(diff)} titles**. This describes content mix, not audience demand.")
                    elif str(x).lower() in {"country","region","genre"}:
                        _append(parts,"Interpretation","A title can have multiple country, region or genre labels. Each ranked category counts distinct associated titles; do not add the groups to estimate a unique catalogue total.")
                    elif str(x).lower()=="rating":
                        _append(parts,"Interpretation","These are maturity classifications, not audience review scores.")
                    elif len(t)>=2:
                        _append(parts,"Interpretation",f"The difference between the highest and lowest returned values is **{number(float(vmax[y])-float(vmin[y]))}**. These comparisons refer to the rows returned by the query.")
                else:
                    _append(parts,"Answer",f"The query returned {len(table):,} records. The table shows {name(x)} and {name(y)}; the highest returned measure is **{number(vmax[y])}** and the lowest is **{number(vmin[y])}**.")
            else:_append(parts,"Answer","The query returned rows, but the selected metric contains no usable values.")
        else:
            _append(parts,"Answer",f"**{len(table):,} matching rows** are shown in the result table. Review the requested title metadata below.")
    if explanation:
        _append(parts,"Method / context",explanation)
    if chart_kind=="pie":_append(parts,"Reading the chart","Each slice represents its share of the plotted total. Multi-label category counts are not mutually exclusive catalogue shares.")
    if len(table)>=200:_append(parts,"Result limit","The SQL result is capped at 200 rows. Do not assume this is the complete set of matching titles.")
    if selected_count is not None:_append(parts,"Data scope",f"{selected_count:,} titles selected before question-specific conditions. Historical catalogue snapshot, not current Netflix availability.")
    return "\n\n".join(parts)
