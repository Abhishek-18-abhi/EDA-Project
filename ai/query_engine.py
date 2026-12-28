"""A restricted, in-memory read-only query executor. No generated Python runs."""
import duckdb
import sqlglot
from sqlglot import exp
from utils.data_loader import make_tables

TABLES={"netflix","countries","genres","regions"}
FUNCTIONS={"AND","OR","NOT","COUNT","SUM","AVG","MIN","MAX","MEDIAN","ROUND","ABS","COALESCE","LOWER","UPPER","TRIM","LENGTH","SUBSTRING","CONCAT","CASE","IF","NULLIF","CAST","TRY_CAST","EXTRACT","YEAR","MONTH","DATE_TRUNC","STDDEV","STDDEV_SAMP","STDDEV_POP","VARIANCE","VAR_POP","VAR_SAMP","CORR","COVAR_SAMP","COVAR_POP","QUANTILE_CONT","PERCENTILE_CONT","DENSE_RANK","RANK","ROW_NUMBER","LAG","LEAD","GREATEST","LEAST","FLOOR","CEIL","POWER","SQRT","STR_POSITION","REGEXP_LIKE","REGEXP_MATCHES"}
FORBIDDEN=(exp.Command,exp.Insert,exp.Delete,exp.Update,exp.Create,exp.Drop,exp.Alter,exp.Copy,exp.Transaction,exp.Attach,exp.Use,exp.Set,exp.CTE,exp.Subquery,exp.Union,exp.Intersect,exp.Except,exp.Into)
MAX_ROWS=200

def validate_sql(sql):
    if not isinstance(sql,str) or len(sql)>5000:raise ValueError("Query too long or invalid.")
    trees=sqlglot.parse(sql,read="duckdb")
    if len(trees)!=1 or not isinstance(trees[0],exp.Select):raise ValueError("Only one SELECT query is supported.")
    tree=trees[0]
    if any(isinstance(node,FORBIDDEN) for node in tree.walk()):raise ValueError("Unsupported SQL operation.")
    tables=list(tree.find_all(exp.Table))
    if not tables or len(tables)>3:raise ValueError("Use one to three approved catalogue tables.")
    for t in tables:
        if not isinstance(t.this,exp.Identifier) or t.name.lower() not in TABLES or t.db or t.catalog:raise ValueError("Only registered catalogue tables may be queried.")
    if len({t.name.lower() for t in tables})!=len(tables):raise ValueError("Self joins are not supported.")
    for join in tree.find_all(exp.Join):
        # Restrict joins to the identifier key, not Cartesian or row-multiplying predicates.
        on=join.args.get("on")
        if not isinstance(on,exp.EQ) or not all(isinstance(p,exp.Column) and p.name.lower()=="show_id" and p.table for p in [on.this,on.expression]) or on.this.table.lower()==on.expression.table.lower():
            raise ValueError("Join only approved tables on qualified show_id equality.")
        if join.args.get("kind","").upper()=="CROSS":raise ValueError("Cross joins are disabled.")
    for f in tree.find_all(exp.Func):
        name=f.name.upper() if isinstance(f,exp.Anonymous) else f.sql_name().upper()
        if name not in FUNCTIONS:raise ValueError(f"Function {name} is not supported.")
    limit=tree.args.get("limit")
    if limit:
        val=limit.expression
        if not isinstance(val,exp.Literal) or not val.is_int or int(val.this)<1:raise ValueError("Use a positive integer LIMIT.")
        if int(val.this)>MAX_ROWS:tree=tree.limit(MAX_ROWS)
    else:tree=tree.limit(MAX_ROWS)
    return tree.sql(dialect="duckdb")

def execute_query(sql,df):
    checked=validate_sql(sql)
    tables=make_tables(df)
    con=duckdb.connect(":memory:",config={"enable_external_access":"false","memory_limit":"192MB","threads":"2"})
    try:
        for name,t in tables.items():con.register(name,t)
        # Disable extension auto-install/load and external access. Query operates only on data frame views.
        con.execute("SET autoinstall_known_extensions=false")
        con.execute("SET autoload_known_extensions=false")
        result=con.execute(checked).fetchdf()
        return result,checked
    finally:con.close()
