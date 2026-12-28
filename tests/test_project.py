import pandas as pd
import pytest
from utils.data_loader import load_data,clean_data,make_tables,apply_filters
from utils.statistics import iqr_outliers, summarize
from ai.query_engine import execute_query,validate_sql
from ai.chatbot import answer

@pytest.fixture(scope="module")
def catalogue():
    return clean_data(load_data())

def test_original_snapshot(catalogue):
    d,a=catalogue
    assert len(d)==8807
    assert d.type.value_counts().to_dict()=={"Movie":6131,"TV Show":2676}
    assert a["misplaced_durations_repaired"]==3
    assert d.loc[d.type=="Movie","tv_seasons"].isna().all()
    assert d.loc[d.type=="TV Show","movie_minutes"].isna().all()
    assert not d.show_id.duplicated().any()
    assert d.date_added.isna().sum()==10

def test_multilabel_and_filters(catalogue):
    d,_=catalogue;t=make_tables(d)
    assert not t["countries"].duplicated(["show_id","country"]).any()
    assert not t["regions"].duplicated(["show_id","region"]).any()
    assert not (t["countries"].region=="Unknown").any()
    india=apply_filters(d,["Movie"],countries=["India"])
    expected=t["countries"].query("country=='India'").show_id
    assert len(india)==len(d[(d.type=="Movie")&d.show_id.isin(expected)])
    assert india.type.eq("Movie").all()

def test_stats(catalogue):
    d,_=catalogue;s=summarize(d.movie_minutes)
    assert s["Count"]==6131 and round(s["Mean"],2)==99.56
    out,lo,hi=iqr_outliers(d,"movie_minutes")
    assert len(out)==450
    assert ((out.movie_minutes<lo)|(out.movie_minutes>hi)).all()

@pytest.mark.parametrize("sql",["DELETE FROM netflix","SELECT * FROM read_csv('/etc/passwd')","SELECT * FROM netflix; DROP TABLE netflix","SELECT * FROM netflix n CROSS JOIN countries c","SELECT * FROM information_schema.tables","SELECT * FROM netflix n JOIN countries c ON n.type=c.country","SELECT read_blob('/etc/passwd') FROM netflix","SELECT * FROM netflix LIMIT -1"])
def test_reject_unsafe_sql(sql):
    with pytest.raises(Exception):validate_sql(sql)

def test_sql(catalogue):
    d,_=catalogue
    t,_=execute_query("SELECT type,COUNT(*) AS titles FROM netflix GROUP BY type ORDER BY titles DESC",d)
    assert list(t.titles)==[6131,2676]
    t,_=execute_query("SELECT title FROM netflix",d)
    assert len(t)==200

@pytest.mark.parametrize("q",["Compare Movies and TV Shows","Top 5 countries","Show titles added by year","Top 10 genres","Detect duration outliers"])
def test_chat_charts(catalogue,q):
    d,_=catalogue;r=answer(q,d)
    assert r["image"].startswith(b"\x89PNG")
    assert len(r["table"])>0

def test_filtered_chat(catalogue):
    d,_=catalogue
    india=apply_filters(d,["Movie"],countries=["India"])
    r=answer("How many titles?",india)
    assert int(r["table"].iloc[0,0])==len(india)
    assert answer("What is the IMDb rating?",d)["table"] is None
    assert answer("How many titles?",d.iloc[:0])["table"] is None

def test_gemini_mock(catalogue,monkeypatch):
    d,_=catalogue
    from ai import llm_provider
    monkeypatch.setattr(llm_provider,"plan",lambda *a:{"sql":"SELECT type, COUNT(*) AS titles FROM netflix GROUP BY type ORDER BY titles DESC","chart":"bar","x":"type","y":"titles","title":"Content mix","explanation":"Count per type."})
    monkeypatch.setattr(llm_provider,"explain",lambda *a:"The calculated movie count exceeds the TV show count.")
    r=answer("Compare content",d,key="fake",model="fake",online=True)
    assert r["image"] and len(r["table"])==2
    monkeypatch.setattr(llm_provider,"plan",lambda *a:{"sql":"DROP TABLE netflix"})
    r=answer("Compare Movies and TV Shows",d,key="fake",model="fake",online=True)
    assert "Offline result follows" in r["text"] and len(r["table"])==2
